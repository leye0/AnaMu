"""Confronter les lectures aug6 au cas MTE-1221 « même sonorité, deux destinations » (H12).

Entrées en lecture seule :

- ``docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid`` —
  tranches simultanées via ``pitched_segments`` (profil gm1) ; les lignes
  sont les correspondances ``track:channel`` non ambiguës ou ``None`` ;
- ``docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml``
  — témoin adjacent de la graphie écrite (seule source d'orthographe) ;
- ``analysis/examples/chromatic-context-execution.md`` — preuve antérieure
  à recouper (spans 7680–9600 et 24960–26880, touches 44, 51, 60, 66).

Méthode énoncée : pour chaque tranche documentée, collections de classes de
hauteur recomputées depuis le MIDI, puis confrontées aux lectures
``anamu.harmony.aug6`` de la variante Ger+6 dans les tonalités candidates
dont ``aug6_pcs`` égale exactement la collection observée (C majeur et
C mineur — mêmes classes, graphies de la route 6/4 distinctes par la tierce).
Trois destinations sont comparées côte à côte, sans trancher : résolution
directe Ger+6 → V, route via la 6/4 cadentielle, lecture enharmonique
V7/bII respellée (Fa♯→Sol♭) vers bII. Concordances chiffrées en classes de
hauteur (intersection, manquantes, surnuméraires) et, quand les lignes
``track:channel`` le permettent, en mouvements individuels par ligne source ;
sinon le mouvement est écrit ``inconnu``.

Aucune orthographe n'est déduite du MIDI seul et aucune modulation n'est
certifiée : le module aug6 ne fournit pas de table de mouvements par ton pour
la lecture enharmonique, celle-ci est donc contrôlée par appartenance des
classes observées à la cible bII, les mouvements individuels observés étant
listés tels quels.

Sortie JSON sur stdout ; aucun fichier d'entrée modifié.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from anamu.harmony.aug6 import aug6_pcs, compare_variants
from anamu.harmony.chords import Quality
from anamu.harmony.pitch import Key, pc_name
from anamu_analysis.detectors import pitched_segments
from anamu_analysis.midi_io import read_midi

ROOT = Path(__file__).resolve().parents[2]
MIDI_PATH = ROOT / "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid"
MUSICXML_PATH = ROOT / "docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml"
PRIOR_PATH = ROOT / "analysis/examples/chromatic-context-execution.md"

#: segments documentés par chromatic-context-execution.md (recoupement requis)
DOCUMENTED = [
    {"label": "segment_1", "chord_span": [7680, 9600], "touches": [44, 51, 60, 66]},
    {"label": "segment_2", "chord_span": [24960, 26880], "touches": [44, 51, 60, 66]},
]

LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def spelling_pc(spelling: str) -> int:
    """Classe de hauteur d'une orthographe sans octave (ex. ``'Eb'``, ``'F#'``)."""
    name = spelling.rstrip("0123456789-")
    pc = LETTER_PC[name[0]]
    for ch in name[1:]:
        pc += 1 if ch == "#" else -1 if ch == "b" else 0
    return pc % 12


def _frame_record(frame: dict) -> dict:
    return {
        "span_ticks": list(frame["span"]),
        "keys": list(frame["keys"]),
        "pcs": sorted({k % 12 for k in frame["keys"]}),
        "lines": dict(frame["lines"]) if frame.get("lines") is not None else None,
    }


def _line_motion_checks(from_frame: dict, to_frame: dict, expected_motions: list[dict]) -> list[dict]:
    """Mouvements attendus (module) confrontés aux lignes sources, pc par pc."""
    checks: list[dict] = []
    for motion in expected_motions:
        from_pc = spelling_pc(str(motion["spelling"]))
        to_pc = int(motion["to_pitch_class"])
        record: dict = {
            "role": motion["role"],
            "label": motion["label"],
            "spelling": motion["spelling"],
            "from_pc": from_pc,
            "to_label": motion["to_label"],
            "to_spelling": motion["to_spelling"],
            "to_pc": to_pc,
            "candidates": [],
        }
        from_lines, to_lines = from_frame.get("lines"), to_frame.get("lines")
        if from_lines is None or to_lines is None:
            record["status"] = "inconnu"
            record["detail"] = "correspondance track:channel indisponible sur l'une des tranches"
            checks.append(record)
            continue
        candidates = [ln for ln, key in sorted(from_lines.items()) if key % 12 == from_pc]
        if not candidates:
            record["status"] = "inconnu"
            record["detail"] = "aucune ligne source sur la classe attendue dans la tranche de départ"
            checks.append(record)
            continue
        for line in candidates:
            to_key = to_lines.get(line)
            if to_key is None:
                record["candidates"].append(
                    {"line": line, "from_key": from_lines[line], "to_key": None,
                     "delta": None, "to_pc": None, "matches_expected_to_pc": None,
                     "status": "inconnu"})
                continue
            record["candidates"].append(
                {"line": line, "from_key": from_lines[line], "to_key": int(to_key),
                 "delta": int(to_key) - int(from_lines[line]), "to_pc": int(to_key) % 12,
                 "matches_expected_to_pc": (int(to_key) % 12) == to_pc,
                 "status": "concorde" if (int(to_key) % 12) == to_pc else "discordant"})
        known = [c for c in record["candidates"] if c["status"] != "inconnu"]
        record["status"] = (
            "concorde" if known and all(c["status"] == "concorde" for c in known)
            else "discordant" if known else "inconnu"
        )
        checks.append(record)
    return checks


def _observed_line_motions(from_frame: dict, to_frame: dict) -> list[dict] | str:
    """Mouvements individuels observés par ligne source, ou ``'inconnu'``."""
    from_lines, to_lines = from_frame.get("lines"), to_frame.get("lines")
    if from_lines is None or to_lines is None:
        return "inconnu"
    motions: list[dict] = []
    for line in sorted(set(from_lines) | set(to_lines)):
        fk, tk = from_lines.get(line), to_lines.get(line)
        motions.append({
            "line": line,
            "from_key": fk,
            "to_key": tk,
            "delta": None if fk is None or tk is None else int(tk) - int(fk),
            "from_pc": None if fk is None else int(fk) % 12,
            "to_pc": None if tk is None else int(tk) % 12,
            "status": "connu" if fk is not None and tk is not None else "inconnu",
        })
    return motions


def _pc_compare(expected: set[int], observed: set[int]) -> dict:
    overlap = sorted(expected & observed)
    if expected == observed:
        verdict = "exacte"
    elif not overlap:
        verdict = "aucun recoupement"
    elif observed < expected:
        verdict = "sous-ensemble (cible incomplète observée)"
    else:
        verdict = "partielle"
    return {
        "expected_pcs": sorted(expected),
        "observed_pcs": sorted(observed),
        "overlap_pcs": overlap,
        "overlap_count": len(overlap),
        "expected_count": len(expected),
        "observed_count": len(observed),
        "missing_expected_pcs": sorted(expected - observed),
        "extra_observed_pcs": sorted(observed - expected),
        "verdict_pc_level": verdict,
    }


def _musicxml_measures() -> list[dict]:
    """Mesures du MusicXML adjacent : orthographes écrites et classes, par mesure."""
    root = ET.parse(MUSICXML_PATH).getroot()
    measures: list[dict] = []
    alter_symbol = {None: "", "0": "", "1": "#", "2": "##", "-1": "b", "-2": "bb"}
    for part in root.findall("part"):
        for measure in part.findall("measure"):
            spellings: list[str] = []
            pcs: list[int] = []
            for note in measure.findall("note"):
                pitch = note.find("pitch")
                if pitch is None:
                    continue
                step = pitch.findtext("step") or ""
                alter = pitch.findtext("alter")
                octave = pitch.findtext("octave") or ""
                spellings.append(f"{step}{alter_symbol.get(alter, '?')}{octave}")
                pcs.append((LETTER_PC[step] + int(alter or 0)) % 12)
            measures.append({
                "measure": measure.get("number"),
                "spellings_written": spellings,
                "pcs": sorted(set(pcs)),
            })
    return measures


def _ger_reading(key: Key) -> dict:
    """Lecture Ger+6 complète du module pour une tonalité candidate."""
    comparison = compare_variants(key)
    variant = next(v for v in comparison.variants if v.quality is Quality.GER6)
    resolution = next(r for r in comparison.resolutions if r.label == "Ger+6")
    via = resolution.via_six_four
    assert via is not None
    return {
        "key": key.to_dict(),
        "ger_spellings_module": list(variant.spellings),
        "ger_pcs_module": sorted(aug6_pcs(key, Quality.GER6)),
        "direct_motions": [m.to_dict() for m in resolution.direct],
        "direct_target_pcs": sorted({int(m.to_pitch_class) for m in resolution.direct}),
        "direct_target_spellings": sorted({str(m.to_spelling) for m in resolution.direct},
                                           key=spelling_pc),
        "parallel_fifth_risk": resolution.parallel_fifth_risk,
        "risk_note": resolution.risk_note,
        "via_six_four_spellings": list(via.six_four_spellings),
        "via_six_four_pcs": sorted({spelling_pc(s) for s in via.six_four_spellings}),
        "via_to_six_four_motions": [m.to_dict() for m in via.to_six_four],
        "via_to_dominant_motions": [m.to_dict() for m in via.to_dominant],
        "enharmonic": resolution.enharmonic.to_dict(),
        "enharmonic_target_pcs": sorted(
            {spelling_pc(s) for s in resolution.enharmonic.target_spellings}),
    }


def main() -> int:
    features = read_midi(MIDI_PATH, "gm1")
    segments = [list(segment) for segment in pitched_segments(features)]

    segment_records = []
    chord_frames: list[dict] = []
    for seg_index, segment in enumerate(segments):
        frames = [_frame_record(f) for f in segment]
        segment_records.append({"segment_index": seg_index, "frames": frames})
        for frame in frames:
            if frame["span_ticks"] in (d["chord_span"] for d in DOCUMENTED):
                chord_frames.append({**frame, "segment_index": seg_index})

    documented_match = [
        {
            "label": doc["label"],
            "documented_span_ticks": doc["chord_span"],
            "documented_touches": doc["touches"],
            "recomputed": next(
                ({"segment_index": cf["segment_index"], "span_ticks": cf["span_ticks"],
                  "keys": cf["keys"], "pcs": cf["pcs"], "lines": cf["lines"]}
                 for cf in chord_frames if cf["span_ticks"] == doc["chord_span"]),
                None),
            "match": any(cf["span_ticks"] == doc["chord_span"] and cf["keys"] == doc["touches"]
                         for cf in chord_frames),
        }
        for doc in DOCUMENTED
    ]

    observed_pcs = {k % 12 for k in DOCUMENTED[0]["touches"]}
    candidate_keys = [
        Key(tonic=tonic, mode=mode)
        for tonic in range(12)
        for mode in ("major", "minor")
        if aug6_pcs(Key(tonic=tonic, mode=mode), Quality.GER6) == frozenset(observed_pcs)
    ]
    readings = {_key_label(k): _ger_reading(k) for k in candidate_keys}

    comparisons: list[dict] = []
    for doc in DOCUMENTED:
        seg = next(s for s in segments
                   if any(list(f["span"]) == doc["chord_span"] for f in s))
        idx = next(i for i, f in enumerate(seg) if list(f["span"]) == doc["chord_span"])
        chord, nxt = seg[idx], seg[idx + 1]
        after = seg[idx + 2] if idx + 2 < len(seg) else None
        for key in candidate_keys:
            reading = readings[_key_label(key)]
            base = {
                "segment": doc["label"],
                "key_candidate": _key_label(key),
                "chord_span_ticks": list(chord["span"]),
                "next_span_ticks": list(nxt["span"]),
                "next_next_span_ticks": list(after["span"]) if after else None,
            }
            # destination immédiate : tranche suivante
            nxt_pcs = {k % 12 for k in nxt["keys"]}
            comparisons.append({**base, "route": "directe vers V",
                                "target_frame": "suivante",
                                **_pc_compare(set(reading["direct_target_pcs"]), nxt_pcs),
                                "line_motion_checks": _line_motion_checks(
                                    chord, nxt, reading["direct_motions"])})
            comparisons.append({**base, "route": "via 6/4 — première jambe (Ger+6 → 6/4)",
                                "target_frame": "suivante",
                                **_pc_compare(set(reading["via_six_four_pcs"]), nxt_pcs),
                                "line_motion_checks": _line_motion_checks(
                                    chord, nxt, reading["via_to_six_four_motions"])})
            comparisons.append({**base, "route": "enharmonique V7/bII → bII",
                                "target_frame": "suivante",
                                **_pc_compare(set(reading["enharmonic_target_pcs"]), nxt_pcs),
                                "line_motion_checks": None,
                                "line_motion_note": "le module ne fournit aucune table de "
                                                    "mouvements par ton pour cette lecture ; "
                                                    "contrôle par appartenance pc seulement",
                                "observed_line_motions": _observed_line_motions(chord, nxt)})
            # tranche +2 : dominante (directe ou après 6/4) / bII différée éventuelle
            if after is not None:
                after_pcs = {k % 12 for k in after["keys"]}
                comparisons.append({**base, "route": "via 6/4 — deuxième jambe (6/4 → V)",
                                    "target_frame": "suivante+1",
                                    **_pc_compare(set(reading["direct_target_pcs"]), after_pcs),
                                    "line_motion_checks": _line_motion_checks(
                                        nxt, after, reading["via_to_dominant_motions"])})
                comparisons.append({**base, "route": "directe vers V (tranche +2, cumul)",
                                    "target_frame": "suivante+1",
                                    **_pc_compare(set(reading["direct_target_pcs"]), after_pcs),
                                    "line_motion_checks": _line_motion_checks(
                                        chord, after, reading["direct_motions"])})
                comparisons.append({**base, "route": "enharmonique V7/bII → bII (tranche +2)",
                                    "target_frame": "suivante+1",
                                    **_pc_compare(set(reading["enharmonic_target_pcs"]), after_pcs),
                                    "line_motion_checks": None,
                                    "line_motion_note": "lecture à la tranche +2 seulement ; "
                                                        "aucune motion par ton dans le module",
                                    "observed_line_motions": _observed_line_motions(chord, after)})

    measures = _musicxml_measures()
    payload = {
        "inputs": {
            "midi": MIDI_PATH.relative_to(ROOT).as_posix(),
            "musicxml_adjacent": MUSICXML_PATH.relative_to(ROOT).as_posix(),
            "prior_report": PRIOR_PATH.relative_to(ROOT).as_posix(),
            "prior_report_recomputed_match": all(d["match"] for d in documented_match),
            "documented": documented_match,
            "method": "pitched_segments (profil gm1) ; tonalité candidate dérivée par égalité "
                      "aug6_pcs Ger+6 == collection observée sur les 24 couples tonique/mode ; "
                      "comparaisons pc par tranche, mouvements par ligne track:channel quand "
                      "disponibles sinon 'inconnu'",
        },
        "midi": {
            "notes": len(features["notes"]),
            "ticks_per_quarter": features["ticks_per_quarter"],
            "segments": segment_records,
        },
        "musicxml": {
            "source_note": "orthographes écrites du seul MusicXML adjacent ; jamais déduites du MIDI",
            "measures": measures,
            "measures_with_exact_ger_pcs": [
                m for m in measures if set(m["pcs"]) == observed_pcs],
        },
        "aug6_readings_ger": readings,
        "candidate_tonics_derivation": {
            "observed_pcs": sorted(observed_pcs),
            "candidates": [_key_label(k) for k in candidate_keys],
            "candidates_note": "C majeur et C mineur donnent les mêmes classes Ger+6 ; "
                               "leurs graphies de 6/4 diffèrent (tierce Mi♮ en majeur, "
                               "Mi♭ en mineur) — conservées côte à côte",
        },
        "comparisons": comparisons,
        "limits": [
            "le MIDI ne porte aucune graphie : l'orthographe Ger+6 (La♭-Do-Mi♭-Fa♯) et sa "
            "respelling (Sol♭) sont attestées uniquement par le MusicXML adjacent cité",
            "aucune modulation n'est certifiée depuis le MIDI (limite reprise de "
            "chromatic-context-execution.md) : les destinations sont des lectures "
            "concurrentes confrontées aux collections observées",
            "les lignes sont les correspondances track:channel du MIDI source, pas une "
            "attribution de voix universelle ; un échange de classes entre lignes "
            "apparaît tel quel dans les mouvements individuels",
            "le module aug6 ne fournit pas de mouvements par ton pour la lecture "
            "enharmonique : contrôle par appartenance des classes à la cible bII",
            "tonalité candidate locale seulement (C), dérivée de la collection Ger+6 ; "
            "pas une tonalité globale établie",
        ],
        "tonic_names_sharp": {str(pc): pc_name(pc) for pc in range(12)},
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def _key_label(key: Key) -> str:
    return f"{pc_name(key.tonic)} {'majeur' if key.mode == 'major' else 'mineur'}"


if __name__ == "__main__":
    raise SystemExit(main())
