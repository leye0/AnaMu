"""Confrontation du module diminué aux MIDI pédagogiques documentés (chantier 10).

Exécute `anamu.diminished` en lecture seule sur les trois MIDI du rapport
historique `analysis/examples/diminished-paths-execution.md` :

- ancres de co-attaque (>= 3 notes au même `onset_tick`, touches des pistes
  et canaux qui les portent) extraites via `anamu_analysis.midi_io.read_midi` ;
- lectures du module (`readings_from_keys`, registre réel) par ancre ;
- `passage_function` sur les triples complets nécessaires (prev, dim, next) —
  seules les occurrences encadrées par deux ancres ont une triple ;
- guides `resolve_leading_tone` confrontés aux lignes réelles
  (track/channel) : une lecture est **confirmée** seulement si la triade
  cible (majeure ou mineure) est un sous-ensemble des classes de l'ancre
  suivante **et** si le pas de sensible (+1 demi-ton) est présent sur la
  ligne de la touche racine réelle.

Les montées d'un demi-ton sans cible complète sont rapportées comme
contre-cas (`semi_without_target`), jamais promues en cibles.

Sortie JSON sur stdout ; aucun MIDI généré, aucun corpus nouveau.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from anamu.diminished import passage_function, readings_from_keys, resolve_leading_tone
from anamu_analysis.midi_io import read_midi

ROOT = Path(__file__).resolve().parents[2]

FILES = (
    "docs/courses/berklee/HR-215/exemple.mid",
    "docs/courses/mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid",
    "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
)

#: taille minimale d'une ancre de co-attaque retenue pour le parcours
MIN_ANCHOR_NOTES = 3


def _pcs_of(notes: list[dict]) -> list[int]:
    return sorted({int(n["midi_key"]) % 12 for n in notes})


def _keys_of(notes: list[dict]) -> list[int]:
    return sorted(int(n["midi_key"]) for n in notes)


def _lane(note: dict) -> str:
    return f"track:{note['track']}:channel:{note['channel']}"


def _triad(tonic_pc: int, quality: str) -> frozenset[int]:
    steps = (0, 4, 7) if quality == "major" else (0, 3, 7)
    return frozenset((tonic_pc + s) % 12 for s in steps)


def _analyse_file(rel_path: str) -> dict:
    path = ROOT / rel_path
    features = read_midi(path, "unknown")
    notes = features["notes"]

    by_onset: dict[int, list[dict]] = defaultdict(list)
    for note in notes:
        by_onset[int(note["onset_tick"])].append(note)
    ancre_ticks = sorted(t for t, ns in by_onset.items() if len(ns) >= MIN_ANCHOR_NOTES)
    ancre_index = {t: i for i, t in enumerate(ancre_ticks)}

    occurrences: list[dict] = []
    for tick in ancre_ticks:
        anchor_notes = by_onset[tick]
        keys = _keys_of(anchor_notes)
        registered = readings_from_keys(keys)
        if not registered:
            continue
        idx = ancre_index[tick]
        prev_tick = ancre_ticks[idx - 1] if idx > 0 else None
        next_tick = ancre_ticks[idx + 1] if idx + 1 < len(ancre_ticks) else None
        prev_notes = by_onset[prev_tick] if prev_tick is not None else []
        next_notes = by_onset[next_tick] if next_tick is not None else []
        next_pcs = frozenset(_pcs_of(next_notes))

        passage = None
        if prev_tick is not None and next_tick is not None:
            passage = passage_function(_keys_of(prev_notes), keys, _keys_of(next_notes)).to_dict()

        readings: list[dict] = []
        for reading in registered:
            tonic_pc = (reading.root_pc + 1) % 12
            guide = next(
                g
                for g in resolve_leading_tone(reading.root_pc, tonic_pc, quality="major")
                if g.from_pc == reading.root_pc
            )
            source_notes = [n for n in anchor_notes if int(n["midi_key"]) == reading.root_key]
            lanes = sorted({_lane(n) for n in source_notes})
            next_keys_by_lane: dict[str, list[int]] = {}
            for lane in lanes:
                track = int(lane.split(":")[1])
                channel = int(lane.split(":")[3])
                next_keys_by_lane[lane] = sorted(
                    int(n["midi_key"])
                    for n in next_notes
                    if n["track"] == track and n["channel"] == channel
                )
            demi = any(
                (reading.root_key + 1) in lane_keys for lane_keys in next_keys_by_lane.values()
            )
            maj_ok = _triad(tonic_pc, "major") <= next_pcs
            min_ok = _triad(tonic_pc, "minor") <= next_pcs
            confirmed = bool(next_tick is not None and demi and (maj_ok or min_ok))
            readings.append(
                {
                    "root_pc": reading.root_pc,
                    "root_key": reading.root_key,
                    "tonic_pc": tonic_pc,
                    "guide": guide.to_dict(),
                    "source_events": [n["id"] for n in source_notes],
                    "lanes": lanes,
                    "next_keys_by_lane": next_keys_by_lane,
                    "leading_tone_rise_on_lane": demi,
                    "major_triad_subset": maj_ok,
                    "minor_triad_subset": min_ok,
                    "confirmed": confirmed,
                    "semi_without_target": not confirmed and demi,
                }
            )

        occurrences.append(
            {
                "tick": tick,
                "keys": keys,
                "pcs": _pcs_of(anchor_notes),
                "lanes": sorted(
                    {
                        f"{_lane(n)}:{n['midi_key']}"
                        for n in anchor_notes
                    }
                ),
                "events": [n["id"] for n in anchor_notes],
                "prev_tick": prev_tick,
                "prev_keys": _keys_of(prev_notes) if prev_tick is not None else None,
                "next_tick": next_tick,
                "next_keys": _keys_of(next_notes) if next_tick is not None else None,
                "next_pcs": sorted(next_pcs),
                "passage": passage,
                "readings": readings,
            }
        )

    return {
        "file": rel_path,
        "attacks": len(notes),
        "anchor_ticks": list(ancre_ticks),
        "occurrences": occurrences,
        "occurrence_count": len(occurrences),
        "reading_count": sum(len(o["readings"]) for o in occurrences),
        "confirmed_count": sum(
            1 for o in occurrences for r in o["readings"] if r["confirmed"]
        ),
    }


def main() -> int:
    results = [_analyse_file(rel) for rel in FILES]
    payload = {
        "limites": [
            "ancres de co-attaque seules (>= 3 notes au même onset_tick)",
            "notes tenues séparées : non comptées dans une ancre",
            "aucune preuve de graphie ni de perception",
            "une montée d'un demi-ton sans triade cible complète n'est pas une cible",
        ],
        "files": results,
        "total_attacks": sum(r["attacks"] for r in results),
        "total_occurrences": sum(r["occurrence_count"] for r in results),
        "total_readings": sum(r["reading_count"] for r in results),
        "total_confirmed": sum(r["confirmed_count"] for r in results),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
