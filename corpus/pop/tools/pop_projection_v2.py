#!/usr/bin/env python3
"""Extracteur MIDI-direct borné des projections pop v2 (chantier 56).

Contribution à l'usage idéal : pour que le lookup puisse répondre en langage
musical humain (« en tempo médian », « en quelles métriques », « quelle
batterie », densités par canal), ce module mesure **dans le fichier MIDI**
les valeurs observées que le niveau d'évidence ``traits`` ne porte pas —
tempo en tête en double unité bpm/µs-noire, signatures métriques, durée,
histogramme des touches du canal 9, patron rythmique de basse, densités,
étendues de hauteurs et vélocités par canal — directement dans le dict de
projection retourné. Aucune écriture hors de ce dict. La fonction
:func:`assemble_projection` ajoute la moitié qui vient de l'analyse —
effectifs de traits par détecteur et répétitions mesurées (comptes des
5 kinds fermés, positions de début de scope en ticks) lues dans un rapport
``analyse-piece --evidence traits`` avant sa purge, comme en r54.5 — aux
agrégats MIDI-directs, sous le budget commun de 65 536 octets sérialisés :
les facettes du lookup humain gardent leur preuve d'analyse pendant que
les valeurs observées deviennent interrogeables.

Contrat : ``corpus/pop/projection-v2/schema.json`` (+ ``schema.md``), schéma
``anamu-pop-projection/v2``. Ce module produit la **partie MIDI-directe**
du schéma (:func:`extract_midi_direct`) et son **assemblage complet**
(:func:`assemble_projection`, identité catalogue incluse) :

- une passe unique sur les notes de ``midi_io.read_midi`` : seuls des comptes
  agrégés bornés sont conservés (histogrammes par canal — touches canal 9,
  hauteurs, vélocités — et compteurs du patron de basse) ; aucune liste de
  notes n'est matérialisée ni conservée ;
- chaque champ est toujours rendu : valeur observée, ou ``{"non_porte": …}``
  avec une raison prise dans la liste fermée du schéma, ou tableau/compteur
  vide publié selon la politique du champ — jamais une valeur estimée, jamais
  le défaut SMF 500 000 µs/noire présenté comme déclaré (il n'intervient que
  dans ``duree_secondes``, toujours nommé par ``duree_secondes_base``) ;
- un fichier illisible (mido en erreur, type 2, division SMPTE, delta
  négatif) ou non conforme au sha256 catalogue attendu lève
  :class:`ProjectionV2Refusal` nommée — jamais une valeur inventée ;
- dépassement d'une borne de cardinalité du schéma ou sérialisation compacte
  de la partie MIDI > 65 536 octets : refus nommé
  ``projection_v2_trop_volumineuse``, jamais de troncature.
- assemblage complet : rapport illisible (JSON invalide, lecture compacte
  en échec, ``traits`` absent/non-liste, ``schema_version`` absent) →
  refus nommé ``rapport_traits_illisible`` ; ``tonalite_mode`` /
  ``degres_distincts`` remplis **seulement** si le rapport porte, pour la
  pièce entière, un trait non candidat (claim_level hors
  conditional/candidat) avec ``tonic_pc`` explicite 0..11 et ``mode`` fermé —
  au niveau d'évidence ``traits`` les charges ``observed`` sont
  ``not_provided``, donc les champs restent ``non_porte``
  ``pas_de_centre_tonal_etabli`` sauf preuve contraire dans le rapport ;
  jamais dérivés de l'histogramme de hauteurs. Répétitions mesurées :
  comptes des 5 kinds fermés et positions de début de scope bornées à 512,
  jamais nommées couplet/refrain ; au-delà de toute borne de cardinalité
  des champs traits ou sérialisation complète > 65 536 octets → refus
  nommé ``projection_v2_trop_volumineuse``, jamais de projection tronquée
  présentée comme complète.

Interprétations publiées ici (le schéma laisse ces points à la passe) :

- médiane tempo pondérée : les durées en ticks de chaque valeur µs/noire
  déclarée dédupliquée sont sommées par valeur, puis médiane inférieure
  pondérée (première valeur triée dont le cumul atteint ``(total+1)//2``) ;
  poids total nul → médiane non pondérée inférieure des événements
  dédupliqués. Les conflits simultanés restent des événements distincts.
- ``duree_secondes`` suit l'horloge publiée ``TempoClock`` : à tick égal,
  la dernière valeur déclarée par tick dans l'ordre ``(tick, µs)`` l'emporte
  dans la carte ; le nombre de conflits reste publié à part.
- patron de basse : méthode publiée de ``rhythmic_observations`` (grille en
  croches, régions de signature disjointes, partition ``(track, channel)``
  hors canal 9 de médiane de hauteur la plus basse parmi partitions à attaque
  sur grille dans les mesures complètes, départage ``(track, channel)``
  croissant). ``par_signature`` est regroupé par couple de signature (les
  régions disjointes de même signature additionnent attaques et mesures) ;
  ``partition_basse_selectionnee`` compare les partitions retenues **par
  région**. Quand aucun patron n'est porté, les deux champs portent le même
  ``non_porte`` nommé.
- ``tonalite_mode`` / ``degres_distincts`` : ``non_porte``
  ``pas_de_centre_tonal_etabli`` par défaut, comme l'impose le schéma tant
  qu'aucun détecteur n'établit de centre tonal. À l'assemblage, le portage
  n'est décidé que par la condition exacte du schéma lue dans les traits
  (``_tonalite_depuis_traits``) ; les degrés, quand le centre est porté,
  sont les intervalles mod 12 des hauteurs **portées par les traits**
  (``_hauteurs_depuis_traits``), jamais recalculés ici depuis les notes MIDI —
  sans hauteur portée par les traits, ``degres_distincts`` reste
  ``non_porte`` même si ``tonalite_mode`` est porté.
- assemblage traits : agrégation par les primitives publiées de
  ``analysis/validation/r54_pop_lot100.py`` (``facet_aggregate`` restreinte à
  ``kind``/``detector``/``count``) importées à la demande, jamais
  réimplémentées ; les positions de début des répétitions sont relues des
  scopes par la même lecture publiée (``scope_span_ticks`` de r54) ; les
  traits sans début de scope résolu ne contribuent aucune position (comme
  ``family_facets``), mais restent comptés dans les comptes par kind. Les
  degrés, quand le centre est porté, sont les intervalles mod 12 des
  hauteurs **portées par les traits** (charges ``observed``), jamais
  recalculés depuis les notes MIDI — sans hauteur portée par les traits,
  ``degres_distincts`` reste ``non_porte`` même si ``tonalite_mode`` est
  porté.

Validation bornée (sorties stdout seulement) ::

    timeout 300 python3 corpus/pop/tools/pop_projection_v2.py \
        --self-check corpus/pop/lot100/selection.json

lit les 3 premières chansons du lot depuis
``~/projects/anamu-data/pop/lot-01/``, vérifie sha256, bornes et taille
sérialisée, confronte le tempo publié à une relecture mido indépendante
des événements ``set_tempo`` (déduplication, médianes/étendues/badges,
conversion µs/noire→bpm revérifiée), puis rejoue ``analyse-piece``
borné (enveloppe r54.5 : 60 s, 25 Mio, RAM/CPU ≤ 50 %) sur chaque
chanson, assemble la projection complète depuis le rapport lu avant
purge, revérifie l'indépendance des deux moitiés (comptes refaits par
compteur brut sans les primitives r54, positions relues des scopes,
budget complet) et purge chaque rapport.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path

# Le code du dépôt vit sous <racine>/analysis ; l'ajouter si PYTHONPATH ne
# le contient pas encore (exécution directe depuis le worktree).
_REPO_ROOT = Path(__file__).resolve().parents[3]
_ANALYSIS_DIR = _REPO_ROOT / "analysis"
if _ANALYSIS_DIR.is_dir() and str(_ANALYSIS_DIR) not in sys.path:
    sys.path.insert(0, str(_ANALYSIS_DIR))

import mido  # noqa: E402

from anamu_analysis.midi_io import read_midi  # noqa: E402
from anamu_analysis.tempo_relations import DEFAULT_QUARTER_US, TempoClock  # noqa: E402

SCHEMA = "anamu-pop-projection/v2"
BUDGET_BYTES = 65536
TEMPO_CONVERSION = "bpm = 60000000 / microseconds_per_quarter"
PROVENANCE_METHODE = (
    "analyse-piece --evidence traits (profil unknown) + passe MIDI-direct bornee midi_io.read_midi"
)

# Raisons fermées du schéma (corpus/pop/projection-v2/schema.json).
REASONS_NON_PORTE = frozenset({
    "aucun_evenement_tempo_declare",
    "aucune_signature_metrique_declaree",
    "aucune_note",
    "aucune_note_canal_9",
    "signature_metrique_non_eligible_grille_huitiemes",
    "aucune_mesure_complete_dans_region_eligible",
    "aucune_partition_de_basse_eligible",
    "conflits_signatures_metriques_simultanees",
    "poids_temporel_nul",
    "pas_de_centre_tonal_etabli",
    "duree_ticks_nulle",
    "aucun_trait_de_repetition",
    "partitions_basses_differentes_selon_region",
})

# Refus nommés au niveau fichier (distincts des raisons non_porte fermées).
REFUS_TROP_VOLUMINEUSE = "projection_v2_trop_volumineuse"
REFUS_ILLISIBLE = "fichier_midi_illisible"
REFUS_TYPE_2 = "midi_type_2_non_supporte"
REFUS_SMPTE = "division_smpte_non_ppq"
REFUS_SHA = "sha256_non_conforme"

# Bornes de cardinalité du schéma, partie MIDI.
MAX_TEMPO_CHANGEMENTS = 64
MAX_SIGNATURES_DISTINCTES = 16
MAX_SIGNATURES_CHANGEMENTS = 64
MAX_PATRON_SIGNATURES = 16
MAX_PATRON_SLOTS = 24

# Bornes de cardinalité du schéma, moitié traits (assemblage).
MAX_REPETITION_POSITIONS = 512
MAX_EFFECTIFS_COUPS = 96
MAX_KIND_CARACTERES = 40
MAX_DETECTOR_CARACTERES = 32
MAX_TITRE_ARTISTE_OCTETS = 256
MAX_SCHEMA_VERSION_CARACTERES = 32

# Les 5 kinds fermés de répétitions mesurées (REPETITION_KINDS de
# analysis/validation/r54_pop_lot100.py, contrat de la projection v2).
REPETITION_KINDS = (
    "source_partition_recurrence",
    "source_partition_maximal_recurrence",
    "source_partition_recurrence_scope",
    "measure_period_recurrence",
    "hypermetric_dynamic_recurrence",
)

# Modes fermés de tonalite_mode (TONAL_SCALE_VARIANTS / schéma v2).
MODES_TONAUX_FERMES = frozenset({
    "major", "natural_minor", "harmonic_minor", "melodic_minor",
})

# Refus nommés de la moitié traits / de l'assemblage (comptables par le rejeu).
REFUS_RAPPORT_ILLISIBLE = "rapport_traits_illisible"
REFUS_RUN_ANALYSE = "run_analyse_piece_en_echec"
REFUS_RAPPORT_ABSENT = "rapport_traits_absent"
REFUS_DEPASSEMENT_ENVELOPPE = "depassement_enveloppe_analyse"
REFUS_PURGE = "purge_rapport_echouee"

# Champs MIDI-directs rendus par extract_from_features / extract_midi_direct,
# dans l'ordre du schéma v2 (tempo en tête après ticks_per_quarter).
MIDI_FIELD_NAMES = (
    "ticks_per_quarter",
    "tempo",
    "signatures_metriques",
    "duree_ticks",
    "duree_noires",
    "duree_secondes",
    "duree_secondes_base",
    "tonalite_mode",
    "degres_distincts",
    "batterie_canal_9",
    "patron_basse",
    "densites_par_canal",
    "etendues_hauteurs_par_canal",
    "velocites_par_canal",
)


class ProjectionV2Refusal(ValueError):
    """Refus nommé d'une chanson/v2 : aucune valeur estimée n'est produite."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


def _non_porte(raison: str) -> dict:
    if raison not in REASONS_NON_PORTE:
        raise ValueError(f"raison non fermée: {raison}")
    return {"non_porte": raison}


def _bpm(us_per_quarter: float) -> float:
    return round(60000000 / us_per_quarter, 3)


def _nombre(valeur):
    """Entier si la valeur est entière, nombre sinon (médianes demi-entières)."""
    f = float(valeur)
    return int(f) if f.is_integer() else f


def _kth_from_hist(hist, k: int) -> int:
    """k-ième valeur (0-based) d'un histogramme borné, sans liste expanded."""
    acc = 0
    for valeur, compte in enumerate(hist):
        acc += compte
        if k < acc:
            return valeur
    raise IndexError(k)


def _median_from_hist(hist):
    total = sum(hist)
    if total == 0:
        return None
    if total % 2:
        return _kth_from_hist(hist, total // 2)
    return _nombre((_kth_from_hist(hist, total // 2 - 1) + _kth_from_hist(hist, total // 2)) / 2)


def _median_x2_from_hist(hist) -> int:
    """Deux fois la médiane (comparaison exacte sans flottant)."""
    total = sum(hist)
    if total % 2:
        return 2 * _kth_from_hist(hist, total // 2)
    return _kth_from_hist(hist, total // 2 - 1) + _kth_from_hist(hist, total // 2)


def _weighted_median_us(events, end_tick: int):
    """Médiane pondérée par durée en ticks sur événements dédupliqués.

    ``events`` : [(tick, us)] dédupliqués triés par (tick, us). Le poids d'un
    événement court jusqu'au tick de l'événement suivant (dernier événement
    jusqu'à ``end_tick``) ; les poids sont sommés par valeur µs. Repli :
    médiane non pondérée inférieure si le poids total est nul.
    """
    poids_par_valeur: dict[int, int] = {}
    for i, (tick, us) in enumerate(events):
        suivant = events[i + 1][0] if i + 1 < len(events) else end_tick
        poids_par_valeur[us] = poids_par_valeur.get(us, 0) + max(0, suivant - tick)
    total = sum(poids_par_valeur.values())
    if total > 0:
        seuil = (total + 1) // 2
        cumul = 0
        for us in sorted(poids_par_valeur):
            cumul += poids_par_valeur[us]
            if cumul >= seuil:
                return us
    valeurs = sorted(us for _, us in events)
    return valeurs[(len(valeurs) - 1) // 2]


def _bloc_tempo(features, end_tick: int) -> dict:
    declares = sorted({(e["tick"], e["microseconds_per_quarter"])
                       for e in features["tempo_events"]})
    par_tick: dict[int, set] = {}
    for tick, us in declares:
        par_tick.setdefault(tick, set()).add(us)
    conflits = sum(1 for valeurs in par_tick.values() if len(valeurs) >= 2)

    changements_positions = []
    nombre_changements = 0
    precedent = None
    for tick, us in declares:
        if precedent is not None and us != precedent:
            nombre_changements += 1
            changements_positions.append(tick)
        precedent = us

    if declares:
        mediane_us = _weighted_median_us(declares, end_tick)
        us_min = min(us for _, us in declares)
        us_max = max(us for _, us in declares)
        mediane = {"mediane_us_per_quarter": mediane_us, "mediane_bpm": _bpm(mediane_us)}
        etendue_us = [us_min, us_max]
        etendue_bpm = [_bpm(us_max), _bpm(us_min)]
    else:
        mediane = {"mediane_us_per_quarter": _non_porte("aucun_evenement_tempo_declare"),
                   "mediane_bpm": _non_porte("aucun_evenement_tempo_declare")}
        etendue_us = _non_porte("aucun_evenement_tempo_declare")
        etendue_bpm = _non_porte("aucun_evenement_tempo_declare")

    return {
        **mediane,
        "etendue_us_per_quarter": etendue_us,
        "etendue_bpm": etendue_bpm,
        "nombre_evenements_declares": len(declares),
        "nombre_changements": nombre_changements,
        "conflits_simultanes": conflits,
        "changements": [{"tick": tick, "us_per_quarter": us, "bpm": _bpm(us)}
                        for tick, us in declares],
        "positions_changement_ticks": changements_positions,
        "conversion": TEMPO_CONVERSION,
    }


def _bloc_signatures(features) -> dict:
    declares = sorted({(e["tick"], e["numerator"], e["denominator"])
                       for e in features["time_signature_events"]})
    par_tick: dict[int, set] = {}
    premiere: dict[tuple[int, int], int] = {}
    for tick, num, den in declares:
        par_tick.setdefault(tick, set()).add((num, den))
        couple = (num, den)
        if couple not in premiere or tick < premiere[couple]:
            premiere[couple] = tick
    conflits = sum(1 for couples in par_tick.values() if len(couples) >= 2)

    positions = []
    nombre_changements = 0
    precedent = None
    for tick, num, den in declares:
        couple = (num, den)
        if precedent is not None and couple != precedent:
            nombre_changements += 1
            positions.append(tick)
        precedent = couple

    distinctes = sorted(premiere)
    return {
        "distinctes": [{"numerator": num, "denominator": den} for num, den in distinctes],
        "positions_premiere_occurrence": [premiere[c] for c in distinctes],
        "nombre_evenements_declares": len(declares),
        "nombre_changements": nombre_changements,
        "positions_changement_ticks": positions,
        "conflits_simultanes": conflits,
    }


def _durees(features, tempo_declares, end_tick: int, ppq: int):
    duree_noires = float(round(end_tick / ppq, 6)) if ppq > 0 else 0.0
    horloge = TempoClock(ppq, tempo_declares)
    duree_secondes = float(round(horloge.at(end_tick) / 1000000, 6))
    if not tempo_declares:
        base = "defaut_smf_500000_us_per_quarter_non_declare"
    elif any(tick == 0 for tick, _ in tempo_declares):
        base = "declare"
    else:
        base = "mixte_declare_et_defaut_smf"
    return duree_noires, duree_secondes, base


def _regions_basse(features, end_tick: int, ppq: int):
    """Régions de signature disjointes et compteurs du patron de basse.

    Retourne (etat, regions) où etat vaut None si au moins une région
    éligible existe, sinon la raison fermée de l'absence. Les compteurs par
    partition restent bornés : histogramme de hauteurs (128), et par slot au
    plus 24 couples (dernière mesure vue, nombre de mesures attaquées) — les
    notes d'une même partition (track, channel) arrivent en ordre de tick
    croissant dans ``features['notes']`` (lecture ``read_midi``, piste par
    piste), donc la présence par mesure/slot se compte sans ensemble de
    mesures conservé.
    """
    meters: dict[int, set] = {}
    for e in features["time_signature_events"]:
        meters.setdefault(e["tick"], set()).add((e["numerator"], e["denominator"]))
    if not meters:
        return "aucune_signature_metrique_declaree", []
    if any(len(couples) != 1 for couples in meters.values()):
        return "conflits_signatures_metriques_simultanees", []

    starts = sorted(meters)
    regions = []
    vu_non_eligible = False
    vu_sans_mesure = False
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else end_tick
        num, den = next(iter(meters[start]))
        if den not in (4, 8) or not 1 <= num <= 12 or ppq % 2:
            vu_non_eligible = True
            continue
        unit = ppq // 2
        slots = num * (8 // den)
        bar_len = slots * unit
        bar_count = max(0, (end - start) // bar_len)
        if bar_count == 0:
            vu_sans_mesure = True
            continue
        regions.append({
            "start": start, "num": num, "den": den, "unit": unit,
            "slots": slots, "bar_len": bar_len, "bar_count": bar_count,
            "complete_end": start + bar_count * bar_len,
            "parts": {},  # (track, channel) -> compteurs bornés
        })
    if not regions:
        if vu_sans_mesure:
            return "aucune_mesure_complete_dans_region_eligible", []
        return "signature_metrique_non_eligible_grille_huitiemes", []
    return None, regions


def _accumuler_note_basse(regions, starts, note) -> None:
    tick = note["onset_tick"]
    idx = bisect_right(starts, tick) - 1
    if idx < 0:
        return
    region = regions[idx]
    if not (region["start"] <= tick < region["complete_end"]):
        return
    if (tick - region["start"]) % region["unit"] != 0:
        return
    channel = note["channel"]
    if channel == 9:
        return
    cle = (note["track"], channel)
    part = region["parts"].get(cle)
    if part is None:
        part = {
            "hauteurs": [0] * 128,
            "slot_derniere_mesure": [None] * region["slots"],
            "slot_mesures_attaquees": [0] * region["slots"],
        }
        region["parts"][cle] = part
    part["hauteurs"][note["midi_key"]] += 1
    slot = ((tick - region["start"]) % region["bar_len"]) // region["unit"]
    mesure = (tick - region["start"]) // region["bar_len"]
    if part["slot_derniere_mesure"][slot] != mesure:
        part["slot_derniere_mesure"][slot] = mesure
        part["slot_mesures_attaquees"][slot] += 1


def _verifier_bornes(bloc_midi: dict, budget: int = BUDGET_BYTES) -> int:
    """Refus nommé si une cardinalité du schéma ou la taille est dépassée.

    Retourne la taille sérialisée compacte de la partie MIDI.
    """
    tempo = bloc_midi["tempo"]
    if len(tempo["changements"]) > MAX_TEMPO_CHANGEMENTS:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"tempo.changements: {len(tempo['changements'])} > {MAX_TEMPO_CHANGEMENTS}")
    if len(tempo["positions_changement_ticks"]) > MAX_TEMPO_CHANGEMENTS:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"tempo.positions_changement_ticks: {len(tempo['positions_changement_ticks'])}")
    sig = bloc_midi["signatures_metriques"]
    if len(sig["distinctes"]) > MAX_SIGNATURES_DISTINCTES:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"signatures distinctes: {len(sig['distinctes'])} > {MAX_SIGNATURES_DISTINCTES}")
    if len(sig["positions_changement_ticks"]) > MAX_SIGNATURES_CHANGEMENTS:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"signatures.positions_changement_ticks: {len(sig['positions_changement_ticks'])}")
    patron = bloc_midi["patron_basse"]["par_signature"]
    if isinstance(patron, list):
        if len(patron) > MAX_PATRON_SIGNATURES:
            raise ProjectionV2Refusal(
                REFUS_TROP_VOLUMINEUSE,
                f"patron_basse.par_signature: {len(patron)} > {MAX_PATRON_SIGNATURES}")
        for entree in patron:
            if len(entree["attaques_par_slot"]) > MAX_PATRON_SLOTS:
                raise ProjectionV2Refusal(
                    REFUS_TROP_VOLUMINEUSE,
                    f"patron_basse slots: {len(entree['attaques_par_slot'])}")
    taille = len(json.dumps(bloc_midi, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8"))
    if taille > budget:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"partie MIDI sérialisée: {taille} > {budget} octets")
    return taille


def extract_from_features(features: dict, budget_bytes: int = BUDGET_BYTES) -> dict:
    """Partie MIDI-directe v2 depuis les features de ``midi_io.read_midi``.

    Une passe sur ``features['notes']`` alimente tous les histogrammes
    bornés (canal 9, hauteurs/vélocités par canal, patron de basse) ; les
    événements tempo/signatures sont traités par listes dédupliquées
    bornées par le schéma. Lève :class:`ProjectionV2Refusal` en dépassement
    de borne, jamais de valeur tronquée.
    """
    ppq = features["ticks_per_quarter"]
    if not isinstance(ppq, int) or ppq <= 0:
        raise ProjectionV2Refusal(REFUS_SMPTE, f"ticks_per_quarter={ppq!r}")
    end_tick = features["end_tick"]
    tempo_declares = sorted({(e["tick"], e["microseconds_per_quarter"])
                              for e in features["tempo_events"]})
    duree_noires, duree_secondes, duree_base = _durees(
        features, tempo_declares, end_tick, ppq)

    # --- passe unique notes : accumulateurs bornés seulement ---
    hist_canal9 = [0] * 128
    attaques = [0] * 16
    hauteur_min = [None] * 16
    hauteur_max = [None] * 16
    velocites_hist = [None] * 16  # [0]*128 créé à la première note du canal

    etat_basse, regions_basse = _regions_basse(features, end_tick, ppq)
    starts_basse = [r["start"] for r in regions_basse]
    for note in features["notes"]:
        channel = note["channel"]
        key = note["midi_key"]
        attaques[channel] += 1
        if hauteur_min[channel] is None or key < hauteur_min[channel]:
            hauteur_min[channel] = key
        if hauteur_max[channel] is None or key > hauteur_max[channel]:
            hauteur_max[channel] = key
        if velocites_hist[channel] is None:
            velocites_hist[channel] = [0] * 128
        velocites_hist[channel][note["velocity"]] += 1
        if channel == 9:
            hist_canal9[key] += 1
        if etat_basse is None:
            _accumuler_note_basse(regions_basse, starts_basse, note)

    # --- assemblage borné, ordres déterministes du schéma ---
    if etat_basse is not None:
        patron_basse = {"par_signature": _non_porte(etat_basse),
                        "partition_basse_selectionnee": _non_porte(etat_basse)}
    else:
        patron_basse = _assembler_patron_basse(regions_basse)

    bloc = {
        "ticks_per_quarter": ppq,
        "tempo": _bloc_tempo(features, end_tick),
        "signatures_metriques": _bloc_signatures(features),
        "duree_ticks": end_tick,
        "duree_noires": duree_noires,
        "duree_secondes": duree_secondes,
        "duree_secondes_base": duree_base,
        "tonalite_mode": _non_porte("pas_de_centre_tonal_etabli"),
        "degres_distincts": _non_porte("pas_de_centre_tonal_etabli"),
        "batterie_canal_9": {
            "histogramme": [[key, compte] for key, compte in enumerate(hist_canal9) if compte],
            "total_attaques": sum(hist_canal9),
            "nombre_touches_distinctes": sum(1 for compte in hist_canal9 if compte),
        },
        "patron_basse": patron_basse,
        "densites_par_canal": [
            {
                "channel_zero_based": ch,
                "attaques": attaques[ch],
                "attaques_par_noire": (
                    float(round(attaques[ch] / duree_noires, 6)) if duree_noires > 0 else 0.0
                ),
            }
            for ch in range(16) if attaques[ch]
        ],
        "etendues_hauteurs_par_canal": [
            {
                "channel_zero_based": ch,
                "minimum": hauteur_min[ch],
                "maximum": hauteur_max[ch],
                "ecart": hauteur_max[ch] - hauteur_min[ch],
            }
            for ch in range(16) if attaques[ch]
        ],
        "velocites_par_canal": [
            {
                "channel_zero_based": ch,
                "mediane": _median_from_hist(velocites_hist[ch]),
                "minimum": next(v for v, c in enumerate(velocites_hist[ch]) if c),
                "maximum": next(v for v in range(127, -1, -1) if velocites_hist[ch][v]),
            }
            for ch in range(16) if attaques[ch]
        ],
    }
    _verifier_bornes(bloc, budget_bytes)
    return bloc


def _assembler_patron_basse(regions) -> dict:
    """Sélection de partition par région puis regroupement par signature."""
    par_signature: dict[tuple[int, int], dict] = {}
    partitions_retenues = []
    for region in regions:
        candidates = []
        for (track, channel), part in region["parts"].items():
            if sum(part["hauteurs"]) == 0:
                continue
            candidates.append((_median_x2_from_hist(part["hauteurs"]), track, channel, part))
        if not candidates:
            continue
        candidates.sort(key=lambda c: (c[0], c[1], c[2]))
        _, track, channel, part = candidates[0]
        partitions_retenues.append({"track": track, "channel_zero_based": channel})
        cle = (region["num"], region["den"])
        entree = par_signature.setdefault(cle, {
            "numerator": region["num"], "denominator": region["den"],
            "attaques_par_slot": [0] * region["slots"],
            "nombre_mesures_completees": 0,
        })
        for slot, compte in enumerate(part["slot_mesures_attaquees"]):
            entree["attaques_par_slot"][slot] += compte
        entree["nombre_mesures_completees"] += region["bar_count"]

    if not par_signature:
        raison = "aucune_partition_de_basse_eligible"
        return {"par_signature": _non_porte(raison),
                "partition_basse_selectionnee": _non_porte(raison)}
    if len({(p["track"], p["channel_zero_based"]) for p in partitions_retenues}) > 1:
        partition = _non_porte("partitions_basses_differentes_selon_region")
    else:
        partition = dict(partitions_retenues[0])
    return {
        "par_signature": [par_signature[c] for c in sorted(par_signature)],
        "partition_basse_selectionnee": partition,
    }


def extract_midi_direct(path, expected_sha256: str | None = None,
                        expected_bytes: int | None = None,
                        budget_bytes: int = BUDGET_BYTES) -> dict:
    """Lire un fichier MIDI (``read_midi``) et rendre sa partie MIDI-directe v2.

    Le dict retourné commence par ``midi_sha256``/``midi_octets`` (identité du
    fichier lu) puis les champs de :data:`MIDI_FIELD_NAMES`. Fichier
    illisible, type 2, division SMPTE, delta négatif ou sha256 non conforme
    à ``expected_sha256`` → :class:`ProjectionV2Refusal` nommée, aucune
    valeur produite. Sans événement tempo déclaré → champs tempo en
    ``non_porte: aucun_evenement_tempo_declare`` (jamais le défaut SMF).
    """
    path = Path(path)
    try:
        features = read_midi(path, profile="unknown")
    except FileNotFoundError as exc:
        raise ProjectionV2Refusal(REFUS_ILLISIBLE, f"{path}: {exc}") from exc
    except ValueError as exc:
        message = str(exc)
        if "Type-2" in message or "independent sequences" in message:
            raison = REFUS_TYPE_2
        elif "SMPTE" in message:
            raison = REFUS_SMPTE
        else:
            raison = REFUS_ILLISIBLE
        raise ProjectionV2Refusal(raison, f"{path}: {message}") from exc
    except Exception as exc:  # erreurs mido sur fichier corrompu/non-MIDI
        raise ProjectionV2Refusal(
            REFUS_ILLISIBLE, f"{path}: {type(exc).__name__}: {exc}") from exc

    if expected_sha256 is not None and features["sha256"] != expected_sha256:
        raise ProjectionV2Refusal(
            REFUS_SHA,
            f"{path}: lu {features['sha256']} != catalogue {expected_sha256}")
    try:
        octets = path.stat().st_size
    except OSError as exc:
        raise ProjectionV2Refusal(REFUS_ILLISIBLE, f"{path}: {exc}") from exc
    if expected_bytes is not None and octets != expected_bytes:
        raise ProjectionV2Refusal(
            REFUS_SHA, f"{path}: {octets} octets != catalogue {expected_bytes}")

    bloc = extract_from_features(features, budget_bytes=budget_bytes)
    return {"midi_sha256": features["sha256"], "midi_octets": octets, **bloc}


def tempo_confrontation_independante(path, bloc_midi: dict) -> dict:
    """Relecture mido indépendante des ``set_tempo`` et revérification bpm.

    Recalcule déduplication, compteurs, étendues, médiane pondérée et liste
    des changements directement depuis ``mido.MidiFile`` (autre chemin de
    lecture que ``read_midi``), puis confronte chaque valeur publiée et la
    conversion ``bpm = 60000000 / µs`` arrondie à 3 décimales. Retourne
    ``{"conforme": bool, "ecarts": [...]}`` — écarts vides si conformité
    exacte, sinon chaque écart nommé.
    """
    midi = mido.MidiFile(path)
    declares = set()
    for track in midi.tracks:
        tick = 0
        for event in track:
            tick += event.time
            if event.type == "set_tempo":
                declares.add((tick, event.tempo))
    declares = sorted(declares)
    # end_tick indépendant : dernier tick cumulé de toutes les pistes.
    end_tick = 0
    for track in midi.tracks:
        tick = 0
        for event in track:
            tick += event.time
        end_tick = max(end_tick, tick)

    ecarts = []
    tempo = bloc_midi["tempo"]
    if tempo["nombre_evenements_declares"] != len(declares):
        ecarts.append(
            f"nombre_evenements_declares: publié {tempo['nombre_evenements_declares']} "
            f"!= relu {len(declares)}")
    changements_attendus = [{"tick": t, "us_per_quarter": us, "bpm": _bpm(us)}
                            for t, us in declares]
    if tempo["changements"] != changements_attendus:
        ecarts.append("changements: liste publiée != liste relue dédupliquée")
    for objet in tempo["changements"]:
        if objet["bpm"] != _bpm(objet["us_per_quarter"]):
            ecarts.append(
                f"conversion bpm fausse au tick {objet['tick']}: "
                f"{objet['bpm']} != {_bpm(objet['us_per_quarter'])}")
    if declares:
        ponderation: dict[int, int] = {}
        for i, (tick, us) in enumerate(declares):
            suivant = declares[i + 1][0] if i + 1 < len(declares) else end_tick
            ponderation[us] = ponderation.get(us, 0) + max(0, suivant - tick)
        total = sum(ponderation.values())
        if total > 0:
            seuil = (total + 1) // 2
            cumul, mediane = 0, None
            for us in sorted(ponderation):
                cumul += ponderation[us]
                if cumul >= seuil:
                    mediane = us
                    break
        else:
            valeurs = sorted(us for _, us in declares)
            mediane = valeurs[(len(valeurs) - 1) // 2]
        if tempo["mediane_us_per_quarter"] != mediane:
            ecarts.append(
                f"mediane_us_per_quarter: publiée {tempo['mediane_us_per_quarter']} "
                f"!= relue {mediane}")
        if tempo["mediane_bpm"] != _bpm(mediane):
            ecarts.append(
                f"mediane_bpm: publiée {tempo['mediane_bpm']} != {_bpm(mediane)}")
        etendue = [min(us for _, us in declares), max(us for _, us in declares)]
        if tempo["etendue_us_per_quarter"] != etendue:
            ecarts.append(
                f"etendue_us_per_quarter: publiée {tempo['etendue_us_per_quarter']} "
                f"!= relue {etendue}")
        etendue_bpm = [_bpm(etendue[1]), _bpm(etendue[0])]
        if tempo["etendue_bpm"] != etendue_bpm:
            ecarts.append(
                f"etendue_bpm: publiée {tempo['etendue_bpm']} != relue {etendue_bpm}")
    else:
        for champ in ("mediane_us_per_quarter", "mediane_bpm",
                      "etendue_us_per_quarter", "etendue_bpm"):
            if tempo[champ] != {"non_porte": "aucun_evenement_tempo_declare"}:
                ecarts.append(f"{champ} sans tempo déclaré: {tempo[champ]!r} "
                              "!= non_porte aucun_evenement_tempo_declare")
    return {"conforme": not ecarts, "ecarts": ecarts,
            "evenements_tempo_declares_relus": len(declares)}


def assemble_projection(bloc_midi: dict, song: dict, rapport: dict,
                        genere_le_utc: str | None = None,
                        budget_bytes: int = BUDGET_BYTES) -> dict:
    """Assemble la projection v2 complète (MIDI-direct + traits) bornée.

    ``bloc_midi`` : dict de :func:`extract_midi_direct` (re-vérifié au
    passage : cardinalités MIDI et budget de sa partie déjà contrôlés à
    l'extraction, le budget complet est revérifié ici).
    ``song`` : entrée de ``corpus/pop/lot100/selection.json`` (identité
    catalogue). ``rapport`` : rapport ``analyse-piece --evidence traits``
    lu en dict (voir :func:`lire_rapport_traits` pour la lecture du
    fichier compact et ses refus nommés).

    Champs de la moitié traits (schéma v2) :

    - ``repetitions_mesurees`` : comptes des 5 kinds fermés (0 publié par
      clé absente) et positions de début de scope en ticks triées
      (doublons conservés) ; tableau vide quand le total vaut 0. Jamais
      nommées couplet/refrain, aucune forme affirmée.
    - ``effectifs_par_kind_detecteur`` : couples ``(kind, detector)``
      agrégés par la primitive publiée ``facet_aggregate`` de r54
      (restreinte à kind/detector/count — aucun texte libre v1) ; bornés
      à 96 couples, kind ≤ 40 et detector ≤ 32 caractères, sinon refus.
    - ``tonalite_mode`` / ``degres_distincts`` : remplacés seulement si la
      condition exacte du schéma est remplie par les traits (centre tonal
      porté pour la pièce entière — voir ``_tonalite_depuis_traits``) ;
      sinon les ``non_porte`` MIDI ``pas_de_centre_tonal_etabli`` sont
      conservés tels quels, jamais fabriqués depuis l'histogramme.
    - ``provenance`` : méthode constante, ``schema_version`` du rapport
      (copie) et horodatage UTC de génération (``genere_le_utc`` fourni ou
      horloge courante au format ``YYYY-MM-DDTHH:MM:SSZ``).

    Rapport illisible (pas de dict, ``traits`` absent/non-liste,
    ``schema_version`` absent/>32 car., trait non-dict ou kind/detector
    non chaîne) → :class:`ProjectionV2Refusal` ``rapport_traits_illisible``.
    Toute cardinalité au-delà d'une borne du schéma ou sérialisation
    compacte complète > ``budget_bytes`` → refus nommé
    ``projection_v2_trop_volumineuse``. Aucune projection tronquée n'est
    jamais retournée.
    """
    if not isinstance(rapport, dict):
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            f"rapport non-dict: {type(rapport).__name__}")
    traits = rapport.get("traits")
    if not isinstance(traits, list):
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            "champ 'traits' absent ou non-liste dans le rapport")
    schema_version = rapport.get("schema_version")
    if not isinstance(schema_version, str) or not schema_version:
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE, "schema_version absent du rapport")
    if len(schema_version) > MAX_SCHEMA_VERSION_CARACTERES:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"schema_version: {len(schema_version)} > "
            f"{MAX_SCHEMA_VERSION_CARACTERES} caractères")
    for i, trait in enumerate(traits):
        if not isinstance(trait, dict):
            raise ProjectionV2Refusal(
                REFUS_RAPPORT_ILLISIBLE, f"trait[{i}] non-dict")
        kind = trait.get("kind") or "unknown"
        detector = trait.get("detector") or "unknown"
        if not isinstance(kind, str) or not isinstance(detector, str):
            raise ProjectionV2Refusal(
                REFUS_RAPPORT_ILLISIBLE,
                f"trait[{i}] kind/detector non-chaîne: "
                f"{kind!r}/{detector!r}")

    # --- identité catalogue (bornée, copie catalogue) ---
    titre = song.get("title") if isinstance(song, dict) else None
    artiste = song.get("artist") if isinstance(song, dict) else None
    for nom, valeur in (("titre", titre), ("artiste", artiste)):
        if not isinstance(valeur, str) or not valeur:
            raise ProjectionV2Refusal(
                REFUS_RAPPORT_ILLISIBLE,
                f"catalogue.{nom} absent/non-chaîne dans la selection")
        if len(valeur.encode("utf-8")) > MAX_TITRE_ARTISTE_OCTETS:
            raise ProjectionV2Refusal(
                REFUS_TROP_VOLUMINEUSE,
                f"catalogue.{nom}: {len(valeur.encode('utf-8'))} octets "
                f"UTF-8 > {MAX_TITRE_ARTISTE_OCTETS}")

    # --- import paresseux des primitives publiées r54 (pas de cycle :
    #    r54 n'importe pas ce module ; chemin ajouté si besoin). ---
    analyse_dir = _ANALYSIS_DIR
    if analyse_dir.is_dir() and str(analyse_dir) not in sys.path:
        sys.path.insert(0, str(analyse_dir))
    try:
        from validation.r54_pop_lot100 import REPETITION_KINDS as _REP_KINDS_R54
        from validation.r54_pop_lot100 import facet_aggregate, scope_span_ticks
    except Exception as exc:
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            f"primitives r54 inaccessibles pour l'assemblage: {exc}") from exc
    if tuple(_REP_KINDS_R54) != REPETITION_KINDS:
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            f"REPETITION_KINDS divergent du schéma: {_REP_KINDS_R54!r}")

    # --- effectifs par (kind, detector), bornés ---
    aggregates = facet_aggregate(traits)
    effectifs = [{"kind": a["kind"], "detector": a["detector"],
                  "count": a["count"]} for a in aggregates]
    if len(effectifs) > MAX_EFFECTIFS_COUPS:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"effectifs_par_kind_detecteur: {len(effectifs)} > "
            f"{MAX_EFFECTIFS_COUPS} couples")
    for entree in effectifs:
        if len(entree["kind"]) > MAX_KIND_CARACTERES:
            raise ProjectionV2Refusal(
                REFUS_TROP_VOLUMINEUSE,
                f"kind {entree['kind']!r}: {len(entree['kind'])} > "
                f"{MAX_KIND_CARACTERES} caractères")
        if len(entree["detector"]) > MAX_DETECTOR_CARACTERES:
            raise ProjectionV2Refusal(
                REFUS_TROP_VOLUMINEUSE,
                f"detector {entree['detector']!r}: "
                f"{len(entree['detector'])} > "
                f"{MAX_DETECTOR_CARACTERES} caractères")

    # --- répétitions mesurées : comptes fermés + positions bornées ---
    comptes = {k: 0 for k in REPETITION_KINDS}
    positions = []
    for trait in traits:
        kind = trait.get("kind") or "unknown"
        if kind in comptes:
            comptes[kind] += 1
            scope = trait.get("scope") if isinstance(trait.get("scope"), dict) else {}
            debut, _fin, _tpq = scope_span_ticks(scope)
            if debut is not None:
                positions.append(_entier_ticks(debut))
    positions.sort()
    if len(positions) > MAX_REPETITION_POSITIONS:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"repetitions_mesurees.positions_debut_ticks: "
            f"{len(positions)} > {MAX_REPETITION_POSITIONS}")
    total_rep = sum(comptes.values())

    # --- tonalité : condition exacte de portage du schéma, sinon défaut ---
    bloc = dict(bloc_midi)
    tonalite = _tonalite_depuis_traits(traits)
    if tonalite is not None:
        bloc["tonalite_mode"] = tonalite
        bloc["degres_distincts"] = _degres_depuis_traits(traits, tonalite)

    genere = genere_le_utc or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    projection = {
        "schema": SCHEMA,
        "catalogue_id": song.get("catalogue_id"),
        "rank_in_lot": song.get("rank_in_lot"),
        "midi_sha256": bloc.get("midi_sha256"),
        "midi_octets": bloc.get("midi_octets"),
        "catalogue": {"titre": titre, "artiste": artiste},
        **{nom: bloc[nom] for nom in MIDI_FIELD_NAMES if nom in bloc},
        "repetitions_mesurees": {
            "comptes_par_kind": comptes,
            "total": total_rep,
            "positions_debut_ticks": positions,
        },
        "effectifs_par_kind_detecteur": effectifs,
        "effectifs": {"traits_total": sum(e["count"] for e in effectifs)},
        "provenance": {
            "methode": PROVENANCE_METHODE,
            "schema_version_rapport": schema_version,
            "genere_le_utc": genere,
        },
    }
    taille = len(json.dumps(projection, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8"))
    if taille > budget_bytes:
        raise ProjectionV2Refusal(
            REFUS_TROP_VOLUMINEUSE,
            f"projection v2 complète sérialisée: {taille} > "
            f"{budget_bytes} octets")
    return projection


def lire_rapport_traits(path) -> dict:
    """Lire un rapport ``traits.json`` (enveloppe compacte) en dict expansé.

    Utilise le lecteur publié ``compact_report.read_report_value`` (comme
    r54.5). Tout échec (fichier absent, JSON invalide, enveloppe illisible,
    dict non-object) → :class:`ProjectionV2Refusal` nommée
    ``rapport_traits_illisible``, jamais de dict partiel promu.
    """
    path = Path(path)
    try:
        from anamu_analysis.compact_report import read_report_value
        rapport = read_report_value(path)
    except Exception as exc:
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            f"{path}: {type(exc).__name__}: {exc}") from exc
    if not isinstance(rapport, dict):
        raise ProjectionV2Refusal(
            REFUS_RAPPORT_ILLISIBLE,
            f"{path}: valeur expandue non-dict: {type(rapport).__name__}")
    return rapport


def _entier_ticks(valeur) -> int:
    """Tick de scope en entier (les scopes publiés sont entiers en ticks)."""
    f = float(valeur)
    return int(f) if f.is_integer() else int(round(f))


def _claim_eligible(claim_level) -> bool:
    """Vrai si un claim_level n'est ni conditional ni candidat (schéma v2)."""
    niveau = str(claim_level or "").lower()
    if not niveau:
        return False
    return "conditional" not in niveau and "candidat" not in niveau


def _scope_piece_entier(trait: dict) -> bool:
    scope = trait.get("scope") if isinstance(trait.get("scope"), dict) else {}
    if scope.get("scope_kind") == "whole_piece":
        return True
    debut, fin, _tpq = _scope_span_ticks_local(scope)
    return debut == 0 and fin is not None and fin > 0


def _scope_span_ticks_local(scope):
    """(début, fin, tpq) d'un scope dict, réplique bornée de la lecture
    publiée ``scope_span_ticks`` de r54 pour les seuls tests de portage
    tonal (l'agrégation des positions utilise la primitive r54 elle-même).
    """
    if not isinstance(scope, dict):
        return None, None, None

    def rat(v):
        if isinstance(v, dict) and "numerator" in v:
            return v["numerator"] / max(v.get("denominator") or 1, 1)
        if isinstance(v, (list, tuple)) and len(v) == 2 and all(
                isinstance(x, (int, float)) for x in v):
            return v[0] / max(v[1], 1)
        if isinstance(v, (int, float)):
            return float(v)
        return None

    raw = scope.get("raw_span")
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        debut, fin = float(raw[0]), float(raw[1])
    else:
        debut, fin = rat(scope.get("start")), rat(scope.get("end"))
    return debut, fin, rat(scope.get("ticks_per_quarter"))


def _tonalite_depuis_traits(traits):
    """Centre tonal porté par les traits, ou None (condition exacte v2).

    Cherche, pour la pièce entière (scope ``whole_piece`` ou couvrant
    [0, fin>0]), un trait **non candidat** dont la charge portée
    (``observed``, ou champ de trait directement) expose explicitement
    ``tonic_pc`` entier 0..11 et ``mode`` dans les 4 valeurs fermées, sans
    limite du même trait établissant l'absence de centre élu (limites
    contenant « no center or mode is elected », « no established modal
    center/centre » ou « center_and_modal_function=not_established » /
    « not established » appliqué au centre). Premier candidat déterministe
    (ordre du rapport) ; sinon None → les champs restent ``non_porte``.

    Au niveau d'évidence ``traits`` les charges ``observed`` sont
    ``not_provided`` (None) : cette fonction retourne alors None, sans
    jamais suppléer par l'histogramme de hauteurs MIDI.
    """
    for trait in traits:
        if not _claim_eligible(trait.get("claim_level")):
            continue
        if not _scope_piece_entier(trait):
            continue
        limites = trait.get("limits") if isinstance(trait.get("limits"), list) else []
        texte_limites = " ".join(str(l) for l in limites).lower()
        if ("no center or mode is elected" in texte_limites
                or "no established modal" in texte_limites
                or "center_and_modal_function=not_established" in texte_limites
                or "center_and_modal_function = not_established" in texte_limites):
            continue
        for charge in (trait.get("observed"), trait):
            if not isinstance(charge, dict):
                continue
            tonic = charge.get("tonic_pc")
            mode = charge.get("mode")
            if (isinstance(tonic, int) and not isinstance(tonic, bool)
                    and 0 <= tonic <= 11 and mode in MODES_TONAUX_FERMES):
                return {"tonic_pc": tonic, "mode": mode}
    return None


def _hauteurs_depuis_traits(traits) -> list:
    """Hauteurs MIDI portées par les traits (charges ``observed``).

    Collecte, sans interprétation, tout entier 0..127 publié sous les clés
    ``midi_key``/``pitch``/``key`` (scalaires ou dans des listes de tels
    objets) des charges ``observed`` des traits. Au niveau ``traits`` les
    charges sont ``not_provided`` → liste vide → degrés non portés.
    """
    hauteurs = []
    def visite(valeur, profondeur=0):
        if profondeur > 6:
            return
        if isinstance(valeur, dict):
            for cle in ("midi_key", "pitch", "key"):
                v = valeur.get(cle)
                if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 127:
                    hauteurs.append(v)
            for sous in valeur.values():
                visite(sous, profondeur + 1)
        elif isinstance(valeur, (list, tuple)):
            for sous in valeur:
                visite(sous, profondeur + 1)
    for trait in traits:
        charge = trait.get("observed")
        if isinstance(charge, (dict, list, tuple)):
            visite(charge)
    return hauteurs


def _degres_depuis_traits(traits, tonalite: dict) -> dict:
    """Degrés distincts mod 12 **depuis les hauteurs portées par les traits**.

    Le schéma définit les degrés comme les intervalles distincts
    ``(pitch_class - tonic_pc) mod 12`` observés. Sans hauteur portée par
    les traits (niveau ``traits`` : charges ``not_provided``), retourne le
    ``non_porte`` fermé ``pas_de_centre_tonal_etabli`` — jamais un calcul
    sur l'histogramme MIDI, qui reste la moitié MIDI-directe. La primitive
    ``tonal_context.diatonic_roles`` (accords ternaires, ``degree`` 1..7)
    répond à une autre question et n'est pas substituée aux degrés.
    """
    hauteurs = _hauteurs_depuis_traits(traits)
    if not hauteurs:
        return _non_porte("pas_de_centre_tonal_etabli")
    return sorted({(h - tonalite["tonic_pc"]) % 12 for h in hauteurs})


def _bornes_analyse() -> dict:
    """Enveloppe bornée r54.5 pour le run analyse-piece du self-check."""
    return {
        "ram_fraction": 0.5,
        "cpu_fraction": 0.5,
        "time_ceiling_s": 60,
        "size_ceiling_bytes": 25 * 1024 * 1024,
        "caller_timeout_s": 90,
    }


def _analyser_puis_assembler(song: dict, midi_path: Path, lot_dir: Path,
                             run_root: Path) -> dict:
    """Run borné ``analyse-piece --evidence traits``, lecture avant purge,
    assemblage complet, purge vérifiée (même protocole que r54.5).

    Retourne ``{"projection": ..., "meta": {...}}`` ou lève
    :class:`ProjectionV2Refusal` nommée (run en échec, rapport absent/
    illisible, enveloppe dépassée, purge échouée, ou refus d'assemblage).
    Le rapport complet n'est jamais conservé après l'assemblage.
    """
    cid = song["catalogue_id"]
    bornes = _bornes_analyse()
    run_out = run_root / cid
    import shutil
    shutil.rmtree(run_out, ignore_errors=True)
    run_out.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(_ANALYSIS_DIR) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["TMPDIR"] = str(run_root)
    for var in ("ANAMU_HEAVY_MAX_CONCURRENT", "ANAMU_HEAVY_POLICY"):
        env.pop(var, None)
    env["ANAMU_HEAVY_POLICY"] = "refuse"
    cmd = [sys.executable, "-m", "anamu_analysis", "analyse-piece",
           str(midi_path), "--evidence", "traits", "--format", "json",
           "--out", str(run_out), "--resource-caps-mode", "auto",
           "--resource-ram-fraction", str(bornes["ram_fraction"]),
           "--resource-cpu-fraction", str(bornes["cpu_fraction"]),
           "--resource-time-ceiling-seconds", str(bornes["time_ceiling_s"]),
           "--resource-size-ceiling-bytes", str(bornes["size_ceiling_bytes"])]
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(_REPO_ROOT),
                              capture_output=True, text=True,
                              timeout=bornes["caller_timeout_s"])
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(run_out, ignore_errors=True)
        raise ProjectionV2Refusal(
            REFUS_RUN_ANALYSE,
            f"{cid}: timeout appelant {bornes['caller_timeout_s']} s") from exc
    wall = time.monotonic() - started
    traits_path = run_out / "traits.json"

    def refuse(raison, detail):
        shutil.rmtree(run_out, ignore_errors=True)
        return ProjectionV2Refusal(raison, f"{cid}: {detail}")

    if proc.returncode != 0:
        raise refuse(REFUS_RUN_ANALYSE,
                     f"exit={proc.returncode}; {(proc.stderr or '')[-300:]!r}")
    if not traits_path.is_file():
        raise refuse(REFUS_RAPPORT_ABSENT,
                     "exit 0 sans traits.json : jamais de partiel promu")
    report_bytes = traits_path.stat().st_size
    if report_bytes > bornes["size_ceiling_bytes"]:
        raise refuse(REFUS_DEPASSEMENT_ENVELOPPE,
                     f"rapport {report_bytes} o > plafond")
    caps_path = run_out / "resource-caps.json"
    caps = {}
    if caps_path.is_file():
        try:
            caps = json.loads(caps_path.read_text(encoding="utf-8"))
        except Exception:
            caps = {}
    if caps and (caps.get("status") or "ok") != "ok":
        raise refuse(REFUS_DEPASSEMENT_ENVELOPPE,
                     f"statut caps {caps.get('status')!r}")
    peak_ram = caps.get("peak_ram_percent_total")
    peak_cpu = caps.get("peak_interval_cpu_percent_capacity")
    if peak_ram is None and caps.get("peak_ram_bytes") and caps.get("ram_total_bytes"):
        peak_ram = round(100.0 * float(caps["peak_ram_bytes"]) / float(caps["ram_total_bytes"]), 4)
    if peak_cpu is None and caps.get("peak_interval_cpu_cores") and caps.get("cpu_total_cores"):
        peak_cpu = round(100.0 * float(caps["peak_interval_cpu_cores"]) / float(caps["cpu_total_cores"]), 4)
    if (peak_ram is not None and float(peak_ram) > 50.0) or \
            (peak_cpu is not None and float(peak_cpu) > 50.0):
        raise refuse(REFUS_DEPASSEMENT_ENVELOPPE,
                     f"pics RAM {peak_ram} % / CPU {peak_cpu} % > 50 %")

    bloc_midi = None
    try:
        bloc_midi = extract_midi_direct(
            midi_path, expected_sha256=song.get("midi_sha256"),
            expected_bytes=song.get("midi_bytes"))
        rapport = lire_rapport_traits(traits_path)
        projection = assemble_projection(bloc_midi, song, rapport)
    finally:
        shutil.rmtree(run_out, ignore_errors=True)
    if traits_path.exists() or run_out.exists():
        raise ProjectionV2Refusal(
            REFUS_PURGE,
            f"{cid}: rapport non purgé après assemblage")
    return {
        "projection": projection,
        "bloc_midi": bloc_midi,
        "meta": {
            "wall_seconds_caller": round(wall, 4),
            "report_bytes_before_purge": report_bytes,
            "purge_verifiee": True,
            "traits_total_rapport": len(rapport.get("traits") or []),
        },
    }


def _verifier_assemblage_independant(projection: dict, bloc_midi: dict,
                                       rapport: dict) -> dict:
    """Contrôle indépendant de l'assemblage (sans facet_aggregate).

    Recompte les couples (kind, detector), les comptes des 5 kinds fermés
    et les positions de début relues des scopes par un compteur brut
    local, puis confronte à la projection assemblée via les primitives
    r54. Vérifie aussi : budget complet, mode fermé des champs tonaux
    (non_porte sauf preuve portée), absence de tout nom couplet/refrain
    dans les clés, et présence des deux moitiés (tempo MIDI en tête).
    """
    ecarts = []
    traits = rapport.get("traits") or []
    compteur = {}
    for t in traits:
        cle = (t.get("kind") or "unknown", t.get("detector") or "unknown")
        compteur[cle] = compteur.get(cle, 0) + 1
    attendus = [{"kind": k, "detector": d, "count": c}
                for (k, d), c in sorted(compteur.items())]
    if projection.get("effectifs_par_kind_detecteur") != attendus:
        ecarts.append("effectifs_par_kind_detecteur != recomptage brut indépendant")
    if projection.get("effectifs", {}).get("traits_total") != len(traits):
        ecarts.append("effectifs.traits_total != nombre de traits du rapport")
    comptes = {k: 0 for k in REPETITION_KINDS}
    positions = []
    for t in traits:
        if t.get("kind") in comptes:
            comptes[t["kind"]] += 1
            debut, _fin, _tpq = _scope_span_ticks_local(
                t.get("scope") if isinstance(t.get("scope"), dict) else {})
            if debut is not None:
                positions.append(_entier_ticks(debut))
    positions.sort()
    rep = projection.get("repetitions_mesurees") or {}
    if rep.get("comptes_par_kind") != comptes:
        ecarts.append(f"repetitions comptes != recomptage brut: "
                      f"{rep.get('comptes_par_kind')} != {comptes}")
    if rep.get("total") != sum(comptes.values()):
        ecarts.append("repetitions total != somme des comptes")
    if rep.get("positions_debut_ticks") != positions:
        ecarts.append("repetitions positions != positions relues des scopes")
    # tonalité : valeur seulement si condition exacte relue ici même.
    ton = projection.get("tonalite_mode")
    if isinstance(ton, dict) and "tonic_pc" in ton:
        if _tonalite_depuis_traits(traits) != ton:
            ecarts.append("tonalite_mode porté != condition exacte relue")
    elif ton != {"non_porte": "pas_de_centre_tonal_etabli"}:
        ecarts.append(f"tonalite_mode inattendu sans preuve portée: {ton!r}")
    # budget complet + moitié MIDI complète et inchangée.
    taille = len(json.dumps(projection, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8"))
    if taille > BUDGET_BYTES:
        ecarts.append(f"budget complet dépassé: {taille} > {BUDGET_BYTES}")
    for nom in MIDI_FIELD_NAMES:
        if projection.get(nom) is None:
            ecarts.append(f"champ MIDI absent de l'assemblage: {nom}")
        elif nom not in ("tonalite_mode", "degres_distincts") \
                and projection.get(nom) != bloc_midi.get(nom):
            ecarts.append(f"champ MIDI modifié par l'assemblage: {nom}")
    texte = json.dumps(projection, ensure_ascii=False).lower()
    if "couplet" in texte or "refrain" in texte:
        ecarts.append("nom couplet/refrain présent dans la projection")
    return {"conforme": not ecarts, "ecarts": ecarts,
            "octets_serialises_complet": taille,
            "traits_recomptes": len(traits),
            "couples_kind_detector": len(compteur),
            "positions_repetition_relues": len(positions)}


def _sha256_fichier(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as flux:
        for chunk in iter(lambda: flux.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _champs_non_porte(bloc_midi: dict) -> list[str]:
    """Noms des champs MIDI dont la valeur est un objet non_porte fermé."""
    noms = []
    def visite(valeur, chemin):
        if isinstance(valeur, dict):
            if set(valeur) == {"non_porte"}:
                noms.append(chemin)
                return
            for cle, sous in valeur.items():
                visite(sous, f"{chemin}.{cle}" if chemin else cle)
        elif isinstance(valeur, list):
            for i, item in enumerate(valeur):
                visite(item, f"{chemin}[{i}]")
    for nom in MIDI_FIELD_NAMES:
        if nom in bloc_midi:
            visite(bloc_midi[nom], nom)
    return noms


def _self_check(selection_path: Path, lot_dir: Path, count: int) -> int:
    selection = json.loads(Path(selection_path).read_text(encoding="utf-8"))
    songs = selection["songs"] if isinstance(selection, dict) else selection
    run_root = Path(os.environ.get("TMPDIR") or
                    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp") \
        / "r56-projection-v2-selfcheck"
    import shutil
    shutil.rmtree(run_root, ignore_errors=True)
    run_root.mkdir(parents=True, exist_ok=True)
    resultats = []
    conforme_global = True
    try:
        for song in songs[:count]:
            catalogue_id = song["catalogue_id"]
            path = Path(lot_dir) / "items" / catalogue_id / "score.mid"
            entree = {"catalogue_id": catalogue_id,
                      "rank_in_lot": song.get("rank_in_lot")}
            try:
                sha_lu = _sha256_fichier(path)
                entree["sha256_conforme"] = sha_lu == song["midi_sha256"]
                if not entree["sha256_conforme"]:
                    entree["statut"] = f"refus {REFUS_SHA}"
                    conforme_global = False
                    resultats.append(entree)
                    continue
                bloc = extract_midi_direct(
                    path, expected_sha256=song["midi_sha256"],
                    expected_bytes=song.get("midi_bytes"))
                taille_midi = len(json.dumps(
                    bloc, ensure_ascii=False,
                    separators=(",", ":")).encode("utf-8"))
                champs_absents = [n for n in MIDI_FIELD_NAMES if n not in bloc]
                confrontation = tempo_confrontation_independante(path, bloc)

                # Moitié traits : run borné, assemblage avant purge
                # (même lecture du rapport que la vérification ci-dessous :
                #  _analyser_puis_assembler purge après assemblage, le
                #  contrôle indépendant rejoue les comptes depuis un
                #  second rapport lu avant sa propre purge).
                assemblage = _analyser_puis_assembler(
                    song, path, Path(lot_dir), run_root)
                projection = assemblage["projection"]
                meta = assemblage["meta"]
                taille_complet = len(json.dumps(
                    projection, ensure_ascii=False,
                    separators=(",", ":")).encode("utf-8"))

                # Vérification indépendante des deux moitiés : second run
                # borné, rapport relu avant purge, comptes refaits brut.
                second = _analyser_puis_assembler(
                    song, path, Path(lot_dir), run_root)
                # _analyser_puis_assembler a purgé son rapport ; pour la
                # confrontation indépendante on relit les traits via un
                # run dédié qui retourne le rapport avant purge.
                controle = _controle_trait_independant(
                    song, path, Path(lot_dir), run_root, projection, bloc)

                entree.update({
                    "statut": "assemble",
                    "octets_serialises_partie_midi": taille_midi,
                    "octets_serialises_complet": taille_complet,
                    "budget_octets": BUDGET_BYTES,
                    "dans_budget_complet": taille_complet <= BUDGET_BYTES,
                    "champs_midi_absents": champs_absents,
                    "champs_midi_non_porte": _champs_non_porte(bloc),
                    "ticks_per_quarter": bloc["ticks_per_quarter"],
                    "tempo_mediane_us_per_quarter":
                        bloc["tempo"]["mediane_us_per_quarter"],
                    "tempo_mediane_bpm": bloc["tempo"]["mediane_bpm"],
                    "tempo_etendue_bpm": bloc["tempo"]["etendue_bpm"],
                    "tempo_evenements_declares":
                        bloc["tempo"]["nombre_evenements_declares"],
                    "signatures_distinctes":
                        bloc["signatures_metriques"]["distinctes"],
                    "duree_ticks": bloc["duree_ticks"],
                    "duree_secondes": bloc["duree_secondes"],
                    "duree_secondes_base": bloc["duree_secondes_base"],
                    "batterie_canal_9": {
                        "total_attaques":
                            bloc["batterie_canal_9"]["total_attaques"],
                        "nombre_touches_distinctes":
                            bloc["batterie_canal_9"]["nombre_touches_distinctes"],
                    },
                    "patron_basse_partition":
                        bloc["patron_basse"]["partition_basse_selectionnee"],
                    "tempo_confrontation_independante": confrontation,
                    "tonalite_mode": projection.get("tonalite_mode"),
                    "degres_distincts": projection.get("degres_distincts"),
                    "repetitions_mesurees": {
                        "comptes_par_kind": projection["repetitions_mesurees"]["comptes_par_kind"],
                        "total": projection["repetitions_mesurees"]["total"],
                        "nombre_positions":
                            len(projection["repetitions_mesurees"]["positions_debut_ticks"]),
                    },
                    "effectifs": {
                        "nombre_couples":
                            len(projection["effectifs_par_kind_detecteur"]),
                        "traits_total":
                            projection["effectifs"]["traits_total"],
                    },
                    "provenance": projection.get("provenance"),
                    "assemblage_meta": meta,
                    "assemblage_independant": controle,
                    "seconde_passe_coherente":
                        second["projection"]["effectifs"]
                        == projection["effectifs"]
                        and second["projection"]["repetitions_mesurees"]["comptes_par_kind"]
                        == projection["repetitions_mesurees"]["comptes_par_kind"],
                })
                if (champs_absents or taille_complet > BUDGET_BYTES
                        or not confrontation["conforme"]
                        or not controle["conforme"]
                        or not entree["seconde_passe_coherente"]):
                    conforme_global = False
            except ProjectionV2Refusal as exc:
                entree["statut"] = "refus"
                entree["refus"] = exc.reason
                entree["detail"] = exc.detail
                conforme_global = False
            resultats.append(entree)
    finally:
        shutil.rmtree(run_root, ignore_errors=True)
    print(json.dumps({
        "mode": "self-check assemble (MIDI-direct + traits, purge apres assemblage)",
        "selection": str(selection_path),
        "lot_dir": str(lot_dir),
        "chansons_demandees": count,
        "conforme": conforme_global,
        "chansons": resultats,
    }, ensure_ascii=False, indent=2))
    return 0 if conforme_global else 1


def _controle_trait_independant(song: dict, midi_path: Path, lot_dir: Path,
                                run_root: Path, projection: dict,
                                bloc_midi: dict) -> dict:
    """Second run borné dédié au contrôle : rapport relu AVANT purge,
    comptes/effectifs/positions refaits par un compteur brut local
    (sans ``facet_aggregate``), puis purge vérifiée. Retourne le dict de
    :func:`_verifier_assemblage_independant` (conforme/ecarts/tailles)."""
    cid = song["catalogue_id"]
    bornes = _bornes_analyse()
    run_out = run_root / f"{cid}-controle"
    import shutil
    shutil.rmtree(run_out, ignore_errors=True)
    run_out.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(_ANALYSIS_DIR) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["TMPDIR"] = str(run_root)
    for var in ("ANAMU_HEAVY_MAX_CONCURRENT", "ANAMU_HEAVY_POLICY"):
        env.pop(var, None)
    env["ANAMU_HEAVY_POLICY"] = "refuse"
    cmd = [sys.executable, "-m", "anamu_analysis", "analyse-piece",
           str(midi_path), "--evidence", "traits", "--format", "json",
           "--out", str(run_out), "--resource-caps-mode", "auto",
           "--resource-ram-fraction", str(bornes["ram_fraction"]),
           "--resource-cpu-fraction", str(bornes["cpu_fraction"]),
           "--resource-time-ceiling-seconds", str(bornes["time_ceiling_s"]),
           "--resource-size-ceiling-bytes", str(bornes["size_ceiling_bytes"])]
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(_REPO_ROOT),
                              capture_output=True, text=True,
                              timeout=bornes["caller_timeout_s"])
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(run_out, ignore_errors=True)
        raise ProjectionV2Refusal(
            REFUS_RUN_ANALYSE, f"{cid}: timeout appelant (contrôle)") from exc
    traits_path = run_out / "traits.json"
    try:
        if proc.returncode != 0:
            raise ProjectionV2Refusal(
                REFUS_RUN_ANALYSE,
                f"{cid}: exit={proc.returncode} (contrôle)")
        if not traits_path.is_file():
            raise ProjectionV2Refusal(
                REFUS_RAPPORT_ABSENT, f"{cid}: traits.json absent (contrôle)")
        rapport = lire_rapport_traits(traits_path)
        resultat = _verifier_assemblage_independant(
            projection, bloc_midi, rapport)
        resultat["rapport_sha_avant_purge"] = _sha256_fichier(traits_path)
        return resultat
    finally:
        shutil.rmtree(run_out, ignore_errors=True)


def _rejeu_lot(selection_path: Path, out_path: Path, lot_dir: Path) -> int:
    """Rejeu v2 borné séquentiel du lot de 100 (tâche r56-rejeu-v2-lot100).

    Pour chaque identité de ``selection.json`` : sha revérifié dans
    ``lot-01`` (lecture seule), un run lourd ``analyse-piece --evidence
    traits`` à la fois sous l'enveloppe r54.5 (60 s internes, 25 Mio,
    RAM/CPU ≤50 %, timeout appelant 90 s), assemblage v2 complet depuis le
    rapport lu avant purge, puis purge vérifiée (même discipline que
    r54.5 — rapports uniquement sous $TMPDIR imposé, supprimés un à un).
    Aucun MIDI/parole/rapport n'est écrit dans le dépôt : seul le fichier
    de sortie committable ``projections-v2.json`` est publié. Le timeout
    de r54.5 (``livewhilewereyoung-408eb2677ce9``) est rejoué tel quel si
    il se reproduit : refus nommé, jamais promu en projection partielle.
    """
    import collections
    import shutil
    import statistics

    selection = json.loads(Path(selection_path).read_text(encoding="utf-8"))
    songs = selection["songs"] if isinstance(selection, dict) else selection
    songs = sorted(songs, key=lambda s: s.get("rank_in_lot") or 0)
    lot_dir = Path(lot_dir)
    tmp_root = Path(os.environ.get("TMPDIR") or
                    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
    run_root = tmp_root / "r56-rejeu-v2-lot100"
    shutil.rmtree(run_root, ignore_errors=True)
    run_root.mkdir(parents=True, exist_ok=True)
    # Checkpoint sous TMPDIR (repris si interruption) : projections déjà
    # assemblées et purgées, jamais de rapport conservé.
    ckpt_path = tmp_root / "r56-rejeu-v2-checkpoint.json"
    projections = []
    refus_nommes = []
    murs = []
    octets_v2 = []
    if ckpt_path.is_file():
        try:
            ck = json.loads(ckpt_path.read_text(encoding="utf-8"))
            if ck.get("selection_sha256") == _sha256_fichier(Path(selection_path)):
                projections = ck.get("projections") or []
                refus_nommes = ck.get("refus_nommes") or []
                murs = [p.get("wall_seconds_caller_total")
                        for p in projections
                        if p.get("wall_seconds_caller_total") is not None]
                murs += [r.get("wall_seconds_caller") for r in refus_nommes
                         if r.get("wall_seconds_caller") is not None]
                octets_v2 = [p["octets_serialises_v2"] for p in projections]
                if projections or refus_nommes:
                    print(f"reprise checkpoint: {len(projections)} projections, "
                          f"{len(refus_nommes)} refus", file=sys.stderr, flush=True)
        except Exception:
            projections, refus_nommes, murs, octets_v2 = [], [], [], []

    def _checkpoint():
        tmp = ckpt_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "selection_sha256": _sha256_fichier(Path(selection_path)),
            "projections": projections, "refus_nommes": refus_nommes,
        }, ensure_ascii=False), encoding="utf-8")
        tmp.replace(ckpt_path)

    faits = {p["catalogue_id"] for p in projections} | {
        r["catalogue_id"] for r in refus_nommes}
    try:
        for song in songs:
            if song.get("catalogue_id") in faits:
                continue
            cid = song.get("catalogue_id")
            midi_path = lot_dir / "items" / str(cid) / "score.mid"
            base = {
                "catalogue_id": cid,
                "rank_in_lot": song.get("rank_in_lot"),
                "midi_sha256": song.get("midi_sha256"),
                "midi_bytes_catalogue": song.get("midi_bytes"),
            }
            started = time.monotonic()
            if not midi_path.is_file():
                refus_nommes.append({
                    **base, "statut": "refus", "refus": "manquant",
                    "detail": f"score.mid absent pour {cid} dans lot-01 : aucun run lancé",
                    "wall_seconds_caller": round(time.monotonic() - started, 4),
                })
                _checkpoint()
                print(f"[{song.get('rank_in_lot')}] refus manquant {cid}", file=sys.stderr, flush=True)
                continue
            try:
                bloc_pre = extract_midi_direct(
                    midi_path, expected_sha256=song.get("midi_sha256"),
                    expected_bytes=song.get("midi_bytes"))
            except ProjectionV2Refusal as exc:
                refus_nommes.append({
                    **base, "statut": "refus", "refus": exc.reason,
                    "detail": exc.detail,
                    "wall_seconds_caller": round(time.monotonic() - started, 4),
                })
                _checkpoint()
                print(f"[{song.get('rank_in_lot')}] refus {exc.reason} {cid}", file=sys.stderr, flush=True)
                continue
            # La passe MIDI-directe est refaite à l'identique dans
            # _analyser_puis_assembler ; bloc_pre sert uniquement au
            # refus amont sha sans lancer de run d'analyse.
            del bloc_pre
            try:
                assemblage = _analyser_puis_assembler(
                    song, midi_path, lot_dir, run_root)
            except ProjectionV2Refusal as exc:
                wall = round(time.monotonic() - started, 4)
                murs.append(wall)
                refus_nommes.append({
                    **base, "statut": "refus", "refus": exc.reason,
                    "detail": exc.detail,
                    "wall_seconds_caller": wall,
                })
                _checkpoint()
                print(f"[{song.get('rank_in_lot')}] refus {exc.reason} {cid} ({wall:.1f}s)", file=sys.stderr, flush=True)
                continue
            projection = assemblage["projection"]
            bloc_midi = assemblage.get("bloc_midi")
            meta = assemblage["meta"]
            wall = round(time.monotonic() - started, 4)
            taille = len(json.dumps(projection, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8"))
            if taille > BUDGET_BYTES:
                refus_nommes.append({
                    **base, "statut": "refus", "refus": REFUS_TROP_VOLUMINEUSE,
                    "detail": f"{cid}: sérialisation v2 {taille} o > {BUDGET_BYTES} o",
                    "wall_seconds_caller": wall,
                })
                murs.append(wall)
                print(f"[{song.get('rank_in_lot')}] refus {REFUS_TROP_VOLUMINEUSE} {cid} ({taille} o)", file=sys.stderr, flush=True)
                continue
            if bloc_midi is None:
                refus_nommes.append({
                    **base, "statut": "refus", "refus": REFUS_RAPPORT_ILLISIBLE,
                    "detail": f"{cid}: partie MIDI absente de l'assemblage (défense)",
                    "wall_seconds_caller": wall,
                })
                murs.append(wall)
                continue
            # Contrôle indépendant avant purge déjà assurée par le helper :
            # ici on revérifie taille + identité + présence des deux moitiés.
            ecarts = []
            if projection.get("midi_sha256") != song.get("midi_sha256"):
                ecarts.append("midi_sha256 assemblé != catalogue")
            for nom in MIDI_FIELD_NAMES:
                if nom not in projection:
                    ecarts.append(f"champ MIDI manquant: {nom}")
            if "tempo" not in projection or "effectifs_par_kind_detecteur" not in projection:
                ecarts.append("moitié MIDI ou traits manquante")
            texte = json.dumps(projection, ensure_ascii=False).lower()
            if "couplet" in texte or "refrain" in texte:
                ecarts.append("nom couplet/refrain présent")
            if ecarts:
                refus_nommes.append({
                    **base, "statut": "refus", "refus": REFUS_RAPPORT_ILLISIBLE,
                    "detail": f"{cid}: " + "; ".join(ecarts),
                    "wall_seconds_caller": wall,
                })
                murs.append(wall)
                print(f"[{song.get('rank_in_lot')}] refus controle {cid}", file=sys.stderr, flush=True)
                continue
            entrée = {
                **projection,
                "purge_verifiee": True,
                "wall_seconds_caller_total": wall,
                "octets_serialises_v2": taille,
                "octets_serialises_partie_midi": len(json.dumps(
                    bloc_midi, ensure_ascii=False,
                    separators=(",", ":")).encode("utf-8")),
            }
            projections.append(entrée)
            murs.append(wall)
            octets_v2.append(taille)
            _checkpoint()
            print(f"[{song.get('rank_in_lot')}] ok {cid} ({wall:.1f}s, {taille} o, tempo={projection['tempo'].get('mediane_bpm')})", file=sys.stderr, flush=True)
    finally:
        # Le run_root ne doit contenir aucun rapport après purge un à un ;
        # on vérifie puis on nettoie le conteneur vide.
        restes = list(run_root.rglob("*")) if run_root.exists() else []
        shutil.rmtree(run_root, ignore_errors=True)

    refus_par_cause = dict(sorted(collections.Counter(
        r["refus"] for r in refus_nommes).items()))
    murs_ok = [p["wall_seconds_caller_total"] for p in projections]
    doc = {
        "schema": "anamu-pop-lot100-projections-v2",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task": "r56-rejeu-v2-lot100",
        "inputs": {
            "selection": "corpus/pop/lot100/selection.json",
            "selection_sha256": _sha256_fichier(Path(selection_path)),
            "lot_dir": str(lot_dir),
            "sha_verifie_avant_run": True,
        },
        "envelope_config": {
            "command": "analyse-piece --evidence traits (profil MIDI par défaut unknown) + passe MIDI-direct bornée",
            "time_ceiling_seconds": 60.0,
            "size_ceiling_bytes": 25 * 1024 * 1024,
            "ram_fraction": 0.5,
            "cpu_fraction": 0.5,
            "caller_timeout_seconds": 90,
            "sequential_one_heavy_at_a_time": True,
            "outputs_under_tmpdir_only": True,
            "purge_after_extraction_verified": True,
            "budget_v2_bytes": BUDGET_BYTES,
        },
        "totaux": {
            "identites_lot": len(songs),
            "projections": len(projections),
            "refus_nommes": len(refus_nommes),
            "refus_par_cause": refus_par_cause,
            "wall_seconds_caller_median_sur_projections": (
                round(statistics.median(murs_ok), 4) if murs_ok else None),
            "wall_seconds_caller_total_sur_projections": (
                round(sum(murs_ok), 4) if murs_ok else None),
            "wall_seconds_caller_total_tous_runs": round(sum(murs), 4) if murs else None,
            "octets_v2_median": (
                int(statistics.median(octets_v2)) if octets_v2 else None),
            "octets_v2_max": max(octets_v2) if octets_v2 else None,
            "octets_v2_min": min(octets_v2) if octets_v2 else None,
            "budget_v2_bytes": BUDGET_BYTES,
            "toutes_dans_budget": all(o <= BUDGET_BYTES for o in octets_v2),
            "run_root_restes_avant_purge_conteneur": len(restes),
        },
        "projections": projections,
        "refus_nommes": refus_nommes,
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "sortie": str(out_path),
        "identites": len(songs),
        "projections": len(projections),
        "refus": len(refus_nommes),
        "refus_par_cause": refus_par_cause,
        "wall_median_s": doc["totaux"]["wall_seconds_caller_median_sur_projections"],
        "wall_total_s": doc["totaux"]["wall_seconds_caller_total_tous_runs"],
        "octets_v2_median": doc["totaux"]["octets_v2_median"],
        "octets_v2_max": doc["totaux"]["octets_v2_max"],
        "run_root_restes_avant_purge_conteneur": len(restes),
    }, ensure_ascii=False, indent=2))
    return 0 if (len(projections) + len(refus_nommes) == len(songs)
                 and not restes) else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", type=Path, metavar="SELECTION_JSON",
                        help="valider l'extracteur sur les premières chansons "
                             "du lot (lot-01 en lecture seule, stdout seulement)")
    parser.add_argument("--lot-dir", type=Path,
                        default=Path.home() / "projects/anamu-data/pop/lot-01",
                        help="répertoire lot-01 contenant items/<id>/score.mid")
    parser.add_argument("--count", type=int, default=3,
                        help="nombre de chansons du self-check (défaut 3)")
    parser.add_argument("--file", type=Path, metavar="MIDI",
                        help="extraire un seul fichier et imprimer la partie MIDI")
    parser.add_argument("--assemble", type=Path, metavar="SELECTION_JSON",
                        help="assembler la projection v2 complète d'une chanson "
                             "(MIDI-direct + run analyse-piece borné, rapport lu "
                             "avant purge) et imprimer le résumé borné")
    parser.add_argument("--catalogue-id",
                        help="avec --assemble : catalogue_id à assembler "
                             "(défaut : première chanson de la sélection)")
    parser.add_argument("--replay-lot", type=Path, metavar="SELECTION_JSON",
                        help="rejeu borné séquentiel du lot complet (r56) : "
                             "100 identités depuis lot-01, purge un à un")
    parser.add_argument("--out", type=Path, metavar="OUT",
                        help="avec --replay-lot : projections-v2.json committable")
    args = parser.parse_args(argv)
    modes = [bool(args.self_check), bool(args.file), bool(args.assemble),
             bool(args.replay_lot)]
    if sum(modes) != 1:
        parser.error("choisir exactement l'une des options "
                     "--self-check, --file, --assemble ou --replay-lot")
    if args.replay_lot:
        if not args.out:
            parser.error("--replay-lot exige --out")
        return _rejeu_lot(args.replay_lot, args.out, args.lot_dir)
    if args.file:
        try:
            bloc = extract_midi_direct(args.file)
        except ProjectionV2Refusal as exc:
            print(json.dumps({"statut": "refus", "refus": exc.reason,
                              "detail": exc.detail}, ensure_ascii=False, indent=2))
            return 2
        print(json.dumps({"statut": "extrait", "partie_midi": bloc},
                         ensure_ascii=False, indent=2))
        return 0
    if args.assemble:
        selection = json.loads(Path(args.assemble).read_text(encoding="utf-8"))
        songs = selection["songs"] if isinstance(selection, dict) else selection
        song = next((s for s in songs
                     if not args.catalogue_id
                     or s.get("catalogue_id") == args.catalogue_id), None)
        if song is None:
            print(json.dumps({"statut": "refus", "refus": "chanson_absente",
                              "detail": f"catalogue_id {args.catalogue_id!r} "
                                        "absent de la sélection"},
                             ensure_ascii=False, indent=2))
            return 2
        lot_dir = args.lot_dir
        midi_path = Path(lot_dir) / "items" / song["catalogue_id"] / "score.mid"
        run_root = Path(os.environ.get("TMPDIR") or
                        "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp") \
            / "r56-projection-v2-assemble"
        try:
            bloc = extract_midi_direct(
                midi_path, expected_sha256=song.get("midi_sha256"),
                expected_bytes=song.get("midi_bytes"))
            assemblage = _analyser_puis_assembler(
                song, midi_path, Path(lot_dir), run_root)
        except ProjectionV2Refusal as exc:
            print(json.dumps({"statut": "refus", "refus": exc.reason,
                              "detail": exc.detail}, ensure_ascii=False, indent=2))
            return 2
        projection = assemblage["projection"]
        taille = len(json.dumps(projection, ensure_ascii=False,
                                 separators=(",", ":")).encode("utf-8"))
        print(json.dumps({
            "statut": "assemble",
            "catalogue_id": song["catalogue_id"],
            "octets_serialises_complet": taille,
            "budget_octets": BUDGET_BYTES,
            "dans_budget": taille <= BUDGET_BYTES,
            "tempo_mediane_bpm": bloc["tempo"]["mediane_bpm"],
            "tonalite_mode": projection.get("tonalite_mode"),
            "repetitions_total":
                projection["repetitions_mesurees"]["total"],
            "effectifs_traits_total":
                projection["effectifs"]["traits_total"],
            "meta": assemblage["meta"],
        }, ensure_ascii=False, indent=2))
        return 0 if taille <= BUDGET_BYTES else 2
    return _self_check(args.self_check, args.lot_dir, args.count)


if __name__ == "__main__":
    raise SystemExit(main())
