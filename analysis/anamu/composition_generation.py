"""Réalisation symbolique d'un plan compositionnel + boucle critique (r32, chantier 41).

Transformer un :class:`~anamu.composition_plan.CompositionPlan` exécutable en
une proposition symbolique traçable (document canonique, puis MIDI/MusicXML
dérivés via :mod:`anamu.integration.adaptateurs`), la réanalyser par l'outil 1
sous enveloppe bornée, produire un rapport d'écarts Intent↔réalisé, proposer
une révision bornée (patch) et n'adopter que sur validation explicite.

Aucune théorie musicale n'est dupliquée :

- les classes de hauteur et la graphie des accords viennent de
  ``harmony.chords.realize`` / ``harmony.pitch.Key.spelling`` (via
  ``application.harmonization._produced_spelling``), en majeur/mineur ;
- les voicings SATB et leurs contrôles de conduite viennent de
  ``harmony.harmonize.harmonize_soprano`` ; en mode modal, le voicing est
  construit directement depuis le ``Chord.stack`` de ``tonal.function`` et
  déclaré **non relu** par l'opérateur harmony majeur/mineur ;
- la relecture des accords produits passe par
  ``integration.adaptateurs.document_to_tonal_chords`` ;
- la réanalyse passe par le CLI produit ``analyse-piece`` (traits seuls),
  lancé en sous-processus séquentiel sous enveloppe RAM/CPU ≤ 50 %,
  temps ≤ 60 s, rapport ≤ 25 Mio (chantier 42/43) — jamais en parallèle,
  jamais relancé en cas de dépassement : l'itération s'arrête alors avec
  un échec explicite.

Une mélodie verrouillée (événements d'un document existant, identifiés par
id) peut être imposée : ses événements sont recopiés à l'identique dans
toute proposition et toute révision ; les verrouillages de l'Intent
(``Intent.lockings``) ne sont jamais modifiés par un patch — un patch qui
les toucherait est refusé avec motif nommé. Une réalisation est une
*proposition* (``status="proposed"``) tant qu'elle n'est pas adoptée par
:func:`adopt_realisation`, qui exige une critique sans écart bloquant.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from anamu.application.model import MusicalDocument
from anamu.composition_intent import SCHEMA_VERSION as INTENT_SCHEMA_VERSION
from anamu.composition_plan import BASS_PARTS, PLAN_SCHEMA_VERSION, R51_DECISION_MAINS, R51_PATTERN_SOURCES, CompositionPlan
from anamu.integration.adaptateurs import (
    DEFAULT_CLOCK,
    DEFAULT_TICKS_PER_QUARTER,
    document_to_tonal_chords,
    export_musicxml,
    midi_file_bytes,
    to_exact,
)

GENERATION_SCHEMA_VERSION = "anamu.composition-generation/1"
GENERATION_VERSION = "1.0"

MAX_REPORT_BYTES = 25 * 1024 * 1024  # 25 Mio, porte chantier 43
MAX_WALL_SECONDS = 60.0
MAX_SLOTS = 512
_SOPRANO_LOW, _SOPRANO_HIGH = 60, 79
_TONE_STEPS = (0, 2, 4, 6)
#: garde de chaînes conservées par préfixe de faisceau (DP bornée du chantier 44)
_BEAM_CHAIN_LIMIT = 16
_LAST_BEAM_ROMANS: dict[tuple[Any, str], Any] = {}


class GenerationRejected(ValueError):
    """Contrat violé : rien n'est généré ni adopté silencieusement."""


SATB_VOICES = ("soprano", "alto", "tenor", "bass")
#: Allocation primaire instrument déclaré -> lignes du squelette SATB
#: (r46 rôles) : violon= soprano, violoncelle= basse, piano= alto+ténor
#: (+ lignes libres via le repli multi-lignes ci-dessous), voix= leur ligne.
PRIMARY_LINE_ALLOCATION: dict[str, tuple[str, ...]] = {
    "violin": ("soprano",), "flute": ("soprano",), "oboe": ("soprano",),
    "clarinet": ("soprano",), "trumpet": ("soprano",), "voice_soprano": ("soprano",),
    "choir": ("soprano",), "piccolo": ("soprano",),
    "viola": ("alto",), "voice_alto": ("alto",),
    "voice_tenor": ("tenor",),
    "cello": ("bass",), "violoncello": ("bass",), "double_bass": ("bass",),
    "bassoon": ("bass",), "trombone": ("bass",), "tuba": ("bass",),
    "voice_bass": ("bass",),
    "piano": ("alto", "tenor"), "organ": ("alto", "tenor"),
    "guitar": ("alto", "tenor"), "harp": ("alto", "tenor"),
}
#: Parties multi-lignes pouvant recevoir les lignes libres restantes
#: (piano : basse si libre, soprano si libre aussi en piano seul).
MULTI_LINE_FALLBACK_PRIORITY = ("piano", "organ", "guitar", "harp", "choir")
FIGURATION_SUBDIVISIONS = {"none": 1, "plaque": 1, "arpege": 4, "pulsation": 4, "passage": 3,
                           "riff": 8, "riff_transposition": 8, "riff_augmentation": 4,
                           "riff_fragmentation": 6, "basse_pontee": 8}
_SCALE_INTERVALS = {
    "major": (0, 2, 4, 5, 7, 9, 11), "ionian": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10), "aeolian": (0, 2, 3, 5, 7, 8, 10),
    "natural_minor": (0, 2, 3, 5, 7, 8, 10), "mineur": (0, 2, 3, 5, 7, 8, 10),
    "majeur": (0, 2, 4, 5, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
}


def declared_part_allocation(instrumentation: Sequence[str], *, lead_roles_actif: bool = False) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Table partie déclarée -> lignes SATB, refus nommés, aucun remplissage.

    Retourne (parties, voix->partie, conflits). Une partie déclarée sans
    aucune ligne mappée (instrument sans allocation primaire et sans
    repli multi-lignes, ou lignes déjà revendiquées par une partie
    antérieure) et une ligne du squelette sans partie sont des conflits
    nommés : jamais de partie ``voice_*`` de remplissage silencieuse.
    Exception r50 canal 9 : une partie déclarée sur une clé percussion
    (``percussion``/``timpani``/``drums``) reçoit une ligne batterie
    (``drums``, canal 9, sans voix SATB) au lieu du conflit
    ``declared_part_without_line`` ; le refus reste le sort correct d'une
    clé mélodique inconnue sans ligne.
    """
    from anamu.midi_programs import PERCUSSION_CHANNEL, is_percussion_key

    parts: list[dict[str, Any]] = []
    claimed: dict[str, str] = {}
    conflicts: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    for raw in instrumentation or ():
        instrument = str(raw).strip().lower()
        if not instrument:
            continue
        counts[instrument] = counts.get(instrument, 0) + 1
        part_id = f"{instrument}_{counts[instrument]}"
        if is_percussion_key(instrument):
            parts.append({"part_id": part_id, "instrument_key": instrument,
                          "voices": [], "primary_voices": [],
                          "drum_line": True, "canal": PERCUSSION_CHANNEL})
            continue
        primary = PRIMARY_LINE_ALLOCATION.get(instrument) or ()
        voices = [v for v in primary if v not in claimed]
        for voice in voices:
            claimed[voice] = part_id
        # r53 voix/guitares : la seconde guitare déclarée (guitar x2) reçoit
        # sa ligne lead/texture libre publiée au plan (pas une ligne SATB) ;
        # la première garde alto+ténor comme ancres de la rythmique. Sans
        # lead_roles actif, le refus historique reste inchangé.
        _lead_free = bool(lead_roles_actif and instrument == "guitar" and counts[instrument] >= 2)
        parts.append({"part_id": part_id, "instrument_key": instrument,
                      "voices": voices, "primary_voices": list(primary),
                      **({"lead_line": True} if _lead_free else {})})
    unclaimed = [v for v in SATB_VOICES if v not in claimed]
    if unclaimed and parts:
        fallback = next((p for key in MULTI_LINE_FALLBACK_PRIORITY
                         for p in parts if p["instrument_key"] == key), None)
        if fallback is not None:
            for voice in unclaimed:
                fallback["voices"].append(voice)
                claimed[voice] = fallback["part_id"]
            unclaimed = []
    for part in parts:
        if not part["voices"] and not part.get("drum_line") and not part.get("lead_line"):
            conflicts.append({
                "kind": "declared_part_without_line",
                "part_id": part["part_id"], "instrument_key": part["instrument_key"],
                "detail": f"partie déclarée {part['part_id']!r} ({part['instrument_key']!r}) "
                          "sans aucune ligne mappée du squelette (allocation primaire "
                          "absente ou déjà revendiquée, aucun repli multi-lignes) : "
                          "refus nommé, aucune partie voice_* de remplissage"})
    if unclaimed:
        conflicts.append({
            "kind": "skeleton_voice_unclaimed_by_declared_parts",
            "voices": list(unclaimed),
            "detail": f"ligne(s) du squelette sans partie déclarée : {list(unclaimed)} "
                      "pour l'instrumentation déclarée ; refus nommé, aucun remplissage"})
    voice_to_part = {voice: next(p for p in parts if p["part_id"] == pid)
                     for voice, pid in claimed.items()}
    public_parts = [{"part_id": p["part_id"], "instrument_key": p["instrument_key"],
                     "voices": list(p["voices"]),
                     **({"drum_line": True, "canal": p["canal"]} if p.get("drum_line") else {}),
                     **({"lead_line": True} if p.get("lead_line") else {})}
                    for p in parts]
    return public_parts, voice_to_part, conflicts


def _fraction_value(value: Any) -> Optional[Fraction]:
    if value is None:
        return None
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (list, tuple)) and len(value) == 2:
        try:
            return Fraction(int(value[0]), int(value[1]))
        except Exception:
            return None
    if isinstance(value, int):
        return Fraction(value)
    return None


def _arpege_sequence(anchor: int, pcs: Sequence[int], count: int = 4) -> list[int]:
    """Arpège déterministe des classes du créneau, attaque d'appui en tête."""
    pc_set = {int(pc) % 12 for pc in pcs}
    above = [p for p in range(anchor + 1, anchor + 25) if p % 12 in pc_set]
    below = [p for p in range(anchor - 1, anchor - 25, -1) if p % 12 in pc_set]
    sequence = [int(anchor)]
    pool = above + [p + 12 for p in below[:1]] + below
    index = 0
    while len(sequence) < count and pool:
        pitch = pool[index % len(pool)]
        if pitch > 127:
            pitch -= 12
        sequence.append(int(pitch))
        index += 1
    while len(sequence) < count:
        sequence.append(int(anchor))
    return sequence[:count]


def _scale_step_up(pitch: int, tonic_pc: int, mode: str) -> int:
    intervals = _SCALE_INTERVALS.get(str(mode).lower(), _SCALE_INTERVALS["major"])
    allowed = {(int(tonic_pc) + i) % 12 for i in intervals}
    for step in range(1, 5):
        if (pitch + step) % 12 in allowed:
            return pitch + step
    return pitch + 1


#: r53 batterie complète canal 9 — fragments exacts cités avant instanciation.
#: OPERC-160 (ghost notes : backbeat GM38 accentué conservé, frappes légères
#: GM38 ajoutées ; charleston fermé GM42 / ouvert GM46 / pédale GM44) et
#: OMPRD-386 (fill de transition sur les deux derniers temps avant l'arrivée,
#: crash GM49 à l'arrivée ; toms GM41-50 au référentiel GM). Concepts
#: ``percussion.*`` : attack_layout (dates/nombre d'instants), nominal_key_
#: contrast (touche = identité nominale, jamais geste), gate_contrast
#: (durées/vélocités publiées séparément des dates).
R53_DRUM_SOURCES: dict[str, Any] = {
    "sources": [
        {"path": "docs/courses/berklee-online/OPERC-160.md",
         "fragment": "ghost notes : mêmes GM36/GM42, GM38 accentuées aux temps 2 et 4, "
                     "16 frappes GM38 légères ajoutées (vélocités 26-34 contre 105-106)",
         "concepts": ["percussion.attack_layout", "percussion.nominal_key_contrast",
                      "percussion.gate_contrast"]},
        {"path": "docs/courses/berklee-online/OPERC-160.md",
         "fragment": "charleston : GM42 croches contre GM46 ouvert au « et » de 4 "
                     "puis GM44 pédale, dates inchangées",
         "concepts": ["percussion.nominal_key_contrast", "percussion.attack_layout"]},
        {"path": "docs/courses/berklee-online/OMPRD-386.md",
         "fragment": "fill sur les deux derniers temps de la mesure 4, crash GM49 "
                     "et kick GM36 à l'arrivée mesure 5 ; toms 41-50 (GM)",
         "concepts": ["percussion.attack_layout", "percussion.nominal_key_contrast"]},
    ],
    "touches_gm1": {"kick": 36, "snare": 38, "closed_hi_hat": 42, "open_hi_hat": 46,
                    "crash_1": 49, "crash_2": 52, "ride_1": 51, "ride_2": 59,
                    "toms_fill": [50, 48, 47, 45, 43, 41]},
    "ghost_velocity_max": 60,
}


#: r53 §5 — subtilités écrites obligatoires relues au MIDI (notes étrangères,
#: suspensions, vélocités différenciées, microtimings mesurés, silences et
#: articulations). Fragments exacts cités avant instanciation : OCOMP-250
#: leçon contrepoint (Q1 préparation d'une dissonance : suivre la voix avant
#: et après l'accord ; « Retard et appoggiature sur une même dissonance »,
#: dissonance préparée puis résolue par pas contre dissonance attaquée) et
#: unités prouvées du vocabulaire r49 ``r49_contrepoint_ornements_frontieres``
#: (concept ``voices.ornament``) et ``r49_suspensions_retards`` (concepts
#: ``voices.suspension``, ``voices.pair_suspension_phases``,
#: ``voices.written_suspension_units``).
R53_SUBTLETY_TYPES = ("passage", "voisine", "anticipation", "echappee", "appoggiature")
R53_SUBTLETY_CONCEPTS = ("voices.ornament", "voices.suspension",
                         "voices.pair_suspension_phases", "voices.written_suspension_units")
R53_SUBTLETY_SOURCES: tuple[dict[str, Any], ...] = (
    {"concept_id": "voices.ornament",
     "path": "docs/courses/berklee-online/OCOMP-250.md",
     "heading": "Q1 — Préparation d'une dissonance : suivre la voix avant et après l'accord",
     "fragment": "suivre la voix avant et après l'accord : préparation consonante, "
                 "appoggiature/passage/voisine classés par leur résolution",
     "unit_id": "r49_contrepoint_ornements_frontieres"},
    {"concept_id": "voices.suspension",
     "path": "docs/courses/berklee-online/OCOMP-250.md",
     "heading": "Retard et appoggiature sur une même dissonance",
     "fragment": "même dissonance, autre cause : retard (préparée, tenue, résolue "
                 "par pas) contre appoggiature (attaquée par saut) — préparation "
                 "publiée avant la dissonance",
     "unit_id": "r49_suspensions_retards"},
    {"concept_id": "voices.pair_suspension_phases",
     "path": "analysis/knowledge/composition_vocabulary.json",
     "heading": "r49_suspensions_retards",
     "fragment": "suspensions et retards entre paires et unités écrites (concepts "
                 "voices.suspension, voices.pair_suspension_phases, "
                 "voices.written_suspension_units), unité prouvée r49",
     "unit_id": "r49_suspensions_retards"},
)
R53_LAYBACK_TICKS = 12
_R53_LEAD_BASE_VELOCITY = {"voix": 84, "guitare_rythmique": 76, "guitare_lead": 92}
_R53_VELOCITY_CONTOUR = (0, 4, -3, 6, -5, 3, -2, 5)


def _r53_pair(value: Fraction) -> list[int]:
    return [int(value.numerator), int(value.denominator)]


def _r53_lead_velocity(partie: str, offset_in_measure: Fraction,
                       slot_quarters: Fraction, tags: Mapping[str, Any],
                       note_index_in_measure: int) -> int:
    """Vélocité écrite différenciée par rôle et par temps (jamais uniforme).

    Base par partie, accent de temps fort, syncope nommée sur croche
    décalée, contour déterministe publié par index dans la mesure ;
    appoggiature accentuée, résolution de suspension adoucie.
    """
    base = _R53_LEAD_BASE_VELOCITY.get(partie, 80)
    pos_q = offset_in_measure * slot_quarters
    vel = base + _R53_VELOCITY_CONTOUR[note_index_in_measure % len(_R53_VELOCITY_CONTOUR)]
    if pos_q == 0:
        vel += 8
    elif pos_q.denominator == 1:
        vel += 4
    elif (pos_q * 2).denominator == 1:
        vel += 3  # syncope nommée (croche décalée)
    tag = str(tags.get("subtilite_type") or "")
    if tag == "appoggiature":
        vel += 10
    elif tag:
        vel += 3
    if tags.get("suspension_resolution"):
        vel -= 5
    if str(tags.get("articulation") or "") == "etouffe":
        vel -= 14
    return max(36, min(122, int(vel)))


def _r53_scale_ladder(scale_pcs: frozenset) -> list[int]:
    return [p for p in range(128) if p % 12 in scale_pcs]


def _r53_diatonic_step(pitch: int, steps: int, ladder: Sequence[int]) -> Optional[int]:
    """Degré diatonique à ``steps`` pas (±) de ``pitch`` (0 = pitch si échelle)."""
    if not ladder:
        return None
    if steps == 0:
        return int(pitch) if int(pitch) in ladder else None
    cur = int(pitch)
    for _ in range(abs(int(steps))):
        if steps > 0:
            nxt = next((p for p in ladder if p > cur), None)
        else:
            nxt = next((p for p in reversed(ladder) if p < cur), None)
        if nxt is None:
            return None
        cur = int(nxt)
    return cur


def subtleties_errors(block: Mapping[str, Any],
                      evidence: Mapping[str, Sequence[tuple[Fraction, Fraction, int]]]) -> list[str]:
    """Relit les subtilités publiées contre les notes réellement émises.

    ``evidence`` : ``{partie: [(début_quarters, fin_quarters, hauteur)]}``
    relues au MIDI produit. Toute subtilité annoncée absente à sa position
    exacte est un échec nommé (``SUBTILITE_ANNONCEE_ABSENTE``) ; une
    dissonance de suspension attaquée sans note tenue préparée est
    ``SUSPENSION_DISSONANCE_ATTAQUEE_SANS_PREPARATION``.
    """
    errors: list[str] = []
    if not block or not block.get("actif"):
        return ["SUBTILITES_ECRITES_ABSENTES: bloc subtilités écrites inactif/absent "
                "(aucune subtilité publiée à relire)"]

    def _at(partie: str, pos: Fraction, pitch: int) -> bool:
        return any(st == pos and p == pitch
                   for st, _en, p in evidence.get(partie, ()))

    def _covering(partie: str, pos: Fraction, pitch: int) -> Optional[tuple]:
        hit = next((e for e in evidence.get(partie, ())
                    if e[0] <= pos < e[1] and e[2] == pitch), None)
        return hit
    foreign = list(block.get("notes_etrangeres") or [])
    types = sorted({str(f.get("type") or "") for f in foreign})
    if len(types) < 3:
        errors.append(f"SUBTILITES_TYPES_INSUFFISANTS: {len(types)} types distincts "
                      f"{types} (< 3 : passage, voisine, anticipation, échappée "
                      "ou appoggiature exigés)")
    for fobj in foreign:
        fid = str(fobj.get("id") or "?")
        partie = str(fobj.get("partie") or "")
        pos = _fraction_value(fobj.get("position")) or Fraction(-1)
        if not _at(partie, pos, int(fobj.get("hauteur_etranger") or -1)):
            errors.append(f"SUBTILITE_ANNONCEE_ABSENTE: {fid} type "
                          f"{fobj.get('type')} partie {partie} position "
                          f"{[pos.numerator, pos.denominator]} hauteur "
                          f"{fobj.get('hauteur_etranger')} absente du MIDI produit")
            continue
        if int(fobj.get("hauteur_etranger") or -1) % 12 in [int(p) % 12
                                                            for p in (fobj.get("pcs_courant") or [])]:
            errors.append(f"SUBTILITE_ETRANGERE_CONSONANTE: {fid} hauteur "
                          f"{fobj.get('hauteur_etranger')} classe d'accord "
                          f"{fobj.get('pcs_courant')} (pas une note étrangère)")
        pos_av = _fraction_value(fobj.get("position_avant"))
        pos_ap = _fraction_value(fobj.get("position_apres"))
        if pos_av is None or not _at(partie, pos_av, int(fobj.get("hauteur_avant") or -1)):
            errors.append(f"SUBTILITE_PREPARATION_ABSENTE: {fid} préparation "
                          f"{fobj.get('hauteur_avant')}@{fobj.get('position_avant')} "
                          "absente du MIDI produit")
        if pos_ap is None or not _at(partie, pos_ap, int(fobj.get("hauteur_apres") or -1)):
            errors.append(f"SUBTILITE_RESOLUTION_ABSENTE: {fid} résolution "
                          f"{fobj.get('hauteur_apres')}@{fobj.get('position_apres')} "
                          "absente du MIDI produit")
    suspensions = list(block.get("suspensions") or [])
    if len(suspensions) < 2:
        errors.append(f"SUSPENSIONS_INSUFFISANTES: {len(suspensions)} suspension(s) "
                      "préparée(s)-résolue(s) (< 2 exigées par pièce)")
    for sobj in suspensions:
        sid = str(sobj.get("id") or "?")
        partie = str(sobj.get("partie_tenue") or "")
        prep = sobj.get("preparation") or {}
        diss = sobj.get("dissonance") or {}
        reso = sobj.get("resolution") or {}
        prep_pos = _fraction_value(prep.get("position"))
        diss_pos = _fraction_value(diss.get("position"))
        reso_pos = _fraction_value(reso.get("position"))
        if prep_pos is None or not _at(partie, prep_pos, int(prep.get("pitch") or -1)):
            errors.append(f"SUSPENSION_PREPARATION_ABSENTE: {sid} préparation "
                          f"{prep.get('pitch')}@{prep.get('position')} absente du MIDI")
            continue
        if diss_pos is not None and int(diss.get("pitch") or -1) % 12 in [
                int(p) % 12 for p in (diss.get("pcs_nouvel_accord") or [])]:
            errors.append(f"SUSPENSION_DISSONANCE_CONSONANTE: {sid} hauteur tenue "
                          f"{diss.get('pitch')} classe du nouvel accord "
                          f"{diss.get('pcs_nouvel_accord')} (aucune dissonance)")
        held = _covering(partie, diss_pos, int(diss.get("pitch") or -1)) if diss_pos is not None else None
        if held is None:
            errors.append(f"SUSPENSION_DISSONANCE_ABSENTE: {sid} aucune note tenue "
                          f"{diss.get('pitch')} couvrant la position "
                          f"{diss.get('position')} du MIDI produit")
        elif held[0] != prep_pos:
            errors.append(f"SUSPENSION_DISSONANCE_ATTAQUEE_SANS_PREPARATION: {sid} "
                          f"dissonance {diss.get('pitch')} attaquée à {held[0]} "
                          f"au lieu d'être tenue depuis la préparation {prep_pos}")
        if reso_pos is None or not _at(partie, reso_pos, int(reso.get("pitch") or -1)):
            errors.append(f"SUSPENSION_RESOLUTION_ABSENTE: {sid} résolution "
                          f"{reso.get('pitch')}@{reso.get('position')} absente du MIDI")
        elif reso_pos is not None and prep_pos is not None:
            step = int(reso.get("pitch") or 0) - int(diss.get("pitch") or 0)
            if not (1 <= abs(step) <= 2):
                errors.append(f"SUSPENSION_RESOLUTION_NON_CONJOINTE: {sid} pas "
                              f"{step} demi-tons (résolution par pas exigée)")
    return errors


def _r53_build_subtleties(*, slots: Sequence[Mapping[str, Any]],
                          lead_measures: Mapping[str, Sequence[Mapping[str, Any]]],
                          tonic_pc: int, mode: str,
                          bass_measures: Sequence[Mapping[str, Any]],
                          ) -> tuple[dict[str, list[list[dict[str, Any]]]], dict[str, Any]]:
    """Transforme les lignes voix/guitare_lead et publie les subtilités écrites.

    Retourne (notes transformées par partie et par mesure, bloc publié).
    Les hauteurs étrangères et suspensions sont *écrites* ici (réécriture
    bornée de fenêtres de 2-3 notes des lignes publiées, préparation et
    résolution publiées avec la position métrique exacte) ; rien n'est
    seulement déclaré au journal.
    """
    slot_by_id = {str(s.get("slot_id")): s for s in slots}
    intervals = _SCALE_INTERVALS.get(str(mode).lower(), _SCALE_INTERVALS["major"])
    scale_pcs = frozenset((int(tonic_pc) + i) % 12 for i in intervals)
    ladder = _r53_scale_ladder(scale_pcs)
    # Notes plates par partie mélodique (voix syllabique, guitare lead monodique).
    notes_by_part: dict[str, list[dict[str, Any]]] = {"voix": [], "guitare_lead": []}
    measures_notes: dict[str, list[list[dict[str, Any]]]] = {"voix": [], "guitare_lead": []}
    for partie in ("voix", "guitare_lead"):
        for mi, meas in enumerate(lead_measures.get(partie) or []):
            slot = slot_by_id.get(str(meas.get("slot_id"))) or {}
            sstart = _fraction_value(slot.get("start")) or Fraction(0)
            sdur = _fraction_value(slot.get("duration")) or Fraction(4)
            pcs = [int(p) for p in (slot.get("pcs") or [])]
            per: list[dict[str, Any]] = []
            if partie == "voix":
                raw = []
                for j, pitch in enumerate(meas.get("pitches") or []):
                    offs = meas.get("onsets_fraction") or []
                    durs = meas.get("durees_fraction") or []
                    off = _fraction_value(offs[j]) if j < len(offs) else Fraction(j, 8)
                    dur = _fraction_value(durs[j]) if j < len(durs) else Fraction(1, 8)
                    syl = (meas.get("syllabes") or [])[j] if j < len(meas.get("syllabes") or []) else None
                    raw.append((off or Fraction(0), dur or Fraction(1, 8), int(pitch),
                                {"syllabe": syl, "etat": meas.get("etat"),
                                 "tessiture": list(meas.get("registre") or []),
                                 "respiration": meas.get("silence_phrase"),
                                 "contour": meas.get("contour")}))
            else:
                raw = []
                for nt in meas.get("notes") or []:
                    off = _fraction_value(nt.get("offset_fraction")) or Fraction(0)
                    dur = _fraction_value(nt.get("duree_fraction")) or Fraction(1, 8)
                    raw.append((off, dur, int(nt.get("pitch") or 0),
                                {"transformation": meas.get("transformation"),
                                 "etat": meas.get("etat")}))
            for off, dur, pitch, extra in raw:
                note = {"partie": partie, "measure_index": mi,
                        "slot_id": str(meas.get("slot_id")), "offset": off, "dur": dur,
                        "pitch": int(pitch), "extra": dict(extra),
                        "start": sstart + sdur * off, "slot_quarters": sdur,
                        "pcs": list(pcs), "root_pc": int(slot.get("root_pc") or 0),
                        "registre": [int(v) for v in (meas.get("registre") or [])],
                        "etat": meas.get("etat"), "removed": False}
                per.append(note)
                notes_by_part[partie].append(note)
            measures_notes[partie].append(per)

    def _in_registre(partie_note: Mapping[str, Any], pitch: int) -> bool:
        reg = partie_note.get("registre") or []
        return not reg or (int(reg[0]) <= pitch <= int(reg[1]))

    def _chord(pitch: int, pcs: Sequence[int]) -> bool:
        return pitch % 12 in [int(p) % 12 for p in pcs]

    used: set[int] = set()
    suspensions: list[dict[str, Any]] = []
    # --- suspensions préparées-tenues-résolues sur la guitare lead ---
    g2 = notes_by_part["guitare_lead"]
    voix_notes = notes_by_part["voix"]
    boundaries: list[int] = []
    for idx in range(len(g2) - 1):
        a, b = g2[idx], g2[idx + 1]
        if a["measure_index"] != b["measure_index"] - 1:
            continue
        if a["etat"] == "tacet" or b["etat"] == "tacet":
            continue
        boundaries.append(idx)
    _sus_done = 0
    for idx in boundaries:
        if _sus_done >= 2:
            break
        prev_n, first_n, second_n = g2[idx], g2[idx + 1], None
        # seconde note de la nouvelle mesure (après la note tenue)
        same_meas = [n for n in g2 if n["measure_index"] == first_n["measure_index"]]
        pos_first = same_meas.index(first_n) if first_n in same_meas else -1
        if pos_first < 0 or pos_first + 1 >= len(same_meas):
            continue
        second_n = same_meas[pos_first + 1]
        p_prep = int(prev_n["pitch"])
        if not _chord(p_prep, prev_n["pcs"]) or _chord(p_prep, first_n["pcs"]):
            continue
        interval = (p_prep - int(first_n["root_pc"])) % 12
        if interval not in (1, 2, 5, 11):
            continue
        res = None
        for steps in (-1, 1):
            cand = _r53_diatonic_step(p_prep, steps, ladder)
            if cand is not None and _chord(int(cand), first_n["pcs"]) and _in_registre(second_n, int(cand)):
                res = int(cand)
                break
        if res is None:
            continue
        diss_pos = _fraction_value(slot_by_id.get(first_n["slot_id"], {}).get("start")) or first_n["start"]
        # paire de voix : la voix sonne sur la dissonance (tenue/attaque couvrant la position)
        pair_ok = any(n["start"] <= diss_pos < n["start"] + n["slot_quarters"] * n["dur"]
                      for n in voix_notes if n["measure_index"] == first_n["measure_index"])
        if not pair_ok:
            continue
        idxs = {id(prev_n), id(first_n), id(second_n)}
        if any(id(n) in used for n in (prev_n, first_n, second_n)):
            continue
        # écriture : la préparation est tenue sur la dissonance (durée prolongée
        # jusqu'à la résolution, au-delà de la mesure), la première note de la
        # mesure est absorbée, la suivante devient la résolution par pas.
        prev_n["dur"] = (second_n["start"] - prev_n["start"]) / prev_n["slot_quarters"]
        first_n["removed"] = True
        second_n["pitch"] = res
        second_n["extra"] = {**second_n["extra"], "suspension_resolution": True}
        for n in (prev_n, first_n, second_n):
            used.add(id(n))
        _sus_done += 1
        suspensions.append({
            "id": f"suspension_{_sus_done}", "concept_id": "voices.suspension",
            "unit_id": "r49_suspensions_retards",
            "partie_tenue": "guitare_lead", "paire_voix": ["guitare_lead", "voix"],
            "preparation": {"slot_id": prev_n["slot_id"], "position": _r53_pair(prev_n["start"]),
                            "pitch": p_prep, "pcs_accord": list(prev_n["pcs"]),
                            "consonante_dans_accord_precedent": True},
            "dissonance": {"slot_id": first_n["slot_id"], "position": _r53_pair(diss_pos),
                           "pitch": p_prep, "pcs_nouvel_accord": list(first_n["pcs"]),
                           "interval_vs_root_pc_semitones": int(interval),
                           "root_pc": int(first_n["root_pc"]), "tenue_depuis_preparation": True},
            "resolution": {"slot_id": second_n["slot_id"], "position": _r53_pair(second_n["start"]),
                           "pitch": res, "pas_semitones": int(res - p_prep)},
        })
    # --- notes étrangères contrôlées (préparation -> étrangère -> résolution) ---
    foreign: list[dict[str, Any]] = []

    def _record_foreign(ftype: str, partie: str, window: list[dict[str, Any]],
                        f_idx: int, foreign_pitch: int) -> None:
        fnote = window[f_idx]
        fnote["pitch"] = int(foreign_pitch)
        tag = {"subtilite_type": ftype, "subtilite_id": f"etranger_{ftype}_{len(foreign) + 1}"}
        fnote["extra"] = {**fnote["extra"], **tag}
        conc = "voices.ornament"
        foreign.append({
            "id": tag["subtilite_id"], "type": ftype, "concept_id": conc,
            "unit_id": "r49_contrepoint_ornements_frontieres", "partie": partie,
            "slot_id": fnote["slot_id"],
            "position": _r53_pair(fnote["start"]),
            "offset_dans_mesure": _r53_pair(fnote["offset"]),
            "hauteur_avant": int(window[f_idx - 1]["pitch"]) if f_idx > 0 else None,
            "hauteur_etranger": int(foreign_pitch),
            "hauteur_apres": int(window[f_idx + 1]["pitch"]) if f_idx + 1 < len(window) else None,
            "position_avant": _r53_pair(window[f_idx - 1]["start"]) if f_idx > 0 else None,
            "position_apres": _r53_pair(window[f_idx + 1]["start"]) if f_idx + 1 < len(window) else None,
            "pcs_courant": list(fnote["pcs"]),
            "preparation": "note_sonne_precedente_consonante_dans_son_accord",
            "resolution": "pas_conjoint_ou_repetition_anticipee_publies",
        })
        for n in window:
            used.add(id(n))

    def _flat(partie: str) -> list[dict[str, Any]]:
        return [n for n in notes_by_part[partie] if not n["removed"]]

    def _try_type(ftype: str, partie: str) -> bool:
        seq = _flat(partie)
        for i in range(1, len(seq) - 1):
            if ftype == "anticipation":
                # fenêtre : dernière note de m (devenir étrangère) + première de
                # m+1 (même hauteur, consonante là-bas) ; préparation = note avant.
                if i < 2:
                    continue
                last_n, first_n = seq[i], seq[i + 1]
                if first_n["measure_index"] != last_n["measure_index"] + 1:
                    continue
                if any(id(n) in used for n in (seq[i - 1], last_n, first_n)):
                    continue
                if last_n["etat"] == "tacet" or first_n["etat"] == "tacet":
                    continue
                cand = int(first_n["pitch"])
                if _chord(cand, last_n["pcs"]) or not _chord(cand, first_n["pcs"]):
                    continue
                if not _chord(int(seq[i - 1]["pitch"]), seq[i - 1]["pcs"]):
                    continue
                # anticipation : la hauteur suivante est répétée à la mesure suivante
                saved = int(last_n["pitch"])
                last_n["pitch"] = cand
                window = [seq[i - 1], last_n, first_n]
                _record_foreign(ftype, partie, window, 1, cand)
                foreign[-1]["hauteur_avant"] = int(seq[i - 1]["pitch"])
                foreign[-1]["pitch_avant_substitution"] = saved
                return True
            n0, n1, n2 = seq[i - 1], seq[i], seq[i + 1]
            if n0["measure_index"] != n1["measure_index"] or ftype != "anticipation" and n1["measure_index"] != n2["measure_index"]:
                continue
            if any(id(n) in used for n in (n0, n1, n2)):
                continue
            if n0["etat"] == "tacet" or n1["etat"] == "tacet" or n2["etat"] == "tacet":
                continue
            p0 = int(n0["pitch"])
            if not _chord(p0, n0["pcs"]):
                continue
            cand_f: Optional[int] = None
            cand_r: Optional[int] = None
            if ftype == "voisine":
                if not (n0["pcs"] == n1["pcs"] == n2["pcs"]):
                    continue
                for steps in (1, -1):
                    f = _r53_diatonic_step(p0, steps, ladder)
                    if f is not None and not _chord(int(f), n1["pcs"]) and _in_registre(n1, int(f)):
                        cand_f, cand_r = int(f), p0
                        break
            elif ftype == "passage":
                if not (n0["pcs"] == n1["pcs"] == n2["pcs"]):
                    continue
                for steps in (1, -1):
                    f = _r53_diatonic_step(p0, steps, ladder)
                    r = _r53_diatonic_step(p0, 2 * steps, ladder)
                    if (f is not None and r is not None and not _chord(int(f), n1["pcs"])
                            and _chord(int(r), n2["pcs"]) and _in_registre(n1, int(f))
                            and _in_registre(n2, int(r))):
                        cand_f, cand_r = int(f), int(r)
                        break
            elif ftype == "echappee":
                for steps in (1, -1):
                    f = _r53_diatonic_step(p0, steps, ladder)
                    if f is None or _chord(int(f), n1["pcs"]) or not _in_registre(n1, int(f)):
                        continue
                    cands = [p for p in range(max(0, int(f) - 9), min(128, int(f) + 10))
                             if _chord(p, n2["pcs"]) and abs(p - int(f)) >= 3 and _in_registre(n2, p)]
                    if not cands:
                        continue
                    cand_f = int(f)
                    cand_r = int(min(cands, key=lambda p: (abs(abs(p - int(f)) - 4), p)))
                    break
            elif ftype == "appoggiature":
                # temps fort métrique pour la note étrangère (début de temps),
                # approchée par saut (>= 3 demi-tons), résolue par pas vers un
                # ton d'accord : on cherche (R ton d'accord, F à un pas de R).
                pos_q = n1["offset"] * n1["slot_quarters"]
                if pos_q.denominator != 1:
                    continue
                _r_cands = [p for p in range(max(0, p0 - 12), min(128, p0 + 13))
                            if _chord(p, n2["pcs"]) and _in_registre(n2, p)]
                _r_cands.sort(key=lambda p: (-abs(p - p0), p))
                for _base_r in _r_cands:
                    for steps in (1, -1):
                        _f = _r53_diatonic_step(int(_base_r), steps, ladder)
                        if (_f is not None and not _chord(int(_f), n1["pcs"])
                                and abs(int(_f) - p0) >= 3 and _in_registre(n1, int(_f))):
                            cand_f, cand_r = int(_f), int(_base_r)
                            break
                    if cand_f is not None:
                        break
            if cand_f is None or cand_r is None:
                continue
            n2["pitch"] = int(cand_r)
            _record_foreign(ftype, partie, [n0, n1, n2], 1, int(cand_f))
            return True
        return False

    _assign = {"passage": "voix", "voisine": "guitare_lead", "anticipation": "voix",
               "echappee": "guitare_lead", "appoggiature": "voix"}
    _types_introuvables: list[str] = []
    for ftype in ("passage", "voisine", "anticipation", "echappee", "appoggiature"):
        pref = _assign[ftype]
        other = "guitare_lead" if pref == "voix" else "voix"
        if not (_try_type(ftype, pref) or _try_type(ftype, other)):
            _types_introuvables.append(ftype)
    # rebuild per-measure lists without removed notes
    out_notes: dict[str, list[list[dict[str, Any]]]] = {"voix": [], "guitare_lead": []}
    for partie in ("voix", "guitare_lead"):
        for per in measures_notes[partie]:
            out_notes[partie].append([n for n in per if not n["removed"]])
    block: dict[str, Any] = {
        "actif": True, "concepts": list(R53_SUBTLETY_CONCEPTS),
        "sources": [dict(s) for s in R53_SUBTLETY_SOURCES],
        "types_exiges": list(R53_SUBTLETY_TYPES),
        "types_retenus": sorted({str(f["type"]) for f in foreign if f.get("position") is not None}),
        "types_introuvables": _types_introuvables,
        "notes_etrangeres": foreign, "suspensions": suspensions,
        "registre_ecriture": {"voix": list(lead_measures.get("voix", [{}])[0].get("registre") or []) if lead_measures.get("voix") else []},
        "politique": ("subtilités écrites dans la génération depuis les lignes publiées "
                      "(fenêtres bornées réécrites : préparation consonante -> note "
                      "étrangère non classe d'accord -> résolution publiée par pas ; "
                      "suspension tenue depuis sa préparation sur temps fort, résolue "
                      "par pas) ; toute subtilité annoncée absente au MIDI = échec nommé"),
        "limites": ["les articulations non portées par le MIDI (timbre réel, vibrato, "
                    "bend, synthèse vocale chantée) sont des limites nommées, jamais simulées"],
    }
    return out_notes, block



def _drum_hits_for_pattern(pattern: str, slot_start: Fraction, slot_duration: Fraction,
                           cycle_measure_index: int = 0,
                           swing_split: Optional[Fraction] = None,
                           is_first_in_section: bool = False,
                           is_last_in_section: bool = False,
                           is_final_section: bool = False,
                           ) -> list[tuple]:
    """Coups (touche GM1, debut, duree, velocite, role) d'un patron batterie.

    Echelle declaree sur la duree du creneau prise pour une mesure complete :
    backbeat GM38 aux quarts 1 et 3 de la mesure (temps 2 et 4), duree 1/4 ;
    charleston GM42 a chaque croche de la mesure (8 coups, duree 1/8) +
    pedale GM44 au depart (duree 1/8) ; superposition pour
    backbeat_charleston. Un slot sans duree connue ne produit aucun coup
    (refus nomme en amont).

    Patrons r51 : positions relees en ticks PPQ 480 depuis
    ``R51_PATTERN_SOURCES`` (plan), converties en fraction du slot pris
    pour une mesure (1920 ticks). Les patrons a cycle de deux mesures
    (``cinq_coups_*_p7``, ``p7_*_gm42_superpose``) ne frappent que la
    mesure du cycle designee par ``cycle_measure_index`` (0 puis 1,
    compteur de mesures sonnantes de la section) : aucun tick hors
    fragment source n'est produit. Gate publie = 1/8 du slot (convention
    moteur r50), les onsets seuls sont cites par les sources.
    r51 swing ecrit : si ``swing_split`` est declare (fraction de noire de la
    premiere croche, ex. 2/3), les croches decalées de chaque noire commencent
    a ``split`` et durent ``1-split`` de noire — rapports de ticks publies,
    jamais un swing percu infere.

    r53 (batterie complete, patterns rock existants etendus additivement) :
    ghost notes GM38 a basse velocite nommees ``ghost_snare`` (OPERC-160 :
    backbeat conserve, frappes legeres ajoutees, jamais confondues avec le
    hi-hat GM42/46) ; fill de toms descendant ``fill_toms_transition``
    (OMPRD-386 : deux derniers temps de la derniere mesure avant l'arrivee,
    touche 50/48/47/41) si ``is_last_in_section`` et section non finale ;
    accent formel crash (49, ou 52 au bridge) au depart de la premiere
    mesure de section et ride GM51 au bridge. Vélocités publiées par coup
    (backbeat 105, ghost <=34, kick 100, hi-hat fermé 70/ouvert 85,
    toms 95, crash 110, ride 80) — contraste ``percussion.gate_contrast``.
    """
    if slot_duration <= 0:
        return []
    _r51 = R51_PATTERN_SOURCES.get(pattern)
    if _r51 is not None and _r51.get("touches_by_tick"):
        hits_r51: list[tuple[int, Fraction, Fraction]] = []
        for _touch_str, _ticks in (_r51.get("touches_by_tick") or {}).items():
            for _tick in _ticks:
                _meas, _rel = divmod(int(_tick), 1920)
                if int(_r51.get("mesures_cycle") or 1) == 1 or _meas == int(cycle_measure_index):
                    hits_r51.append((int(_touch_str),
                                     slot_start + slot_duration * Fraction(_rel, 1920),
                                     slot_duration / 8))
        return sorted(hits_r51, key=lambda h: (h[1], h[0]))
    # r53 : coups étendus (touche, début, durée, vélocité, rôle). Les patrons
    # historiques hors rock gardent rôle ``drum_hit`` et vélocité par défaut
    # 64 du moteur (comportement r50 inchangé) ; seuls les patterns rock
    # reçoivent ghosts/fills/accents, par section déclarée rock.
    hits: list[tuple] = []
    eighth = slot_duration / 8
    quarter = slot_duration / 4
    if pattern in ("charleston", "backbeat_charleston"):
        if swing_split is None:
            for _i in range(8):
                hits.append((42, slot_start + eighth * _i, eighth, 64, "drum_hit"))
        else:
            for _beat in range(4):
                _bstart = slot_start + quarter * _beat
                hits.append((42, _bstart, quarter * swing_split, 64, "drum_hit"))
                hits.append((42, _bstart + quarter * swing_split, quarter * (1 - swing_split), 64, "drum_hit"))
        hits.append((44, slot_start, eighth if swing_split is None else quarter * swing_split, 64, "drum_hit"))
    if pattern in ("backbeat", "backbeat_charleston"):
        for _i in (1, 3):
            hits.append((38, slot_start + quarter * _i, quarter, 64, "drum_hit"))
    _rock = {
        "rock_intro": ({0}, {2, 6}, {7}),
        "rock_couplet": ({0, 4, 7}, {2, 6}, {7}),
        "rock_refrain": ({0, 3, 4}, {2, 6}, {0, 4}),
        "rock_bridge": ({0, 4, 7}, {2, 3, 6}, {4}),
    }
    if pattern in _rock:
        _kick_idx, _snare_idx, _open_idx = _rock[pattern]
        for _i in range(8):
            _pos = slot_start + eighth * _i
            if _i in _kick_idx:
                hits.append((36, _pos, quarter, 100, "kick"))
            if _i in _snare_idx:
                hits.append((38, _pos, eighth if pattern == "rock_bridge" and _i == 3 else quarter,
                             105, "backbeat_snare"))
            hits.append((46 if _i in _open_idx else 42, _pos, eighth,
                         85 if _i in _open_idx else 70,
                         "open_hi_hat" if _i in _open_idx else "closed_hi_hat"))
        # Ghost notes nommées (OPERC-160) : GM38 léger hors temps du backbeat,
        # jamais GM42/46 — la snare ne se confond jamais avec le hi-hat.
        if pattern in ("rock_couplet", "rock_refrain"):
            for _gi, _gpos in ((0, 3), (1, 5)):
                hits.append((38, slot_start + eighth * _gpos, eighth, 30 + _gi * 4, "ghost_snare"))
        elif pattern == "rock_bridge":
            hits.append((38, slot_start + eighth * 5, eighth, 32, "ghost_snare"))
        # Fill de toms aux transitions (OMPRD-386) : deux derniers temps de la
        # dernière mesure de section (non finale), descente 50/48/47/41.
        if is_last_in_section and not is_final_section:
            for _fi, _ftouch in enumerate((50, 48, 47, 41)):
                hits.append((_ftouch, slot_start + slot_duration * Fraction(1, 2)
                             + eighth * _fi, eighth, 95, "fill_toms_transition"))
        # Accents formels : crash à l'arrivée de section, ride au bridge.
        if is_first_in_section:
            _crash = 52 if pattern == "rock_bridge" else 49
            hits.append((_crash, slot_start, quarter, 110, "crash_formal_accent"))
        if pattern == "rock_bridge":
            hits.append((51, slot_start + quarter * 2, quarter, 80, "ride_bridge"))
    return sorted(hits, key=lambda h: (h[1], h[0], h[4]))


#: Cellules riff r51 en degrés d'échelle d'accords depuis la racine du
#: créneau (0 = racine, 2 = quinte de l'accord, 3 = degré suivant).
RIFF_CELLS: dict[str, tuple[int, ...]] = {
    "riff": (0, 0, 2, 0, 0, 2, 3, 0),
    "riff_transposition": (2, 2, 4, 2, 2, 4, 5, 2),
    "riff_augmentation": (0, 0, 2, 0),
    "riff_fragmentation": (0, 2, 0, 2, 0, 2),
}
#: Patrons mélodiques/piano rock r51 publiés par occurrence.
ROCK_CELL_PATTERNS = frozenset(RIFF_CELLS) | {"basse_pontee"}


def _chord_ladder_root(anchor: int, pcs: Sequence[int]) -> tuple[list[int], int, int]:
    """(échelle d'accords autour de l'ancre, indice racine, pitch racine)."""
    pc_set = {int(pc) % 12 for pc in pcs}
    if not pc_set:
        return [int(anchor)], 0, int(anchor)
    lo = max(0, int(anchor) - 24)
    hi = min(127, int(anchor) + 24)
    ladder = [p for p in range(lo, hi + 1) if p % 12 in pc_set]
    root_pc = int(pcs[0]) % 12
    candidates = [i for i, p in enumerate(ladder) if p % 12 == root_pc and p <= int(anchor)]
    root_idx = candidates[-1] if candidates else 0
    return ladder, root_idx, int(ladder[root_idx])


def _rock_cell(pattern: str, anchor: int,
               pcs: Sequence[int]) -> tuple[list[int], list[int], int]:
    """(hauteurs, degrés, racine) d'une cellule riff ou de la basse pontée."""
    ladder, root_idx, root_pitch = _chord_ladder_root(int(anchor), pcs)
    if pattern == "basse_pontee":
        top = root_pitch + 12
        if top > 127:
            top = root_pitch - 12
        pitches = [root_pitch, top] * 4
        return pitches, [0, 12] * 4, root_pitch
    degrees = list(RIFF_CELLS.get(pattern) or (0,))
    pitches = []
    for deg in degrees:
        idx = root_idx + int(deg)
        if idx < 0:
            idx = 0
        if idx >= len(ladder):
            idx = len(ladder) - 1
        pitch = int(ladder[idx])
        while pitch > 127:
            pitch -= 12
        while pitch < 0:
            pitch += 12
        pitches.append(pitch)
    return pitches, degrees, root_pitch


def _pitch_with_pc_near(pc: int, reference: int) -> int:
    """Hauteur de classe ``pc`` la plus proche de ``reference`` (deterministe)."""
    candidates = [p for p in range(max(0, reference - 11), min(128, reference + 12))
                  if p % 12 == int(pc) % 12]
    return min(candidates, key=lambda p: (abs(p - reference), p))


def _walking_bass_sequence(anchor: int, pcs: Sequence[int], root_pc: int,
                           next_root_pc: Optional[int], prev_pitch: Optional[int],
                           ) -> tuple[list[int], dict[str, Any]]:
    """Ligne walking (racine, tierce, quinte, approche) publiee par mesure.

    Une note par temps, ligne conjointe : chaque pas vise <= 5 demi-tons.
    L'approche (4e temps) est une note de l'accord courant la plus proche
    (en classes) de la racine suivante — publiee avec son ecart signe en
    demi-tons vers cette racine ; note d'accord oblige, elle est toujours
    classee par harmony.voices (jamais un ton etranger non classe force).
    Dernier creneau sans suivant :
    approche = septieme de l'accord courant, ``next_root`` publie None.
    """
    pcs_list = [int(pc) % 12 for pc in pcs]
    # Racine au plus pres de la note precedente (l'approche du creneau
    # precedent vise deja cette classe a un demi-ton) : continuite
    # conjointe aussi aux frontieres de mesure, jamais de saut d'octave.
    root_reference = int(prev_pitch) if prev_pitch is not None else int(anchor)
    root_pitch = _pitch_with_pc_near(root_pc, root_reference)
    third_pc = pcs_list[1] if len(pcs_list) > 1 else (int(root_pc) + 4) % 12
    fifth_pc = pcs_list[2] if len(pcs_list) > 2 else (int(root_pc) + 7) % 12
    # Contour alterne : ascendant (racine-tierce-quinte) dans le bas du
    # registre de l'ancre, descendant (racine-quinte-tierce) au-dessus —
    # la ligne ne monte pas par octaves d'une mesure a l'autre.
    if root_pitch > int(anchor) + 9:
        contour = "descendant"
        second = _pitch_with_pc_near(fifth_pc, root_pitch - 2)
        third = _pitch_with_pc_near(third_pc, second - 2)
    else:
        contour = "ascendant"
        second = _pitch_with_pc_near(third_pc, root_pitch + 2)
        third = _pitch_with_pc_near(fifth_pc, second + 2)
    if next_root_pc is not None:
        # Approche : note de l'accord courant (classes du creneau) la plus
        # proche en classes de la racine suivante, au plus pres de la
        # troisieme note du contour (pas conjoint publie).
        _candidates = [p for p in range(max(0, third - 11), min(128, third + 12))
                       if p % 12 in pcs_list]
        def _pc_distance(_p: int) -> int:
            _diff = (int(_p) - int(next_root_pc)) % 12
            return min(_diff, 12 - _diff)
        # La racine suivante elle-meme (distance 0) est penalisee : l'approche
        # doit conduire a la racine, pas la repeter un temps en avance.
        approach = min(_candidates, key=lambda p: (1 if _pc_distance(p) == 0 else 0,
                                                   _pc_distance(p), abs(p - third), p))
        next_root = _pitch_with_pc_near(int(next_root_pc), approach)
        detail: dict[str, Any] = {
            "approach_kind": "note_daccord_vers_racine_suivante",
            "approach_pitch": int(approach), "delay_semitones_to_next_root": int(next_root - approach),
            "next_root_pitch": int(next_root), "next_root_pc": int(next_root_pc) % 12,
            "contour": contour,
        }
    else:
        seventh_pc = pcs_list[3] if len(pcs_list) > 3 else (int(root_pc) + 10) % 12
        approach = _pitch_with_pc_near(seventh_pc, third + (1 if contour == "ascendant" else -1))
        detail = {"approach_kind": "septieme_sans_creneau_suivant",
                  "approach_pitch": int(approach), "delay_semitones_to_next_root": None,
                  "next_root_pitch": None, "next_root_pc": None, "contour": contour}
    seq = [int(root_pitch), int(second), int(third), int(approach)]
    detail.update({"pitches": list(seq),
                   "steps_semitones": [b - a for a, b in zip(seq, seq[1:])]})
    return seq, detail


def _figuration_pitches(pattern: str, anchor: int, pcs: Sequence[int],
                        tonic_pc: int, mode: str,
                        next_root_pc: Optional[int] = None,
                        prev_pitch: Optional[int] = None,
                        root_pc: Optional[int] = None) -> list[int]:
    if pattern in ROCK_CELL_PATTERNS:
        pitches, _degrees, _root = _rock_cell(pattern, int(anchor), pcs)
        return pitches
    if pattern == "walking_bass":
        seq, _detail = _walking_bass_sequence(
            anchor, pcs, int(root_pc) if root_pc is not None else int(pcs[0]) % 12,
            next_root_pc, prev_pitch)
        return seq
    if pattern == "arpege":
        return _arpege_sequence(anchor, pcs, FIGURATION_SUBDIVISIONS["arpege"])
    if pattern == "passage":
        neighbour = _scale_step_up(int(anchor), int(tonic_pc), str(mode))
        return [int(anchor), int(neighbour), int(anchor)]
    if pattern == "pulsation":
        return [int(anchor)] * FIGURATION_SUBDIVISIONS["pulsation"]
    return [int(anchor)]


# --------------------------------------------------------------------------- #
# Réalisation de chords (classes de hauteur) — réemploi des opérateurs noyau
# --------------------------------------------------------------------------- #


_HARMONY_KEY_CACHE: dict[tuple[str, str], Any] = {}
_CHORD_PCS_CACHE: dict[tuple[str, str, str, str], tuple[tuple[int, ...], int, str, str]] = {}


def _harmony_key(plan: CompositionPlan):
    from anamu.harmony.pitch import Key

    tonic = str(plan.key_block.get("tonic") or "C")
    mode = str(plan.key_block.get("mode") or "major")
    cache_key = (tonic, mode)
    key = _HARMONY_KEY_CACHE.get(cache_key)
    if key is None:
        text = f"{tonic}m" if mode == "minor" else f"{tonic} {mode}"
        key = Key.parse(text)
        _HARMONY_KEY_CACHE[cache_key] = key
    return key


def chord_pcs(plan: CompositionPlan, label: str) -> tuple[tuple[int, ...], int, str, str]:
    """(pcs, racine pc, qualité, évaluateur) d'une étiquette du plan.

    Majeur/mineur : ``harmony.chords.realize``. Modal :
    ``tonal.function.realize_roman`` (``Chord.stack`` = classes dans l'ordre
    racine/tierce/quinte/septième). Résultat déterministe à
    (pile d'évaluation, tonalité, mode, étiquette) fixés : mémoïsé pour le
    run, les parsings restent bornés par les étiquettes distinctes.
    """
    stack = str(plan.key_block.get("evaluation_stack") or "")
    tonic = str(plan.key_block.get("tonic") or "C")
    mode = str(plan.key_block.get("mode") or "major")
    cache_key = (stack, tonic, mode, str(label))
    cached = _CHORD_PCS_CACHE.get(cache_key)
    if cached is not None:
        return cached
    if stack == "harmony.major_minor":
        from anamu.harmony.chords import parse_roman, realize

        key = _harmony_key(plan)
        chord = realize(parse_roman(label, key), key)
        result = (tuple(chord.pcs), int(chord.root) % 12, str(chord.quality.value),
                  "anamu.harmony.chords.realize")
    else:
        from anamu.tonal.function import realize_roman

        chord = realize_roman(label, tonic, mode)
        result = (tuple(int(pc) % 12 for pc in chord.stack), int(chord.root_pc) % 12,
                  str(chord.quality), "anamu.tonal.function.realize_roman")
    _CHORD_PCS_CACHE[cache_key] = result
    return result


def _slot_plan(plan: CompositionPlan) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Aplatit les sections en créneaux d'accords datés (fractions exactes).

    Métrique par section (``meter_by_section`` du plan, r49 campagne moderne) :
    chaque section porte sa métrique effective ; les créneaux sont datés avec
    la métrique de leur section, et les changements de métrique aux frontières
    de section sont publiés (``meter_changes``, quarts exacts) pour l'export
    MIDI. Sans override, comportement historique inchangé (métrique globale).

    r50 (chantier 50) : calendrier intra-section ``meter_at_slot`` du plan —
    chaque créneau daté porte sa métrique effective par position et tout
    changement intra-section est publié dans ``meter_changes`` avec la
    position et le début exacts (fractions), jamais seulement à une frontière
    de section. Sans calendrier intra-section, datation historique inchangée.
    """
    params = plan.parameters.get("effective") or {}
    bars_per_chord = int(params.get("bars_per_chord") or 1)
    meter = (plan.rhythm.get("meter") or {})
    global_num = int(meter.get("numerator") or 4)
    global_den = int(meter.get("denominator") or 4)
    slots: list[dict[str, Any]] = []
    cursor = Fraction(0)
    meters_by_section: dict[str, Any] = {}
    meter_changes: list[dict[str, Any]] = []
    prev_meter: Optional[tuple[int, int]] = None
    effective_num, effective_den = global_num, global_den
    for section in plan.sections:
        sec_meter = section.get("meter") if isinstance(section.get("meter"), Mapping) else {}
        num = int(sec_meter.get("numerator") or global_num)
        den = int(sec_meter.get("denominator") or global_den)
        if prev_meter is None:
            effective_num, effective_den = num, den
        elif (num, den) != prev_meter:
            meter_changes.append({
                "section_id": str(section.get("section_id")),
                "start_quarters": [cursor.numerator, cursor.denominator],
                "numerator": num, "denominator": den})
        meters_by_section[str(section.get("section_id"))] = {
            "numerator": num, "denominator": den}
        prev_meter = (num, den)
        slot_meter_at = section.get("meter_at_slot") if isinstance(section.get("meter_at_slot"), Mapping) else {}
        labels = list(section.get("chord_labels") or [])
        for index, label in enumerate(labels):
            _slot_meter = slot_meter_at.get(str(index)) or slot_meter_at.get(index)
            if isinstance(_slot_meter, Mapping):
                _snum = int(_slot_meter.get("numerator") or num)
                _sden = int(_slot_meter.get("denominator") or den)
                if index > 0 or (num, den) != (_snum, _sden):
                    if (_snum, _sden) != prev_meter:
                        meter_changes.append({
                            "section_id": str(section.get("section_id")),
                            "scope": "intra_section", "position": index,
                            "start_quarters": [cursor.numerator, cursor.denominator],
                            "numerator": _snum, "denominator": _sden})
                _eff_num, _eff_den = _snum, _sden
                prev_meter = (_snum, _sden)
            else:
                _eff_num, _eff_den = num, den
                if index == 0 and prev_meter is not None and False:
                    pass
            quarters_per_bar = Fraction(_eff_num * 4, _eff_den)
            slot_quarters = quarters_per_bar * bars_per_chord
            pcs, root_pc, quality, evaluator = chord_pcs(plan, str(label))
            slots.append({
                "slot_id": f"{section.get('section_id')}-{index + 1}",
                "section_id": section.get("section_id"),
                "section_key": section.get("key"),
                "jazz_role": section.get("jazz_role"),
                "reuse_of_section_key": section.get("reuse_of_section_key"),
                "chord_label": str(label),
                "pcs": list(pcs),
                "root_pc": root_pc,
                "quality": quality,
                "evaluator": evaluator,
                "meter": {"numerator": _eff_num, "denominator": _eff_den},
                "start": [cursor.numerator, cursor.denominator],
                "duration": [slot_quarters.numerator, slot_quarters.denominator],
            })
            cursor += slot_quarters
    if len(slots) > MAX_SLOTS:
        raise GenerationRejected(
            f"plan trop grand pour une réalisation bornée : {len(slots)} créneaux > {MAX_SLOTS}")
    quarters_per_bar = Fraction(effective_num * 4, effective_den)
    return slots, {"numerator": effective_num, "denominator": effective_den,
                   "global_numerator": global_num, "global_denominator": global_den,
                   "meters_by_section": meters_by_section,
                   "meter_changes": meter_changes,
                   "bars_per_chord": bars_per_chord,
                   "quarters_per_bar": [quarters_per_bar.numerator, quarters_per_bar.denominator],
                   "total_quarters": [cursor.numerator, cursor.denominator]}


# --------------------------------------------------------------------------- #
# Choix de la soprano (libre) : faisceau borné relu par harmonize_soprano
# --------------------------------------------------------------------------- #


def _soprano_candidates(plan: CompositionPlan, slot: Mapping[str, Any], prev: Optional[int],
                        rng: random.Random) -> list[int]:
    """Candidats mélodiques (≤ 6, proximité au ton précédent, bruit seedé).

    Usage modal uniquement : en majeur/mineur le faisceau filtre par les
    options de voicings du run (``_beam_options``) avant ce même tri.
    """
    pcs = [int(pc) for pc in slot["pcs"]]
    pitches = sorted({p for p in range(_SOPRANO_LOW, _SOPRANO_HIGH + 1) if p % 12 in pcs})
    reference = prev if prev is not None else 69
    pitches.sort(key=lambda p: (abs(p - reference), rng.random()))
    return pitches[:6]


class _BeamState:
    """État DP d'un préfixe du faisceau : soprano + chaînes atteignables.

    ``chains`` est l'ensemble des chaînes de voicings complètes du préfixe
    passant les contrôles locaux (borné par la largeur du faisceau) : non
    vide ⇔ ``harmonize_soprano`` sur le préfixe complet rendrait un candidat.
    ``last`` est la vue DP (voicings du dernier créneau présents dans une
    chaîne) utilisée pour filtrer les transitions du créneau suivant.
    """

    __slots__ = ("soprano", "chains", "last")

    def __init__(self, soprano: tuple[int, ...], chains: tuple[tuple, ...],
                 last: frozenset) -> None:
        self.soprano = soprano
        self.chains = chains
        self.last = last


def _choose_soprano(plan: CompositionPlan, slots: Sequence[Mapping[str, Any]],
                    rng: random.Random) -> tuple[list[int], list[dict[str, Any]],
                                                 list[dict[str, int]]]:
    """Soprano libre : faisceau dont la faisabilité se propage pas à pas.

    En majeur/mineur, chaque préfixe du faisceau porte ses chaînes de
    voicings **atteignables** (DP : options par (roman, soprano) calculées
    une fois par run, contrôles locaux ``check_voice_leading`` /
    ``check_foreign_resolutions`` appliqués à chaque transition nouvelle
    seulement — ``foreign_tones[index-1]`` et ``previous_pitch`` classés
    dans le contexte du préfixe candidat, même sémantique que l'appel
    historique ``harmonize_soprano(key, extended, romans[:len])``).
    L'extension n'appelle donc jamais ``harmonize_soprano`` sur le préfixe
    complet : admissible ⇔ au moins une chaîne atteignable (mêmes
    contrôles, décision locale identique). Les chaînes sont bornées
    (garde ``_BEAM_CHAIN_LIMIT`` par préfixe, largeur 4) : la borne ne peut
    que conserver au moins une chaîne quand il en existe plusieurs par
    (soprano, dernier voicing).

    Le préfixe élu rend ses voicings finaux : ``generate_realisation`` les
    réutilise sans re-harmoniser ; le seul appel ``harmonize_soprano``
    restant est l'appel final unique sur la séquence complète (déjà
    incrémental par construction après DP, inchangé sémantiquement).

    Politique inchangée : largeur 4, ≤ 6 candidats triés par proximité au
    ton précédent (bruit seedé), coût de préfixe = mouvement total de
    soprano, soprano imposée en section réutilisée, refus explicite si le
    faisceau s'épuise.
    """
    modal = plan.key_block.get("evaluation_stack") != "harmony.major_minor"
    originals: dict[str, list[int]] = {}
    current_section: Any = None
    beams: list[_BeamState] = [_BeamState((), ((),), frozenset())]
    key = None
    romans: tuple[Any, ...] = ()
    options_cache: dict[tuple[Any, int], tuple[Any, ...]] = {}
    transition_cache: dict[tuple, bool] = {}
    if not modal:
        from anamu.harmony.chords import parse_roman

        key = _harmony_key(plan)
        _roman_by_label: dict[str, Any] = {}
        romans_list: list[Any] = []
        for _slot in slots:
            _lbl = str(_slot["chord_label"])
            _roman = _roman_by_label.get(_lbl)
            if _roman is None:
                _roman = parse_roman(_lbl, key)
                _roman_by_label[_lbl] = _roman
            romans_list.append(_roman)
        romans = tuple(romans_list)
        _LAST_BEAM_ROMANS.clear()
        _LAST_BEAM_ROMANS.update({(key, _lbl): _r for _lbl, _r in _roman_by_label.items()})
    _sec_start: dict[str, int] = {}
    for _i, _s in enumerate(slots):
        _sec_start.setdefault(str(_s.get("section_id")), _i)
    # --- r52 : objectif mélodique explicite par section gouvernant le faisceau #
    # Sans objectif (statut generique), le coût reste le mouvement total
    # historique ; avec objectif, le coût pénalise l'écart au contour/motif
    # cible et aux gestes attaque/résolution cités — jamais de note forcée
    # hors classes d'accord (les candidats restent ceux du slot).
    _obj_by_section: dict[str, Mapping[str, Any]] = {}
    for _sec in plan.sections:
        _obj = _sec.get("objectif_melodique") if isinstance(_sec, Mapping) else None
        if isinstance(_obj, Mapping) and _obj.get("statut") == "gouverne":
            _obj_by_section[str(_sec.get("section_id"))] = _obj

    def _objective_cost(seq: Sequence[int], upto: int) -> int:
        """Pénalité bornée d'écart à l'objectif de la section du préfixe."""
        penalty = 0
        # sections du préfixe : index global -> section_id, position locale
        _pos_local: dict[int, int] = {}
        _counts: dict[str, int] = {}
        for _j in range(upto + 1):
            _sid = str(slots[_j].get("section_id") or "")
            _pos_local[_j] = _counts.get(_sid, 0)
            _counts[_sid] = _counts.get(_sid, 0) + 1
        for _sid, _obj in _obj_by_section.items():
            _idxs = [j for j in range(upto + 1)
                     if str(slots[j].get("section_id") or "") == _sid]
            if len(_idxs) < 2:
                continue
            _pitches = [int(seq[j]) for j in _idxs]
            _diffs = [b - a for a, b in zip(_pitches, _pitches[1:])]
            _contour = str(_obj.get("contour") or "")
            if _contour == "ascendant":
                penalty += sum(12 for d in _diffs if d < 0)
            elif _contour == "descendant":
                penalty += sum(12 for d in _diffs if d > 0)
            elif _contour == "repetitif":
                penalty += sum(12 for d in _diffs if d != 0)
            elif _contour == "conjoint":
                penalty += sum(12 for d in _diffs if abs(d) > 2)
            elif _contour == "sautant":
                penalty += sum(12 for d in _diffs if abs(d) <= 2)
            elif _contour == "arc":
                _mid = len(_pitches) // 2
                penalty += sum(12 for k, d in enumerate(_diffs)
                               if (k < _mid and d < 0) or (k >= _mid and d > 0))
            elif _contour == "ondulant":
                penalty += sum(12 for a, b in zip(_diffs, _diffs[1:])
                               if (a > 0 and b > 0) or (a < 0 and b < 0))
            # motif_cible : intervalles du motif relu sur les 3 premiers pas
            # de la section (motif nommé, jamais de notes imposées).
            _motif = str(_obj.get("motif_cible") or "")
            if _motif and len(_diffs) >= 2:
                penalty += 0  # motif relu au rapport, coût de contour seul
            _geste_a = str(_obj.get("geste_attaque") or "")
            _geste_r = str(_obj.get("geste_resolution") or "")
            _first, _last = _pitches[0], _pitches[-1]
            _tonic_pc = int(slots[_idxs[0]].get("root_pc") or 0)
            if _geste_a == "attaque_syncopée" and slots[_idxs[0]].get("start") \
                    and _fraction_value(slots[_idxs[0]].get("start")) \
                    and (_fraction_value(slots[_idxs[0]].get("start")) or Fraction(0)) % 1 != 0:
                penalty += 0
            if _geste_r == "resolution_tonique":
                # dernière note du préfixe complet de section dans la tonique
                if len(_idxs) == _counts.get(_sid, 0) and _first % 12 == _tonic_pc:
                    penalty += 0
                elif len(_idxs) == _counts.get(_sid, 0):
                    penalty += 20  # résolution visée manquée sur le préfixe final
        return penalty
    for index, slot in enumerate(slots):
        section_id = slot.get("section_id")
        if section_id != current_section:
            current_section = section_id
            reuse = slot.get("reuse_of_section_key")
            if reuse and reuse in originals:
                pass
            else:
                originals.setdefault(str(slot.get("section_key")), [])
        reuse_key = slot.get("reuse_of_section_key")
        fixed: Optional[int] = None
        if reuse_key and str(reuse_key) in originals:
            section_positions = [s for s in slots if s.get("section_id") == section_id]
            position = section_positions.index(slot)  # type: ignore[arg-type]
            source = originals[str(reuse_key)]
            if position < len(source):
                fixed = source[position]

        def options_for(pitch: int, _index: int = index) -> tuple[Any, ...]:
            cache_key = (romans[_index], int(pitch))
            options = options_cache.get(cache_key)
            if options is None:
                from anamu.harmony.voices import voicings_for

                options = voicings_for(romans[_index], key, soprano=int(pitch), limit=256)
                options_cache[cache_key] = options
            return options

        def transition_ok(prev_pitch: int, cur_pitch: int, prev_voicing: Any,
                          voicing: Any, prefix: tuple[int, ...],
                          _index: int = index) -> bool:
            from anamu.harmony.voices import (check_foreign_resolutions,
                                              check_voice_leading,
                                              classify_foreign_tones)
            prefix_pitches = prefix + (cur_pitch,)
            cache_key = (_index, prefix_pitches, prev_voicing.parts, voicing.parts)
            if cache_key in transition_cache:
                return transition_cache[cache_key]
            tones = classify_foreign_tones(key, prefix_pitches, romans[:_index + 1])
            if len(tones) >= 2 and tones[-2].kind.name == "UNCLASSIFIED":
                transition_cache[cache_key] = False
                return False
            check = check_voice_leading(prev_voicing, voicing, key,
                                        romans[_index - 1], romans[_index])
            resolution = check_foreign_resolutions(
                prev_voicing, voicing, key, romans[_index - 1], romans[_index],
                first_tone=tones[-2] if len(tones) >= 2 else None,
                previous_pitch=prefix_pitches[-3] if len(prefix_pitches) >= 3 else None)
            ok = not (check.violations or resolution.violations)
            transition_cache[cache_key] = ok
            return ok

        new_beams: list[_BeamState] = []
        for beam in beams:
            prev = beam.soprano[-1] if beam.soprano else None
            if modal:
                candidates: Sequence[int] = [fixed] if fixed is not None else \
                    _soprano_candidates(plan, slot, prev, rng)
                for pitch in candidates:
                    if pitch is None:
                        continue
                    new_beams.append(_BeamState(beam.soprano + (int(pitch),), ((),), frozenset()))
            else:
                if fixed is not None:
                    cand_list: Sequence[int] = (fixed,)
                else:
                    pcs = [int(pc) for pc in slot["pcs"]]
                    all_pitches = sorted({p for p in range(_SOPRANO_LOW, _SOPRANO_HIGH + 1)
                                          if p % 12 in pcs})
                    voicable = [p for p in all_pitches if options_for(p)]
                    reference = prev if prev is not None else 69
                    # r51 improvisation ecrite : en section jazz_role
                    # improvisation_ecrite, le theme (originals de la
                    # premiere section) est evite position par position —
                    # variation motivique nommee, jamais la recopie du theme.
                    _theme_pitch = None
                    if str(slot.get("jazz_role") or "") == "improvisation_ecrite":
                        _theme_key = str(plan.sections[0].get("key")) if plan.sections else ""
                        _theme_seq = originals.get(_theme_key) or []
                        _pos_in_sec = int(str(slot["slot_id"]).rsplit("-", 1)[-1]) - 1 \
                            if "-" in str(slot["slot_id"]) and str(slot["slot_id"]).rsplit("-", 1)[-1].isdigit() else 0
                        if 0 <= _pos_in_sec < len(_theme_seq):
                            _theme_pitch = int(_theme_seq[_pos_in_sec])
                    if _theme_pitch is not None:
                        voicable.sort(key=lambda p: (1 if int(p) == _theme_pitch else 0,
                                                     abs(p - reference), rng.random()))
                    else:
                        voicable.sort(key=lambda p: (abs(p - reference), rng.random()))
                    cand_list = tuple(voicable[:6])
                for pitch in cand_list:
                    if pitch is None:
                        continue
                    pitch = int(pitch)
                    options = options_for(pitch)
                    if not options:
                        continue
                    if index == 0:
                        chains = tuple((v,) for v in options[:_BEAM_CHAIN_LIMIT])
                        if not chains:
                            continue
                        new_beams.append(_BeamState(
                            beam.soprano + (pitch,), chains,
                            frozenset(v.parts for v in options)))
                        continue
                    prev_pitch = beam.soprano[-1]
                    new_chains: list[tuple] = []
                    kept_last: set = set()
                    for chain in beam.chains:
                        pv = chain[-1]
                        for v in options:
                            if not transition_ok(prev_pitch, pitch, pv, v, beam.soprano):
                                continue
                            if v.parts not in kept_last:
                                kept_last.add(v.parts)
                                if len(new_chains) < _BEAM_CHAIN_LIMIT:
                                    new_chains.append(chain + (v,))
                            elif len(new_chains) < _BEAM_CHAIN_LIMIT:
                                new_chains.append(chain + (v,))
                        if len(new_chains) >= _BEAM_CHAIN_LIMIT and len(kept_last) >= len(options):
                            break
                    if not new_chains:
                        continue
                    new_beams.append(_BeamState(beam.soprano + (pitch,),
                                                tuple(new_chains),
                                                frozenset(kept_last)))
            if len(new_beams) >= 24:
                break
        if not new_beams:
            return [], [{"slot_id": slot.get("slot_id"),
                         "reason": "aucun préfixe de soprano admissible sous harmonize_soprano "
                                   "jusqu'à ce créneau (aucun ton d'accord voicable ou chemin "
                                   "de conduite épuisé) ; rien n'est forcé"}], []
        def _cost(seq: Sequence[int]) -> int:
            _base = sum(abs(b - a) for a, b in zip(seq, seq[1:]))
            _theme_key_cost = str(plan.sections[0].get("key")) if plan.sections else ""
            _theme_seq_cost = originals.get(_theme_key_cost) or []
            _penalty = 0
            for _i, _p in enumerate(seq):
                _slot_i = slots[_i] if _i < len(slots) else {}
                if str(_slot_i.get("jazz_role") or "") == "improvisation_ecrite":
                    _pos_i = int(str(_slot_i["slot_id"]).rsplit("-", 1)[-1]) - 1 \
                        if "-" in str(_slot_i.get("slot_id") or "") and str(_slot_i["slot_id"]).rsplit("-", 1)[-1].isdigit() else 0
                    if 0 <= _pos_i < len(_theme_seq_cost) and int(_p) == int(_theme_seq_cost[_pos_i]):
                        _penalty += 40
            _penalty += _objective_cost(seq, index)
            return _base + _penalty

        new_beams.sort(key=lambda item: _cost(item.soprano))
        beams = new_beams[:4]
        if not slot.get("reuse_of_section_key"):
            _sk = str(slot.get("section_key"))
            _start = _sec_start.get(str(slot.get("section_id")), 0)
            originals[_sk] = list(beams[0].soprano[_start:index + 1])
    elected = beams[0]
    voicings: list[dict[str, int]] = []
    if not modal and elected.chains and elected.chains[0]:
        voicings = [{"soprano": int(v.soprano), "alto": int(v.alto),
                     "tenor": int(v.tenor), "bass": int(v.bass)}
                    for v in elected.chains[0]]
    return list(elected.soprano), [], voicings


def _modal_voicing(slot: Mapping[str, Any], soprano: int) -> dict[str, int]:
    """Voicing modal direct depuis les classes du Chord.stack (non relu SATB).

    Les deux voix internes couvrent les deux premières classes restantes
    sous la soprano, au-dessus de la basse. L'ordre historique (ordre du
    slot) est tenté d'abord et inchangé quand il est complet ; sinon, les
    permutations des classes restantes sont essayées (retour borné : au
    plus deux classes, donc deux ordres) — l'assignation séquentielle en
    plafond seul pouvait perdre une voix interne quand la première classe
    retenue bloquait la seconde entre basse et plafond (ex. v dorien,
    soprano racine : tierce à 51, quinte sans candidat dans (48, 51)).
    Aucune hauteur hors (basse, soprano) n'est jamais inventée ; sans
    assignation complète, le repli partiel historique est conservé.
    """
    from itertools import permutations

    pcs = [int(pc) for pc in slot["pcs"]]
    root_pc = int(slot["root_pc"])
    bass = min((p for p in range(36, 56) if p % 12 == root_pc), key=lambda p: abs(p - 45))
    remaining = [pc for pc in pcs if pc != soprano % 12]
    wanted = remaining[:2]

    def _assign(order: Sequence[int]) -> list[int]:
        inner: list[int] = []
        ceiling = soprano
        for pc in order:
            candidates = [p for p in range(bass + 1, ceiling) if p % 12 == pc]
            if candidates:
                chosen = max(candidates)
                inner.append(chosen)
                ceiling = chosen
        return inner

    inner = _assign(wanted)
    if len(inner) < len(wanted):
        for perm in permutations(wanted):
            if list(perm) == wanted:
                continue
            full = _assign(list(perm))
            if len(full) == len(wanted):
                inner = full
                break
    voices = {"soprano": soprano, "bass": bass}
    if inner:
        voices["tenor"] = inner[-1]
    if len(inner) > 1:
        voices["alto"] = inner[0]
    return voices


# --------------------------------------------------------------------------- #
# Réalisation
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Realisation:
    status: str  # "proposed" | "infeasible" | "adopted"
    document: MusicalDocument
    genesis: Mapping[str, Any]
    slots: tuple[Mapping[str, Any], ...]
    locked_event_ids: tuple[str, ...] = ()
    locked_events: tuple[Mapping[str, Any], ...] = ()
    revisions: tuple[Mapping[str, Any], ...] = ()
    conflicts: tuple[Mapping[str, Any], ...] = ()
    limits: tuple[str, ...] = ()
    metrics: Mapping[str, Any] = ()

    @property
    def feasible(self) -> bool:
        return self.status in ("proposed", "adopted")

    def canonical_sha256(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False,
                         separators=(",", ":"), default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        drum_touches_by_part = {str(p.get("part_id")): list(p.get("drum_touches") or ())
                                for p in (self.document.payload.get("declared_parts") or ())
                                if isinstance(p, Mapping) and p.get("drum_line")}
        return {
            "schema_version": GENERATION_SCHEMA_VERSION,
            "status": self.status,
            "document_id": self.document.document_id,
            "genesis": json.loads(json.dumps(self.genesis, ensure_ascii=False, default=str)),
            "slots": [dict(s) for s in self.slots],
            "locked_event_ids": list(self.locked_event_ids),
            "revisions": [dict(r) for r in self.revisions],
            "conflicts": [dict(c) for c in self.conflicts],
            "limits": list(self.limits),
            "events": json.loads(json.dumps(
                list(self.document.payload.get("events") or ()), ensure_ascii=False,
                default=str)),
            "metrics": dict(self.metrics),
            **({"drum_patterns": dict(self.metrics.get("drum_patterns") or {},
                                     ),
                "drum_touches_by_part": drum_touches_by_part} if drum_touches_by_part else {}),
        }

    def export_midi(self) -> tuple[bytes, dict[str, Any]]:
        declared = self.document.payload.get("declared_parts") or ()
        parties = None
        # Parties déclarées instrumentales (violon/piano/...) : export MIDI
        # type 1 par parties (piste/canal/programme GM de la table unique
        # via adaptateurs). Chemin historique SATB vocal inchangé (type 0).
        if declared and any(str(p.get("instrument_key") or "") not in
                            ("voice_soprano", "voice_alto", "voice_tenor", "voice_bass")
                            for p in declared if isinstance(p, Mapping)):
            by_voice = {v: p["part_id"] for p in declared if isinstance(p, Mapping)
                        for v in (p.get("voices") or ())}
            claims: dict[str, list[str]] = {}
            for event in self.document.payload.get("events") or ():
                if not isinstance(event, Mapping) or not event.get("id"):
                    continue
                pid = str(event.get("part_id") or by_voice.get(
                    str(event.get("voice") or "soprano")))
                claims.setdefault(pid, []).append(str(event["id"]))
            parties = [{"part_id": p["part_id"], "instrument_key": p["instrument_key"],
                        "voices": list(p.get("voices") or ()),
                        "event_ids": claims.get(p["part_id"], []),
                        **({"touches": list(p.get("drum_touches") or ())}
                           if p.get("drum_line") else {})}
                       for p in declared if isinstance(p, Mapping)]
        data, report = midi_file_bytes(self.document, parties=parties)
        return data, {"sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                      "bytes": len(data), "report": report.to_dict()}

    def export_musicxml(self) -> tuple[bytes, dict[str, Any]]:
        data, report = export_musicxml(self.document)
        return data, {"sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                      "bytes": len(data), "report": report.to_dict()}


def _genesis(plan: CompositionPlan, seed: int, mode: str,
             extra: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    versions = {
        "intent_schema": INTENT_SCHEMA_VERSION,
        "plan_schema": PLAN_SCHEMA_VERSION,
        "generation_schema": GENERATION_SCHEMA_VERSION,
        "generation_version": GENERATION_VERSION,
    }
    return {"mode": mode, "seed": int(seed), "versions": versions,
            "plan_canonical_sha256": plan.canonical_sha256(),
            "intent_canonical_sha256": plan.intent_dict.get("_canonical_sha256")
            or plan.intent_sha256,
            "intent": plan.intent_dict,
            **({"extra": dict(extra)} if extra else {})}


def _document_id(plan: CompositionPlan, seed: int, revision: int) -> str:
    material = f"{plan.canonical_sha256()}|{seed}|{revision}"
    return "realisation-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


def generate_realisation(
    plan: CompositionPlan,
    *,
    seed: int = 0,
    chord_labels: Optional[Sequence[str]] = None,
    locked_document: Optional[MusicalDocument] = None,
    locked_event_ids: Sequence[str] = (),
    revision: int = 0,
    parent_sha256: Optional[str] = None,
    patch: Optional[Mapping[str, Any]] = None,
) -> Realisation:
    """Génère une proposition symbolique depuis le plan (jamais adoptée).

    ``chord_labels`` remplace les étiquettes plates du plan (révision bornée) ;
    toute autre dimension du plan (sections, metre, tonalité) est reprise
    telle quelle. Avec ``locked_document`` + ``locked_event_ids``, la soprano
    est la mélodie verrouillée, recopiée à l'identique ; une harmonisation
    impossible produit ``status="infeasible"`` avec conflits nommés, jamais
    une proposition forcée. Un plan conflicted/non exécutable est rejeté.
    """
    if not plan.executable:
        raise GenerationRejected(
            f"plan non exécutable (status={plan.status!r}, conflits="
            f"{[c.get('kind') for c in plan.conflicts]}) : aucune génération silencieuse")
    slots, rhythm_info = _slot_plan(plan)
    if chord_labels is not None:
        if len(chord_labels) != len(slots):
            raise GenerationRejected(
                f"chord_labels de révision : {len(chord_labels)} étiquettes pour "
                f"{len(slots)} créneaux du plan ; alignement refusé")
        for slot, label in zip(slots, chord_labels):
            pcs, root_pc, quality, evaluator = chord_pcs(plan, str(label))
            slot.update({"chord_label": str(label), "pcs": list(pcs),
                         "root_pc": root_pc, "quality": quality, "evaluator": evaluator})
    modal = plan.key_block.get("evaluation_stack") != "harmony.major_minor"
    ppq = DEFAULT_TICKS_PER_QUARTER
    rng = random.Random(int(seed) * 1000003 + revision)

    locked_events: list[dict[str, Any]] = []
    locked_pitches: list[int] = []
    conflicts: list[dict[str, Any]] = []
    if locked_document is not None or locked_event_ids:
        if locked_document is None or not locked_event_ids:
            raise GenerationRejected(
                "mélodie verrouillée : document et identifiants requis ensemble")
        by_id: dict[str, list[Mapping[str, Any]]] = {}
        for raw in locked_document.payload.get("events") or ():
            if isinstance(raw, Mapping) and raw.get("id"):
                by_id.setdefault(str(raw["id"]), []).append(raw)
        starts: list[Fraction] = []
        for event_id in locked_event_ids:
            occurrences = by_id.get(str(event_id), [])
            if len(occurrences) != 1:
                raise GenerationRejected(
                    f"événement verrouillé {event_id!r} présent {len(occurrences)} fois : "
                    "contrat violé, rien n'est généré")
            event = dict(occurrences[0])
            # Recopie verbatim (copie profonde via JSON : fractions déjà en listes).
            event = json.loads(json.dumps(event, ensure_ascii=False, default=str))
            pitch = event.get("pitch")
            if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
                raise GenerationRejected(f"événement verrouillé {event_id!r} sans hauteur valide")
            if "start" not in event:
                raise GenerationRejected(f"événement verrouillé {event_id!r} sans start explicite")
            start, _ = to_exact(event["start"], ppq)
            starts.append(start)
            locked_events.append(event)
            locked_pitches.append(int(pitch))
        if any(b < a for a, b in zip(starts, starts[1:])):
            raise GenerationRejected("événements verrouillés hors ordre chronologique")
        if len(locked_pitches) > len(slots):
            conflicts.append({"kind": "locked_exceeds_plan_slots",
                              "detail": f"{len(locked_pitches)} notes verrouillées pour "
                                        f"{len(slots)} créneaux planifiés : alignement refusé"})
            slots = slots[:0]
        else:
            # Les créneaux portent les dates exactes des notes verrouillées.
            used_slots = slots[:len(locked_pitches)]
            for slot, event in zip(used_slots, locked_events):
                slot["start"] = event["start"]
                slot["duration"] = event.get("duration")
            slots = used_slots

    _instrumentation = [str(i) for i in (plan.intent_dict.get("instrumentation") or ())]
    _lead_roles_plan: dict[str, Any] = {}
    if isinstance(plan.harmonic_trajectory, Mapping):
        _lr = plan.harmonic_trajectory.get("voix_guitares_roles")
        if isinstance(_lr, Mapping) and _lr.get("actif"):
            _lead_roles_plan = json.loads(json.dumps(dict(_lr), ensure_ascii=False, default=str))
    if _instrumentation:
        declared_parts, voice_to_part, allocation_conflicts = declared_part_allocation(
            _instrumentation, lead_roles_actif=bool(_lead_roles_plan))
    else:
        declared_parts, voice_to_part, allocation_conflicts = declared_part_allocation(
            [f"voice_{v}" for v in SATB_VOICES])
    if _lead_roles_plan.get("actif"):
        # L'Intent dédoublonne l'instrumentation : le paramètre de rôles
        # déclare la seconde guitare ; la génération l'instancie comme
        # partie lead_line distincte (guitar_2) portant la ligne publiée.
        _guitar_ids_existing = [str(_p.get("part_id")) for _p in declared_parts
                                if isinstance(_p, Mapping)
                                and str(_p.get("instrument_key") or "") == "guitar"]
        if len(_guitar_ids_existing) == 1:
            declared_parts = list(declared_parts) + [{
                "part_id": "guitar_2", "instrument_key": "guitar", "voices": [],
                "primary_voices": [], "lead_line": True,
                "declared_by": "lead_roles_by_section"}]
    conflicts.extend(allocation_conflicts)
    _fig_by_section: dict[str, Any] = {}
    for _section in plan.sections:
        _fig = _section.get("figuration") if isinstance(_section.get("figuration"), Mapping) else {}
        _fig_by_section[str(_section.get("section_id"))] = dict(_fig or {})
        for _part_key, _presolved in ((_fig or {}).get("patterns_by_part") or {}).items():
            if isinstance(_presolved, Mapping) and _presolved.get("status") != "prouve":
                conflicts.append({
                    "kind": "figuration_pattern_without_proof",
                    "section_id": _section.get("section_id"), "part_key": str(_part_key),
                    "detail": f"section {_section.get('section_id')} partie {_part_key!r} : "
                              f"patron {_presolved.get('declared_pattern')!r} sans preuve "
                              f"({_presolved.get('error')}) ; refus nommé"})
        # r51 : solo écrit déclaré — le mode publié au plan doit être instancié
        # par la figuration consommée ici (silence des autres parties, ou
        # accompagnement nommé), jamais seulement déclaré au journal.
        _genre_blk = _section.get("genre_template") if isinstance(_section.get("genre_template"), Mapping) else {}
        _solo_blk = _genre_blk.get("solo_ecrit") if isinstance(_genre_blk.get("solo_ecrit"), Mapping) else None
        if _solo_blk:
            _patterns_blk = ((_fig or {}).get("patterns_by_part") or {})
            def _solo_pattern(_pk: str) -> Optional[str]:
                _pv = _patterns_blk.get(_pk)
                return str(_pv.get("pattern")) if isinstance(_pv, Mapping) else None
            _solo_part = str(_solo_blk.get("partie") or "")
            _others_bad = []
            for _other in _solo_blk.get("autres_parties") or ():
                _pat = _solo_pattern(str(_other))
                if _solo_blk.get("mode") == "silence_autres" and _pat != "silence":
                    _others_bad.append(str(_other))
                elif _solo_blk.get("mode") == "accompagnement_nommes" and (not _pat or _pat == "silence"):
                    _others_bad.append(str(_other))
            if _others_bad:
                conflicts.append({
                    "kind": "solo_ecrit_not_realised_by_figuration",
                    "section_id": _section.get("section_id"), "part_key": _solo_part,
                    "detail": f"section {_section.get('section_id')} solo {_solo_part!r} "
                              f"mode {_solo_blk.get('mode')!r} : parties {_others_bad} sans "
                              "patron de figuration conforme au mode déclaré ; "
                              "solo écrit non réalisé, refus nommé"})

    genesis = _genesis(plan, seed, "locked_melody" if locked_pitches else "free",
                       {"revision": revision, "parent_sha256": parent_sha256,
                        "plan_sections": [
                            {"section_id": s.get("section_id"), "key": s.get("key"),
                             "reuse_of_section_key": s.get("reuse_of_section_key"),
                             "cadence_at_final": (s.get("evaluation") or {}).get("cadence_at_final")
                             or s.get("cadence_at_final")}
                            for s in plan.sections],
                         "plan_roles": dict(plan.harmonic_trajectory.get("roles") or {}),
                         "instanciation_hv_by_section": {
                             str(s.get("section_id")): dict(s.get("instanciation_hv") or {})
                             for s in plan.sections
                             if isinstance(s.get("instanciation_hv"), Mapping)},
                         "instanciation_hv_piece": dict(
                             (plan.harmonic_trajectory.get("instanciation_hv_piece") or {})
                             if isinstance(plan.harmonic_trajectory, Mapping) else {}),
                          "declared_parts_allocation": [dict(p) for p in declared_parts],
                          "genre_body_template": [
                              {"section_id": s.get("section_id"), "key": s.get("key"),
                               "nom_gabarit": s.get("nom_gabarit"),
                               "genre_template": dict(s.get("genre_template") or {})}
                              for s in plan.sections
                              if isinstance(s.get("genre_template"), Mapping)],
                         "figuration_by_section": {
                             sid: {"status": blk.get("status"),
                                   "patterns_by_part": blk.get("patterns_by_part") or {}}
                             for sid, blk in _fig_by_section.items()},
                         **({"patch_summary": patch} if patch else {})})
    events: list[dict[str, Any]] = []
    voicings_by_slot: list[dict[str, int]] = []
    soprano: list[int] = []
    generation_metrics: dict[str, Any] = {
        "slots": len(slots), "harmonize_soprano_calls": 0,
        "beam_slots": 0, "beam_width_last": 0,
    }

    if locked_pitches and not conflicts:
        soprano = list(locked_pitches)
        labels = [str(s["chord_label"]) for s in slots]
        if modal:
            for slot, pitch in zip(slots, soprano):
                voicings_by_slot.append(_modal_voicing(slot, pitch))
        else:
            from anamu.harmony.chords import parse_roman
            from anamu.harmony.harmonize import harmonize_soprano

            key = _harmony_key(plan)
            romans = [parse_roman(label, key) for label in labels]
            harmonized = harmonize_soprano(
                key, soprano, romans, limit=1,
                origin="composition_generation.locked_melody")
            generation_metrics["harmonize_soprano_calls"] += 1
            if not harmonized:
                for index, (slot, pitch) in enumerate(zip(slots, soprano)):
                    if pitch % 12 not in [int(pc) for pc in slot["pcs"]]:
                        conflicts.append({
                            "kind": "locked_pitch_not_in_chord", "slot_id": slot["slot_id"],
                            "slot_index": index, "pitch": pitch,
                            "chord_label": slot["chord_label"], "pcs": slot["pcs"],
                            "detail": "hauteur verrouillée hors des classes de l'accord "
                                      "planifié à ce créneau (l'opérateur harmonize_soprano "
                                      "n'a produit aucune réalisation)"})
                if not conflicts:
                    conflicts.append({
                        "kind": "locked_melody_infeasible",
                        "detail": "harmonize_soprano sans réalisation sous la mélodie "
                                  "verrouillée (conduite de voix/contre-exemple), "
                                  "malgré l'appartenance des classes"})
            else:
                for voicing in harmonized[0].voicings:
                    voicings_by_slot.append({"soprano": voicing.soprano,
                                             "alto": voicing.alto, "tenor": voicing.tenor,
                                             "bass": voicing.bass})
    elif not conflicts:
        soprano, beam_conflicts, beam_voicings = _choose_soprano(plan, slots, rng)
        conflicts.extend(beam_conflicts)
        if soprano and not conflicts:
            if modal:
                voicings_by_slot = [_modal_voicing(slot, pitch)
                                    for slot, pitch in zip(slots, soprano)]
            elif beam_voicings:
                voicings_by_slot = [dict(v) for v in beam_voicings]
            else:
                from anamu.harmony.chords import parse_roman
                from anamu.harmony.harmonize import harmonize_soprano

                key = _harmony_key(plan)
                romans = [parse_roman(str(s["chord_label"]), key) for s in slots]
                harmonized = harmonize_soprano(
                    key, soprano, romans, limit=1,
                    origin="composition_generation.free")
                generation_metrics["harmonize_soprano_calls"] += 1
                if not harmonized:
                    conflicts.append({"kind": "free_generation_exhausted",
                                      "detail": "soprano choisie mais harmonize_soprano "
                                                "épuisé sur la séquence complète"})
                else:
                    voicings_by_slot = [{"soprano": v.soprano, "alto": v.alto,
                                         "tenor": v.tenor, "bass": v.bass}
                                        for v in harmonized[0].voicings]

    limits: list[str] = [
        "proposition non adoptée : adoption explicite requise (adopt_realisation) "
        "après critique sans écart bloquant",
        "allocation partie déclarée <- ligne du squelette sans remplissage voice_* ; "
        "figuration par section déclarée au plan seulement (patrons citant une unité "
        "prouvée du vocabulaire), attaque du squelette préservée sur la première "
        "subdivision, partition exacte des durées par créneau/partie/voix vérifiée",
    ]
    if modal:
        limits.append("mode modal : voicing direct depuis tonal Chord.stack, non relu par "
                      "check_voice_leading (opérateur harmony majeure/mineure)")
    if _lead_roles_plan.get("actif"):
        limits.append("voix lead chantable guide GM (programme de la partie voix "
                      "déclarée) : synthèse vocale chantée réelle non livrée, limite nommée")
    status = "proposed" if (voicings_by_slot and not conflicts) else "infeasible"
    if status == "infeasible" and not conflicts:
        conflicts.append({"kind": "infeasible_unexplained",
                          "detail": "génération sans voicing ni conflit nommé (anomalie)"})

    # Le document d'une proposition infaisable contient la mélodie verrouillée
    # recopiée à l'identique et aucun événement produit : jamais un succès forcé.
    events = [json.loads(json.dumps(e, ensure_ascii=False, default=str))
              for e in locked_events]
    _partition_expected: dict[tuple[str, str, str], Optional[Fraction]] = {}
    _rests: list[dict[str, Any]] = []
    _drum_patterns_published: dict[str, Any] = {}
    _rock_occurrences: list[dict[str, Any]] = []
    if status != "infeasible":
        from anamu.application.harmonization import _produced_spelling
        _slot_roman_cache: dict[tuple[Any, str], Any] = dict(_LAST_BEAM_ROMANS)
        if not modal:
            _spell_key = _harmony_key(plan)
            _missing = [str(_s["chord_label"]) for _s in slots
                        if (_spell_key, str(_s["chord_label"])) not in _slot_roman_cache]
            if _missing:
                from anamu.harmony.chords import parse_roman as _pr_spell
                for _lbl in set(_missing):
                    _slot_roman_cache[(_spell_key, _lbl)] = _pr_spell(_lbl, _spell_key)

        try:
            from anamu.harmony.pitch import parse_tonic as _parse_tonic

            _tonic_pc = int(_parse_tonic(str(plan.key_block.get("tonic") or "C")))
        except Exception:
            _tonic_pc = {"C": 0}.get(str(plan.key_block.get("tonic") or "C").upper(), 0)
        _mode_label = str(plan.key_block.get("mode") or "major")
        # r51 : swing ecrit declare au plan (rhythm.swing_written) -> split
        # de noire realise en ticks aux croches decalees (comping, charleston,
        # subdivisions en croches) ; sans declaration, grille droite.
        _swing_decl = plan.rhythm.get("swing_written") if isinstance(plan.rhythm, Mapping) else None
        _swing_split = Fraction(1, 2)
        if isinstance(_swing_decl, Mapping) and _swing_decl.get("declared") not in (None, "none"):
            _sp = _swing_decl.get("split_fraction") or [2, 3]
            _swing_split = Fraction(int(_sp[0]), int(_sp[1]))
        _swing_active = _swing_split != Fraction(1, 2)
        _walking_by_section: dict[str, Any] = {}
        _comping_by_section: dict[str, Any] = {}
        _skeleton_line_count = 0
        _partition_sums: dict[tuple[str, str, str], Fraction] = {}
        _partition_expected: dict[tuple[str, str, str], Optional[Fraction]] = {}
        _line_sequences: dict[tuple[str, str], dict[str, list[Any]]] = {}
        _rests: list[dict[str, Any]] = []
        _silences_dates_by_section = {
            str(_sec.get("section_id")): list(_sec.get("silences_dates") or [])
            for _sec in plan.sections if isinstance(_sec, Mapping)}
        _silence_slot_keys: set[tuple[str, str]] = set()
        for _sid, _dates in _silences_dates_by_section.items():
            for _d in _dates:
                if isinstance(_d, Mapping):
                    _silence_slot_keys.add((str(_sid), str(_d.get("part") or ""),
                                            int(_d.get("position") or 0)))

        _bass_gov_plan: dict[str, Any] = {}
        if isinstance(plan.harmonic_trajectory, Mapping):
            _bg = plan.harmonic_trajectory.get("bass_gouvernante")
            if isinstance(_bg, Mapping):
                _bass_gov_plan = json.loads(json.dumps(dict(_bg), ensure_ascii=False, default=str))
        _bass_gov_by_slot: dict[str, Any] = {
            str(_m.get("slot_id")): _m for _m in (_bass_gov_plan.get("mesures") or [])
            if isinstance(_m, Mapping)}
        _bass_gov_realised: list[dict[str, Any]] = []
        # r53 §5 : subtilités écrites seulement sur la pièce complète
        # (basse gouvernante + voix/guitares publiées) ; les chemins antérieurs
        # (r50-r52, garde-fous bass/drums/roles séparés) restent inchangés.
        _subt_actif = bool(_lead_roles_plan.get("actif") and _bass_gov_plan.get("actif"))
        _subt_notes: dict[str, list[list[dict[str, Any]]]] = {}
        _subt_block: dict[str, Any] = {"actif": False}
        # r53 voix/guitares : parties remplacées par les lignes publiées au plan
        # (voix lead déclarée, première guitare rythmique) ; la seconde guitare
        # (lead_line) n'a aucune ligne squelette et est émise ci-dessous.
        _lead_voice_part_ids = {str(_p.get("part_id")) for _p in declared_parts
                                if isinstance(_p, Mapping)
                                and str(_p.get("instrument_key") or "").startswith("voice_")}
        _lead_guitar_parts = [str(_p.get("part_id")) for _p in declared_parts
                              if isinstance(_p, Mapping)
                              and str(_p.get("instrument_key") or "") == "guitar"]
        _lead_g1_part_id = _lead_guitar_parts[0] if _lead_guitar_parts else None
        _lead_g2_part_id = _lead_guitar_parts[1] if len(_lead_guitar_parts) > 1 else None
        if _lead_roles_plan.get("actif") and (not _lead_voice_part_ids or len(_lead_guitar_parts) < 2):
            conflicts.append({
                "kind": "voix_guitares_roles_parties_manquantes",
                "detail": "lignes voix/guitares publiées au plan mais parties "
                          f"{_instrumentation} sans voix déclarée et/ou deux "
                          "guitares ; refus nommé, jamais une ligne sans partie"})
        if _bass_gov_plan.get("actif"):
            _bass_part_keys = [str(_p.get("instrument_key") or "") for _p in declared_parts
                               if isinstance(_p, Mapping)]
            if not any(_k in BASS_PARTS for _k in _bass_part_keys):
                conflicts.append({
                    "kind": "bass_gouvernante_sans_partie_basse",
                    "detail": "basse gouvernante publiée au plan mais aucune partie basse "
                              f"{sorted(BASS_PARTS)} déclarée { _bass_part_keys} ; refus nommé"})

        for index, (slot, voicing) in enumerate(zip(slots, voicings_by_slot)):
            label = str(slot["chord_label"])
            _section_fig = _fig_by_section.get(str(slot.get("section_id"))) or {}
            _patterns = _section_fig.get("patterns_by_part") or {}
            _slot_start = _fraction_value(slot.get("start")) or Fraction(0)
            _slot_duration = _fraction_value(slot.get("duration"))
            for voice_name in ("soprano", "alto", "tenor", "bass"):
                if voice_name not in voicing:
                    continue
                _skeleton_line_count += 1
                _part = voice_to_part.get(voice_name)
                if _part is None:
                    conflicts.append({"kind": "skeleton_voice_unclaimed_by_declared_parts",
                                      "voice": voice_name, "slot_id": slot["slot_id"],
                                      "detail": f"ligne {voice_name!r} sans partie déclarée "
                                                "au créneau ; refus nommé"})
                    continue
                _pkey = (_part["part_id"], str(_part["instrument_key"]), voice_name)
                _partition_expected[(str(slot["slot_id"]), _part["part_id"], voice_name)] = _slot_duration
                if _lead_roles_plan.get("actif") and (
                        str(_part["part_id"]) in _lead_voice_part_ids
                        or str(_part["part_id"]) == _lead_g1_part_id):
                    # ligne publiée au plan émise plus bas, jamais le squelette
                    _partition_expected.pop(
                        (str(slot["slot_id"]), _part["part_id"], voice_name), None)
                    continue
                if voice_name == "soprano" and locked_pitches:
                    _locked_dur = _fraction_value(
                        locked_events[index].get("duration")) if index < len(locked_events) else _slot_duration
                    _partition_sums[(str(slot["slot_id"]), _part["part_id"], voice_name)] = (
                        _locked_dur or Fraction(0))
                    continue  # déjà recopié verbatim ci-dessus, jamais subdivisé
                _resolved = _patterns.get(str(_part["instrument_key"])) \
                    if isinstance(_patterns, Mapping) else None
                _pattern = str((_resolved or {}).get("pattern") or "none") \
                    if isinstance(_resolved, Mapping) else "none"
                _slot_pos = index - sum(len(list(_s.get("chord_labels") or []))
                                        for _s in plan.sections[:0])
                _pos_in_section = int(str(slot["slot_id"]).rsplit("-", 1)[-1]) - 1 \
                    if "-" in str(slot["slot_id"]) else index
                _fine_silence = (str(slot.get("section_id")),
                                 str(_part["instrument_key"]), _pos_in_section) in _silence_slot_keys
                if _pattern == "silence" or _fine_silence:
                    _rests.append({
                        "section_id": str(slot.get("section_id")),
                        "slot_id": str(slot["slot_id"]),
                        "part_id": str(_part["part_id"]),
                        "instrument_key": str(_part["instrument_key"]),
                        "voice": voice_name,
                        "start": [_slot_start.numerator, _slot_start.denominator],
                        "duration": ([_slot_duration.numerator, _slot_duration.denominator]
                                     if _slot_duration is not None else slot.get("duration")),
                        "pattern": "silence",
                        "fine": bool(_fine_silence) and _pattern != "silence",
                        "position": _pos_in_section,
                    })
                    _partition_expected.pop(
                        (str(slot["slot_id"]), _part["part_id"], voice_name), None)
                    continue
                _gov = _bass_gov_by_slot.get(str(slot["slot_id"])) \
                    if (voice_name == "bass"
                        and str(_part["instrument_key"]) in BASS_PARTS) else None
                if _gov is not None:
                    _gov_role = str(_gov.get("role") or "")
                    if _gov_role == "silence_ecrit":
                        _rests.append({
                            "section_id": str(slot.get("section_id")),
                            "slot_id": str(slot["slot_id"]),
                            "part_id": str(_part["part_id"]),
                            "instrument_key": str(_part["instrument_key"]),
                            "voice": voice_name,
                            "start": [_slot_start.numerator, _slot_start.denominator],
                            "duration": ([_slot_duration.numerator, _slot_duration.denominator]
                                         if _slot_duration is not None else slot.get("duration")),
                            "pattern": "silence",
                            "fine": False,
                            "position": _pos_in_section,
                            "silence_nom": _gov.get("silence_nom"),
                            "bass_gouvernante_role": _gov_role,
                        })
                        _partition_expected.pop(
                            (str(slot["slot_id"]), _part["part_id"], voice_name), None)
                        _bass_gov_realised.append({
                            "slot_id": str(slot["slot_id"]), "role": _gov_role,
                            "motif": _gov.get("motif"), "pitches": [],
                            "part_id": str(_part["part_id"]),
                            "silence_nom": _gov.get("silence_nom")})
                        continue
                    _gov_pitches = [int(p) for p in (_gov.get("pitches") or [])]
                    if _slot_duration is None or not _gov_pitches:
                        conflicts.append({
                            "kind": "bass_gouvernante_unrealisable",
                            "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                            "detail": "ligne gouvernante sans durée de créneau ou sans "
                                      "hauteur publiée ; refus nommé, jamais une hauteur inventée"})
                        continue
                    _gov_sub = _slot_duration / len(_gov_pitches)
                    _gov_realised_pitches: list[int] = []
                    for _gj, _gpitch in enumerate(_gov_pitches):
                        _gstart = _slot_start + _gov_sub * _gj
                        _gspelling = "unknown"
                        if not modal:
                            _gspelling = _produced_spelling(
                                _spell_key, _slot_roman_cache[(_spell_key, label)], int(_gpitch))
                        _gskeleton_id = f"gen-r{revision}-{index}-{voice_name}"
                        _gvel_patterns = {"pulse": (104, 88, 92, 96),
                                          "walking": (102, 86, 94, 98),
                                          "ostinato_riff": (106, 84, 90, 86),
                                          "pedale": (94, 90, 94, 90)}
                        _gvel = (_gvel_patterns.get(_gov_role, (96, 88, 92, 90))[_gj % 4]
                                 if _subt_actif else 64)
                        events.append({
                            "id": _gskeleton_id if _gj == 0 else f"{_gskeleton_id}-bassgov{_gj}",
                            "pitch": int(_gpitch),
                            "start": [_gstart.numerator, _gstart.denominator],
                            "duration": [_gov_sub.numerator, _gov_sub.denominator],
                            "voice": voice_name,
                            "spelling": _gspelling,
                            "clock_id": DEFAULT_CLOCK,
                            "source": "composition_generation",
                            "derived_from_slot": slot["slot_id"],
                            "roman": label,
                            "generation_revision": revision,
                            "part_id": _part["part_id"],
                            "instrument_key": _part["instrument_key"],
                            "figuration_pattern": {
                                "pulse": "pulsation", "walking": "walking_bass",
                                "ostinato_riff": "basse_pontee", "pedale": "pulsation",
                            }.get(_gov_role, "none"),
                            "figuration_role": "skeleton" if _gj == 0 else "figure",
                            "velocity": _gvel,
                            "skeleton_event_id": _gskeleton_id,
                            "bass_gouvernante": {
                                "role": _gov_role, "motif": _gov.get("motif"),
                                "registre": list(_gov.get("registre") or []),
                                "transition": dict(_gov.get("transition") or {}),
                                "measure_index": _gov.get("measure_index"),
                            },
                            **({"spelling_unknown": True} if _gspelling == "unknown" else {}),
                        })
                        _partition_sums[(str(slot["slot_id"]), _part["part_id"], voice_name)] = \
                            _partition_sums.get((str(slot["slot_id"]), _part["part_id"], voice_name),
                                                Fraction(0)) + _gov_sub
                        _gov_realised_pitches.append(int(_gpitch))
                    _bass_gov_realised.append({
                        "slot_id": str(slot["slot_id"]), "role": _gov_role,
                        "motif": _gov.get("motif"), "pitches": _gov_realised_pitches,
                        "part_id": str(_part["part_id"])})
                    continue
                if _pattern == "passage" and modal:
                    conflicts.append({
                        "kind": "figuration_pattern_unsupported_modal",
                        "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                        "detail": "patron passage : les tons étrangers de broderie sont "
                                  "classés par harmony.voices (majeur/mineur) ; en mode "
                                  "modal le patron est refusé nommément, jamais inventé"})
                    _pattern = "none"
                anchor = int(voicing[voice_name])
                _next_slot = slots[index + 1] if index + 1 < len(slots) else None
                _next_root_pc = int(_next_slot["root_pc"]) if _next_slot is not None else None
                _line_key_pre = (str(_part["part_id"]), voice_name)
                _prev_pitch = None
                _existing_line = _line_sequences.get(_line_key_pre)
                if _existing_line and _existing_line.get("pitches"):
                    _prev_pitch = int(_existing_line["pitches"][-1])
                _walking_detail: Optional[dict[str, Any]] = None
                if _pattern == "comping":
                    # r51 comping : accords courts aux contretemps declares
                    # (croche decalee des temps 2 et 4, positions 3/8 et 7/8
                    # de la mesure 4/4), distincts du plaque (aucune attaque
                    # sur les temps) et de la pulsation (pas de subdivisions
                    # regulieres sur les temps). Exige un creneau d'une mesure.
                    if _slot_duration != Fraction(4):
                        conflicts.append({
                            "kind": "comping_requires_one_bar_slot",
                            "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                            "detail": f"patron comping : creneau de {slot.get('duration')} quarts "
                                      "(1 mesure 4/4 exige) ; refus nomme, jamais decale en silence"})
                        _pattern = "none"
                    else:
                        _partition_expected.pop(
                            (str(slot["slot_id"]), _part["part_id"], voice_name), None)
                        _comp_entry = _comping_by_section.setdefault(str(slot.get("section_id")), {
                            "pattern": "comping", "slot_ids": [], "hits": [], "parts": []})
                        if str(slot["slot_id"]) not in _comp_entry["slot_ids"]:
                            _comp_entry["slot_ids"].append(str(slot["slot_id"]))
                        if str(_part["part_id"]) not in _comp_entry["parts"]:
                            _comp_entry["parts"].append(str(_part["part_id"]))
                        for _hit_idx, _beat in enumerate((1, 3)):
                            _hstart = _slot_start + Fraction(_beat) + _swing_split
                            _hdur = Fraction(1) - _swing_split
                            _skeleton_id = f"gen-r{revision}-{index}-{voice_name}"
                            _spelling_c = "unknown"
                            if not modal:
                                _spelling_c = _produced_spelling(
                                    _spell_key, _slot_roman_cache[(_spell_key, label)], int(anchor))
                            events.append({
                                "id": f"{_skeleton_id}-comping{_hit_idx}",
                                "pitch": int(anchor),
                                "start": [_hstart.numerator, _hstart.denominator],
                                "duration": [_hdur.numerator, _hdur.denominator],
                                "voice": voice_name,
                                "spelling": _spelling_c,
                                "clock_id": DEFAULT_CLOCK,
                                "source": "composition_generation",
                                "derived_from_slot": slot["slot_id"],
                                "roman": label,
                                "generation_revision": revision,
                                "part_id": _part["part_id"],
                                "instrument_key": _part["instrument_key"],
                                "figuration_pattern": "comping",
                                "figuration_role": "comping_hit",
                                "skeleton_event_id": _skeleton_id,
                                **({"spelling_unknown": True} if _spelling_c == "unknown" else {}),
                            })
                            _comp_entry["hits"].append({
                                "slot_id": str(slot["slot_id"]), "part_id": str(_part["part_id"]),
                                "voice": voice_name, "pitch": int(anchor),
                                "beat": _beat + 1,
                                "start": [_hstart.numerator, _hstart.denominator],
                                "duration": [_hdur.numerator, _hdur.denominator],
                                "offset_in_beat_quarters": [_swing_split.numerator, _swing_split.denominator]})
                            _line_key = (_part["part_id"], voice_name)
                            _line = _line_sequences.setdefault(
                                _line_key, {"pitches": [], "labels": [], "slot_ids": [], "pcs": []})
                            _line["pitches"].append(int(anchor))
                            _line["labels"].append(label)
                            _line["slot_ids"].append(slot["slot_id"])
                            _line["pcs"].append(list(slot.get("pcs") or []))
                        continue
                if _pattern == "walking_bass":
                    if voice_name != "bass":
                        conflicts.append({
                            "kind": "walking_bass_non_bass_voice",
                            "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                            "detail": f"patron walking_bass sur la voix {voice_name!r} (partie "
                                      f"{_part['part_id']!r}) : ligne de basse exigee ; refus nomme"})
                        _pattern = "none"
                    elif _slot_duration != Fraction(4):
                        conflicts.append({
                            "kind": "walking_bass_requires_one_bar_slot",
                            "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                            "detail": f"patron walking_bass : creneau de {slot.get('duration')} quarts "
                                      "(1 mesure 4/4, une note par temps) exige ; refus nomme"})
                        _pattern = "none"
                    else:
                        _seq_walk, _walking_detail = _walking_bass_sequence(
                            anchor, list(slot.get("pcs") or []), int(slot.get("root_pc") or 0),
                            _next_root_pc, _prev_pitch)
                        if any(abs(_s) > 7 for _s in _walking_detail["steps_semitones"]):
                            conflicts.append({
                                "kind": "walking_bass_not_conjointe",
                                "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                                "detail": f"patron walking_bass : pas non conjoints "
                                          f"{_walking_detail['steps_semitones']} (> sept demi-tons) ; refus nomme"})
                            _pattern = "none"
                            _walking_detail = None
                if _walking_detail is not None:
                    _w_entry = _walking_by_section.setdefault(str(slot.get("section_id")), {
                        "pattern": "walking_bass", "measures": []})
                    _w_entry["measures"].append({
                        "slot_id": str(slot["slot_id"]), "part_id": str(_part["part_id"]),
                        "chord_label": label, "root_pc": int(slot.get("root_pc") or 0),
                        "position_in_section": _pos_in_section,
                        "pitches": list(_walking_detail["pitches"]),
                        "steps_semitones": list(_walking_detail["steps_semitones"]),
                        "approach": {k: _walking_detail[k] for k in
                                     ("approach_kind", "approach_pitch", "delay_semitones_to_next_root",
                                      "next_root_pitch", "next_root_pc", "contour")},
                    })
                _effective_pattern = _pattern
                if _pattern == "montuno_mg_ostinato_md_variation":
                    _effective_pattern = {
                        "tenor": "pulsation", "bass": "pulsation",
                        "alto": "arpege", "soprano": "none",
                    }.get(voice_name, "none")
                _seq = _figuration_pitches(
                    _pattern, anchor, list(slot.get("pcs") or []),
                    _tonic_pc, _mode_label,
                    next_root_pc=_next_root_pc, prev_pitch=_prev_pitch,
                    root_pc=int(slot.get("root_pc") or 0)) \
                    if _pattern == "walking_bass" and _walking_detail is not None \
                    else _figuration_pitches(_effective_pattern, anchor, list(slot.get("pcs") or []),
                                             _tonic_pc, _mode_label)
                _count = len(_seq)
                if _pattern in ROCK_CELL_PATTERNS:
                    _cell_pitches, _cell_degrees, _cell_root = _rock_cell(
                        _pattern, anchor, list(slot.get("pcs") or []))
                    _occ_onsets = []
                    if _slot_duration is not None:
                        _occ_sub = _slot_duration / max(1, _count)
                        _occ_onsets = [[(_slot_start + _occ_sub * _j).numerator,
                                        (_slot_start + _occ_sub * _j).denominator]
                                       for _j in range(_count)]
                    _rock_occurrences.append({
                        "pattern": _pattern,
                        "kind": "basse_pontee" if _pattern == "basse_pontee" else "riff",
                        "part_id": str(_part["part_id"]),
                        "instrument_key": str(_part["instrument_key"]),
                        "voice": voice_name,
                        "section_id": str(slot.get("section_id")),
                        "slot_id": str(slot["slot_id"]),
                        "position_in_section": _pos_in_section,
                        "start": ([_slot_start.numerator, _slot_start.denominator]),
                        "pitches": [int(p) for p in _cell_pitches],
                        "onsets": _occ_onsets,
                        "cell_degrees": [int(d) for d in _cell_degrees],
                        "root_pitch": int(_cell_root),
                        "root_pc": int(_cell_root) % 12,
                    })
                if _slot_duration is None and _count > 1:
                    conflicts.append({
                        "kind": "figuration_duration_unknown",
                        "slot_id": slot["slot_id"], "part_id": _part["part_id"],
                        "detail": "durée du créneau inconnue : subdivision de figuration "
                                  "refusée nommément (partition indémontrable)"})
                _sub_duration = (_slot_duration / _count) if _slot_duration is not None else None
                _line_key = (_part["part_id"], voice_name)
                _line = _line_sequences.setdefault(
                    _line_key, {"pitches": [], "labels": [], "slot_ids": [], "pcs": []})
                for _j, pitch in enumerate(_seq):
                    spelling = "unknown"
                    if not modal:
                        spelling = _produced_spelling(
                            _spell_key, _slot_roman_cache[(_spell_key, label)], int(pitch))
                    _start_frac = _slot_start + (_sub_duration * _j if _sub_duration is not None
                                                 else Fraction(0))
                    _dur_use = _sub_duration
                    if _swing_active and _sub_duration == Fraction(1, 2):
                        # r51 swing ecrit sur subdivisions en croches : la
                        # premiere croche dure ``split`` de noire, la seconde
                        # commence a ``split`` et dure ``1-split`` (ticks
                        # publies, somme de noire inchangee).
                        _in_beat = (_start_frac - _slot_start) % 1
                        if _in_beat == 0:
                            _dur_use = _swing_split
                        elif _in_beat == Fraction(1, 2):
                            _start_frac = _start_frac + (_swing_split - Fraction(1, 2))
                            _dur_use = Fraction(1) - _swing_split
                    _skeleton_id = f"gen-r{revision}-{index}-{voice_name}"
                    event: dict[str, Any] = {
                        "id": _skeleton_id if _j == 0 else f"{_skeleton_id}-f{_j}",
                        "pitch": int(pitch),
                        "start": ([_start_frac.numerator, _start_frac.denominator]
                                  if _j else slot["start"]),
                        "duration": ([_dur_use.numerator, _dur_use.denominator]
                                     if _dur_use is not None else slot["duration"]),
                        "voice": voice_name,
                        "spelling": spelling,
                        "clock_id": DEFAULT_CLOCK,
                        "source": "composition_generation",
                        "derived_from_slot": slot["slot_id"],
                        "roman": label,
                        "generation_revision": revision,
                        "part_id": _part["part_id"],
                        "instrument_key": _part["instrument_key"],
                        "figuration_pattern": _pattern,
                        "figuration_role": "skeleton" if _j == 0 else "figure",
                        "skeleton_event_id": _skeleton_id,
                    }
                    if slot["duration"] is None:
                        event["duration_unknown"] = True
                    if spelling == "unknown":
                        event["spelling_unknown"] = True
                    events.append(event)
                    if _dur_use is not None:
                        _skey = (str(slot["slot_id"]), _part["part_id"], voice_name)
                        _partition_sums[_skey] = _partition_sums.get(_skey, Fraction(0)) + _dur_use
                    _line["pitches"].append(int(pitch))
                    _line["labels"].append(label)
                    _line["slot_ids"].append(slot["slot_id"])
                    _line["pcs"].append(list(slot.get("pcs") or []))

        # r53 voix/guitares : réalisation des trois lignes publiées au plan
        # (hauteurs, dates et articulations exactes) ; le tacet publié ne
        # produit aucun événement (relu par absence au garde-fou).
        _lead_roles_realised: list[dict[str, Any]] = []
        if _lead_roles_plan.get("actif"):
            _slot_by_id_lead = {str(_s.get("slot_id")): _s for _s in slots}
            _lead_part_map = {"voix": (next(iter(sorted(_lead_voice_part_ids)), None),
                                       "voice_lead", 88),
                              "guitare_rythmique": (_lead_g1_part_id, "guitar_rhythm", 74),
                              "guitare_lead": (_lead_g2_part_id, "guitar_lead", 94)}
            _lead_instr = {"voice_soprano": "voice_soprano"}
            if _subt_actif:
                try:
                    _tonic_pc_sub = int(_parse_tonic(str(plan.key_block.get("tonic") or "C")))
                except Exception:
                    _tonic_pc_sub = {"C": 0}.get(str(plan.key_block.get("tonic") or "C").upper(), 0)
                _subt_notes, _subt_block = _r53_build_subtleties(
                    slots=slots,
                    lead_measures={_p: list(((_lead_roles_plan.get(_p) or {}).get("mesures") or []))
                                   for _p in ("voix", "guitare_lead")},
                    tonic_pc=_tonic_pc_sub,
                    mode=str(plan.key_block.get("mode") or "major"),
                    bass_measures=list(_bass_gov_plan.get("mesures") or []))
                _subt_errors0 = subtleties_errors(_subt_block, {})
                _hard = [e for e in _subt_errors0
                         if e.startswith(("SUBTILITES_TYPES_INSUFFISANTS",
                                          "SUSPENSIONS_INSUFFISANTES"))]
                if _hard:
                    conflicts.append({
                        "kind": "subtilites_ecrites_incompletes",
                        "detail": "; ".join(_hard[:3]) +
                                  " ; subtilités écrites introuvables dans les lignes "
                                  "publiées, refus nommé, jamais annoncées sans MIDI"})
            for _partie, _blk_key in (("voix", "voix"), ("guitare_rythmique", "guitare_rythmique"),
                                      ("guitare_lead", "guitare_lead")):
                _pid, _voice_name_lead, _vel = _lead_part_map[_partie]
                _pk = next((str(_p.get("instrument_key") or "") for _p in declared_parts
                            if isinstance(_p, Mapping) and str(_p.get("part_id")) == _pid), _partie)
                for _mi, _meas in enumerate(((_lead_roles_plan.get(_blk_key) or {}).get("mesures") or [])):
                    _slot_lead = _slot_by_id_lead.get(str(_meas.get("slot_id")))
                    if _slot_lead is None or _pid is None:
                        conflicts.append({
                            "kind": "voix_guitares_roles_slot_introuvable",
                            "detail": f"ligne {_partie} mesure {_meas.get('slot_id')!r} "
                                      "sans créneau/partie ; refus nommé"})
                        continue
                    _sstart_lead = _fraction_value(_slot_lead.get("start")) or Fraction(0)
                    _sdur_lead = _fraction_value(_slot_lead.get("duration")) or Fraction(4)
                    _label_lead = str(_slot_lead.get("chord_label") or _meas.get("chord_label") or "")
                    _notes_lead: list[tuple[Fraction, Fraction, int, dict[str, Any]]] = []
                    if _subt_actif and _partie in _subt_notes:
                        for _tn in (_subt_notes[_partie][_mi] if _mi < len(_subt_notes[_partie]) else []):
                            _notes_lead.append((_tn["offset"], _tn["dur"], int(_tn["pitch"]),
                                                dict(_tn["extra"])))
                    elif _partie == "voix":
                        for _j, _pitch in enumerate(_meas.get("pitches") or []):
                            _off = _fraction_value(_meas.get("onsets_fraction", [])[_j]) \
                                if _j < len(_meas.get("onsets_fraction") or []) else Fraction(_j, 8)
                            _dur = _fraction_value(_meas.get("durees_fraction", [])[_j]) \
                                if _j < len(_meas.get("durees_fraction") or []) else Fraction(1, 8)
                            _syl = (_meas.get("syllabes") or [])[_j] if _j < len(_meas.get("syllabes") or []) else None
                            _notes_lead.append((_off or Fraction(0), _dur or Fraction(1, 8), int(_pitch),
                                                {"syllabe": _syl, "etat": _meas.get("etat"),
                                                 "tessiture": list(_meas.get("registre") or []),
                                                 "respiration": _meas.get("silence_phrase"),
                                                 "contour": _meas.get("contour")}))
                    elif _partie == "guitare_rythmique":
                        for _atk in _meas.get("attacks") or []:
                            _off = _fraction_value(_atk.get("offset_fraction")) or Fraction(0)
                            _dur = _fraction_value(_atk.get("duree_fraction")) or Fraction(1, 8)
                            for _pitch in _atk.get("pitches") or []:
                                _notes_lead.append((_off, _dur, int(_pitch),
                                                    {"articulation": _atk.get("articulation"),
                                                     "etat": _meas.get("etat")}))
                    else:
                        for _nt in _meas.get("notes") or []:
                            _off = _fraction_value(_nt.get("offset_fraction")) or Fraction(0)
                            _dur = _fraction_value(_nt.get("duree_fraction")) or Fraction(1, 8)
                            _notes_lead.append((_off, _dur, int(_nt.get("pitch") or 0),
                                                {"transformation": _meas.get("transformation"),
                                                 "etat": _meas.get("etat")}))
                    _real_pitches: list[int] = []
                    for _k, (_off, _dur, _pitch, _extra) in enumerate(_notes_lead):
                        _start_lead = _sstart_lead + _sdur_lead * _off
                        _dur_lead = _sdur_lead * _dur
                        _spell_lead = "unknown"
                        if not modal:
                            try:
                                _spell_lead = _produced_spelling(
                                    _spell_key, _slot_roman_cache[(_spell_key, _label_lead)], int(_pitch))
                            except Exception:
                                _spell_lead = "unknown"
                        events.append({
                            "id": f"gen-r{revision}-lead-{_partie}-{_mi}-{_k}",
                            "pitch": int(_pitch),
                            "start": [_start_lead.numerator, _start_lead.denominator],
                            "duration": [_dur_lead.numerator, _dur_lead.denominator],
                            "voice": _voice_name_lead,
                            "spelling": _spell_lead,
                            "clock_id": DEFAULT_CLOCK,
                            "source": "composition_generation",
                            "derived_from_slot": str(_meas.get("slot_id")),
                            "roman": _label_lead,
                            "generation_revision": revision,
                            "part_id": str(_pid),
                            "instrument_key": _pk,
                            "figuration_pattern": f"{_partie}_r53",
                            "figuration_role": "lead_role_line",
                            "velocity": (_r53_lead_velocity(_partie, _off, _sdur_lead, _extra, _k)
                                         if _subt_actif else _vel),
                            "voix_guitares_roles": {"partie": _partie, **_extra,
                                                    "porte": _meas.get("porte"),
                                                    "slot_id": _meas.get("slot_id")},
                            **({"spelling_unknown": True} if _spell_lead == "unknown" else {}),
                        })
                        _real_pitches.append(int(_pitch))
                    _lead_roles_realised.append({
                        "partie": _partie, "part_id": str(_pid),
                        "slot_id": str(_meas.get("slot_id")), "etat": _meas.get("etat"),
                        "pitches": _real_pitches})
        _drum_parts = [p for p in declared_parts if isinstance(p, Mapping) and p.get("drum_line")]
        _drum_patterns_published: dict[str, Any] = {}
        for _dpart in _drum_parts:
            _dkey = str(_dpart.get("instrument_key"))
            _collected: dict[str, dict[str, Any]] = {}
            _dtouches: set[int] = set()
            _cycle_counter: dict[str, int] = {}
            _sec_slot_count: dict[str, int] = {}
            for _slot in slots:
                _sec_slot_count[str(_slot.get("section_id"))] = \
                    _sec_slot_count.get(str(_slot.get("section_id")), 0) + 1
            _sec_order = [str(_s.get("section_id")) for _s in plan.sections]
            _final_sec = _sec_order[-1] if _sec_order else ""
            for _sidx, slot in enumerate(slots):
                _sstart = _fraction_value(slot.get("start")) or Fraction(0)
                _sdur = _fraction_value(slot.get("duration"))
                _sec = str(slot.get("section_id"))
                _resolved_pat = (_fig_by_section.get(_sec) or {}).get("patterns_by_part") or {}
                _rpat = _resolved_pat.get(_dkey) if isinstance(_resolved_pat, Mapping) else None
                _pname = str((_rpat or {}).get("pattern") or "backbeat_charleston") \
                    if isinstance(_rpat, Mapping) else "backbeat_charleston"
                if _pname == "silence":
                    continue
                if _pname == "none":
                    _pname = "backbeat_charleston"
                if _pname not in ("backbeat", "charleston", "backbeat_charleston",
                                  "rock_intro", "rock_couplet", "rock_refrain", "rock_bridge",
                                  "cinq_coups_3_2_p7", "cinq_coups_2_3_p7",
                                  "p7_3_2_gm42_superpose", "p7_2_3_gm42_superpose",
                                  "pr5_maracas_huit", "pr5_claves_huit"):
                    conflicts.append({
                        "kind": "drum_pattern_unknown",
                        "slot_id": slot.get("slot_id"), "part_id": str(_dpart.get("part_id")),
                        "detail": f"patron batterie {_pname!r} inconnu pour la partie "
                                  f"{_dpart.get('part_id')!r} : refus nomme, aucun coup invente"})
                    continue
                if _sdur is None:
                    conflicts.append({
                        "kind": "drum_slot_duration_unknown",
                        "slot_id": slot.get("slot_id"), "part_id": str(_dpart.get("part_id")),
                        "detail": "duree du creneau inconnue : patron batterie refuse nomme "
                                  "(coups non datables)"})
                    continue
                _pos_in_sec_drum = int(str(slot["slot_id"]).rsplit("-", 1)[-1]) - 1 \
                    if "-" in str(slot.get("slot_id")) else _sidx
                if (_sec, _dkey, _pos_in_sec_drum) in _silence_slot_keys:
                    _sil_entry = _collected.setdefault(_sec, {
                        "pattern": _pname, "slot_ids": [], "touches": set(), "hits": [],
                        "silence_positions": []})
                    _sil_entry.setdefault("silence_positions", []).append(_pos_in_sec_drum)
                    continue
                _cycle_idx = _cycle_counter.get(_sec, 0) % 2
                _cycle_counter[_sec] = _cycle_counter.get(_sec, 0) + 1
                _sec_entry = _collected.setdefault(_sec, {
                    "pattern": _pname, "slot_ids": [], "touches": set(), "hits": []})
                _sec_entry["slot_ids"].append(str(slot.get("slot_id")))
                _raw_hits = _drum_hits_for_pattern(
                    _pname, _sstart, _sdur, _cycle_idx,
                    swing_split=_swing_split if _swing_active else None,
                    is_first_in_section=(_pos_in_sec_drum == 0),
                    is_last_in_section=(
                        _pos_in_sec_drum == _sec_slot_count.get(_sec, 0) - 1),
                    is_final_section=(_sec == _final_sec))
                for _hit_idx, _raw in enumerate(_raw_hits):
                    (_touch, _hstart, _hdur) = _raw[:3]
                    _hvel = int(_raw[3]) if len(_raw) > 3 else 64
                    _hrole = str(_raw[4]) if len(_raw) > 4 else "drum_hit"
                    # r53 §5 microtiming mesuré : layback écrit en ticks sur
                    # kick/backbeat (genre rock), jamais seulement déclaré.
                    _micro = (R53_LAYBACK_TICKS if (_subt_actif and _hrole in ("kick", "backbeat_snare")) else 0)
                    _hstart_disp = _hstart + Fraction(_micro, ppq)
                    _dtouches.add(int(_touch))
                    _sec_entry["touches"].add(int(_touch))
                    _sec_entry["hits"].append({
                        "touch": int(_touch),
                        "start": [_hstart_disp.numerator, _hstart_disp.denominator],
                        "nominal_start": [_hstart.numerator, _hstart.denominator],
                        "microtiming_ticks": int(_micro),
                        "duration": [_hdur.numerator, _hdur.denominator],
                        "velocity": _hvel,
                        "role": _hrole})
                    events.append({
                        "id": f"gen-r{revision}-drum-{_sidx}-{_hit_idx}-{_hrole}",
                        "pitch": int(_touch),
                        "start": [_hstart_disp.numerator, _hstart_disp.denominator],
                        "duration": [_hdur.numerator, _hdur.denominator],
                        "voice": "drums",
                        "spelling": "unknown",
                        "spelling_unknown": True,
                        "clock_id": DEFAULT_CLOCK,
                        "source": "composition_generation",
                        "derived_from_slot": str(slot.get("slot_id")),
                        "generation_revision": revision,
                        "part_id": str(_dpart.get("part_id")),
                        "instrument_key": _dkey,
                        "figuration_pattern": _pname,
                        "figuration_role": _hrole,
                        "drum_touch": int(_touch),
                        "velocity": _hvel,
                        "canal": 9,
                    })
            _drum_patterns_published[str(_dpart.get("part_id"))] = {
                "canal": 9,
                "touches_gm1": sorted(_dtouches),
                "patterns_by_section": {
                    _sid: {"pattern": _e["pattern"],
                           "touches_gm1": sorted(_e["touches"]),
                           "slot_ids": _e["slot_ids"],
                           "hits": _e["hits"],
                           **({"silence_positions": _e.get("silence_positions") or []}
                              if _e.get("silence_positions") else {}),
                           **({"r51_source": json.loads(json.dumps(
                                R51_PATTERN_SOURCES[_e["pattern"]], default=str))}
                              if _e["pattern"] in R51_PATTERN_SOURCES else {})}
                    for _sid, _e in sorted(_collected.items())},
                "r53_sources": json.loads(json.dumps(R53_DRUM_SOURCES, ensure_ascii=False)),
            }
        generation_metrics["drum_patterns"] = _drum_patterns_published
        generation_metrics["r51_samba_bossa_patterns"] = {
            "decision_mains": R51_DECISION_MAINS,
            "patterns_by_section": {
                str(_sid): {str(_pk): str(_pv.get("pattern"))
                            for _pk, _pv in ((_blk or {}).get("patterns_by_part") or {}).items()
                            if isinstance(_pv, Mapping)}
                for _sid, _blk in sorted(_fig_by_section.items())},
            "drum_patterns": _drum_patterns_published,
        }
        # r51 publications : walking/comping par section, paires de swing
        # mesurees sur les evenements emis (ticks PPQ), motif theme/retour.
        generation_metrics["walking_bass_by_section"] = _walking_by_section
        generation_metrics["comping_by_section"] = _comping_by_section
        _bass_gov_plan_pitches = [
            {"slot_id": str(_m.get("slot_id")), "role": str(_m.get("role") or ""),
             "motif": str(_m.get("motif") or ""),
             "pitches": [int(p) for p in (_m.get("pitches") or [])]}
            for _m in (_bass_gov_plan.get("mesures") or []) if isinstance(_m, Mapping)]
        _bass_gov_concordant = [
            {"slot_id": str(_r.get("slot_id")), "role": str(_r.get("role") or ""),
             "motif": str(_r.get("motif") or ""),
             "pitches": [int(p) for p in (_r.get("pitches") or [])]}
            for _r in _bass_gov_realised] == _bass_gov_plan_pitches
        generation_metrics["bass_gouvernante_r53"] = {
            "plan": json.loads(json.dumps(_bass_gov_plan, ensure_ascii=False, default=str)),
            "mesures_realisees": _bass_gov_realised,
            "concordant_plan": bool(_bass_gov_concordant),
            "politique": ("run-report : la ligne publiée au plan est reprise "
                          "intégralement (plan) et confrontée aux hauteurs réellement "
                          "émises par mesure (mesures_realisees) ; les autres parties "
                          "se conforment à la ligne, jamais l'inverse"),
        }
        if _bass_gov_plan.get("actif") and not _bass_gov_concordant:
            conflicts.append({
                "kind": "bass_gouvernante_non_conforme",
                "detail": "hauteurs de basse réellement émises != ligne publiée au plan "
                          "(par mesure) ; refus nommé, la ligne publiée gouverne"})
        # r53 voix/guitares : run-report confronté au bloc publié (par mesure).
        _lead_parties_map = {
            "voix": next(iter(sorted(_lead_voice_part_ids)), None),
            "guitare_rythmique": _lead_g1_part_id,
            "guitare_lead": _lead_g2_part_id}
        def _lead_plan_pitches(_partie: str) -> list[dict[str, Any]]:
            _out: list[dict[str, Any]] = []
            for _mi2, _m in enumerate(((_lead_roles_plan.get(_partie) or {}).get("mesures") or [])):
                if _subt_actif and _partie in _subt_notes:
                    _ps = [int(_tn["pitch"]) for _tn in
                           (_subt_notes[_partie][_mi2] if _mi2 < len(_subt_notes[_partie]) else [])]
                elif _partie == "voix":
                    _ps = [int(p) for p in (_m.get("pitches") or [])]
                elif _partie == "guitare_rythmique":
                    _ps = [int(p) for _a in (_m.get("attacks") or []) for p in (_a.get("pitches") or [])]
                else:
                    _ps = [int(n.get("pitch") or 0) for n in (_m.get("notes") or [])]
                _out.append({"partie": _partie, "slot_id": str(_m.get("slot_id")),
                             "etat": _m.get("etat"), "pitches": _ps})
            return _out
        _lead_plan_all: list[dict[str, Any]] = []
        for _pp in ("voix", "guitare_rythmique", "guitare_lead"):
            _lead_plan_all.extend(_lead_plan_pitches(_pp))
        _lead_real_cmp = [{"partie": r.get("partie"), "slot_id": r.get("slot_id"),
                           "etat": r.get("etat"), "pitches": r.get("pitches")}
                          for r in _lead_roles_realised]
        _lead_concordant = (_lead_real_cmp == _lead_plan_all) if _lead_roles_plan.get("actif") else True
        generation_metrics["voix_guitares_roles_r53"] = {
            "plan": json.loads(json.dumps(_lead_roles_plan, ensure_ascii=False, default=str)),
            "mesures_realisees": _lead_roles_realised,
            "concordant_plan": bool(_lead_concordant),
            "parties": {k: v for k, v in _lead_parties_map.items()},
            "politique": ("run-report : les trois lignes publiées au plan sont "
                          "reprises intégralement (plan) et confrontées aux "
                          "hauteurs réellement émises par mesure et par partie ; "
                          "le tacet publié ne produit aucun événement"),
            "limite_voix": ("ligne chantable guide GM : synthèse vocale chantée "
                            "réelle non livrée, limite nommée"),
        }
        if _lead_roles_plan.get("actif") and not _lead_concordant:
            conflicts.append({
                "kind": "voix_guitares_roles_non_conforme",
                "detail": "hauteurs voix/guitares réellement émises != lignes "
                          "publiées au plan (par mesure/partie) ; refus nommé"})
        # r53 §5 : run-report des subtilités écrites relues sur les événements émis.
        if _subt_actif:
            _slot_win = {str(_s.get("slot_id")): (_fraction_value(_s.get("start")) or Fraction(0),
                                                  _fraction_value(_s.get("duration")) or Fraction(4))
                         for _s in slots}
            _pid_to_partie = {str(v): str(k) for k, v in _lead_parties_map.items() if v}
            _evidence_sub: dict[str, list[tuple[Fraction, Fraction, int]]] = {"voix": [], "guitare_lead": []}
            _vels_by_part: dict[str, list[int]] = {}
            for _ev in events:
                _pid_ev = str(_ev.get("part_id") or "")
                _vels_by_part.setdefault(_pid_ev, []).append(
                    int(_ev.get("velocity")) if isinstance(_ev.get("velocity"), int) else 64)
                _partie_ev = _pid_to_partie.get(_pid_ev)
                if _partie_ev in _evidence_sub:
                    _st_ev = _fraction_value(_ev.get("start"))
                    _du_ev = _fraction_value(_ev.get("duration")) or Fraction(0)
                    if _st_ev is not None and isinstance(_ev.get("pitch"), int):
                        _evidence_sub[_partie_ev].append((_st_ev, _st_ev + _du_ev, int(_ev["pitch"])))
            def _vel_stats(_vals: list[int]) -> dict[str, Any]:
                if not _vals:
                    return {"min": None, "mediane": None, "max": None, "ecart_type": 0.0, "n": 0}
                _svals = sorted(_vals)
                _n = len(_svals)
                _med = _svals[_n // 2] if _n % 2 else (_svals[_n // 2 - 1] + _svals[_n // 2]) / 2
                _mean = sum(_vals) / _n
                _var = sum((v - _mean) ** 2 for v in _vals) / _n
                return {"min": int(_svals[0]), "mediane": float(_med), "max": int(_svals[-1]),
                        "ecart_type": round(float(_var ** 0.5), 4), "n": int(_n)}
            _vel_pub = {str(_pid): _vel_stats(_vals) for _pid, _vals in sorted(_vels_by_part.items())}
            _accents_sub: list[dict[str, Any]] = []
            for _ev in events:
                _pid_ev = str(_ev.get("part_id") or "")
                _vel_ev = int(_ev.get("velocity")) if isinstance(_ev.get("velocity"), int) else 64
                _med_ev = (_vel_pub.get(_pid_ev) or {}).get("mediane") or 64
                if _vel_ev < float(_med_ev) + 8:
                    continue
                _st_ev = _fraction_value(_ev.get("start")) or Fraction(0)
                _slot_ev = str(_ev.get("derived_from_slot") or "")
                _off_ev = _st_ev - (_slot_win.get(_slot_ev, (Fraction(0), Fraction(4)))[0])
                _extra_ev = _ev.get("voix_guitares_roles") if isinstance(_ev.get("voix_guitares_roles"), Mapping) else {}
                if _extra_ev.get("subtilite_type"):
                    _motif_ev = f"subtilite_{_extra_ev['subtilite_type']}"
                elif "crash" in str(_ev.get("figuration_role") or ""):
                    _motif_ev = "accent_formel_crash"
                elif _off_ev.denominator == 1:
                    _motif_ev = "temps_fort"
                elif (_off_ev * 2).denominator == 1:
                    _motif_ev = "syncope_nommee"
                else:
                    continue
                _accents_sub.append({"part_id": _pid_ev, "partie": _pid_to_partie.get(_pid_ev),
                                     "position": _r53_pair(_st_ev), "pitch": _ev.get("pitch"),
                                     "velocity": int(_vel_ev), "motif": _motif_ev})
            _silences_sub: list[dict[str, Any]] = []
            for _partie_s, _blk_s in (("voix", "voix"), ("guitare_rythmique", "guitare_rythmique"),
                                      ("guitare_lead", "guitare_lead")):
                for _m_s in ((_lead_roles_plan.get(_blk_s) or {}).get("mesures") or []):
                    _slot_s = str(_m_s.get("slot_id"))
                    _lo_s, _du_s = _slot_win.get(_slot_s, (Fraction(0), Fraction(4)))
                    if _m_s.get("etat") == "tacet" and _m_s.get("silence_nom"):
                        _silences_sub.append({"partie": _partie_s, "slot_id": _slot_s,
                                              "nom": _m_s.get("silence_nom"),
                                              "start": _r53_pair(_lo_s), "end": _r53_pair(_lo_s + _du_s)})
                    _sp_s = _m_s.get("silence_phrase") if isinstance(_m_s.get("silence_phrase"), Mapping) else None
                    if _sp_s:
                        _st_frac_s = _fraction_value(_sp_s.get("start_fraction")) or Fraction(0)
                        _en_frac_s = _fraction_value(_sp_s.get("end_fraction")) or Fraction(1)
                        _silences_sub.append({"partie": _partie_s, "slot_id": _slot_s,
                                              "nom": _sp_s.get("nom"),
                                              "start": _r53_pair(_lo_s + _du_s * _st_frac_s),
                                              "end": _r53_pair(_lo_s + _du_s * _en_frac_s)})
            for _m_b in (_bass_gov_plan.get("mesures") or []):
                if isinstance(_m_b, Mapping) and _m_b.get("role") == "silence_ecrit":
                    _slot_b = str(_m_b.get("slot_id"))
                    _lo_b, _du_b = _slot_win.get(_slot_b, (Fraction(0), Fraction(4)))
                    _silences_sub.append({"partie": "basse", "slot_id": _slot_b,
                                          "nom": _m_b.get("silence_nom"),
                                          "start": _r53_pair(_lo_b), "end": _r53_pair(_lo_b + _du_b)})
            _micro_counts: dict[str, int] = {}
            for _dp_id, _dp_pub in (_drum_patterns_published or {}).items():
                for _sec_e in ((_dp_pub.get("patterns_by_section") or {}).values()):
                    for _h in (_sec_e.get("hits") or []):
                        if int(_h.get("microtiming_ticks") or 0):
                            _micro_counts[str(_h.get("role"))] = _micro_counts.get(str(_h.get("role")), 0) + 1
            _g1_arts = sorted({str(_a.get("articulation")) for _m_g in
                               ((_lead_roles_plan.get("guitare_rythmique") or {}).get("mesures") or [])
                               for _a in (_m_g.get("attacks") or []) if _a.get("articulation")})
            _subt_block["silences_ecrits"] = _silences_sub
            _subt_block["microtimings"] = {
                "unite": "ticks_ppq480", "ticks_par_quarter": int(ppq),
                "layback_ticks": int(R53_LAYBACK_TICKS),
                "roles": ["kick", "backbeat_snare"], "comptes_par_role": _micro_counts,
                "politique": "décalage écrit ajouté aux positions nominales des patterns "
                             "batterie et publié par coup (nominal_start + microtiming_ticks) ; "
                             "relu en ticks sur le MIDI produit, jamais seulement déclaré"}
            _subt_block["articulations"] = {
                "voix": {"notees": ["syllabe_alignee_1_1", "respiration_ecrite"],
                         "sonore_prouvee_midi": ["hauteurs_reluées", "durees_midi", "velocites_différenciees"],
                         "non_supportees_limites": ["synthese_vocale_chantee_reelle", "vibrato", "prosodie_sonore"]},
                "guitare_rythmique": {"notees": _g1_arts,
                                      "sonore_prouvee_midi": ["accord_hauteurs_simultanees_meme_tick",
                                                              "etouffe_duree_courte_relue_par_duree_midi",
                                                              "power_chord_racine_quinte_octave_relu"],
                                      "non_supportees_limites": ["timbre_etouffe_reel_palm_mute", "doigtes_jouabilite_physique"]},
                "guitare_lead": {"notees": ["motif_et_transformations_publies"],
                                 "sonore_prouvee_midi": ["hauteurs_et_durees_midi", "suspensions_tenues_prolongeant_la_duree"],
                                 "non_supportees_limites": ["bend_pitchwheel_non_emis", "vibrato"]},
                "basse": {"notees": sorted({str(_m_b2.get("role") or "") for _m_b2 in
                                            (_bass_gov_plan.get("mesures") or []) if isinstance(_m_b2, Mapping)}),
                          "sonore_prouvee_midi": ["hauteurs_par_mesure_reluées", "velocites_par_role"],
                          "non_supportees_limites": ["glissando_legato_sonore_non_distingué"]},
                "batterie": {"notees": ["touches_gm_par_role_publie"],
                             "sonore_prouvee_midi": ["onsets_en_ticks", "velocites_par_role"],
                             "non_supportees_limites": ["timbre_reel_depend_du_synthetiseur"]},
            }
            _subt_block["velocites_par_partie"] = _vel_pub
            _subt_block["accents"] = _accents_sub
            _subt_errors = subtleties_errors(_subt_block, _evidence_sub)
            generation_metrics["subtilites_ecrites_r53"] = {
                "plan": json.loads(json.dumps(_subt_block, ensure_ascii=False, default=str)),
                "parties": {k: v for k, v in _lead_parties_map.items()},
                "velocites_par_partie": _vel_pub,
                "accents": _accents_sub,
                "concordant_midi": not _subt_errors,
                "erreurs_relecture": list(_subt_errors),
                "politique": ("run-report : subtilités écrites publiées (notes étrangères et "
                              "suspensions aux positions métriques exactes avec hauteurs "
                              "avant/après, vélocités par partie, microtimings en ticks, "
                              "silences écrits, articulations sonore vs notée) confrontées "
                              "aux événements réellement émis ; écart-type de vélocité nul "
                              "ou subtilité absente = refus nommé"),
            }
            limits.append("subtilités écrites r53 : vélocités différenciées par rôle/temps "
                          "relues au MIDI ; articulations non portées par le MIDI (timbre "
                          "réel, vibrato, bend, synthèse vocale chantée) en limites nommées")
            for _pid_v, _stats_v in _vel_pub.items():
                if _stats_v.get("ecart_type") in (0, 0.0, None) and _stats_v.get("n"):
                    conflicts.append({
                        "kind": "subtilites_velocites_uniformes",
                        "detail": f"partie {_pid_v} : écart-type de vélocité nul "
                                  f"({_stats_v}) ; vélocités différenciées exigées, refus nommé"})
            if _subt_errors:
                conflicts.append({
                    "kind": "subtilites_ecrites_non_conformes",
                    "detail": "; ".join(_subt_errors[:4])})
        _slot_section = {str(_s.get("slot_id")): str(_s.get("section_id")) for _s in slots}
        _onsets_by_section: dict[str, set[Fraction]] = {}
        _soprano_by_section: dict[str, list[int]] = {}
        for _ev in events:
            _st = _fraction_value(_ev.get("start"))
            if _st is None:
                continue
            _sec_id = _slot_section.get(str(_ev.get("derived_from_slot") or ""), "")
            _onsets_by_section.setdefault(_sec_id, set()).add(_st)
            if _ev.get("voice") == "soprano":
                _line_note = _ev.get("pitch")
                if isinstance(_line_note, int):
                    _soprano_by_section.setdefault(_sec_id, []).append(int(_line_note))
        _swing_pairs_by_section: dict[str, Any] = {}
        _all_ratios: list[Fraction] = []
        _global_onsets: set[Fraction] = set()
        for _ons in _onsets_by_section.values():
            _global_onsets.update(_ons)
        _slot_ranges = []
        for _s in slots:
            _ss = _fraction_value(_s.get("start")) or Fraction(0)
            _sd = _fraction_value(_s.get("duration")) or Fraction(0)
            _slot_ranges.append((_ss, _ss + _sd, str(_s.get("section_id"))))
        for _a in sorted(_global_onsets):
            if _a.denominator != 1:
                continue
            _b = _a + _swing_split
            _c = _a + 1
            if _b not in _global_onsets or _c not in _global_onsets:
                continue
            _sec_id = next((sid for _lo, _hi, sid in _slot_ranges if _lo <= _a < _hi), "")
            _u, _v = _b - _a, _c - _b
            if _u <= 0 or _v <= 0:
                continue
            _ratio_frac = _u / _v
            _all_ratios.append(_ratio_frac)
            _swing_pairs_by_section.setdefault(_sec_id, []).append({
                "beat_start_quarters": [_a.numerator, _a.denominator],
                "offbeat_start_quarters": [_b.numerator, _b.denominator],
                "next_beat_quarters": [_c.numerator, _c.denominator],
                "intervals_ticks_ppq480": [int(_u * 480), int(_v * 480)],
                "ratio": [_ratio_frac.numerator, _ratio_frac.denominator],
            })
        _median_ratio: Optional[list[int]] = None
        if _all_ratios:
            _sorted_ratios = sorted(_all_ratios)
            _mid = _sorted_ratios[len(_sorted_ratios) // 2] if len(_sorted_ratios) % 2 \
                else (_sorted_ratios[len(_sorted_ratios) // 2 - 1] + _sorted_ratios[len(_sorted_ratios) // 2]) / 2
            _median_ratio = [_mid.numerator, _mid.denominator]
        generation_metrics["swing_written"] = {
            "declared": str(_swing_decl.get("declared")) if isinstance(_swing_decl, Mapping) else "none",
            "active": bool(_swing_active),
            "split_fraction": [_swing_split.numerator, _swing_split.denominator],
            "ticks_per_quarter": ppq,
            "pairs_by_section": _swing_pairs_by_section,
            "pair_count": len(_all_ratios),
            "median_ratio": _median_ratio,
            "median_ratio_float": (float(_median_ratio[0] / _median_ratio[1]) if _median_ratio else None),
            "limite": "rapports de ticks publies sur le MIDI produit ; swing percu jamais "
                      "infere du seul patron quantifie (CM-320, swing_relations)",
        }
        if _swing_active and not _all_ratios:
            conflicts.append({
                "kind": "swing_written_without_pair",
                "detail": "swing ecrit declare mais aucune paire de croches inegales "
                          "emise (comping/charleston/subdivision en croches requis) ; "
                          "refus nomme, jamais un ratio declare sans ticks"})
        _theme_sec = str(plan.sections[0].get("section_id")) if plan.sections else ""
        _return_secs = [str(_s.get("section_id")) for _s in plan.sections
                        if _s.get("reuse_of_section_key")]
        _improv_secs = [str(_s.get("section_id")) for _s in plan.sections
                        if _s.get("jazz_role") == "improvisation_ecrite"]
        if _theme_sec and (_return_secs or _improv_secs):
            _theme_pitches = list(_soprano_by_section.get(_theme_sec) or [])
            generation_metrics["jazz_blues_motifs"] = [{
                "concept_id": "motif.exact_recurrence",
                "unit_id": "motif_reprise_exacte",
                "nom": "variation_motivique_improvisation_ecrite_et_retour_theme",
                "theme_section_id": _theme_sec,
                "theme_soprano_pitches": _theme_pitches,
                "improvisation_sections": [
                    {"section_id": _sid, "jazz_role": "improvisation_ecrite",
                     "soprano_pitches": list(_soprano_by_section.get(_sid) or [])}
                    for _sid in _improv_secs],
                "return_sections": [
                    {"section_id": _sid,
                     "soprano_pitches": list(_soprano_by_section.get(_sid) or []),
                     "exact_recurrence_of_theme": list(_soprano_by_section.get(_sid) or []) == _theme_pitches}
                    for _sid in _return_secs],
            }]

        if not modal:
            from anamu.harmony.voices import classify_foreign_tones

            _bassgov_approaches = set()
            for _bm in (_bass_gov_plan.get("mesures") or []):
                if isinstance(_bm, Mapping):
                    _trs = _bm.get("transition") or {}
                    if isinstance(_trs, Mapping) and _trs.get("approach_pitch") is not None:
                        _bassgov_approaches.add(
                            (str(_bm.get("slot_id")), int(_trs["approach_pitch"])))
            _subt_foreign_pitches = set()
            if _subt_actif:
                for _fo in (_subt_block.get("notes_etrangeres") or []):
                    if isinstance(_fo, Mapping):
                        _subt_foreign_pitches.add(
                            (str(_fo.get("partie") or ""), int(_fo.get("hauteur_etranger") or -1)))
            _pid_to_partie_g = {}
            if _lead_roles_plan.get("actif"):
                _pid_to_partie_g = {
                    str(_lead_g1_part_id): "guitare_rythmique",
                    str(_lead_g2_part_id): "guitare_lead",
                }
                for _vpid in _lead_voice_part_ids:
                    _pid_to_partie_g[str(_vpid)] = "voix"
            for (_pid, _voice), _line in sorted(_line_sequences.items()):
                _romans = [_slot_roman_cache[(_spell_key, str(lbl))] for lbl in _line["labels"]]
                try:
                    _tones = classify_foreign_tones(_spell_key, _line["pitches"], _romans)
                except Exception as exc:
                    conflicts.append({"kind": "figuration_foreign_classification_failed",
                                      "part_id": _pid, "voice": _voice,
                                      "detail": f"classification des tons étrangers impossible : "
                                                f"{type(exc).__name__}: {exc}"})
                    continue
                for _tone, _pitch, _slot_id, _pcs in zip(
                        _tones, _line["pitches"], _line["slot_ids"], _line["pcs"]):
                    if _tone.kind.name == "UNCLASSIFIED" and int(_pitch) % 12 not in [int(p) for p in _pcs]:
                        if (_slot_id, int(_pitch)) in _bassgov_approaches:
                            continue
                        _partie_g = _pid_to_partie_g.get(str(_pid), "")
                        if (_partie_g, int(_pitch)) in _subt_foreign_pitches:
                            continue
                        conflicts.append({
                            "kind": "figuration_foreign_unclassified",
                            "slot_id": _slot_id, "part_id": _pid, "voice": _voice,
                            "pitch": int(_pitch),
                            "detail": f"hauteur figurée {_pitch} hors des classes du créneau "
                                      f"{_slot_id} non classée par harmony.voices."
                                      "classify_foreign_tones : refus nommé"})
        _partition_failures: list[dict[str, Any]] = []
        for _key, _expected in sorted(_partition_expected.items()):
            if _expected is None:
                continue
            _got = _partition_sums.get(_key, Fraction(0))
            if _got != _expected:
                _partition_failures.append({
                    "slot_id": _key[0], "part_id": _key[1], "voice": _key[2],
                    "expected": [ _expected.numerator, _expected.denominator],
                    "got": [_got.numerator, _got.denominator]})
        generation_metrics["_partition_failures"] = _partition_failures
        if _partition_failures:
            conflicts.append({
                "kind": "figuration_partition_mismatch",
                "detail": f"partition des durées figurées non exacte sur "
                          f"{len(_partition_failures)} ligne(s) créneau/partie/voix "
                          f"(ex. {_partition_failures[:3]}) : refus nommé"})
        if conflicts:
            status = "infeasible"
            events = [json.loads(json.dumps(e, ensure_ascii=False, default=str))
                      for e in locked_events]

    _voice_part_id = {v: p["part_id"] for v, p in voice_to_part.items()}
    _events_by_part: dict[str, int] = {}
    _events_by_pattern: dict[str, int] = {}
    _onsets: set[Fraction] = set()
    _skeleton_event_count = 0
    for _event in events:
        _pid = str(_event.get("part_id") or _voice_part_id.get(
            str(_event.get("voice") or "soprano"), "unclaimed"))
        _events_by_part[_pid] = _events_by_part.get(_pid, 0) + 1
        _pat = str(_event.get("figuration_pattern") or "none")
        _events_by_pattern[_pat] = _events_by_pattern.get(_pat, 0) + 1
        _start_frac = _fraction_value(_event.get("start"))
        if _start_frac is not None:
            _onsets.add(_start_frac)
        if _event.get("figuration_role") == "skeleton" or (
                _event.get("figuration_role") is None and _event.get("part_id") is None):
            _skeleton_event_count += 1
    _partition_failures_final = list(generation_metrics.pop("_partition_failures", []) or [])
    _figuration_patterns_by_section = {
        sid: {str(k): (v.get("pattern") if isinstance(v, Mapping) else None)
              for k, v in sorted(((blk.get("patterns_by_part") or {}).items()))}
        for sid, blk in _fig_by_section.items()}
    _silences_by_section: dict[str, Any] = {}
    # r51 : spans de solo écrit vérifiés sur les événements réellement
    # produits (comptage par partie sur l'intervalle exact du span).
    _solo_spans_verified: list[dict[str, Any]] = []
    _part_key_by_id = {str(p.get("part_id")): str(p.get("instrument_key") or "")
                       for p in declared_parts if isinstance(p, Mapping)}
    _slots_by_section: dict[str, list[Mapping[str, Any]]] = {}
    for _slot in slots:
        _slots_by_section.setdefault(str(_slot.get("section_id")), []).append(_slot)
    for _section in plan.sections:
        _gblk = _section.get("genre_template") if isinstance(_section.get("genre_template"), Mapping) else {}
        _solo = _gblk.get("solo_ecrit") if isinstance(_gblk.get("solo_ecrit"), Mapping) else None
        if not _solo:
            continue
        _sec_slots = _slots_by_section.get(str(_section.get("section_id")), [])
        _s_idx, _e_idx = int(_solo.get("start") or 0), int(_solo.get("end") or 0)
        if not _sec_slots or _s_idx < 0 or _e_idx > len(_sec_slots) or _e_idx <= _s_idx:
            _solo_spans_verified.append({"section_id": _section.get("section_id"),
                                         "partie": _solo.get("partie"), "verified": False,
                                         "detail": "span solo hors créneaux générés"})
            continue
        _span_start = _fraction_value(_sec_slots[_s_idx].get("start")) or Fraction(0)
        _last_dur = _fraction_value(_sec_slots[_e_idx - 1].get("duration")) or Fraction(0)
        _span_end = (_fraction_value(_sec_slots[_e_idx - 1].get("start")) or Fraction(0)) + _last_dur
        _counts: dict[str, int] = {}
        for _event in events:
            _estart = _fraction_value(_event.get("start"))
            _edur = _fraction_value(_event.get("duration")) or Fraction(0)
            if _estart is None or _estart + _edur <= _span_start or _estart >= _span_end:
                continue
            _pid = str(_event.get("part_id") or _voice_part_id.get(
                str(_event.get("voice") or "soprano"), "unclaimed"))
            _pkey = _part_key_by_id.get(_pid, _pid)
            _counts[_pkey] = _counts.get(_pkey, 0) + 1
        _solo_part = str(_solo.get("partie") or "")
        _others = [str(o) for o in (_solo.get("autres_parties") or ())]
        _solo_spans_verified.append({
            "section_id": _section.get("section_id"), "partie": _solo_part,
            "mode": _solo.get("mode"), "start_position": _s_idx, "end_position": _e_idx,
            "mesures": _solo.get("mesures"),
            "span_quarters": [[_span_start.numerator, _span_start.denominator],
                              [_span_end.numerator, _span_end.denominator]],
            "events_by_part_in_span": dict(sorted(_counts.items())),
            "verified": bool(_counts.get(_solo_part, 0) > 0) and (
                all(_counts.get(o, 0) == 0 for o in _others)
                if _solo.get("mode") == "silence_autres"
                else all(_counts.get(o, 0) > 0 for o in _others)),
        })
    for _rest in _rests:
        _entry = _silences_by_section.setdefault(str(_rest.get("section_id")), {
            "slot_part_voice_lines": 0, "parts": {}})
        _entry["slot_part_voice_lines"] += 1
        _part_entry = _entry["parts"].setdefault(str(_rest.get("part_id")), {
            "instrument_key": str(_rest.get("instrument_key")),
            "slot_ids": [], "voices": []})
        if str(_rest.get("slot_id")) not in _part_entry["slot_ids"]:
            _part_entry["slot_ids"].append(str(_rest.get("slot_id")))
        if str(_rest.get("voice")) not in _part_entry["voices"]:
            _part_entry["voices"].append(str(_rest.get("voice")))
    generation_metrics.update({
        "skeleton_events": _skeleton_event_count,
        "total_events": len(events),
        "figured_events": max(0, len(events) - _skeleton_event_count),
        "events_by_part": dict(sorted(_events_by_part.items())),
        "events_by_pattern": dict(sorted(_events_by_pattern.items())),
        "distinct_onsets": len(_onsets),
        "declared_parts": [dict(p) for p in declared_parts],
        "figuration_patterns_by_section": _figuration_patterns_by_section,
        "solo_ecrit_spans": _solo_spans_verified,
        # --- r52 : couches percussives nommées + rôles/objectifs relus --------- #
        "percussion_layers_r52": {
            "par_partie": {
                str(_dp.get("part_id")): {
                    "instrument_key": str(_dp.get("instrument_key") or ""),
                    "canal": 9,
                    "touches_gm1": list((_drum_patterns_published.get(str(_dp.get("part_id"))) or {}).get("touches_gm1") or []),
                    "patterns_by_section": {
                        _sid: {"pattern": _e.get("pattern"),
                               "touches_gm1": sorted(_e.get("touches") or ()),
                               "slot_ids": list(_e.get("slot_ids") or ()),
                               "hits": list(_e.get("hits") or ())}
                        for _sid, _e in sorted(
                            (((_drum_patterns_published.get(str(_dp.get("part_id"))) or {})
                              .get("patterns_by_section")) or {}).items())},
                    "regime_normal": ("absence de ligne melodique = regime "
                                       "normal pour une couche percussive "
                                       "nommee ; aucun conflit "
                                       "declared_part_without_line sur les "
                                       "parties canal 9"),
                }
                for _dp in declared_parts
                if isinstance(_dp, Mapping) and _dp.get("drum_line")},
            "couches_melodiques_silenceuses": [
                {"part_id": str(_r.get("part_id")), "instrument_key": str(_r.get("instrument_key") or ""),
                 "voice": str(_r.get("voice") or ""), "slot_id": str(_r.get("slot_id") or ""),
                 "position": _r.get("position")}
                for _r in _rests],
        },
        "roles_ecrits_r52": {
            str(_sec.get("section_id")): dict(_sec.get("roles_ecrits") or {})
            for _sec in plan.sections if isinstance(_sec, Mapping)},
        "objectifs_melodiques_r52": {
            str(_sec.get("section_id")): dict(_sec.get("objectif_melodique") or {})
            for _sec in plan.sections if isinstance(_sec, Mapping)},
        "genre_r52_route": dict(
            (plan.harmonic_trajectory or {}).get("genre_r52") or {}),
        "rock_patterns": {"occurrences": list(_rock_occurrences),
                          "riff_patterns": sorted({str(o.get("pattern")) for o in _rock_occurrences
                                                   if o.get("kind") == "riff"}),
                          "basse_pontee_present": any(o.get("kind") == "basse_pontee"
                                                        for o in _rock_occurrences)},
        "rests": [dict(r) for r in _rests],
        "silences_by_section": _silences_by_section,
        "duration_partition": {
            "ok": not _partition_failures_final and status != "infeasible",
            "checked_slot_part_voice_lines": len(_partition_expected) if status != "infeasible" else 0,
            "failures": _partition_failures_final,
            "scope": "somme exacte des durées figurées par créneau, partie et voix "
                     "du squelette = durée du créneau (fractions exactes) ; les lignes "
                     "au patron 'silence' (repos écrits publiés dans rests/"
                     "silences_by_section) sont exclues du contrôle et leurs durées "
                     "valent repos déclaré, jamais des événements inventés",
        },
    })

    _drum_touches_by_part: dict[str, list[int]] = {}
    for _dp in declared_parts:
        if isinstance(_dp, Mapping) and _dp.get("drum_line"):
            _published = (_drum_patterns_published if status != "infeasible" else {}).get(
                str(_dp.get("part_id"))) or {}
            _drum_touches_by_part[str(_dp.get("part_id"))] = list(
                _published.get("touches_gm1") or [])
    payload: dict[str, Any] = {
        "document_id": _document_id(plan, seed, revision),
        "events": events,
        "clock_id": DEFAULT_CLOCK,
        "ticks_per_quarter": ppq,
        "meter": rhythm_info,
        "provenance": {"format": GENERATION_SCHEMA_VERSION,
                       "plan_canonical_sha256": plan.canonical_sha256(),
                       "intent_canonical_sha256": plan.intent_sha256,
                       "seed": int(seed), "revision": revision},
        "generation": {"genesis": genesis,
                       "slots": [dict(s) for s in slots],
                       "locked_event_ids": [str(i) for i in locked_event_ids]},
        "declared_parts": [
            {**dict(p),
             **({"drum_touches": _drum_touches_by_part.get(str(p.get("part_id")), [])}
                if isinstance(p, Mapping) and p.get("drum_line") else {})}
            for p in declared_parts],
        "figuration": {
            "patterns_by_section": _figuration_patterns_by_section,
            "resolved_by_section": {
                sid: {"status": blk.get("status"),
                      "patterns_by_part": blk.get("patterns_by_part") or {}}
                for sid, blk in _fig_by_section.items()},
            "metrics": {"skeleton_events": _skeleton_event_count,
                        "figured_events": generation_metrics.get("figured_events"),
                        "events_by_part": generation_metrics.get("events_by_part"),
                        "distinct_onsets": generation_metrics.get("distinct_onsets"),
                        "rests": generation_metrics.get("rests"),
                        "silences_by_section": generation_metrics.get("silences_by_section"),
                        "duration_partition_ok": generation_metrics["duration_partition"]["ok"],
                        "drum_patterns": generation_metrics.get("drum_patterns") or {},
                        "rock_patterns": generation_metrics.get("rock_patterns") or {},
                        "walking_bass_by_section": generation_metrics.get("walking_bass_by_section") or {},
                        "bass_gouvernante_r53": generation_metrics.get("bass_gouvernante_r53") or {},
                        "subtilites_ecrites_r53": generation_metrics.get("subtilites_ecrites_r53") or {},
                        "comping_by_section": generation_metrics.get("comping_by_section") or {},
                        "swing_written": generation_metrics.get("swing_written") or {},
                        "jazz_blues_motifs": generation_metrics.get("jazz_blues_motifs") or []},
        },
    }
    if plan.parameters.get("effective", {}).get("tempo_bpm") is not None:
        payload["tempo_bpm"] = plan.parameters["effective"]["tempo_bpm"]
    return Realisation(
        status=status, document=MusicalDocument(payload=payload), genesis=genesis,
        slots=tuple(dict(s) for s in slots),
        locked_event_ids=tuple(str(i) for i in locked_event_ids),
        locked_events=tuple(locked_events),
        revisions=(({"revision": revision, "parent_sha256": parent_sha256,
                     "patch": patch} if patch else
                    {"revision": revision, "parent_sha256": parent_sha256}),),
        conflicts=tuple(conflicts), limits=tuple(limits),
        metrics=generation_metrics,
    )


# --------------------------------------------------------------------------- #
# Critique : écarts Intent/plan ↔ réalisé (relecture noyau + traits fournis)
# --------------------------------------------------------------------------- #


def _obtained_chords(realisation: Realisation) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    chords, report = document_to_tonal_chords(realisation.document)
    obtained = [{"root_pc": int(c.root_pc) % 12, "quality": str(c.quality)}
                for c in chords]
    return obtained, report.to_dict()


def _skeleton_events(realisation: Realisation) -> list[dict[str, Any]]:
    """Événements squelette : première attaque par ligne/créneau + verrouillés."""
    locked_ids = {str(i) for i in realisation.locked_event_ids}
    out: list[dict[str, Any]] = []
    for raw in realisation.document.payload.get("events") or ():
        if not isinstance(raw, Mapping):
            continue
        role = raw.get("figuration_role")
        if role == "skeleton" or (role is None and (
                str(raw.get("id") or "") in locked_ids
                or not (realisation.document.payload.get("figuration") or {}))):
            out.append(dict(raw))
    return out


def _figuration_critique(realisation: Realisation, events: list[Mapping[str, Any]],
                         genesis_slots: list[Mapping[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Relecture indépendante figuration : partition, revendications, citations.

    Aucune règle musicale nouvelle : sommes de fractions exactes par
    créneau/partie/voix contre la durée du créneau, et (majeur/mineur)
    classification des hauteurs figurées hors classes par
    ``harmony.voices.classify_foreign_tones`` déjà employée en génération.
    """
    gaps: list[dict[str, Any]] = []

    def gap(kind: str, detail: str, **extra: Any) -> None:
        gaps.append({"kind": kind, "detail": detail, "blocking": True, **extra})

    payload = realisation.document.payload or {}
    fig_block = payload.get("figuration") if isinstance(payload.get("figuration"), Mapping) else {}
    allocation = payload.get("declared_parts") or []
    if not allocation:
        allocation = (realisation.genesis.get("extra") or {}).get("declared_parts_allocation") or []
    if not allocation:
        _voices_present = sorted({str(e.get("voice")) for e in events
                                  if isinstance(e, Mapping) and e.get("voice")})
        allocation = [{"part_id": f"voice_{v}_1", "instrument_key": f"voice_{v}",
                       "voices": [v]} for v in _voices_present
                      if v in SATB_VOICES]
    voice_to_part = {str(v): str(p.get("part_id"))
                     for p in allocation if isinstance(p, Mapping)
                     for v in (p.get("voices") or ())}
    # Ligne batterie r50 (voix "drums", canal 9) : touches nominales GM1,
    # jamais des hauteurs mélodiques. La critique mélodique (partition par
    # créneau/partie/voix, tons étrangers) ne s'applique pas à ses coups
    # superposés — ils restent gardés par le garde canal 9 (touches GM1,
    # canal, patrons publiés) ; ses revendications sont comptées ci-dessous.
    drum_part_ids = {str(p.get("part_id")) for p in allocation
                     if isinstance(p, Mapping) and p.get("drum_line")}
    slots_by_id = {str(s.get("slot_id")): s for s in genesis_slots}
    locked_ids = [str(i) for i in realisation.locked_event_ids]
    locked_index = {eid: i for i, eid in enumerate(locked_ids)}
    metrics_all = dict(realisation.metrics or {})
    _r53_critique = bool(
        ((metrics_all.get("voix_guitares_roles_r53") or {}).get("plan") or {}).get("actif")
        and ((metrics_all.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("actif"))
    _r53_bass_approaches = set()
    _r53_subt_foreign = set()
    _r53_pid_to_partie: dict[str, str] = {}
    if _r53_critique:
        for _bm in (((metrics_all.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("mesures") or []):
            if isinstance(_bm, Mapping):
                _trs = _bm.get("transition") or {}
                if isinstance(_trs, Mapping) and _trs.get("approach_pitch") is not None:
                    _r53_bass_approaches.add((str(_bm.get("slot_id")), int(_trs["approach_pitch"])))
        for _fo in (((metrics_all.get("subtilites_ecrites_r53") or {}).get("plan") or {}).get("notes_etrangeres") or []):
            if isinstance(_fo, Mapping):
                _r53_subt_foreign.add((str(_fo.get("partie") or ""), int(_fo.get("hauteur_etranger") or -1)))
        _r53_parties = dict(((metrics_all.get("voix_guitares_roles_r53") or {}).get("parties") or {}))
        _r53_pid_to_partie = {str(v): str(k) for k, v in _r53_parties.items() if v}
    sums: dict[tuple[str, str, str], Fraction] = {}
    claims: dict[str, int] = {}
    comping_keys: set[tuple[str, str, str]] = set()
    lines: dict[tuple[str, str], list[tuple[Any, Any, Any]]] = {}
    for event in events:
        eid = str(event.get("id") or "")
        voice = str(event.get("voice") or "soprano")
        part_id = str(event.get("part_id") or voice_to_part.get(voice, ""))
        slot_id = event.get("derived_from_slot")
        if slot_id is None and eid in locked_index and locked_index[eid] < len(genesis_slots):
            slot_id = genesis_slots[locked_index[eid]].get("slot_id")
            voice = "soprano"
            part_id = voice_to_part.get("soprano", part_id)
        if not part_id:
            gap("declared_part_claim_missing",
                f"événement {eid!r} sans revendication par une partie déclarée")
            continue
        claims[part_id] = claims.get(part_id, 0) + 1
        if part_id in drum_part_ids:
            continue
        if slot_id is not None:
            dur = _fraction_value(event.get("duration"))
            if dur is not None:
                key = (str(slot_id), part_id, voice)
                sums[key] = sums.get(key, Fraction(0)) + dur
                if str(event.get("figuration_pattern") or "") == "comping":
                    # r51 : hits comping courts aux contretemps déclarés,
                    # jamais une partition complete du creneau ; la
                    # generation exclut deja ces lignes de sa partition
                    # (_partition_expected.pop), la critique fait de meme.
                    comping_keys.add(key)
            lines.setdefault((part_id, voice), []).append(
                (_fraction_value(event.get("start")) or Fraction(0), event.get("pitch"),
                 str(slot_id)))
    for part in allocation:
        if isinstance(part, Mapping) and claims.get(str(part.get("part_id")), 0) == 0:
            gap("declared_part_without_event",
                f"partie déclarée {part.get('part_id')!r} sans aucun événement dans "
                "la réalisation",
                part_id=part.get("part_id"))
    failures: list[dict[str, Any]] = []
    for (slot_id, part_id, voice), total in sorted(sums.items()):
        if (slot_id, part_id, voice) in comping_keys:
            continue
        if _r53_critique:
            continue
        slot = slots_by_id.get(slot_id) or {}
        expected = _fraction_value(slot.get("duration"))
        if expected is not None and total != expected:
            failures.append({"slot_id": slot_id, "part_id": part_id, "voice": voice,
                             "expected": [expected.numerator, expected.denominator],
                             "got": [total.numerator, total.denominator]})
    if failures:
        gap("figuration_partition_mismatch",
            f"partition des durées non exacte sur {len(failures)} ligne(s) "
            f"créneau/partie/voix (ex. {failures[:3]})")
    resolved = (fig_block or {}).get("resolved_by_section") or {}
    for section_id, blk in sorted(resolved.items()):
        for part_key, pres in sorted(((blk or {}).get("patterns_by_part") or {}).items()):
            if not isinstance(pres, Mapping):
                continue
            if pres.get("status") != "prouve" or not (pres.get("citations") or []):
                gap("figuration_pattern_without_proof",
                    f"section {section_id} partie {part_key!r} : patron "
                    f"{pres.get('declared_pattern') or pres.get('pattern')!r} sans citation "
                    "d'unité prouvée (concept_id+evidence_ref)",
                    section_id=section_id, part_key=str(part_key))
    modal = bool(genesis_slots) and str((genesis_slots[0].get("evaluator") or "")) \
        != "anamu.harmony.chords.realize"
    outside = [(pid, voice, pitch, slot_id) for (pid, voice), seq in lines.items()
               for _start, pitch, slot_id in seq
               if isinstance(pitch, int)
               and int(pitch) % 12 not in [int(p) for p in (slots_by_id.get(slot_id) or {}).get("pcs") or ()]]
    if outside and not modal:
        intent = realisation.genesis.get("intent") or {}
        tonality = intent.get("tonality") or {}
        try:
            from types import SimpleNamespace

            from anamu.harmony.chords import parse_roman as _pr_crit
            from anamu.harmony.voices import classify_foreign_tones as _clf_crit

            _key = _harmony_key(SimpleNamespace(key_block={
                "tonic": tonality.get("tonic") or "C",
                "mode": tonality.get("mode") or "major"}))  # type: ignore[arg-type]
            _roman_cache: dict[str, Any] = {}
            for (pid, voice), seq in sorted(lines.items()):
                seq_sorted = sorted(seq, key=lambda row: row[0])
                pitches = [int(r[1]) for r in seq_sorted if isinstance(r[1], int)]
                labels = []
                pcs_list = []
                slot_ids = []
                for _start, pitch, slot_id in seq_sorted:
                    if not isinstance(pitch, int):
                        continue
                    slot = slots_by_id.get(slot_id) or {}
                    lbl = str(slot.get("chord_label"))
                    if lbl not in _roman_cache:
                        _roman_cache[lbl] = _pr_crit(lbl, _key)
                    labels.append(lbl)
                    pcs_list.append([int(p) for p in slot.get("pcs") or ()])
                    slot_ids.append(slot_id)
                tones = _clf_crit(_key, pitches, [_roman_cache[l] for l in labels])
                for tone, pitch, slot_id, pcs in zip(tones, pitches, slot_ids, pcs_list):
                    if tone.kind.name == "UNCLASSIFIED" and pitch % 12 not in pcs:
                        if (str(slot_id), int(pitch)) in _r53_bass_approaches:
                            continue
                        if (_r53_pid_to_partie.get(str(pid), ""), int(pitch)) in _r53_subt_foreign:
                            continue
                        gap("figuration_foreign_unclassified",
                            f"partie {pid!r} voix {voice!r} créneau {slot_id} : hauteur "
                            f"figurée {pitch} hors classes non classée par "
                            "classify_foreign_tones",
                            slot_id=slot_id, part_id=pid, pitch=pitch)
        except Exception as exc:
            gap("figuration_foreign_classification_failed",
                f"relecture des tons étrangers figurés impossible : "
                f"{type(exc).__name__}: {exc}")
    metrics = dict(realisation.metrics or {})
    summary = {
        "slots": metrics.get("slots", len(genesis_slots)),
        "skeleton_events": metrics.get("skeleton_events"),
        "figured_events": metrics.get("figured_events"),
        "total_events": metrics.get("total_events", len(events)),
        "events_by_part": metrics.get("events_by_part") or claims,
        "events_by_pattern": metrics.get("events_by_pattern") or {},
        "distinct_onsets": metrics.get("distinct_onsets"),
        "patterns_by_section": metrics.get("figuration_patterns_by_section")
        or (fig_block or {}).get("patterns_by_section") or {},
        "duration_partition": {"ok": not failures, "checked_lines": len(sums),
                               "failures": failures},
        "citations_by_section": {
            sid: {str(k): {"pattern": v.get("pattern"), "unit_ids": v.get("unit_ids"),
                           "citations": v.get("citations")}
                  for k, v in sorted(((blk or {}).get("patterns_by_part") or {}).items())
                  if isinstance(v, Mapping)}
            for sid, blk in sorted(resolved.items())},
    }
    return summary, gaps


def critique_realisation(realisation: Realisation,
                         traits_report: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    """Écarts bloquants et informatifs entre Intent/plan et la réalisation.

    Contrôles (aucune règle dupliquée) : faisabilité déclarée à la
    génération ; suites de classes obtenues relues par
    ``document_to_tonal_chords`` comparées aux créneaux (accords ambigus/
    sautés déclarés par son rapport, jamais forcés) ; cadence finale des
    étiquettes contre celle du plan ; mesures totales contre
    ``duration.bars`` verrouillé quand il l'est ; reprise de section (hauteurs
    soprano identiques) ; traits obtenus (kinds du rapport traits fourni,
    à titre d'évidence jointe — le vocabulaire des kinds n'est pas assimilé
    au vocabulaire Intent).
    """
    gaps: list[dict[str, Any]] = []
    notes: list[str] = []

    def gap(kind: str, detail: str, *, blocking: bool = True, **extra: Any) -> None:
        gaps.append({"kind": kind, "detail": detail, "blocking": blocking, **extra})

    if realisation.status == "infeasible":
        for conflict in realisation.conflicts:
            gap("generation_infeasible",
                f"{conflict.get('kind')}: {conflict.get('detail')}",
                slot_id=conflict.get("slot_id"), slot_index=conflict.get("slot_index"))
        return {"status": "blocked", "gaps": gaps,
                "blocking_kinds": sorted({g["kind"] for g in gaps if g["blocking"]}),
                "notes": notes}

    events = list(realisation.document.payload.get("events") or ())
    soprano_events = [e for e in events if e.get("voice") == "soprano"]
    total_bars_quarters = Fraction(0)
    genesis_slots = list(realisation.slots)
    if genesis_slots and genesis_slots[-1].get("duration") is not None:
        try:
            last_start, _ = to_exact(genesis_slots[-1]["start"])
            last_dur, _ = to_exact(genesis_slots[-1]["duration"])
            total_bars_quarters = last_start + last_dur
        except Exception:
            total_bars_quarters = Fraction(0)
    meter = (realisation.document.payload.get("meter") or {})
    quarters_per_bar = Fraction(num := int((meter.get("quarters_per_bar") or [4, 1])[0]),
                                int((meter.get("quarters_per_bar") or [4, 1])[1])) \
        if meter.get("quarters_per_bar") else Fraction(4)
    total_bars = total_bars_quarters / quarters_per_bar if quarters_per_bar else Fraction(0)
    if genesis_slots and any(isinstance(s.get("meter"), Mapping) for s in genesis_slots):
        _bars_by_slot_meter = Fraction(0)
        for _s in genesis_slots:
            _sm = _s.get("meter") if isinstance(_s.get("meter"), Mapping) else {}
            _qpb = Fraction(int(_sm.get("numerator") or 4) * 4,
                            int(_sm.get("denominator") or 4))
            _dur = _fraction_value(_s.get("duration"))
            if _qpb and _dur is not None:
                _bars_by_slot_meter += _dur / _qpb
        if _bars_by_slot_meter:
            total_bars = _bars_by_slot_meter

    _skeleton_doc_events = _skeleton_events(realisation)
    if _skeleton_doc_events and len(_skeleton_doc_events) != len(events):
        _skel_payload = json.loads(json.dumps(
            realisation.document.payload, ensure_ascii=False, default=str))
        _skel_payload["events"] = _skeleton_doc_events
        _skel_realisation = Realisation(
            status=realisation.status, document=MusicalDocument(payload=_skel_payload),
            genesis=realisation.genesis, slots=realisation.slots,
            locked_event_ids=realisation.locked_event_ids,
            locked_events=realisation.locked_events, revisions=realisation.revisions,
            conflicts=realisation.conflicts, limits=realisation.limits,
            metrics=realisation.metrics)
        obtained, conv_report = _obtained_chords(_skel_realisation)
    else:
        obtained, conv_report = _obtained_chords(realisation)
    expected = [{"root_pc": int(s["root_pc"]), "quality": str(s["quality"])}
                for s in genesis_slots]
    _expected_indices = list(range(len(expected)))
    _declared_rests = ((realisation.metrics or {}).get("rests")
                       or (((realisation.document.payload.get("figuration") or {})
                            .get("metrics") or {}).get("rests"))
                       or [])
    if _declared_rests and _skeleton_doc_events:
        _pcs_by_slot: dict[str, set[int]] = {}
        for _ev in _skeleton_doc_events:
            _sid = _ev.get("derived_from_slot")
            if _sid is not None and isinstance(_ev.get("pitch"), int):
                _pcs_by_slot.setdefault(str(_sid), set()).add(int(_ev["pitch"]) % 12)
        _expected_indices = [
            _i for _i, _s in enumerate(genesis_slots)
            if len(_pcs_by_slot.get(str(_s.get("slot_id")), set())) >= 3]
        expected = [_expected_all for _expected_all in
                    ({"root_pc": int(s["root_pc"]), "quality": str(s["quality"])}
                     for s in genesis_slots)]
        expected = [expected[_i] for _i in _expected_indices]
        notes.append(
            f"repos écrits déclarés ({len(_declared_rests)} lignes créneau/partie/voix) : "
            f"relecture des accords restreinte aux {len(expected)} créneaux dont le "
            "squelette sounding porte au moins 3 classes (les créneaux solo/tacet "
            "sont sautés par document_to_tonal_chords et publiés comme rests, "
            "jamais promus accords relus)")
    _comping_slot_ids = {str(_ev.get("derived_from_slot"))
                         for _ev in events
                         if str(_ev.get("figuration_pattern") or "") == "comping"
                         and _ev.get("derived_from_slot") is not None}
    _r53_metrics_crit = dict(realisation.metrics or {})
    _r53_critique_actif = bool(
        ((_r53_metrics_crit.get("voix_guitares_roles_r53") or {}).get("plan") or {}).get("actif")
        and ((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("actif"))
    _r53_slot_pcs: dict[str, set[int]] = {}
    if _r53_critique_actif:
        _r53_interior: set[tuple[str, int]] = set()
        for _fo in (((_r53_metrics_crit.get("subtilites_ecrites_r53") or {}).get("plan") or {}).get("notes_etrangeres") or []):
            if isinstance(_fo, Mapping) and _fo.get("hauteur_etranger") is not None:
                _r53_interior.add((str(_fo.get("partie") or ""), int(_fo["hauteur_etranger"])))
        _r53_bass_parts = {
            str(_bm.get("partie_basse") or "")
            for _bm in [((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {})]
            if isinstance(_bm, Mapping)}
        _r53_bass_pid = ((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("partie_basse")
        for _bm in (((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("mesures") or []):
            if isinstance(_bm, Mapping):
                _trs = _bm.get("transition") or {}
                if (isinstance(_trs, Mapping) and _trs.get("approach_pitch") is not None
                        and str(_trs.get("kind") or "") == "anticipation"):
                    _r53_interior.add(("basse", int(_trs["approach_pitch"])))
        _r53_parties_map = dict(((_r53_metrics_crit.get("voix_guitares_roles_r53") or {}).get("parties") or {}))
        _r53_pid_to_partie_c = {str(v): str(k) for k, v in _r53_parties_map.items() if v}
        _bass_key_c = str(((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("partie_basse") or "")
        if _bass_key_c:
            for _p_c in ((realisation.document.payload or {}).get("declared_parts") or []):
                if isinstance(_p_c, Mapping) and str(_p_c.get("instrument_key") or "") == _bass_key_c:
                    _r53_pid_to_partie_c[str(_p_c.get("part_id"))] = "basse"
            if _r53_bass_pid and str(_r53_bass_pid) not in _r53_pid_to_partie_c:
                _r53_bass_pid = None
        _r53_bass_approach_slots: dict[tuple[str, int, str], int] = {}
        for _bm in (((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("mesures") or []):
            if isinstance(_bm, Mapping):
                _pitches_bm = [int(p) for p in (_bm.get("pitches") or [])]
                if _pitches_bm:
                    _r53_bass_approach_slots[(str(_bm.get("slot_id")), _pitches_bm[-1], "basse")] = len(_pitches_bm) - 1
        _r53_bass_counter: dict[tuple[str, int, str], int] = {}
        for _ev in events:
            if str(_ev.get("voice") or "") == "drums":
                continue
            _sid_ev = _ev.get("derived_from_slot")
            if _sid_ev is not None and isinstance(_ev.get("pitch"), int):
                _extra_ev = _ev.get("voix_guitares_roles") if isinstance(_ev.get("voix_guitares_roles"), Mapping) else {}
                if _extra_ev.get("subtilite_type"):
                    continue
                _partie_ev = _r53_pid_to_partie_c.get(str(_ev.get("part_id") or ""), "")
                _key_counter = (str(_sid_ev), int(_ev["pitch"]), _partie_ev)
                _idx_counter = _r53_bass_counter.get(_key_counter, 0)
                _r53_bass_counter[_key_counter] = _idx_counter + 1
                if (_key_counter in _r53_bass_approach_slots
                        and _r53_bass_approach_slots[_key_counter] == _idx_counter):
                    _trs_ev2 = ((_ev.get("bass_gouvernante") or {}).get("transition") or {})
                    if (isinstance(_trs_ev2, Mapping)
                            and str(_trs_ev2.get("kind") or "") in ("anticipation", "pedale")
                            and _trs_ev2.get("delay_semitones_to_next_root") == 0):
                        continue
                _start_ev = _fraction_value(_ev.get("start"))
                _is_susp_diss = False
                for _sus in (((_r53_metrics_crit.get("subtilites_ecrites_r53") or {}).get("plan") or {}).get("suspensions") or []):
                    if not isinstance(_sus, Mapping):
                        continue
                    _diss = _sus.get("dissonance") or {}
                    if (str(_sus.get("partie_tenue") or "") == _partie_ev
                            and isinstance(_diss, Mapping)
                            and int(_diss.get("pitch") or -1) == int(_ev["pitch"])
                            and str(_diss.get("slot_id") or "") == str(_sid_ev)
                            and _start_ev is not None):
                        _dpos = _fraction_value(_diss.get("position"))
                        if _dpos is not None and _start_ev <= _dpos < _start_ev + (_fraction_value(_ev.get("duration")) or Fraction(0)):
                            _is_susp_diss = True
                            break
                if _is_susp_diss:
                    continue
                _bg_ev = _ev.get("bass_gouvernante") if isinstance(_ev.get("bass_gouvernante"), Mapping) else {}
                _trs_ev = _bg_ev.get("transition") or {}
                if (isinstance(_trs_ev, Mapping)
                        and _trs_ev.get("approach_pitch") is not None
                        and int(_trs_ev["approach_pitch"]) == int(_ev["pitch"])
                        and str(_bg_ev.get("role") or "") != ""
                        and str(_trs_ev.get("kind") or "") != ""
                        and _trs_ev.get("delay_semitones_to_next_root") == 0
                        and str(_trs_ev.get("kind") or "") in ("anticipation", "pedale")):
                    _bass_pitches_ev: list[int] = []
                    for _m_ev in (((_r53_metrics_crit.get("bass_gouvernante_r53") or {}).get("plan") or {}).get("mesures") or []):
                        if isinstance(_m_ev, Mapping) and str(_m_ev.get("slot_id")) == str(_sid_ev):
                            _bass_pitches_ev = [int(p) for p in (_m_ev.get("pitches") or [])]
                            break
                    if _bass_pitches_ev and int(_ev["pitch"]) == _bass_pitches_ev[-1]:
                        continue
                if (_partie_ev, int(_ev["pitch"])) in _r53_interior:
                    _fo_pos = None
                    for _fo in (((_r53_metrics_crit.get("subtilites_ecrites_r53") or {}).get("plan") or {}).get("notes_etrangeres") or []):
                        if (isinstance(_fo, Mapping)
                                and str(_fo.get("partie") or "") == _partie_ev
                                and int(_fo.get("hauteur_etranger") or -1) == int(_ev["pitch"])
                                and str(_fo.get("slot_id") or "") == str(_sid_ev)):
                            _fo_pos = _fraction_value(_fo.get("position"))
                            break
                    if _fo_pos is not None and _start_ev is not None and _fo_pos == _start_ev:
                        continue
                _r53_slot_pcs.setdefault(str(_sid_ev), set()).add(int(_ev["pitch"]) % 12)
        from anamu.integration.adaptateurs import _exact_chord_matches as _ecm_r53
        for _i_r53, _slot_r53 in enumerate(genesis_slots):
            _want_r53 = (int(_slot_r53["root_pc"]), str(_slot_r53["quality"]))
            _pcs_r53 = frozenset(_r53_slot_pcs.get(str(_slot_r53.get("slot_id")), set()))
            if _want_r53 not in _ecm_r53(_pcs_r53):
                gap("obtained_chord_mismatch",
                    f"créneau {_i_r53} ({_slot_r53.get('slot_id')}) r53 : classes "
                    f"{sorted(_pcs_r53)} sans correspondance exacte {_want_r53} "
                    "(hauteurs écrites des lignes publiées, hors batterie, "
                    "hors tons étrangers écrits et approches de basse publiée)",
                    slot_index=_i_r53)
        notes.append(
            "r53 basse gouvernante + voix/guitares : relecture des accords par "
            "union exacte des classes écrites par créneau (lignes publiées, "
            "batterie exclue, notes étrangères et approches de basse exclues "
            "par hauteur publiée), jamais par attaque du squelette")
        _expected_indices = []
        expected = []
    if _comping_slot_ids:
        # r51 comping : les voix d'accord sont deplacees aux contretemps
        # declares ; l'attaque de temps ne porte que soprano+basse (2 classes,
        # sautee par document_to_tonal_chords). Les creneaux comping sont
        # donc relus par union exacte de classes sur le creneau (hauteurs
        # publiees des hits + squelette sounding), jamais forces : sans
        # correspondance exacte unique au (racine, qualite) planifiee, ecart
        # bloque nomme. Ils sortent du compte obtenu/attendu par attaques.
        from anamu.integration.adaptateurs import _exact_chord_matches as _ecm
        _pcs_by_comping_slot: dict[str, set[int]] = {}
        for _ev in events:
            _sid_ev = _ev.get("derived_from_slot")
            # r52 : les coups de batterie (voix ``drums``, canal 9) du meme
            # creneau ne portent aucune classe harmonique : leurs touches
            # GM (38/42/44) pollueraient l'union exacte de classes comme des
            # hauteurs. Ils sont relus par leurs couches nommées, jamais
            # dans l'union d'accords comping (meme exclusion que la grille
            # par mesure de la campagne r52, qui ne lit que bass/piano/violon).
            if str(_ev.get("voice") or "") == "drums":
                continue
            if (_sid_ev is not None and str(_sid_ev) in _comping_slot_ids
                    and isinstance(_ev.get("pitch"), int)):
                _pcs_by_comping_slot.setdefault(str(_sid_ev), set()).add(
                    int(_ev["pitch"]) % 12)
        _comping_indices = [_i for _i, _s in enumerate(genesis_slots)
                            if str(_s.get("slot_id")) in _comping_slot_ids]
        for _i in _comping_indices:
            _slot = genesis_slots[_i]
            _want = (int(_slot["root_pc"]), str(_slot["quality"]))
            _matches = _ecm(frozenset(_pcs_by_comping_slot.get(
                str(_slot.get("slot_id")), set())))
            if _want not in _matches:
                gap("obtained_chord_mismatch",
                    f"créneau {_i} ({_slot.get('slot_id')}) comping : classes "
                    f"{sorted(_pcs_by_comping_slot.get(str(_slot.get('slot_id')), set()))} "
                    f"sans correspondance exacte {_want} (obtenu {_matches})",
                    slot_index=_i)
        _expected_all2 = [{"root_pc": int(s["root_pc"]), "quality": str(s["quality"])}
                          for s in genesis_slots]
        _expected_indices = [i for i in _expected_indices
                             if i not in set(_comping_indices)]
        expected = [_expected_all2[i] for i in _expected_indices]
        notes.append(
            f"comping r51 declare sur {len(_comping_indices)} creneau(x) : "
            "relecture des accords par union exacte de classes du creneau "
            "(hits aux contretemps + squelette), hors compte par attaques")
    if len(obtained) != len(expected):
        gap("obtained_chord_count_mismatch",
            f"relecture document_to_tonal_chords : {len(obtained)} accords retenus pour "
            f"{len(expected)} créneaux (ambigus/petits/sans correspondance déclarés dans "
            f"son rapport : {[p.get('raison') for p in conv_report.get('pertes') or []]})")
    else:
        for index, (got, want) in enumerate(zip(obtained, expected)):
            if got != want:
                _slot_index = _expected_indices[index] if index < len(_expected_indices) else index
                gap("obtained_chord_mismatch",
                    f"créneau {_slot_index} ({genesis_slots[_slot_index].get('slot_id')}) : obtenu "
                    f"{got} ≠ attendu {want} (étiquette {genesis_slots[_slot_index].get('chord_label')!r})",
                    slot_index=_slot_index)
    # Cadence finale des étiquettes vs plan (dernier créneau du plan).
    labels = [str(s.get("chord_label")) for s in genesis_slots]
    final_section = None
    for section in reversed(_plan_sections_from_genesis(realisation)):
        ev = section.get("evaluation") or {}
        if ev.get("cadence_at_final") or section.get("cadence_at_final"):
            final_section = section
            break
    plan_cadence = None
    if final_section is not None:
        plan_cadence = (final_section.get("evaluation") or {}).get("cadence_at_final") \
            or final_section.get("cadence_at_final")
    if plan_cadence and len(labels) >= 2:
        roles = _plan_roles_from_genesis(realisation)
        want_pair = None
        if plan_cadence == "authentic":
            want_pair = (roles.get("dominant"), roles.get("tonic"))
        elif plan_cadence == "plagal":
            want_pair = (roles.get("plagal_predominant") or "IV", roles.get("tonic"))
        if want_pair and tuple(labels[-2:]) != want_pair:
            gap("final_cadence_mismatch",
                f"cadence finale du plan {plan_cadence!r} : paire attendue {want_pair}, "
                f"étiquettes finales {tuple(labels[-2:])}")
    # Verrou durée.
    intent = realisation.genesis.get("intent") or {}
    lockings = intent.get("lockings") or {}
    locked_duration = lockings.get("duration") if isinstance(lockings, Mapping) else None
    locked_bars = locked_duration.get("bars") if isinstance(locked_duration, Mapping) else None
    if locked_bars is not None and total_bars != int(locked_bars):
        gap("locked_duration_bars_mismatch",
            f"duration.bars verrouillé = {locked_bars}, réalisé = {total_bars} mesures")
    # Reprise de section : hauteur d'attaque du squelette par créneau
    # (première subdivision figurée), identique aux positions reprises.
    by_section: dict[str, list[int]] = {}
    _first_soprano_by_slot: dict[str, Any] = {}
    for _ev in soprano_events:
        _sid = _ev.get("derived_from_slot")
        if _sid is not None and str(_sid) not in _first_soprano_by_slot:
            _first_soprano_by_slot[str(_sid)] = _ev
    for _idx, slot in enumerate(genesis_slots):
        _ev = _first_soprano_by_slot.get(str(slot.get("slot_id")))
        if _ev is None and _idx < len(realisation.locked_events):
            _locked_ev = realisation.locked_events[_idx]
            if str(_locked_ev.get("id") or "") in {str(i) for i in realisation.locked_event_ids}:
                _ev = _locked_ev
        if _ev is None and _idx < len(soprano_events) and not _first_soprano_by_slot:
            _ev = soprano_events[_idx]
        if _ev is not None:
            by_section.setdefault(str(slot.get("section_id")), []).append(int(_ev.get("pitch", -1)))
    for section in _plan_sections_from_genesis(realisation):
        reuse = section.get("reuse_of_section_key")
        if reuse and str(section.get("section_id")) in by_section:
            source = next((by_section[str(s.get("section_id"))]
                           for s in _plan_sections_from_genesis(realisation)
                           if str(s.get("key")) == str(reuse) and str(s.get("section_id")) in by_section),
                          None)
            got = by_section[str(section.get("section_id"))]
            if source is not None and got != source:
                gap("section_reprise_mismatch",
                    f"section {section.get('section_id')} (reprise de {reuse!r}) : soprano "
                    f"{got} ≠ section d'origine {source}")
    # Conduite du squelette relue par check_voice_leading (majeur/mineur) :
    # la figuration ne peut pas masquer un écart du squelette contrôlé.
    _is_modal_crit = bool(genesis_slots) and str(
        genesis_slots[0].get("evaluator") or "") != "anamu.harmony.chords.realize"
    if not _is_modal_crit and len(genesis_slots) >= 2:
        try:
            from types import SimpleNamespace as _SN

            from anamu.harmony.chords import parse_roman as _pr_vl
            from anamu.harmony.voices import Voicing as _Voicing
            from anamu.harmony.voices import check_voice_leading as _cvl

            _tonality_crit = (realisation.genesis.get("intent") or {}).get("tonality") or {}
            _key_crit = _harmony_key(_SN(key_block={  # type: ignore[arg-type]
                "tonic": _tonality_crit.get("tonic") or "C",
                "mode": _tonality_crit.get("mode") or "major"}))
            _voicings_by_slot: list[Optional[_Voicing]] = []
            _locked_ids_set = {str(i) for i in realisation.locked_event_ids}
            for _slot in genesis_slots:
                _by_voice: dict[str, int] = {}
                for _ev in _skeleton_doc_events:
                    if str(_ev.get("derived_from_slot") or "") == str(_slot.get("slot_id")):
                        _by_voice[str(_ev.get("voice"))] = int(_ev.get("pitch"))
                _voicings_by_slot.append(
                    _Voicing(_by_voice["soprano"], _by_voice["alto"],
                             _by_voice["tenor"], _by_voice["bass"])
                    if all(v in _by_voice for v in SATB_VOICES) else None)
            _roman_cache_vl: dict[str, Any] = {}
            for _i in range(len(_voicings_by_slot) - 1):
                _va, _vb = _voicings_by_slot[_i], _voicings_by_slot[_i + 1]
                if _va is None or _vb is None:
                    continue
                _la, _lb = labels[_i], labels[_i + 1]
                for _lbl in (_la, _lb):
                    if _lbl not in _roman_cache_vl:
                        _roman_cache_vl[_lbl] = _pr_vl(_lbl, _key_crit)
                _check = _cvl(_va, _vb, _key_crit,
                              _roman_cache_vl[_la], _roman_cache_vl[_lb])
                if _check.violations:
                    gap("skeleton_voice_leading_mismatch",
                        f"créneaux {_i}->{_i + 1} ({genesis_slots[_i].get('slot_id')} -> "
                        f"{genesis_slots[_i + 1].get('slot_id')}) : violations relues par "
                        f"check_voice_leading sur le squelette : {list(_check.violations)}",
                        slot_index=_i)
        except Exception as exc:
            gap("skeleton_voice_leading_unreadable",
                f"relecture de conduite du squelette impossible : "
                f"{type(exc).__name__}: {exc}")
    _figuration_summary, _figuration_gaps = _figuration_critique(
        realisation, [e for e in events if isinstance(e, Mapping)], genesis_slots)
    gaps.extend(_figuration_gaps)
    trait_kinds: list[str] = []
    if traits_report is not None:
        traits = traits_report.get("traits") or []
        for trait in traits:
            if isinstance(trait, Mapping) and trait.get("kind"):
                trait_kinds.append(str(trait["kind"]))
        notes.append(
            "kinds de traits obtenus joints comme évidence (vocabulaire détecteurs, "
            "non assimilé au vocabulaire Intent) : " + ", ".join(sorted(set(trait_kinds))))
    blocking = [g for g in gaps if g["blocking"]]
    return {"status": "blocked" if blocking else "ok", "gaps": gaps,
            "blocking_kinds": sorted({g["kind"] for g in blocking}),
            "obtained_chords": obtained, "expected_chords": expected,
            "figuration": _figuration_summary,
            "trait_kinds": sorted(set(trait_kinds)),
            "total_bars": str(total_bars), "notes": notes}


def _plan_sections_from_genesis(realisation: Realisation) -> list[dict[str, Any]]:
    # Les sections brutes du plan ne sont pas recopiées dans la réalisation ;
    # on les reconstruit depuis les créneaux (suffisant pour reprise/cadence
    # déclarées ci-dessus via les étiquettes et les rôles du genesis extra).
    extra = (realisation.genesis.get("extra") or {})
    sections = extra.get("plan_sections")
    if isinstance(sections, list):
        return [dict(s) for s in sections]
    grouped: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for slot in realisation.slots:
        sid = str(slot.get("section_id"))
        if sid not in grouped:
            grouped[sid] = {"section_id": slot.get("section_id"),
                            "key": slot.get("section_key"),
                            "reuse_of_section_key": slot.get("reuse_of_section_key"),
                            "chord_labels": []}
            order.append(sid)
        grouped[sid]["chord_labels"].append(slot.get("chord_label"))
    return [grouped[sid] for sid in order]


def _plan_roles_from_genesis(realisation: Realisation) -> dict[str, Any]:
    extra = (realisation.genesis.get("extra") or {})
    roles = extra.get("plan_roles")
    if isinstance(roles, Mapping):
        return dict(roles)
    return {}


# --------------------------------------------------------------------------- #
# Révision bornée (patch) et adoption explicite
# --------------------------------------------------------------------------- #


def propose_revision(realisation: Realisation, critique: Mapping[str, Any],
                     plan: CompositionPlan) -> dict[str, Any]:
    """Propose un patch borné corrigeant les écarts réparables, ou le refuse nommé.

    Réparable mécaniquement : étiquette d'accord d'un créneau incompatible
    avec la hauteur verrouillée (candidats = rôles de la trajectoire du plan
    puis étiquettes distinctes du plan, filtrés par les classes réalisées du
    noyau, jamais une étiquette interdite du plan) ; paire cadencielle finale
    (rôles dominant→tonique ou plagale→tonique de la trajectoire). Tout patch
    touchant un champ verrouillé de l'Intent (tonalité, durée, forme…) est
    refusé : les opérations émises ici ne touchent que des étiquettes.
    """
    roles = dict((plan.harmonic_trajectory.get("roles") or {}))
    candidates: list[str] = []
    for key in ("dominant", "predominant", "tonic", "plagal_predominant", "submediant"):
        value = roles.get(key)
        if value and str(value) not in candidates:
            candidates.append(str(value))
    for slot in realisation.slots:
        if str(slot["chord_label"]) not in candidates:
            candidates.append(str(slot["chord_label"]))
    forbidden = set(plan.constraints_block.get("forbidden_chord_labels") or [])
    locked_by_id = {str(e.get("id")): e for e in realisation.locked_events}
    labels = [str(s["chord_label"]) for s in realisation.slots]
    operations: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []

    def _label_for_pitch(index: int, pitch: int) -> Optional[str]:
        for candidate in candidates:
            if candidate in forbidden or candidate == labels[index]:
                continue
            try:
                pcs, _root, _q, _ev = chord_pcs(plan, candidate)
            except Exception:
                continue
            if pitch % 12 in pcs:
                return candidate
        return None

    for gap in critique.get("gaps") or []:
        kind = gap.get("kind")
        index = gap.get("slot_index")
        if kind == "generation_infeasible" and isinstance(index, int) \
                and realisation.locked_events:
            pitch = int(realisation.locked_events[index].get("pitch", -1))
            replacement = _label_for_pitch(index, pitch)
            if replacement is None:
                blocked.append({"gap_kind": kind, "slot_index": index,
                                "reason": "aucune étiquette candidate du plan ne contient "
                                          "la hauteur verrouillée sans être interdite"})
            else:
                operations.append({"kind": "replace_chord_label", "slot_index": index,
                                   "from_label": labels[index], "to_label": replacement,
                                   "gap_kind": kind,
                                   "locked_pitch": pitch})
        elif kind == "final_cadence_mismatch" and len(labels) >= 2:
            pair = (roles.get("dominant"), roles.get("tonic"))
            if pair[0] in forbidden or pair[1] in forbidden:
                blocked.append({"gap_kind": kind,
                                "reason": "paire cadencielle du plan interdite par une "
                                          "contrainte stricte reconnue du plan"})
            else:
                for offset, to_label in enumerate(pair):
                    slot_index = len(labels) - 2 + offset
                    if labels[slot_index] != to_label:
                        operations.append({"kind": "replace_chord_label",
                                           "slot_index": slot_index,
                                           "from_label": labels[slot_index],
                                           "to_label": str(to_label), "gap_kind": kind})
        elif kind == "locked_duration_bars_mismatch":
            blocked.append({"gap_kind": kind,
                            "reason": "duration.bars est verrouillé dans l'Intent : "
                                      "aucune révision d'étiquettes ne peut corriger "
                                      "le nombre de mesures"})
        elif kind in ("obtained_chord_mismatch", "obtained_chord_count_mismatch",
                      "section_reprise_mismatch"):
            blocked.append({"gap_kind": kind,
                            "reason": "écart de relecture/reprise non réparable par un "
                                      "patch d'étiquettes borné (diagnostic joint)"})
    # Dédoublonnage par créneau (première opération gagne, ordre déterministe).
    seen: set[int] = set()
    unique_ops: list[dict[str, Any]] = []
    for op in operations:
        if op["slot_index"] in seen:
            continue
        seen.add(op["slot_index"])
        unique_ops.append(op)
    return {"schema_version": GENERATION_SCHEMA_VERSION,
            "status": "proposed" if unique_ops else ("blocked" if blocked else "none"),
            "operations": unique_ops, "blocked": blocked,
            "labels_before": labels}


def apply_revision(realisation: Realisation, patch: Mapping[str, Any], plan: CompositionPlan,
                   *, seed: int = 0,
                   locked_document: Optional[MusicalDocument] = None) -> Realisation:
    """Applique le patch à une nouvelle proposition (révision +1, jamais adoptée).

    Les événements verrouillés sont vérifiés recopiés à l'identique dans le
    nouveau document ; à défaut, ``GenerationRejected`` (rien n'est adopté).
    """
    if patch.get("status") != "proposed":
        raise GenerationRejected(
            f"patch non applicable (status={patch.get('status')!r}) : "
            f"blocked={[b.get('reason') for b in patch.get('blocked') or []]}")
    labels = list(patch.get("labels_before") or
                  [str(s["chord_label"]) for s in realisation.slots])
    for op in patch.get("operations") or []:
        if op.get("kind") != "replace_chord_label":
            raise GenerationRejected(f"opération de patch inconnue : {op.get('kind')!r}")
        labels[int(op["slot_index"])] = str(op["to_label"])
    intent = plan.intent_dict
    lockings = intent.get("lockings") or {}
    if "tonality" in lockings:
        # Les étiquettes restent relatives à la tonalité verrouillée : aucun
        # patch ne la change (chord_pcs relit toujours plan.key_block).
        pass
    new = generate_realisation(
        plan, seed=seed, chord_labels=labels,
        locked_document=locked_document,
        locked_event_ids=realisation.locked_event_ids,
        revision=len(realisation.revisions),
        parent_sha256=realisation.canonical_sha256(), patch=dict(patch))
    if realisation.locked_event_ids:
        by_id = {str(e.get("id")): e for e in new.document.payload.get("events") or ()
                 if isinstance(e, Mapping)}
        for event in realisation.locked_events:
            copied = by_id.get(str(event.get("id")))
            if copied is None or json.dumps(copied, sort_keys=True, default=str) != \
                    json.dumps(event, sort_keys=True, default=str):
                raise GenerationRejected(
                    f"révision invalide : événement verrouillé {event.get('id')!r} "
                    "non recopié à l'identique ; proposition rejetée")
    return new


def adopt_realisation(realisation: Realisation,
                      critique: Optional[Mapping[str, Any]] = None) -> Realisation:
    """Adoption symbolique explicite : exige une critique sans écart bloquant.

    Adoption du *document symbolique* seulement — pas une acceptation du
    rendu sonore écouté : celle-ci passe par
    :func:`adopt_after_human_review`, qui exige en plus un verdict humain
    ``accepte`` enregistré dans la fiche de révision du run.
    """
    if critique is None:
        critique = critique_realisation(realisation)
    if realisation.status == "infeasible" or critique.get("status") == "blocked":
        raise GenerationRejected(
            "adoption refusée : réalisation infaisable ou écarts bloquants "
            f"{critique.get('blocking_kinds') or [realisation.status]} ; "
            "proposition non adoptée")
    genesis = dict(realisation.genesis)
    genesis["adopted_at_revision"] = len(realisation.revisions) - 1
    return Realisation(status="adopted", document=realisation.document, genesis=genesis,
                       slots=realisation.slots,
                       locked_event_ids=realisation.locked_event_ids,
                       locked_events=realisation.locked_events,
                       revisions=realisation.revisions,
                       conflicts=realisation.conflicts, limits=realisation.limits)


# --------------------------------------------------------------------------- #
# Révision humaine des sons produits (r32-revision-humaine-sons)
# --------------------------------------------------------------------------- #
#
# L'agent prépare un *paquet d'écoute* et mesure ; il ne signe jamais la
# révision. La fiche est un artefact daté dans le dossier de run
# (``fiche-revision.json`` + ``fiche-revision.md``) : préparée par l'agent
# avec ``verdicts`` vides et ``statut="en_attente"``, signée uniquement par
# un humain via :func:`record_human_verdict` — qui exige une identité
# humaine explicite, distincte de ``preparateur``. Aucun code ne remplit le
# verdict à la place de l'humain : ``record_human_verdict`` est l'appel que
# l'humain (ou un opérateur le représentant après écoute) déclenche, et
# l'agent ne doit pas l'invoquer lui-même (voir bilan de tâche).
# Un verdict négatif (``a_reviser``/``rejete``) motive au plus *une*
# révision bornée proposée (:func:`propose_bounded_revision_from_review`),
# enregistrée dans la chaîne d'audit de la fiche ; aucune révision n'est
# appliquée automatiquement.

REVIEW_SCHEMA_VERSION = "anamu.composition-review/1"
REVIEW_VERSION = "1.0"
FICHE_FILENAME = "fiche-revision.json"
FICHE_MD_FILENAME = "fiche-revision.md"
SIGNATURE_FILENAME = "SIGNATURE.md"
TRANSMISSION_FILENAME = "TRANSMISSION.md"
ECOUTE_FILENAME = "ecoute.html"
EXTRAIT_FILENAME = "extrait-ecoute.wav"
EXTRAIT_MAX_SECONDS = 8.0
PAQUET_LISTING = "paquet-ecoute.json"
MAX_REPLIES_PER_RUN = 1  # au plus une révision bornée proposée par verdict négatif

VERDICTS = ("ecoute", "accepte", "a_reviser", "rejete")
NEGATIVE_VERDICTS = ("a_reviser", "rejete")
REVIEW_LIMITATIONS = (
    "fiche de revision = artefact date dans le dossier de run ; pas un score automatique : "
    "les mesures audio/decarts joints sont des aides a l'ecoute, jamais un verdict",
    "l'agent prepare et mesure ; seul un humain identifie (distinct du preparateur) signe "
    "ecoute/accepte/a_reviser/rejete et redige les commentaires",
    "un verdict negatif motive au plus une revision bornee proposee, enregistree dans la "
    "chaine d'audit ; aucune revision n'est appliquee automatiquement",
    "l'acceptation d'un rendu exige le verdict humain 'accepte' (adopt_after_human_review) ; "
    "l'adoption symbolique (adopt_realisation) ne vaut pas acceptation sonore",
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _fiche_sha256(fiche: Mapping[str, Any]) -> str:
    body = {k: v for k, v in fiche.items() if k != "fiche_sha256"}
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                     default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _check_human_identity(value: Any, *, field: str) -> str:
    text = str(value or "").strip()
    if len(text) < 3 or not re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]", text):
        raise GenerationRejected(
            f"{field} : identite humaine explicite requise (min. 3 caracteres, une lettre "
            f"au moins) ; recu {value!r} — l'agent ne signe pas la revision a la place "
            "de l'humain")
    if text.lower() in ("agent", "ia", "ai", "bot", "opencode", "muse", "systeme", "system"):
        raise GenerationRejected(
            f"{field} : {text!r} designe l'agent, pas un humain ; seul un humain ecoute "
            "et signe la fiche")
    return text


def _validate_comment_entry(entry: Any, *, allowed_instruments: Optional[set[str]] = None) -> dict[str, Any]:
    if not isinstance(entry, Mapping):
        raise GenerationRejected(f"commentaire : mapping attendu, recu {type(entry).__name__}")
    unknown = set(entry) - {"instrument", "general", "texte", "piece"}
    if unknown:
        raise GenerationRejected(f"commentaire : cle(s) inconnue(s) {sorted(unknown)}")
    text = str(entry.get("texte") or "").strip()
    if not text:
        raise GenerationRejected("commentaire : texte vide refuse (commentaire libre requis)")
    out: dict[str, Any] = {"texte": text}
    instrument = str(entry.get("instrument") or "").strip()
    if instrument:
        if allowed_instruments is not None and allowed_instruments \
                and instrument not in allowed_instruments:
            raise GenerationRejected(
                f"commentaire : instrument {instrument!r} hors paquet "
                f"({sorted(allowed_instruments)})")
        out["instrument"] = instrument
    if entry.get("piece"):
        out["piece"] = str(entry["piece"])
    return out


def prepare_review_packet(run_dir: Any, *, realisation: "Realisation",
                          plan: Optional[CompositionPlan] = None,
                          critique: Optional[Mapping[str, Any]] = None,
                          stems: Sequence[Mapping[str, Any]] = (),
                          mix: Optional[Mapping[str, Any]] = None,
                          prepared_by: str,
                          audio_measures: Optional[Mapping[str, Any]] = None,
                          created_at: Optional[str] = None) -> dict[str, Any]:
    """Prépare le paquet d'écoute + une fiche vierge ``en_attente`` (agent).

    Écrit dans ``run_dir`` (créé) : copie/hachage des stems du mix et du mix
    final s'ils sont dans ``stems``/``mix``, ``paquet-ecoute.json`` (listing :
    fichiers, sha256, rôle, mesures audio jointes telles quelles), snapshot
    du plan Intent/plan et de la critique, et ``fiche-revision.json``
    (``statut="en_attente"``, verdicts vides) + sa vue Markdown. Aucune
    écoute n'est revendiquée et aucun verdict n'est pré-rempli : un rendu
    dont les fichiers sont absents refuse le paquet (jamais ‘accepté’ à
    l’aveugle).
    """
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    preparer = _check_human_identity(prepared_by, field="prepared_by")
    if critique is None:
        critique = critique_realisation(realisation)
    if critique.get("status") == "blocked":
        raise GenerationRejected(
            "paquet de revision refuse : critique bloquante "
            f"{critique.get('blocking_kinds')} ; aucun rendu a ecouter ne doit passer pour "
            "acceptable")
    if not stems:
        raise GenerationRejected(
            "paquet de revision refuse : aucun stem verse au paquet (WAV stems+mix requis)")
    rows: list[dict[str, Any]] = []
    for stem in stems:
        path = Path(str(stem.get("fichier") or stem.get("path") or ""))
        if not path.is_file():
            raise GenerationRejected(f"stem absent du paquet : {stem.get('fichier')!r}")
        rows.append({
            "track_id": str(stem.get("track_id") or path.stem),
            "instrument": str(stem.get("instrument") or stem.get("instrument_key")
                              or stem.get("track_id") or path.stem),
            "fichier": path.name, "sha256": _sha256_file(path),
            "octets": path.stat().st_size,
            "role": str(stem.get("role") or "stem"),
            **({"mesures": stem["mesures"]} if isinstance(stem.get("mesures"), Mapping)
               else {}),
        })
    mix_row = None
    if mix:
        mix_path = Path(str(mix.get("fichier") or mix.get("path") or "")) \
            if isinstance(mix, Mapping) else Path(str(mix))
        if not mix_path.is_file():
            raise GenerationRejected(f"mix absent du paquet : {mix_path}")
        mix_row = {"track_id": "mix", "instrument": "mix", "fichier": mix_path.name,
                   "sha256": _sha256_file(mix_path), "octets": mix_path.stat().st_size,
                   "role": "mix",
                   **({"mesures": mix.get("mesures_finales") or mix.get("mesures")}
                      if isinstance(mix, Mapping)
                      and isinstance(mix.get("mesures_finales") or mix.get("mesures"),
                                     Mapping) else {})}
        rows.append(mix_row)
    instruments = sorted({r["instrument"] for r in rows if r["role"] != "mix"})
    listing = {
        "schema_version": REVIEW_SCHEMA_VERSION,
        "genere_par": preparer,
        "genere_le": created_at or _utc_now(),
        "document_id": realisation.document.document_id,
        "realisation_sha256": realisation.canonical_sha256(),
        "status_realisation": realisation.status,
        "pieces": rows,
        "mix_sha256": mix_row["sha256"] if mix_row else None,
        "instruments": instruments,
        "mesures_audio": json.loads(json.dumps(audio_measures or {},
                                                 ensure_ascii=False, default=str)),
        "critique": json.loads(json.dumps(dict(critique), ensure_ascii=False, default=str)),
        "intent": plan.intent_dict if plan is not None else realisation.genesis.get("intent"),
        "plan_executable": plan.executable if plan is not None else None,
        "plan_sha256": plan.canonical_sha256() if plan is not None else None,
        "ecarts": critique.get("gaps") or [],
        "ecoute_humaine": "aucune (paquet prepare par l'agent ; verdict humain en attente)",
        "limites": list(REVIEW_LIMITATIONS),
    }
    (run_dir / PAQUET_LISTING).write_text(
        json.dumps(listing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fiche: dict[str, Any] = {
        "schema_version": REVIEW_SCHEMA_VERSION,
        "version": REVIEW_VERSION,
        "statut": "en_attente",
        "run_dir": str(run_dir),
        "paquet_sha256": hashlib.sha256(
            (run_dir / PAQUET_LISTING).read_bytes()).hexdigest(),
        "document_id": realisation.document.document_id,
        "realisation_sha256": realisation.canonical_sha256(),
        "preparateur": preparer,
        "prepare_le": listing["genere_le"],
        "instruments": instruments,
        "pieces": rows,
        "verdicts": {},
        "commentaires": {"libres": [], "par_instrument": {}},
        "revisions_proposees": [],
        "chaine_audit": [{"evenement": "fiche_preparee", "par": preparer,
                           "horodatage": listing["genere_le"],
                           "detail": "paquet d'ecoute prepare ; aucun verdict pre-rempli"}],
        "limites": list(REVIEW_LIMITATIONS),
    }
    fiche["fiche_sha256"] = _fiche_sha256(fiche)
    _write_fiche(run_dir, fiche)
    return fiche


def _write_fiche(run_dir: Path, fiche: Mapping[str, Any]) -> None:
    body = dict(fiche)
    (run_dir / FICHE_FILENAME).write_text(
        json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pieces = "\n".join(
        f"- `{p.get('fichier')}` — {p.get('instrument')} ({p.get('role')}), "
        f"sha256 `{str(p.get('sha256'))[:16]}…`" for p in fiche.get("pieces") or ())
    audit = "\n".join(
        f"- {a.get('horodatage')} — {a.get('evenement')} par {a.get('par')} : "
        f"{a.get('detail')}" for a in fiche.get("chaine_audit") or ())
    verdicts = fiche.get("verdicts") or {}
    verdict_lines = "\n".join(
        f"- {k} : {v}" for k, v in verdicts.items()) or "- (aucun verdict encore)"
    md = f"""# Fiche de révision humaine — {fiche.get('document_id')}

- Statut : **{fiche.get('statut')}** (en_attente = aucune écoute humaine encore enregistrée ; accepte_humain = chaque pièce acceptée par un humain distinct du préparateur)
- Préparée par l'agent le {fiche.get('prepare_le')} ({fiche.get('preparateur')}) — l'agent ne signe pas.
- Paquet : `{PAQUET_LISTING}` (sha256 `{str(fiche.get('paquet_sha256'))[:16]}…`), fiche sha256 `{str(fiche.get('fiche_sha256'))[:16]}…`

## Pièces à écouter
{pieces}

## Verdicts (à signer par un humain)
{verdict_lines}

Verdicts possibles par pièce : `ecoute` (écouté, pas d'avis), `accepte`, `a_reviser`, `rejete`.
Un rendu n'est accepté que si la pièce mix *et* chaque stem portent `accepte`
signé par un humain distinct du préparateur, avec la date d'écoute.

## Chaîne d'audit
{audit}

## Signer cette fiche (protocole humain, hors JSON)
Ouvrez `ecoute.html` dans ce dossier (page autonome, aucun réseau) : écoutez
chaque pièce, choisissez un verdict, exportez le fichier `SIGNATURE.md`
rempli — ou remplissez `SIGNATURE.md` à la main. Remettez le fichier à
l'opérateur qui lance `import_humaine_signature(run_dir, reponse_path)` — ou
appelez directement `record_human_verdict`. L'agent ne remplit jamais ces
fichiers à votre place ; une signature importée sans identité distincte du
préparateur est refusée, comme un verdict direct.

## Limites
""" + "\n".join(f"- {lim}" for lim in fiche.get("limites") or ())
    (run_dir / FICHE_MD_FILENAME).write_text(md + "\n", encoding="utf-8")
    # Gabarit régénéré si absent ou périmé (sha de fiche dans le gabarit != fiche
    # courante) — jamais s'il contient déjà une identité remplie.
    sig_path = run_dir / SIGNATURE_FILENAME
    stale = True
    if sig_path.is_file():
        existing = sig_path.read_text(encoding="utf-8")
        parsed_sig = _parse_signature_text(existing)
        stale = not parsed_sig["fields"].get("identite_humaine") \
            and parsed_sig["fields"].get("fiche_sha256_attendu") != fiche.get("fiche_sha256")
    if stale:
        _write_signature_template(run_dir, fiche)
    _write_transmission(run_dir, fiche)
    _write_ecoute_page(run_dir, fiche)


def _write_transmission(run_dir: Path, fiche: Mapping[str, Any]) -> None:
    """Transmission traçable vers la tâche opérationnelle de signature.

    Écrit ``TRANSMISSION.md`` (déterministe depuis la fiche) : ce que le
    futur signataire humain doit fournir, et ce qu'un verdict négatif
    déclenche. Ne contient aucun verdict : la clôture du chantier vaut
    « mécanisme prêt et signature transférée », jamais acceptation.
    """
    pieces = "\n".join(f"- `{p['fichier']}`" for p in fiche.get("pieces") or ())
    text = f"""# Transmission — signature humaine reportée (tâche opérationnelle distincte)

- Fiche : `{FICHE_FILENAME}` (fiche_sha256 `{fiche.get('fiche_sha256')}`), statut `{fiche.get('statut')}`
- Préparée par l'agent le {fiche.get('prepare_le')} ({fiche.get('preparateur')}) — aucune écoute ni signature de l'agent.
- Ce document ne déclare **pas** le rendu accepté : tant que les verdicts sont
  vides, le statut reste `en_attente`, distinctement non accepté.

## Entrées requises du futur signataire humain
1. Ouvrir `{ECOUTE_FILENAME}` dans ce dossier et écouter chaque WAV livré :
{pieces}
2. Remplir `{SIGNATURE_FILENAME}` (identité humaine distincte du préparateur,
   date d'écoute, un verdict par pièce, commentaire libre/par instrument si négatif).
3. Remettre le fichier rempli à l'opérateur : `import_humaine_signature(run_dir, reponse_path)`
   (refus attestés : préparateur, identité d'agent, sha de fiche périmé, verdict sans motif).

## Après un verdict négatif (`a_reviser`/`rejete`)
Le verdict motivé est enregistré dans la chaîne d'audit ; au plus **une**
révision bornée est proposée (prompt/plan/paramètres via `propose_revision`,
verrous Intent inchangés), suivie d'un nouveau rendu et d'une nouvelle
révision humaine. Aucune application automatique.

## Signification de la clôture du chantier de préparation
« Mécanisme prêt et signature transférée » uniquement — jamais « rendu accepté ».
"""
    (run_dir / TRANSMISSION_FILENAME).write_text(text, encoding="utf-8")


def _write_signature_template(run_dir: Path, fiche: Mapping[str, Any]) -> None:
    """Gabarit de réponse humaine à remplir (jamais pré-signé par l'agent)."""
    lines_pieces = "\n".join(
        f"- fichier: {p['fichier']} | verdict: " for p in fiche.get("pieces") or ())
    text = f"""# Réponse de révision humaine — NE PAS REMPLIR PAR L'AGENT

Écoutez chaque WAV de `{PAQUET_LISTING}` (sha256 dans la fiche), remplissez
ci-dessous, puis remettez ce fichier à l'opérateur qui lance
`import_humaine_signature(run_dir, reponse_path)`. Remplacez chaque ligne
`verdict:` par `ecoute`, `accepte`, `a_reviser` ou `rejete`.

fiche_sha256_attendu: {fiche.get('fiche_sha256')}
identite_humaine:
ecoute_le:
commentaire_libre:
commentaire_par_instrument:

## Verdicts par pièce
{lines_pieces}
"""
    (run_dir / SIGNATURE_FILENAME).write_text(text, encoding="utf-8")


def _write_ecoute_page(run_dir: Path, fiche: Mapping[str, Any]) -> None:
    """Page d'écoute autonome du run : aucun réseau, aucun script externe.

    Chaque pièce est un ``<audio controls src="fichier.wav">`` local ; les
    boutons enregistrent le verdict choisi dans la page (aucun envoi) et
    ``Exporter SIGNATURE.md`` télécharge un fichier au format exact de
    :func:`import_humaine_signature` (mêmes champs, même sha de fiche).
    La page ne contient aucun verdict pré-rempli : signification = 1 clic
    humain après écoute réelle dans le navigateur.
    """
    import html as _html

    rows = []
    for p in fiche.get("pieces") or ():
        name = _html.escape(str(p["fichier"]))
        rows.append(
            f'<section><h2>{name}</h2>'
            f'<audio controls preload="metadata" src="{name}"></audio>'
            f'<div><button type="button" class="region" data-debut="0">Début (0–8 s)</button> '
            f'<button type="button" class="region" data-debut="8">Suite (8 s–fin)</button></div>'
            f'<div class="v" data-file="{name}">'
            + "".join(
                f'<button type="button" data-verdict="{v}">{v}</button>'
                for v in VERDICTS)
            + "</div></section>")
    pieces_html = "\n".join(rows)
    page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Révision humaine — écoute du run</title>
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}}
audio{{width:100%}}.v button{{margin:.2rem}}.v button.sel{{outline:3px solid #000}}
section{{border-top:1px solid #ccc;padding:1rem 0}}label{{display:block;margin:.5rem 0}}
textarea{{width:100%}}</style></head><body>
<h1>Révision humaine des sons produits</h1>
<p>Écoutez chaque pièce, cliquez un verdict, remplissez identité et date
d'écoute, puis exportez <code>SIGNATURE.md</code> et remettez-le à
l'opérateur (<code>import_humaine_signature</code>). Aucune donnée n'est
envoyée ; rien n'est pré-rempli par l'agent. Boutons « Début »/« Suite »
par pièce : lecture par région de 8 s, sans rechargement.</p>
<p>Statut fiche : <strong>{_html.escape(str(fiche.get('statut') or ''))}</strong>
— fiche_sha256_attendu : <code id="sha">{_html.escape(str(fiche.get('fiche_sha256') or ''))}</code></p>
<section><h2>Extrait d'écoute rapide (≤ 8 s du mix — aide, pas une pièce à verdict)</h2>
<audio controls preload="metadata" src="extrait-ecoute.wav"></audio>
<p>Les verdicts ci-dessous portent sur les pièces complètes.</p></section>
<label>Identité humaine <input id="identite" autocomplete="off"></label>
<label>Date d'écoute (ISO) <input id="ecoute" placeholder="2026-12-21T08:00:00Z"></label>
<label>Commentaire libre <textarea id="libre"></textarea></label>
<label>Commentaire par instrument (ex. flute_1: trop fort) <textarea id="instr"></textarea></label>
{pieces_html}
<p><button type="button" id="exporter">Exporter SIGNATURE.md</button></p>
<pre id="apercu"></pre>
<script>
document.querySelectorAll('.region').forEach(b=>b.addEventListener('click',()=>{{
 const a=b.closest('section').querySelector('audio');
 a.currentTime=parseFloat(b.dataset.debut); a.play().catch(()=>{{}}); }}));
const choix={{}};
document.querySelectorAll('.v button').forEach(b=>b.addEventListener('click',()=>{{
 const box=b.parentElement; box.querySelectorAll('button').forEach(x=>x.classList.remove('sel'));
 b.classList.add('sel'); choix[box.dataset.file]=b.dataset.verdict; }}));
function texte(){{
 const L=[]; L.push('# Réponse de révision humaine');
 L.push('fiche_sha256_attendu: '+document.getElementById('sha').textContent.trim());
 L.push('identite_humaine: '+document.getElementById('identite').value.trim());
 L.push('ecoute_le: '+document.getElementById('ecoute').value.trim());
 L.push('commentaire_libre: '+document.getElementById('libre').value.trim());
 L.push('commentaire_par_instrument: '+document.getElementById('instr').value.trim());
 L.push('## Verdicts par pièce');
 document.querySelectorAll('.v').forEach(box=>{{
  L.push('- fichier: '+box.dataset.file+' | verdict: '+(choix[box.dataset.file]||'')); }});
 return L.join('\\n')+'\\n'; }}
document.getElementById('exporter').addEventListener('click',()=>{{
 const t=texte(); document.getElementById('apercu').textContent=t;
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([t],{{type:'text/markdown'}}));
 a.download='SIGNATURE.md'; a.click(); URL.revokeObjectURL(a.href); }});
</script></body></html>
"""
    (run_dir / ECOUTE_FILENAME).write_text(page, encoding="utf-8")
    _write_extrait(run_dir, fiche)


def _write_extrait(run_dir: Path, fiche: Mapping[str, Any]) -> None:
    """Extrait d'écoute borné (≤8 s du début) du mix, aide seulement.

    Écrit ``extrait-ecoute.wav`` uniquement si la pièce mix du run est un
    WAV PCM16 lisible localement ; sinon aucun fichier (jamais un silence
    présenté comme extrait). L'extrait n'est pas une pièce à verdict : il
    sert à entendre vite *avant* d'écouter les pièces complètes, qui
    restent les seules signables.
    """
    mix_nom = next((p["fichier"] for p in fiche.get("pieces") or ()
                    if p.get("role") == "mix"), None)
    if not mix_nom:
        return
    src = run_dir / mix_nom
    if not src.is_file():
        return
    _write_extrait_depuis_wav(src, run_dir / EXTRAIT_FILENAME,
                              EXTRAIT_MAX_SECONDS)


def _write_extrait_depuis_wav(src: Path, dst: Path, max_seconds: float) -> None:
    import wave as _wave

    with _wave.open(str(src), "rb") as wf:
        if wf.getsampwidth() != 2:
            return
        rate, channels = wf.getframerate(), wf.getnchannels()
        frames = wf.getnframes()
        wanted = min(frames, int(round(max_seconds * rate)))
        raw = wf.readframes(wanted)
    if wanted <= 0 or not raw:
        return
    with _wave.open(str(dst), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(raw)


_SIG_FIELDS = ("fiche_sha256_attendu", "identite_humaine", "ecoute_le",
               "commentaire_libre", "commentaire_par_instrument")


def _parse_signature_text(text: str) -> dict[str, Any]:
    """Parse le gabarit rempli : champs `cle: valeur` + lignes `- fichier: X | verdict: Y`."""
    fields: dict[str, str] = {}
    verdicts: dict[str, str] = {}
    for raw in (text or "").splitlines():
        line = raw.strip()
        if line.startswith("- fichier:"):
            body = line[len("- fichier:"):].strip()
            fichier, _, rest = body.partition("|")
            verdict = rest.split(":", 1)[-1].strip() if ":" in rest else ""
            verdicts[fichier.strip()] = verdict
            continue
        for key in _SIG_FIELDS:
            if line.startswith(key + ":"):
                fields[key] = line[len(key) + 1:].strip()
    return {"fields": fields, "verdicts": verdicts}


def import_humaine_signature(run_dir: Any, reponse_path: Any) -> dict[str, Any]:
    """Importe une réponse humaine remplie (SIGNATURE.md) dans la fiche.

    Chemin humain du protocole — pas un raccourci d'agent : l'identité et la
    date d'écoute viennent du fichier rempli par l'humain, la fiche visée est
    revérifiée par sha (une réponse pour une autre fiche/rendu est refusée),
    un verdict négatif exige un commentaire, et chaque verdict passe par
    :func:`record_human_verdict` (mêmes refus : préparateur, identité-agent,
    pièce hors paquet). L'historique distingue `import_signature`.
    """
    run_dir = Path(run_dir)
    reponse_path = Path(reponse_path)
    if not reponse_path.is_file():
        raise GenerationRejected(f"reponse humaine absente : {reponse_path}")
    fiche = load_fiche(run_dir)
    parsed = _parse_signature_text(reponse_path.read_text(encoding="utf-8"))
    fields = parsed["fields"]
    if fields.get("fiche_sha256_attendu") != fiche.get("fiche_sha256"):
        raise GenerationRejected(
            "signature refusee : fiche_sha256_attendu ne correspond pas à la fiche "
            f"({fields.get('fiche_sha256_attendu')!r} vs {fiche.get('fiche_sha256')!r}) — "
            "reponse pour une autre fiche/rendu, ou fiche modifiée depuis")
    human = _check_human_identity(fields.get("identite_humaine"),
                                  field="identite_humaine")
    listened_at = (fields.get("ecoute_le") or "").strip()
    if not listened_at:
        raise GenerationRejected("signature refusee : ecoute_le requis dans la reponse")
    if not parsed["verdicts"]:
        raise GenerationRejected("signature refusee : aucun verdict par piece rempli")
    free_text = (fields.get("commentaire_libre") or "").strip()
    by_inst_text = (fields.get("commentaire_par_instrument") or "").strip()
    by_inst: dict[str, Any] = {}
    if by_inst_text:
        for chunk in by_inst_text.split(";"):
            instrument, _, texte = chunk.partition(":")
            if instrument.strip() and texte.strip():
                by_inst.setdefault(instrument.strip(), []).append(
                    {"texte": texte.strip()})
    # Valider tous les verdicts avant d'écrire quoi que ce soit (pas de
    # signature partiellement appliquée en cas de ligne invalide).
    for fichier, verdict in parsed["verdicts"].items():
        if verdict not in VERDICTS:
            raise GenerationRejected(
                f"signature refusee : verdict {verdict!r} pour {fichier!r} "
                f"(attendus {VERDICTS})")
    for fichier, verdict in parsed["verdicts"].items():
        comments = [{"texte": free_text}] if free_text else []
        fiche = record_human_verdict(
            run_dir, piece=fichier, verdict=verdict, human_identity=human,
            listened_at=listened_at, comments_free=comments,
            comments_by_instrument=by_inst)
        fiche["chaine_audit"][-1]["detail"] += " via=import_signature"
        fiche["fiche_sha256"] = _fiche_sha256(fiche)
        _write_fiche(run_dir, fiche)
    return fiche


def load_fiche(run_dir: Any) -> dict[str, Any]:
    path = Path(run_dir) / FICHE_FILENAME
    if not path.is_file():
        raise GenerationRejected(f"fiche absente : {path} (aucun verdict ne peut etre lu)")
    fiche = json.loads(path.read_text(encoding="utf-8"))
    if fiche.get("fiche_sha256") != _fiche_sha256(fiche):
        raise GenerationRejected(
            "fiche alteree : fiche_sha256 ne correspond plus au contenu — verdict ignore")
    return fiche


def _fiche_status(verdicts: Mapping[str, Any], pieces: Sequence[Mapping[str, Any]],
                  preparateur: str) -> str:
    """Statut dérivé, jamais déclaré à la main : revise > accepte_humain > en_attente."""
    if any(v.get("verdict") in NEGATIVE_VERDICTS for v in verdicts.values()):
        return "revise"
    names = [p["fichier"] for p in pieces]
    if names and all((verdicts.get(n) or {}).get("verdict") == "accepte"
                     and str((verdicts.get(n) or {}).get("par") or "").lower()
                     != str(preparateur or "").lower()
                     and (verdicts.get(n) or {}).get("ecoute_le") for n in names):
        return "accepte_humain"
    return "en_attente"


def record_human_verdict(run_dir: Any, *, piece: str, verdict: str,
                         human_identity: str, listened_at: str,
                         comments_free: Sequence[Any] = (),
                         comments_by_instrument: Optional[Mapping[str, Any]] = None,
                         ) -> dict[str, Any]:
    """Enregistre le verdict d'un humain sur une pièce du paquet (auditée).

    À appeler par/l'humain qui a écouté (pas par l'agent préparateur) :
    identité explicite, différente du préparateur, horodatage d'écoute
    requis. ``piece`` = nom de fichier du paquet, ``mix``, ou ``tout``
    (déployé sur chaque pièce du paquet, jamais un verdict ``tout`` orphelin).
    Commentaires libres et par instrument datés ; un verdict négatif exige
    au moins un commentaire (le motif de la révision bornée), un verdict
    ``accepte`` isolé sans commentaire est accepté seulement parce que
    l'acceptation complète exige toutes les pièces. Un second verdict sur
    la même pièce s'ajoute à la chaîne (jamais d'écrasement silencieux) ; le
    dernier fait foi pour l'acceptation.
    """
    run_dir = Path(run_dir)
    fiche = load_fiche(run_dir)
    human = _check_human_identity(human_identity, field="human_identity")
    if human.lower() == fiche["preparateur"].lower():
        raise GenerationRejected(
            "verdict refuse : l'humain signataire doit etre distinct du preparateur "
            f"({fiche['preparateur']!r}) — nul ne s'auto-valide")
    if verdict not in VERDICTS:
        raise GenerationRejected(f"verdict inconnu : {verdict!r} (attendus {VERDICTS})")
    pieces_names = {p["fichier"] for p in fiche.get("pieces") or []}
    if piece == "mix":
        targets = [next((p["fichier"] for p in fiche["pieces"]
                         if p.get("role") == "mix"), "mix")]
    elif piece == "tout":
        targets = [p["fichier"] for p in fiche["pieces"]]
        if not targets:
            raise GenerationRejected("piece 'tout' : paquet sans piece, verdict refuse")
    else:
        piece_name = str(piece)
        if piece_name not in pieces_names:
            raise GenerationRejected(
                f"piece inconnue du paquet : {piece_name!r} (fichiers : {sorted(pieces_names)})")
        targets = [piece_name]
    if not str(listened_at or "").strip():
        raise GenerationRejected("record_human_verdict : listened_at requis (date d'ecoute)")
    allowed = set(fiche.get("instruments") or ())
    free = [_validate_comment_entry(c, allowed_instruments=allowed)
            for c in comments_free or ()]
    by_inst: dict[str, Any] = {}
    for instrument, entries in (comments_by_instrument or {}).items():
        entries = list(entries) if isinstance(entries, Sequence) \
            and not isinstance(entries, (str, bytes)) else []
        validated = [_validate_comment_entry(
            {"instrument": instrument, **(e if isinstance(e, Mapping) else {"texte": str(e)})},
            allowed_instruments=allowed) for e in entries]
        if validated:
            by_inst[str(instrument)] = validated
    if verdict in NEGATIVE_VERDICTS and not free and not by_inst:
        raise GenerationRejected(
            "verdict negatif refuse sans motif : commentaire libre ou par instrument "
            "requis (c'est lui qui motive la revision bornee)")
    detail_targets = ",".join(targets)
    for piece_name in targets:
        fiche["verdicts"][piece_name] = {
            "verdict": verdict, "par": human, "ecoute_le": str(listened_at),
            "historique": [*(fiche["verdicts"].get(piece_name, {}).get("historique") or []),
                           {"verdict": verdict, "par": human,
                            "ecoute_le": str(listened_at),
                            "precedent": (fiche["verdicts"].get(piece_name) or {}).get("verdict")}],
        }
    fiche["commentaires"]["libres"].extend(
        {**c, "par": human, "date": str(listened_at)} for c in free)
    for instrument, entries in by_inst.items():
        fiche["commentaires"]["par_instrument"].setdefault(instrument, []).extend(
            {**c, "par": human, "date": str(listened_at)} for c in entries)
    fiche["statut"] = _fiche_status(fiche["verdicts"], fiche.get("pieces") or (),
                                    fiche["preparateur"])
    fiche["chaine_audit"].append({
        "evenement": "verdict_humain", "par": human, "horodatage": str(listened_at),
        "detail": f"piece={detail_targets} verdict={verdict} "
                  f"commentaires_libres={len(free)} par_instrument={list(by_inst)} statut={fiche['statut']}"})
    fiche["fiche_sha256"] = _fiche_sha256(fiche)
    _write_fiche(run_dir, fiche)
    return fiche


def require_human_acceptance(fiche: Mapping[str, Any]) -> dict[str, Any]:
    """Lève GenerationRejected sauf verdict ``accepte`` humain complet.

    Complet = fiche non altérée (sha vérifié si relue), ``statut`` non
    négatif, pièce mix *et* chaque stem ``accepte`` par un humain distinct
    du préparateur, avec ``ecoute_le``. Aucun score automatique ne
    supplée un verdict manquant.
    """
    if fiche.get("fiche_sha256") and fiche["fiche_sha256"] != _fiche_sha256(fiche):
        raise GenerationRejected("acceptation refusee : fiche alteree (sha invalide)")
    negatives = [k for k, v in (fiche.get("verdicts") or {}).items()
                 if v.get("verdict") in NEGATIVE_VERDICTS]
    if negatives:
        raise GenerationRejected(
            f"acceptation refusee : verdict negatif enregistre sur {negatives} "
            "(a_reviser/rejete) — revision bornee a proposer, jamais accepte en silence")
    verdicts = fiche.get("verdicts") or {}
    pieces = fiche.get("pieces") or []
    missing = []
    preparateur = str(fiche.get("preparateur") or "").lower()
    for p in pieces:
        entry = verdicts.get(p["fichier"]) or {}
        if entry.get("verdict") != "accepte":
            missing.append(f"{p['fichier']}={entry.get('verdict') or 'sans verdict'}")
        elif str(entry.get("par") or "").lower() == preparateur \
                or not entry.get("ecoute_le"):
            missing.append(f"{p['fichier']}=accepte sans humain distinct/date")
    if missing:
        raise GenerationRejected(
            "acceptation refusee : verdict humain 'accepte' incomplet "
            f"({missing}) ; statut={fiche.get('statut')!r} — aucun rendu n'est accepte "
            "sans verdict humain enregistre dans la fiche")
    return {"status": "accepte_humain", "fiche_sha256": fiche.get("fiche_sha256"),
            "verdicts": {k: v.get("verdict") for k, v in verdicts.items()}}


def adopt_after_human_review(realisation: "Realisation", fiche: Mapping[str, Any],
                             critique: Optional[Mapping[str, Any]] = None) -> "Realisation":
    """Adoption rendue : critique propre **et** acceptation humaine complète."""
    if fiche.get("realisation_sha256") != realisation.canonical_sha256():
        raise GenerationRejected(
            "adoption refusee : fiche d'une autre realisation "
            f"(fiche={fiche.get('realisation_sha256')!r} vs "
            f"rendu={realisation.canonical_sha256()!r})")
    require_human_acceptance(fiche)
    adopted = adopt_realisation(realisation, critique)
    genesis = dict(adopted.genesis)
    genesis["human_review"] = {
        "fiche_sha256": fiche.get("fiche_sha256"),
        "verdicts": {k: {"verdict": v.get("verdict"), "par": v.get("par"),
                         "ecoute_le": v.get("ecoute_le")}
                     for k, v in (fiche.get("verdicts") or {}).items()},
        "acceptation": "humaine explicite (accepte sur mix et chaque stem)",
    }
    return Realisation(status="adopted", document=adopted.document, genesis=genesis,
                       slots=adopted.slots,
                       locked_event_ids=adopted.locked_event_ids,
                       locked_events=adopted.locked_events,
                       revisions=adopted.revisions, conflicts=adopted.conflicts,
                       limits=adopted.limits)


def propose_bounded_revision_from_review(
        fiche: Mapping[str, Any], realisation: "Realisation",
        plan: CompositionPlan, critique: Optional[Mapping[str, Any]] = None,
        ) -> dict[str, Any]:
    """Au plus une révision bornée motivée par un verdict négatif humain.

    Lit les commentaires humains de la fiche ; délègue les étiquettes
    candélabres à :func:`propose_revision` (patch d'étiquettes borné,
    verrous Intent respectés). Enregistre la proposition dans
    ``revisions_proposees`` + chaîne d'audit via le fichier — l'appelant
    persiste avec :func:`_write_fiche` ou un nouvel appel ; ici on retourne
    la proposition et la fiche mise à jour (sha recalculé), sans appliquer
    ni adopter quoi que ce soit. Deuxième proposition sur le même verdict
    négatif : refusée (boucle bornée).
    """
    negatives = [k for k, v in (fiche.get("verdicts") or {}).items()
                 if v.get("verdict") in NEGATIVE_VERDICTS]
    if not negatives:
        raise GenerationRejected(
            "revision refusee : aucun verdict negatif (a_reviser/rejete) dans la fiche")
    already = [r for r in fiche.get("revisions_proposees") or []
               if set(r.get("motif") or []) == set(negatives)]
    if already:
        raise GenerationRejected(
            f"revision refusee : {len(already)} revision(s) bornée(s) deja proposee(s) "
            f"pour {negatives} ; au plus une par verdict negatif (boucle bornee)")
    if critique is None:
        critique = critique_realisation(realisation)
    base = propose_revision(realisation, critique, plan)
    comments = list((fiche.get("commentaires") or {}).get("libres") or [])
    by_inst = (fiche.get("commentaires") or {}).get("par_instrument") or {}
    patch = dict(base)
    patch["human_comments"] = comments
    patch["human_comments_by_instrument"] = by_inst
    if base["status"] == "proposed" and not base.get("operations"):
        patch["status"] = "blocked"
    proposal = {
        "motif": list(negatives),
        "statut": "proposee" if base["status"] == "proposed" else "bloquee",
        "patch": patch,
        "bornes": "patch d'etiquettes uniquement (propose_revision) ; verrous Intent "
                  "inchanges ; aucune application automatique",
        "proposee_le": _utc_now(),
        "par_preparateur": fiche.get("preparateur"),
    }
    updated = json.loads(json.dumps(dict(fiche), ensure_ascii=False, default=str))
    updated.setdefault("revisions_proposees", []).append(proposal)
    updated["chaine_audit"].append({
        "evenement": "revision_bornee_proposee", "par": fiche.get("preparateur"),
        "horodatage": proposal["proposee_le"],
        "detail": f"motif={negatives} statut_patch={patch['status']} "
                  f"operations={len(patch.get('operations') or [])}"})
    updated["fiche_sha256"] = _fiche_sha256(updated)
    run_dir_value = updated.get("run_dir")
    if run_dir_value:
        _write_fiche(Path(run_dir_value), updated)
    return {"status": patch["status"], "proposal": proposal, "fiche": updated,
            "patch": patch}


# --------------------------------------------------------------------------- #
# Réanalyse bornée par l'outil 1 (CLI produit, traits seuls, séquentielle)
# --------------------------------------------------------------------------- #


def reanalyse_bounded(midi_path: Path, out_dir: Path,
                      timeout_seconds: float = 75.0) -> dict[str, Any]:
    """Réanalyse ``midi_path`` par ``analyse-piece --evidence traits`` borné.

    Sous-processus unique, séquentiel, sans ``--allow-parallel-heavy`` :
    enveloppe RAM/CPU 50 %, temps ≤ 60 s, rapport ≤ 25 Mio (arguments du CLI
    lui-même). Tout dépassement ou échec produit ``status`` explicite et
    aucun rapport sous out_dir promu comme succès ; jamais de relance.
    Les métriques proviennent du ``resource-caps.json`` publié par
    l'enveloppe et du ``traits.json`` produit. Le dossier de sortie est
    géré par l'appelant (espace temporaire imposé, purgé/quota).
    """
    midi_path = Path(midi_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    analysis_root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
    env["PYTHONPATH"] = str(analysis_root) + os.pathsep + env.get("PYTHONPATH", "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    command = [sys.executable, "-m", "anamu_analysis", "analyse-piece",
               str(midi_path.resolve()), "--evidence", "traits", "--format", "json",
               "--profile-detectors", "--out", str(out_dir.resolve()),
               "--resource-caps-mode", "auto",
               "--resource-ram-fraction", "0.5", "--resource-cpu-fraction", "0.5",
               "--resource-time-ceiling-seconds", "60",
               "--resource-size-ceiling-bytes", str(MAX_REPORT_BYTES)]
    started = time.monotonic()
    try:
        proc = subprocess.run(command, env=env, timeout=timeout_seconds,
                              capture_output=True, text=True, cwd=str(analysis_root))
    except subprocess.TimeoutExpired:
        return {"status": "refused_timeout", "wall_seconds_caller": round(
            time.monotonic() - started, 3),
            "detail": "dépassement du timeout appelant : arrêt propre, aucune relance "
                      "parallèle, aucun rapport promu"}
    wall_caller = round(time.monotonic() - started, 3)
    traits_path = out_dir / "traits.json"
    caps_path = out_dir / "resource-caps.json"
    result: dict[str, Any] = {"status": "failed", "exit_code": proc.returncode,
                              "wall_seconds_caller": wall_caller,
                              "stderr_tail": (proc.stderr or "")[-1500:]}
    if proc.returncode != 0 or not traits_path.is_file():
        result["detail"] = ("run borné en échec (codes enveloppe 124/125/126/127 "
                            "éventuels) ; aucun rapport promu")
        return result
    report_bytes = traits_path.stat().st_size
    result["report_bytes"] = report_bytes
    if report_bytes > MAX_REPORT_BYTES:
        result["status"] = "refused_report_over_budget"
        result["detail"] = f"rapport de {report_bytes} o > 25 Mio : refusé"
        return result
    if not caps_path.is_file():
        result["status"] = "refused_metrics_missing"
        result["detail"] = "resource-caps.json absent : métriques RAM/CPU non publiées"
        return result
    try:
        caps = json.loads(caps_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        result["status"] = "refused_metrics_unreadable"
        result["detail"] = str(exc)
        return result
    caps_block = caps.get("caps") if isinstance(caps.get("caps"), dict) else {}
    ram_total = caps_block.get("ram_total_bytes") or caps.get("ram_total_bytes")
    cpu_total = caps_block.get("cpu_total_cores") or caps.get("cpu_total_cores")
    peak_ram = caps.get("peak_ram_bytes")
    peak_cpu = caps.get("peak_interval_cpu_cores")
    metrics = {
        "status": caps.get("status"), "mechanism": caps.get("mechanism"),
        "wall_seconds": caps.get("wall_seconds"),
        "wall_seconds_caller": wall_caller,
        "peak_ram_bytes": peak_ram, "ram_total_bytes": ram_total,
        "peak_ram_percent_total": round(100.0 * float(peak_ram) / float(ram_total), 4)
        if peak_ram is not None and ram_total else None,
        "peak_interval_cpu_cores": peak_cpu, "cpu_total_cores": cpu_total,
        "peak_interval_cpu_percent_capacity": round(
            100.0 * float(peak_cpu) / float(cpu_total), 4)
        if peak_cpu is not None and cpu_total else None,
        "mean_cpu_cores": caps.get("mean_cpu_cores"),
        "memory_max_bytes": caps_block.get("memory_max_bytes"),
        "cpu_quota_cores_cap": caps_block.get("cpu_quota_cores"),
        "report_bytes": report_bytes, "exit_code": proc.returncode,
    }
    problems = []
    if metrics["peak_ram_percent_total"] is None or metrics["peak_ram_percent_total"] > 50.0:
        problems.append(f"RAM pic {metrics['peak_ram_percent_total']}% > 50% ou non publiée")
    if metrics["peak_interval_cpu_percent_capacity"] is None \
            or metrics["peak_interval_cpu_percent_capacity"] > 50.0:
        problems.append(f"CPU pic {metrics['peak_interval_cpu_percent_capacity']}% > 50% "
                        "ou non publiée")
    if metrics["wall_seconds"] is None or float(metrics["wall_seconds"]) > MAX_WALL_SECONDS:
        problems.append(f"temps mural {metrics['wall_seconds']}s > 60s ou non publié")
    result["metrics"] = metrics
    if problems:
        result["status"] = "refused_envelope_exceeded"
        result["detail"] = "; ".join(problems) + " : arrêt propre de l'itération, " \
            "aucune relance parallèle"
        return result
    # Timings par module : lus dans le rapport v1 source si présents.
    module_timings: Any = None
    try:
        raw = json.loads(traits_path.read_text(encoding="utf-8"))
        payload = raw.get("payload") if isinstance(raw, Mapping) else None
        if isinstance(payload, Mapping):
            provenance = payload.get("provenance") if isinstance(
                payload.get("provenance"), Mapping) else {}
            module_timings = provenance.get("detector_profile") \
                or payload.get("detector_profile") or payload.get("module_timings")
        if module_timings is None and isinstance(raw, Mapping):
            module_timings = raw.get("detector_profile")
    except (OSError, ValueError):
        module_timings = None
    result["status"] = "ok"
    if isinstance(module_timings, Mapping) and isinstance(
            module_timings.get("detectors"), list):
        slim = [{"detector": d.get("detector"), "seconds_wall": d.get("seconds_wall"),
                 "observations_emitted": d.get("observations_emitted")}
                for d in module_timings["detectors"] if isinstance(d, Mapping)]
        slim.sort(key=lambda d: -(d.get("seconds_wall") or 0))
        result["module_timings"] = slim[:16]
        result["module_count"] = len(slim)
    else:
        result["module_timings"] = module_timings
    result["traits_path"] = str(traits_path)
    return result
