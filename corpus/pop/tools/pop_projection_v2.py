#!/usr/bin/env python3
"""Extracteur MIDI-direct borné des projections pop v2 (chantier 56).

Contribution à l'usage idéal : pour que le lookup puisse répondre en langage
musical humain (« en tempo médian », « en quelles métriques », « quelle
batterie », densités par canal), ce module mesure **dans le fichier MIDI**
les valeurs observées que le niveau d'évidence ``traits`` ne porte pas —
tempo en tête en double unité bpm/µs-noire, signatures métriques, durée,
histogramme des touches du canal 9, patron rythmique de basse, densités,
étendues de hauteurs et vélocités par canal — directement dans le dict de
projection retourné. Aucune écriture hors de ce dict.

Contrat : ``corpus/pop/projection-v2/schema.json`` (+ ``schema.md``), schéma
``anamu-pop-projection/v2``. Ce module ne produit que la **partie MIDI-directe**
du schéma (identité catalogue, répétitions mesurées, effectifs par détecteur
et provenance relèvent des autres passes du rejeu v2) :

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
  qu'aucun détecteur n'établit de centre tonal.

Validation bornée (sorties stdout seulement) ::

    timeout 300 python3 corpus/pop/tools/pop_projection_v2.py \
        --self-check corpus/pop/lot100/selection.json

lit les 3 premières chansons du lot depuis
``~/projects/anamu-data/pop/lot-01/``, vérifie sha256, bornes et taille
sérialisée, et confronte le tempo publié à une relecture mido indépendante
des événements ``set_tempo`` (déduplication, médianes/étendues/badges,
conversion µs/noire→bpm revérifiée).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from bisect import bisect_right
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
    resultats = []
    conforme_global = True
    for song in songs[:count]:
        catalogue_id = song["catalogue_id"]
        path = Path(lot_dir) / "items" / catalogue_id / "score.mid"
        entree = {"catalogue_id": catalogue_id, "rank_in_lot": song.get("rank_in_lot")}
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
            taille = len(json.dumps(bloc, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8"))
            champs_absents = [n for n in MIDI_FIELD_NAMES if n not in bloc]
            confrontation = tempo_confrontation_independante(path, bloc)
            entree.update({
                "statut": "extrait",
                "octets_serialises_partie_midi": taille,
                "budget_octets": BUDGET_BYTES,
                "dans_budget": taille <= BUDGET_BYTES,
                "champs_midi_absents": champs_absents,
                "champs_midi_non_porte": _champs_non_porte(bloc),
                "ticks_per_quarter": bloc["ticks_per_quarter"],
                "tempo_mediane_us_per_quarter": bloc["tempo"]["mediane_us_per_quarter"],
                "tempo_mediane_bpm": bloc["tempo"]["mediane_bpm"],
                "tempo_etendue_bpm": bloc["tempo"]["etendue_bpm"],
                "tempo_evenements_declares": bloc["tempo"]["nombre_evenements_declares"],
                "signatures_distinctes": bloc["signatures_metriques"]["distinctes"],
                "duree_ticks": bloc["duree_ticks"],
                "duree_secondes": bloc["duree_secondes"],
                "duree_secondes_base": bloc["duree_secondes_base"],
                "batterie_canal_9": {
                    "total_attaques": bloc["batterie_canal_9"]["total_attaques"],
                    "nombre_touches_distinctes":
                        bloc["batterie_canal_9"]["nombre_touches_distinctes"],
                },
                "patron_basse_partition": bloc["patron_basse"]["partition_basse_selectionnee"],
                "tempo_confrontation_independante": confrontation,
            })
            if champs_absents or taille > BUDGET_BYTES or not confrontation["conforme"]:
                conforme_global = False
        except ProjectionV2Refusal as exc:
            entree["statut"] = "refus"
            entree["refus"] = exc.reason
            entree["detail"] = exc.detail
            conforme_global = False
        resultats.append(entree)
    print(json.dumps({
        "mode": "self-check",
        "selection": str(selection_path),
        "lot_dir": str(lot_dir),
        "chansons_demandees": count,
        "conforme": conforme_global,
        "chansons": resultats,
    }, ensure_ascii=False, indent=2))
    return 0 if conforme_global else 1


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
    args = parser.parse_args(argv)
    if bool(args.self_check) == bool(args.file):
        parser.error("choisir exactement l'une des options --self-check ou --file")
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
    return _self_check(args.self_check, args.lot_dir, args.count)


if __name__ == "__main__":
    raise SystemExit(main())
