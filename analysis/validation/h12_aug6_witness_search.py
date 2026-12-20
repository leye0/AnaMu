"""Recherche de témoins aug6 italienne/française dans le répertoire réel (H12).

Balayage lecture seule des MIDI réellement présents au commit exécuté :

- `corpus/opera/items/*/score.mid` (439 fichiers au commit d'exécution ;
  le nombre exact est énuméré dans la sortie) ;
- `docs/courses/**/*.mid` (240 fichiers).

Tranches simultanées via `pitched_segments` (profil gm1 explicite, comme le
moteur historique) — intervalles de touches actives, lignes
`track:channel` non ambiguës ou `None`.

Candidats : collections exactes relatives à un tonique candidat `t` —
It {t, t+6, t+8}, Fr {t, t+2, t+6, t+8} — identiques à
`preparation_shapes` de `predominant_relations` (mêmes définitions).
Chaque candidat est recoupé avec `aug6_pcs`/`compare_variants` du module
`anamu.harmony.aug6` (chantier 12) : les classes de hauteur de la variante
dans la tonalité candidate doivent égaler la collection observée ;
les lectures concurrentes (graphies, résolution directe, route 6/4,
lecture enharmonique) sont conservées côte à côte, jamais tranchées.

Témoin positif (au sens du critère de cette tâche) : relation
`predominant_relations` de famille `italian_sixth`/`french_sixth` —
collection exacte, succession dominante directe ou via 6/4 compatible —
avec basse (plus petite touche active) sur la classe b6 (t+8) et
recoupement aug6 vérifié. Les mouvements de lignes b6/#4 sont rapportés
tels quels (`directed_lines` champ à champ) : liste vide = observé
absent sur correspondance de lignes connue ; `None` = lignes inconnues.

Quasi-candidats rejetés (jamais promus) : collection exacte sans dominante
suivante compatible (`sans_dominante_suivante`), collection exacte avec
dominante mais basse hors b6 (`collection_sans_basse_b6`), ainsi que les
relations predominant dont les lignes sont inconnues
(`ligne_inconnue` — le mouvement ne peut être attesté, pas nié).

Aucune orthographe ni fonction n'est affirmée depuis les classes de
hauteur : le MIDI ne porte aucune graphie. Tonicité/mode candidats sont
des hypothèses locales relatives à la dominante suivante
(`predominant_relations` en fournit le tonique cible), pas une tonalité
établie. Aucun quota de témoins ; un résultat négatif est explicite.

Sortie JSON sur stdout ; aucun MIDI modifié, aucun corpus créé.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from anamu.harmony.aug6 import aug6_pcs, compare_variants
from anamu.harmony.chords import Quality
from anamu.harmony.pitch import Key, pc_name
from anamu_analysis.chromatic_relations import pcs as frame_pcs
from anamu_analysis.detectors import pitched_segments
from anamu_analysis.midi_io import read_midi
from anamu_analysis.predominant_relations import predominant_relations, preparation_shapes
from anamu_analysis.tonal_relations import collection

ROOT = Path(__file__).resolve().parents[2]

#: correspondance famille predominant_relations -> variante aug6
FAMILY_QUALITY = {
    "italian_sixth": Quality.ITA6,
    "french_sixth": Quality.FRA6,
}

#: collections relatives au tonique (mêmes définitions que preparation_shapes)
IT_STEPS = (0, 6, 8)
FR_STEPS = (0, 2, 6, 8)


def _relative_collections(frame: dict) -> list[int]:
    """Toniques candidats `t` dont la collection It/Fr égale celle de la tranche."""
    hits: list[int] = []
    pitches = frame_pcs(frame)
    for t in range(12):
        if pitches in (collection(t, IT_STEPS), collection(t, FR_STEPS)):
            hits.append(t)
    return hits


def _aug6_crosscheck(frame_pcs_set: frozenset[int], tonic_pc: int, family: str) -> dict:
    """Recoupe la collection observée avec les lectures du module aug6.

    Deux modes candidats (majeur/mineur) : les classes de hauteur d'It/Fr
    sont identiques dans les deux modes, mais les graphies et lectures
    enharmoniques diffèrent — les deux sont conservées côte à côte.
    """
    quality = FAMILY_QUALITY[family]
    readings = []
    for mode in ("major", "minor"):
        key = Key(tonic=tonic_pc, mode=mode)
        pcs = aug6_pcs(key, quality)
        if pcs != frame_pcs_set:
            readings.append({"mode": mode, "matched": False, "observed_pcs": sorted(frame_pcs_set),
                             "aug6_pcs": sorted(pcs)})
            continue
        comparison = compare_variants(key)
        variant = next(v for v in comparison.variants if v.quality is quality)
        resolution = next(r for r in comparison.resolutions if r.label == variant.label)
        readings.append(
            {
                "mode": mode,
                "matched": True,
                "key_reading": key.to_dict(),
                "variant_label": variant.label,
                "variant_spellings": list(variant.spellings),
                "shared_spellings": list(comparison.shared_spellings),
                "direct_motions": [m.to_dict() for m in resolution.direct],
                "parallel_fifth_risk": resolution.parallel_fifth_risk,
                "risk_note": resolution.risk_note,
                "via_six_four": resolution.via_six_four.to_dict() if resolution.via_six_four else None,
                "enharmonic": resolution.enharmonic.to_dict(),
            }
        )
    return {"tonic_pc": tonic_pc, "tonic_name_sharp": pc_name(tonic_pc), "family": family,
            "quality": quality.value, "mode_readings": readings}


def _candidate_record(rel_path: str, seg_index: int, frame_index: int, frame: dict,
                      tonic_pc: int, family: str) -> dict:
    return {
        "file": rel_path,
        "segment_index": seg_index,
        "frame_index": frame_index,
        "span_ticks": list(frame["span"]),
        "keys": list(frame["keys"]),
        "pcs": sorted(frame_pcs(frame)),
        "bass_pc": min(frame["keys"]) % 12,
        "tonic_candidate_pc": tonic_pc,
        "tonic_candidate_name": pc_name(tonic_pc),
        "family": family,
        "bass_on_lowered_sixth": (min(frame["keys"]) % 12) == (tonic_pc + 8) % 12,
        "lines_known": frame.get("lines") is not None,
    }


def _analyse_file(path: Path) -> dict:
    rel_path = path.relative_to(ROOT).as_posix()
    try:
        features = read_midi(path, "gm1")
    except Exception as exc:  # illisible : raison conservée, jamais masquée
        return {"file": rel_path, "status": "illisible",
                "reason": f"{type(exc).__name__}: {exc}", "notes": 0, "frames": 0,
                "candidates_exact": [], "witnesses": [], "quasi_candidates": []}

    candidates: list[dict] = []
    witnesses: list[dict] = []
    quasi: list[dict] = []
    total_frames = 0

    for seg_index, segment in enumerate(pitched_segments(features)):
        total_frames += len(segment)
        relations = list(predominant_relations(segment))
        by_frame: dict[int, list[dict]] = {}
        for rel in relations:
            if rel.get("family") in FAMILY_QUALITY:
                by_frame.setdefault(int(rel["frame_index"]), []).append(rel)

        # Collections exactes (balayage exhaustif, indépendant des relations)
        for frame_index, frame in enumerate(segment):
            for tonic_pc in _relative_collections(frame):
                pitches = frame_pcs(frame)
                family = "italian_sixth" if pitches == collection(tonic_pc, IT_STEPS) else "french_sixth"
                record = _candidate_record(rel_path, seg_index, frame_index, frame, tonic_pc, family)
                candidates.append(record)

                rels = [r for r in by_frame.get(frame_index, [])
                        if r.get("target_tonic_pc") == tonic_pc and r.get("family") == family]
                if not rels:
                    quasi.append({**record, "rejection": "sans_dominante_suivante",
                                  "detail": "collection exacte sans succession dominante "
                                            "directe ou via 6/4 compatible (predominant_relations)"})
                    continue
                if not record["bass_on_lowered_sixth"]:
                    quasi.append({**record, "rejection": "collection_sans_basse_b6",
                                  "detail": "dominante suivante présente mais plus petite "
                                            "touche active hors classe b6 (t+8)",
                                  "relations": [_relation_summary(r) for r in rels]})
                    continue

                for rel in rels:
                    cross = _aug6_crosscheck(frozenset(pitches), tonic_pc, family)
                    if not any(m["matched"] for m in cross["mode_readings"]):
                        quasi.append({**record, "rejection": "recoupement_aug6_echec",
                                      "detail": "classes observées absentes des lectures aug6_pcs",
                                      "relations": [_relation_summary(rel)]})
                        continue
                    witness = {
                        **record,
                        "variant_label": FAMILY_QUALITY[family].value,
                        "route": rel.get("route"),
                        "dominant_root_pc": rel.get("dominant_root_pc"),
                        "dominant_quality": rel.get("dominant_quality"),
                        "dominant_frame_index": rel.get("dominant_frame_index"),
                        "dominant_span_ticks": list(segment[int(rel["dominant_frame_index"])]["span"]),
                        "dominant_in_root_position": rel.get("dominant_in_root_position"),
                        "lowered_sixth_down_lines": rel.get("lowered_sixth_down_lines"),
                        "raised_fourth_up_lines": rel.get("raised_fourth_up_lines"),
                        "preceding_tonic_modes": rel.get("preceding_tonic_modes"),
                        "subsequent_tonic_modes": rel.get("subsequent_tonic_modes"),
                        "cadential_six_four_line_candidates": rel.get("cadential_six_four_line_candidates"),
                        "line_motion_semitones": rel.get("line_motion_semitones"),
                        "aug6_crosscheck": cross,
                        "competing_readings": _competing_readings(segment, frame_index, tonic_pc, family),
                    }
                    witnesses.append(witness)
                    # Lignes inconnues : le mouvement ne peut être attesté.
                    if rel.get("lowered_sixth_down_lines") is None or rel.get("raised_fourth_up_lines") is None:
                        quasi.append({**record, "rejection": "ligne_inconnue",
                                      "detail": "correspondance de lignes (track/channel non ambigu) "
                                                "indisponible : mouvements b6/#4 inconnus, non niés",
                                      "relations": [_relation_summary(rel)]})

    return {"file": rel_path, "status": "lu", "notes": len(features["notes"]),
            "frames": total_frames, "ticks_per_quarter": features["ticks_per_quarter"],
            "candidates_exact": candidates, "witnesses": witnesses, "quasi_candidates": quasi}


def _relation_summary(rel: dict) -> dict:
    keep = ("family", "relation", "target_tonic_pc", "dominant_root_pc", "dominant_quality",
            "dominant_frame_index", "route", "dominant_in_root_position",
            "lowered_sixth_down_lines", "raised_fourth_up_lines", "lowered_sixth_in_bass",
            "preceding_tonic_modes", "subsequent_tonic_modes")
    return {k: rel.get(k) for k in keep}


def _competing_readings(segment: list[dict], frame_index: int, tonic_pc: int, family: str) -> list[dict]:
    """Lectures concurrentes conservées côte à côte (jamais tranchées)."""
    readings = []
    for j, frame in enumerate(segment):
        if j == frame_index:
            continue
        for shape in preparation_shapes(frame, tonic_pc):
            readings.append({"frame_index": j, "span_ticks": list(frame["span"]),
                             "keys": list(frame["keys"]),
                             "family": shape.get("family"),
                             "lowered_sixth_in_bass": shape.get("lowered_sixth_in_bass")})
    return readings


def discover_files() -> list[Path]:
    opera = sorted(ROOT.glob("corpus/opera/items/*/score.mid"))
    opera_set = set(opera)
    courses = [p for p in sorted(ROOT.glob("docs/courses/**/*.mid")) if p not in opera_set]
    return opera + courses


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="limite le balayage (développement)")
    args = parser.parse_args()

    files = discover_files()
    if args.limit is not None:
        files = files[: args.limit]

    results = [_analyse_file(p) for p in files]
    read_files = [r for r in results if r["status"] == "lu"]
    unreadable = [r for r in results if r["status"] != "lu"]
    witnesses = [w for r in results for w in r["witnesses"]]
    quasi = [q for r in results for q in r["quasi_candidates"]]
    candidates = [c for r in results for c in r["candidates_exact"]]

    payload = {
        "limites": [
            "tranches simultanées de touches actives (pitched_segments, profil gm1) ; "
            "les tenues séparées et réductions ne sont pas reconstituées",
            "collections exactes seulement ; aucune orthographe ni fonction affirmée "
            "depuis les classes de hauteur (le MIDI ne porte pas de graphie)",
            "tonique/mode candidats = hypothèses locales relatives à la dominante "
            "suivante, pas une tonalité établie",
            "lignes = correspondance track/channel non ambiguë ou inconnue ; "
            "lignes inconnues ≠ absence de résolution",
            "succession dominante directe ou via 6/4 compatible seulement "
            "(predominant_relations) ; pas de réduction, pas de voix inférée",
            "profil gm1 : canal 9 exclu des sonorités ; pas de preuve d'instrument",
        ],
        "scope": {
            "opera_score_mid": len([p for p in files if "corpus/opera/items/" in p.relative_to(ROOT).as_posix()]),
            "docs_courses_mid": len([p for p in files if p.relative_to(ROOT).as_posix().startswith("docs/courses/")]),
            "total_files_discovered": len(files),
        },
        "files_read": [r["file"] for r in read_files],
        "files_unreadable": [{"file": r["file"], "reason": r["reason"]} for r in unreadable],
        "total_notes_read": sum(r["notes"] for r in results),
        "total_frames_examined": sum(r["frames"] for r in results),
        "total_candidates_exact": len(candidates),
        "total_witnesses": len(witnesses),
        "witnesses_by_variant": dict(Counter(w["family"] for w in witnesses)),
        "witnesses_by_route": dict(Counter(str(w["route"]) for w in witnesses)),
        "quasi_by_rejection": dict(Counter(q["rejection"] for q in quasi)),
        "candidates_exact": candidates,
        "witnesses": witnesses,
        "quasi_candidates": quasi,
        "per_file": [{"file": r["file"], "status": r["status"],
                      "notes": r["notes"], "frames": r["frames"],
                      "reason": r.get("reason"),
                      "candidates": len(r["candidates_exact"]),
                      "witnesses": len(r["witnesses"]),
                      "quasi": len(r["quasi_candidates"])} for r in results],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
