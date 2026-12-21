"""H35 — Typage des jonctions confronté à la graphie écrite (MIDI apparié / partition).

Entrées en lecture seule, appariement vérifié par recalcul (multisets de
touches par span) sur les couples présents dans le dépôt et consommables
par les lecteurs existants (`read_midi` profil gm1, `read_musicxml` +
`score_frames`) :

- MTE-1221 (couple imposé) : `partition-meme-touche-fa-diese-sol-bemol.musicxml`
  / `meme-touche-fa-diese-sol-bemol.mid` (« même touche fa♯/sol♭ ») ;
- CM-211, CM-212, HR-211 (×2), HR-212, MUTH-251 (×2) : partitions
  `partition-*.musicxml` appariées par le même stem au MIDI voisin.

Aucune autre source n'est consommée ; les MusicXML de percussion
(OMPRD-386, CM-343) et les MIDI sans partition appariée vérifiée sont
listés comme non couverts pour la graphie, jamais comblés par les
classes de hauteurs.

Méthode — deux vues strictement séparées, jamais fusionnées :

1. **Vue MIDI (classes seules).** Par trame appariée, les classes de
   hauteurs MIDI définissent les candidats exacts (racine pc + qualité
   du vocabulaire `anamu.tonal.chords.QUALITY_INTERVALS` dont les pcs
   égalent exactement la collection ; la qualité `dom7` admet aussi la
   collection sans quinte {0,4,10} relevée comme incomplète). Pour
   chaque frontière de région obtenue par `analyze_modulation`
   (fenêtre 2, span 1) sur une séquence MIDI canonique, le type de
   jonction est calculé pour **chaque** graphie de racine énumérée
   (`spellings_for_pc`) : le MIDI ne choisit aucune orthographe, donc
   le résultat MIDI est l'**ensemble** des types compatibles, pas un
   type unique. Quand les graphies énumérées donnent des types
   différents (ex. jonction enharmonique selon la racine), l'écart est
   listé comme indécidable depuis le MIDI seul.

2. **Vue écrite (graphies lues).** Par trame, les orthographes sont
   lues dans le MusicXML (`written_pitch` par note, jamais déduites).
   Le candidat écrit d'une trame est l'accord tertian bâti sur la
   racine lue (ancre de `spelled_shapes` quand elle existe, sinon
   aucune lecture — `sans_lecture_tertiane`) avec la qualité déduite
   des classes lues ; pour une trame `german_sixth`, la collection
   lue est confrontée au noyau tel quel (la graphie F♯ lue n'est pas
   la graphie tertiane d'Ab7 : écart visible, non corrigé). La même
   frontière est alors typée avec `analyze_junction` sur les accords
   écrits, et la lecture enharmonique exacte du noyau
   (`EnharmonicReading.as_dict()`) y est confrontée **aux graphies
   réellement lues** : paire (`Gb→F#`) du noyau vs paire lue sur la
   partition (ex. m.5 Fa♯ / m.14 Sol♭ à touches identiques), sans
   jamais certifier la graphie littérale depuis le MIDI.

Statut épistémique inchangé, repris tel quel dans la sortie :
`THREE_TYPE_EPISTEMIC_STATUS` (« vocabulaire historique,
certification non établie, typage perceptif non évalué »). Aucune
modification du noyau, aucune certification perceptive ou historique
nouvelle, aucun fichier d'entrée modifié. Sortie JSON sur stdout.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from anamu.tonal.chords import QUALITY_INTERVALS, Chord  # noqa: E402
from anamu.tonal.modulation import (  # noqa: E402
    THREE_JUNCTION_TYPES,
    THREE_TYPE_EPISTEMIC_STATUS,
    analyze_junction,
    analyze_modulation,
    analyze_pivot,
    junction_kind_label,
)
from anamu.tonal.function import read_chord_all  # noqa: E402
from anamu.tonal.pitch import Pitch, spellings_for_pc  # noqa: E402
from anamu_analysis.midi_io import read_midi  # noqa: E402
from anamu_analysis.musicxml_io import read_musicxml  # noqa: E402
from anamu_analysis.notation_relations import enharmonic_groups, score_frames  # noqa: E402

#: Couples appariés (partition, MIDI) du dépôt, stem commun vérifié par
#: recalcul ci-dessous. MTE-1221 en tête (couple imposé par la tâche).
PAIRS = [
    ("MTE-1221",
     "docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml",
     "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid"),
    ("CM-212",
     "docs/courses/berklee/CM-212/partition-tonicisation-ou-region-en-sol.musicxml",
     "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid"),
    ("CM-211",
     "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml",
     "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"),
    ("HR-211-une-note",
     "docs/courses/berklee/HR-211/partition-une-note-change-iv-majeur-mineur.musicxml",
     "docs/courses/berklee/HR-211/une-note-change-iv-majeur-mineur.mid"),
    ("HR-211-substitution",
     "docs/courses/berklee/HR-211/partition-substitution-deux-notes-guides.musicxml",
     "docs/courses/berklee/HR-211/substitution-deux-notes-guides.mid"),
    ("HR-212",
     "docs/courses/berklee/HR-212/partition-dominante-resout-devie-ou-glisse.musicxml",
     "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"),
    ("MUTH-251-diminue",
     "docs/courses/mcgill/MUTH-251/partition-diminue-ornement-ou-dominante.musicxml",
     "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid"),
    ("MUTH-251-septieme",
     "docs/courses/mcgill/MUTH-251/partition-septieme-diminuee-quatre-destinations.musicxml",
     "docs/courses/mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid"),
]

#: MusicXML du dépôt non appariés ici (percussion, pas de hauteurs
#: pitchées consommables pour la graphie) — non couverts, jamais comblés.
UNCOVERED_WRITTEN = [
    "docs/courses/berklee-online/OMPRD-386/partition-batterie-1.musicxml",
    "docs/courses/berklee-online/OMPRD-386/partition-batterie-2.musicxml",
    "docs/courses/berklee/CM-343/partition-peaux-trois-interpretes.musicxml",
]

SHAPE_QUALITY = {
    "major_triad": "maj",
    "minor_triad": "min",
    "dominant7": "dom7",
    "dominant7_without_fifth": "dom7",
    "diminished7": "dim7",
    # german_sixth : pas de qualité tertiane du noyau ; la collection
    # lue est confrontée telle quelle (voir lecture écrite ci-dessous).
}


def pitch_name(letter: str, alter: int) -> str:
    return Pitch(letter, alter).name


def written_note_label(note: dict) -> str:
    p = note["written_pitch"]
    return pitch_name(p["step"], p["alter"]) + str(p["octave"])


def exact_candidates(pcs: frozenset[int]) -> list[tuple[int, str, bool]]:
    """(racine pc, qualité, complète) exacts pour une collection de classes.

    Complète : pcs de l'accord == collection. Incomplète relevée :
    `dom7` sans quinte ({0,4,10} relatifs), collection {r, r+4, r+10}.
    Aucune graphie n'est choisie ici : seule la racine pc est fixée.
    """
    out: list[tuple[int, str, bool]] = []
    for root_pc in range(12):
        for quality, intervals in QUALITY_INTERVALS.items():
            full = frozenset((root_pc + i) % 12 for i in intervals)
            if full == pcs:
                out.append((root_pc, quality, True))
            elif quality == "dom7" and set(intervals) == {0, 4, 7, 10}:
                if pcs == frozenset((root_pc + i) % 12 for i in (0, 4, 10)):
                    out.append((root_pc, quality, False))
    return out


def chord_for(root_pitch: Pitch, quality: str, symbol: str = "") -> Chord:
    return Chord(root=root_pitch, quality=quality, symbol=symbol)


def midi_canonical_candidates(pcs: frozenset[int]) -> list[tuple[int, str, bool, Pitch]]:
    """Candidats MIDI énumérés : (racine pc, qualité, complète, racine énumérée).

    L'énumération des graphies de racine (`spellings_for_pc`) rend
    visible ce que le MIDI ne tranche pas ; aucun choix n'est fait.
    """
    out: list[tuple[int, str, bool, Pitch]] = []
    for root_pc, quality, complete in exact_candidates(pcs):
        for spelling in spellings_for_pc(root_pc):
            out.append((root_pc, quality, complete, spelling))
    return out


def written_candidate(frame: dict, lookup: dict, measures_by_tick: dict) -> dict:
    """Lecture écrite d'une trame : graphies lues + candidat tertian éventuel.

    La racine lue est l'ancre de `spelled_shapes` (premier shape) ;
    `german_sixth` n'a pas de qualité tertiane : le candidat écrit est
    alors l'accord de ses classes sur la racine lue, avec la graphie
    lue conservée à part (écart vs graphie tertiane listé par
    l'appelant). Sans shape, aucune lecture (`sans_lecture_tertiane`).
    """
    notes = [lookup[i] for i in frame["note_ids"]]
    spellings = sorted(
        {pitch_name(n["written_pitch"]["step"], n["written_pitch"]["alter"]): None
         for n in notes}
    )
    spells_by_pc: dict[int, list[str]] = defaultdict(list)
    for n in sorted(notes, key=lambda x: x["written_pitch"]["key"]):
        p = n["written_pitch"]
        spells_by_pc[p["key"] % 12].append(
            pitch_name(p["step"], p["alter"]) + str(p["octave"]))
    labels = [written_note_label(n) for n in
              sorted(notes, key=lambda x: x["written_pitch"]["key"])]
    shapes = frame.get("spelled_shapes") or []
    record: dict = {
        "span_ticks": list(frame["span"]),
        "measure_label": notes[0]["measure_label"] if notes else None,
        "written_spellings_by_pc": {str(pc): sorted(set(v))
                                    for pc, v in sorted(spells_by_pc.items())},
        "written_notes_low_to_high": labels,
        "spelled_shapes": [
            {"shape": s["shape"], "anchor_pc": s["anchor_pc"],
             "anchor_spelling": pitch_name(s["anchor_spelling"]["step"],
                                            s["anchor_spelling"]["alter"]),
             "anchor_at_bass": s["anchor_at_bass"]}
            for s in shapes],
    }
    if not shapes:
        record.update(candidate=None, candidate_status="sans_lecture_tertiane")
        return record
    shape = shapes[0]
    anchor = shape["anchor_spelling"]
    root_pitch = Pitch(anchor["step"], anchor["alter"])
    pcs = frozenset(k % 12 for k in frame["keys"])
    quality = SHAPE_QUALITY.get(shape["shape"])
    if quality is None:  # german_sixth : candidat de classes sur racine lue
        matches = [(q, c) for rp, q, c in exact_candidates(pcs) if rp == anchor["key"] % 12]
        quality = matches[0][0] if matches else None
        record["german_sixth_note"] = (
            "graphie lue non tertiane pour la qualité du noyau ; "
            "candidat retenu par classes sur la racine lue, graphies lues conservées")
    if quality is None:
        record.update(candidate=None, candidate_status="sans_lecture_tertiane")
        return record
    complete = pcs == frozenset((root_pitch.pc + i) % 12
                                 for i in QUALITY_INTERVALS[quality])
    chord = chord_for(root_pitch, quality)
    record.update(
        candidate={"root_spelled": root_pitch.name, "root_pc": root_pitch.pc,
                   "quality": quality, "symbol": str(chord),
                   "complete_pcs": complete, "shape": shape["shape"]},
        candidate_status="lecture_tertiane_lue" if complete else "lecture_incomplete_lue",
    )
    return record


def analyze_pair(label: str, musicxml_rel: str, midi_rel: str) -> dict:
    score = read_musicxml(ROOT / musicxml_rel)
    lookup = {n["id"]: n for n in score["notes"]}
    frames = list(score_frames(score))
    measures_by_tick = {m["span_ticks"][0]: m["measure_label"] for m in score["measures"]}

    # Appariement vérifié : multisets de touches par span, partition == MIDI.
    midi = read_midi(ROOT / midi_rel, "gm1")
    score_spans: dict[tuple[int, int], list[int]] = defaultdict(list)
    for n in score["notes"]:
        if n["kind"] == "pitched":
            score_spans[(int(n["onset_tick"]), int(n["release_tick"]))].append(
                n["concert_pitch"]["key"])
    midi_spans: dict[tuple[int, int], list[int]] = defaultdict(list)
    for n in midi["notes"]:
        midi_spans[(int(n["onset_tick"]), int(n["release_tick"]))].append(n["midi_key"])
    span_keys = sorted(set(score_spans) | set(midi_spans))
    mismatches = [
        {"span_ticks": list(k), "score_keys": sorted(score_spans.get(k, [])),
         "midi_keys": sorted(midi_spans.get(k, []))}
        for k in span_keys
        if sorted(score_spans.get(k, [])) != sorted(midi_spans.get(k, []))
    ]
    paired = not mismatches

    written_records = [written_candidate(f, lookup, measures_by_tick) for f in frames]
    midi_records = []
    for f in frames:
        pcs = frozenset(k % 12 for k in f["keys"])
        cands = midi_canonical_candidates(pcs)
        midi_records.append({
            "span_ticks": list(f["span"]),
            "pcs": sorted(pcs),
            "candidates_root_pc_quality": [
                {"root_pc": rp, "root_spelling_enumerated": sp.name,
                 "quality": q, "complete": complete}
                for rp, q, complete, sp in cands],
        })

    # Groupes enharmoniques lus (même multiset de touches, graphies distinctes).
    enh_groups = []
    for g in enharmonic_groups(frames, lookup):
        variants = []
        for v in g["variants"]:
            ids = v["representative_note_ids"]
            spells = [written_note_label(lookup[i]) for i in ids]
            variants.append({
                "frame_indices": v["frame_indices"],
                "spans_ticks": [list(frames[i]["span"]) for i in v["frame_indices"]],
                "measure_labels": [lookup[frames[i]["note_ids"][0]]["measure_label"]
                                     if frames[i]["note_ids"] else None
                                     for i in v["frame_indices"]],
                "spellings": sorted(set(
                    pitch_name(lookup[i]["written_pitch"]["step"],
                               lookup[i]["written_pitch"]["alter"])
                    for i in ids)),
                "note_labels": spells,
            })
        enh_groups.append({"multiset": list(g["registered_multiset"]),
                           "variants": variants})

    boundaries_out: list[dict] = []
    if paired:
        # Séquence MIDI canonique : premier candidat exact complet par
        # graphie énumérée de racine (choix d'énumération, pas de lecture) ;
        # les trames sans candidat exact sont exclues et listées.
        midi_seq_pcs = [frozenset(k % 12 for k in f["keys"]) for f in frames]
        # Frontières retenues, dans l'ordre :
        # (a) frontières de régions d'`analyze_modulation` sur la séquence
        #     écrite (accords lus) ;
        # (b) frontières enharmoniques lues (`enharmonic_groups`) : trames
        #     de même multiset à graphies distinctes — la paire de
        #     centres est celle que le noyau confronte alors, sans
        #     fabriquer de région ni de frontière formelle. Pour
        #     MTE-1221, c'est la frontière C mineur → Ré♭ majeur
        #     (trame Ab7 lue Sol♭ m.14, arrivée Ré♭ m.15/17) que
        #     `analyze_modulation` seul ne produit pas, sa trame
        #     d'arrivée m.15 étant sans lecture tertiane.
        written_chords: list[Chord | None] = []
        for rec, f in zip(written_records, frames):
            cand = rec.get("candidate")
            if cand is None:
                written_chords.append(None)
                continue
            shape = (f.get("spelled_shapes") or [None])[0]
            anchor = shape["anchor_spelling"]
            written_chords.append(chord_for(
                Pitch(anchor["step"], anchor["alter"]), cand["quality"]))

        # Typage écrit complet (séquence lue, trames sans lecture exclues
        # de la séquence mais leurs indices d'origine conservés).
        idx_written = [i for i, c in enumerate(written_chords) if c is not None]
        written_junctions: dict[int, dict] = {}
        if len(idx_written) >= 2:
            seq_w = [written_chords[i] for i in idx_written]
            report_w = analyze_modulation(seq_w, window=2, span=1)
            for j in report_w.junctions:
                # j.boundary est un indice dans seq_w ; l'indice d'origine suit.
                orig_boundary = idx_written[j.boundary] if j.boundary < len(idx_written) else j.boundary
                written_junctions[orig_boundary] = j.as_dict()

        # (b) Frontières enharmoniques lues : pour chaque groupe
        # `enharmonic_groups`, chaque trame de collection identique à
        # graphie lue distincte est confrontée à la paire de centres
        # ancrée par ses voisines lues. La paire retenue est la première
        # (départ, arrivée) — dans l'ordre déterministe des 24 centres —
        # telle que l'accord de jonction est observé côté arrivée et
        # que la trame précédente lue est observée côté départ (même
        # critère que `analyze_work`) ; à défaut, la frontière reste
        # listée avec ses graphies lues et un type écrit explicite
        # `sans_paire_de_centres`, jamais forcé.
        extra_boundaries: dict[int, dict] = {}
        pos_of_orig = {orig: pos for pos, orig in enumerate(idx_written)}
        for group in enh_groups:
            for variant in group["variants"]:
                for jf_orig in variant["frame_indices"]:
                    if jf_orig in written_junctions or jf_orig not in pos_of_orig:
                        continue
                    jf_pos = pos_of_orig[jf_orig]
                    pair = anchored_pair(seq_w, jf_pos)
                    if pair is not None:
                        src_c, tgt_c = pair
                        j = analyze_junction(seq_w, jf_pos, src_c, tgt_c, span=1)
                        extra_boundaries[jf_orig] = {
                            "junction": j.as_dict(),
                            "junction_frame_pos": j.junction_frame,
                            "center_pair": [f"{src_c[0]}/{src_c[1]}", f"{tgt_c[0]}/{tgt_c[1]}"],
                            "source": "groupe_enharmonique_lu",
                        }
                    else:
                        extra_boundaries[jf_orig] = {
                            "junction": None,
                            "junction_frame_pos": jf_pos,
                            "center_pair": None,
                            "source": "groupe_enharmonique_lu_sans_paire_de_centres",
                        }

        # Typage MIDI : énumération des graphies de racine par trame.
        # Pour chaque frontière (région ou enharmonique), ensemble des
        # types compatibles selon la graphie énumérée de la trame de
        # jonction ; aucun type unique imposé par le MIDI.
        all_written_junctions: dict[int, dict] = dict(written_junctions)
        for jf_orig, extra in extra_boundaries.items():
            jdict = extra["junction"]
            if jdict is not None:
                all_written_junctions.setdefault(jf_orig, jdict)
        midi_types_by_boundary: dict[int, dict] = {}
        # centres MIDI/écrits partagés : on type la même paire de centres
        # par frontière, en ne variant que la graphie (racine/jonction).
        for orig_boundary, jdict in all_written_junctions.items():
            src = jdict["source"]; tgt = jdict["target"]
            if src is None or tgt is None:
                continue
            center_pair = (parse_center(src), parse_center(tgt))
            if center_pair[0] is None or center_pair[1] is None:
                continue
            jf = jdict.get("junction_frame")
            # accord de jonction : trame jf (indice seq_w) -> indice d'origine
            types: list[dict] = []
            if jf is not None and jf < len(idx_written):
                jframe = idx_written[jf]
                jpcs = midi_seq_pcs[jframe]
                for rp, q, complete, sp in midi_canonical_candidates(jpcs):
                    chord = chord_for(sp, q)
                    # Le type MIDI ne dépend que de (racine pc, qualité) pour
                    # les kinds existants ; l'enharmonique dépend de la
                    # graphie énumérée : les deux sont listés séparément.
                    piv = analyze_pivot(chord, center_pair[0], center_pair[1])
                    types.append({
                        "root_pc": rp, "root_spelling_enumerated": sp.name,
                        "quality": q, "complete": complete,
                        "pivot_kind": piv.kind,
                        "junction_kind_via_pivot": (
                            {"common_chord": "imbrication",
                             "partial_pivot": "imbrication",
                             "applied_dominant": "chromatic_junction",
                             "abrupt_entry": "juxtaposition"}.get(piv.kind, piv.kind)),
                        "enharmonic_pairs": (
                            [list(p) for p in piv.enharmonic.pair_names]
                            if piv.enharmonic else None),
                    })
            midi_types_by_boundary[orig_boundary] = {
                "source": src, "target": tgt, "junction_frame_orig": (
                    idx_written[jf] if jf is not None and jf < len(idx_written) else None),
                "enumerated": types,
            }

        for orig_boundary in sorted(set(all_written_junctions) | set(midi_types_by_boundary) | set(extra_boundaries)):
            jf_orig = None
            midi_info = midi_types_by_boundary.get(orig_boundary)
            if midi_info:
                jf_orig = midi_info["junction_frame_orig"]
            wj = all_written_junctions.get(orig_boundary)
            if jf_orig is not None:
                jf = jf_orig
            elif wj and wj.get("junction_frame") is not None:
                jf = idx_written[wj["junction_frame"]]
            else:
                jf = orig_boundary
            frame = frames[jf] if 0 <= jf < len(frames) else None
            boundaries_out.append({
                "boundary_frame_orig_index": orig_boundary,
                "junction_frame_orig_index": jf,
                "span_ticks": list(frame["span"]) if frame else None,
                "measure_label": (lookup[frame["note_ids"][0]]["measure_label"]
                                  if frame and frame["note_ids"] else None),
                "midi_view": {
                    "note": "types énumérés par graphie de racine ; aucun choix MIDI",
                    "source": midi_info["source"] if midi_info else (wj or {}).get("source"),
                    "target": midi_info["target"] if midi_info else (wj or {}).get("target"),
                    "enumerated": midi_info["enumerated"] if midi_info else [],
                    "distinct_junction_kinds": sorted({t["junction_kind_via_pivot"]
                                                        for t in (midi_info or {}).get("enumerated", [])}),
                },
                "written_view": {
                    "junction": wj,
                    "written_candidate_at_junction": written_records[jf] if 0 <= jf < len(written_records) else None,
                    "written_spellings_at_junction": (
                        written_records[jf]["written_spellings_by_pc"] if 0 <= jf < len(written_records) else None),
                },
                "ecart": ecart_of(wj, midi_info, written_records, jf),
            })

    uncovered = []
    if not paired:
        uncovered.append({"reason": "appariement non exact (multisets par span différents)",
                          "mismatches": mismatches})
    return {
        "pair": label,
        "musicxml": musicxml_rel,
        "midi": midi_rel,
        "paired_exact_multisets": paired,
        "pairing_mismatches": mismatches,
        "ticks_per_quarter_score": score["ticks_per_quarter"],
        "ticks_per_quarter_midi": midi["ticks_per_quarter"],
        "frames_count": len(frames),
        "written_frames": written_records,
        "midi_frames_candidates": midi_records,
        "enharmonic_groups_written": enh_groups,
        "boundaries": boundaries_out,
        "uncovered": uncovered,
    }


def observed_centers(chord: Chord) -> list[tuple[int, str]]:
    """Centres (les 24 candidats bornés) lisant `chord` comme observé, en ordre."""
    out: list[tuple[int, str]] = []
    for tonic in range(12):
        for mode in ("major", "natural_minor"):
            readings = read_chord_all(chord, tonic, mode)
            if readings and readings[0].status == "observed":
                out.append((tonic, mode))
    return out


def anchored_pair(seq_w: list[Chord], jf_pos: int):
    """Paire (départ, arrivée) ancrée autour de la trame `jf_pos`, ou None.

    Critère : la trame précédente lue est observée dans le centre de
    départ, l'accord de jonction est observé dans le centre d'arrivée
    (même exigence d'observation que les pivots d'`analyze_work`).
    Première paire dans l'ordre déterministe (tonique croissante,
    majeur avant mineur naturel) ; aucune paire si le critère échoue.
    C'est le cas MTE-1221 m.14 : Cmin observé en C/natural_minor,
    Ab7 observé (V7) en Db/major.
    """
    if jf_pos <= 0 or jf_pos >= len(seq_w):
        return None
    prev_centers = observed_centers(seq_w[jf_pos - 1])
    junc_centers = observed_centers(seq_w[jf_pos])
    for src_c in prev_centers:
        for tgt_c in junc_centers:
            if src_c != tgt_c:
                return (src_c, tgt_c)
    return None


def parse_center(name: str):
    """'C/natural_minor' -> (0, 'natural_minor') ; None si illisible."""
    if "/" not in name:
        return None
    tonic, mode = name.split("/", 1)
    from anamu.tonal.pitch import parse_pitch
    try:
        return (parse_pitch(tonic).pc, mode)
    except Exception:
        return None


def ecart_of(written_junction, midi_info, written_records, jf) -> dict:
    """Écart MIDI/écrit à une frontière, sans déduire d'orthographe du MIDI."""
    midi_kinds = sorted({t["junction_kind_via_pivot"]
                         for t in (midi_info or {}).get("enumerated", [])})
    enh_pairs_midi = sorted({tuple(p) for t in (midi_info or {}).get("enumerated", [])
                              for p in (t.get("enharmonic_pairs") or [])})
    written_kind = (written_junction or {}).get("kind")
    enh_written = (written_junction or {}).get("enharmonic")
    written_read = written_records[jf] if 0 <= jf < len(written_records) else {}
    read_pairs = []
    if enh_written:
        read_pairs = [list(p) for p in enh_written.get("pairs", [])]
    return {
        "midi_distinct_kinds": midi_kinds,
        "midi_enharmonic_pairs_enumerated": [list(p) for p in enh_pairs_midi],
        "written_kind": written_kind,
        "written_enharmonic_kernel_pairs": read_pairs,
        "written_spellings_read_at_junction": written_read.get("written_spellings_by_pc"),
        "midi_chooses_no_spelling": True,
        "written_kind_forced_by_midi": False,
        "verdict": classify_ecart(midi_kinds, written_kind, enh_pairs_midi, read_pairs),
    }


def classify_ecart(midi_kinds, written_kind, enh_pairs_midi, read_pairs) -> str:
    if written_kind is None:
        return "pas_de_type_ecrit_a_cette_frontiere"
    if len(midi_kinds) > 1:
        return "midi_ambiguous_entre_types (graphie non decidable depuis les classes seules)"
    if midi_kinds and written_kind not in midi_kinds and written_kind != "undetermined_junction":
        return "ecart_de_type_midi_ecrit"
    if enh_pairs_midi and read_pairs == []:
        return "enharmonie_kernel_sans_graphie_lue_correspondante"
    return "concorde_ou_non_tranche (voir types listes separement)"


def main() -> int:
    pairs_out = []
    for label, mx, md in PAIRS:
        try:
            pairs_out.append(analyze_pair(label, mx, md))
        except Exception as e:  # source illisible : abstention explicite, jamais comblée
            pairs_out.append({
                "pair": label, "musicxml": mx, "midi": md,
                "paired_exact_multisets": False,
                "error": f"{type(e).__name__}: {e}",
                "uncovered": [{"reason": "source illisible par les lecteurs existants; "
                                          "graphie non couverte, jamais deduite du MIDI"}],
            })
    payload = {
        "task": "t_c6d95375-998d-4df1-90c7-ae7587bffe26",
        "chantier": "H35 — Installation et pivotement tonal : imbrication, jonction, juxtaposition",
        "epistemic_status": THREE_TYPE_EPISTEMIC_STATUS,
        "epistemic_short": "vocabulaire historique, certification non établie, typage perceptif non évalué",
        "three_junction_types": [
            {"kind": k, "label": junction_kind_label(k)} for k in THREE_JUNCTION_TYPES],
        "method": (
            "Vue MIDI : candidats exacts (racine pc + qualité) par classes seules, "
            "graphies de racine énumérées sans choix ; type Midi = ensemble des "
            "kinds compatibles. Vue écrite : graphies lues dans le MusicXML "
            "(written_pitch), candidat tertian lu, analyze_junction sur accords "
            "lus, EnharmonicReading du noyau confrontée aux graphies lues. "
            "Appariement vérifié par multisets de touches par span."),
        "pairs": pairs_out,
        "uncovered_written_sources": [
            {"path": p,
             "reason": "partition de percussion / sans hauteurs pitchées appariées "
                       "consommables ici ; graphie explicitement non couverte, "
                       "jamais comblée par les classes de hauteurs MIDI"}
            for p in UNCOVERED_WRITTEN],
        "limits": [
            "le MIDI ne porte aucune graphie : aucun type MIDI unique n'est imposé "
            "quand l'énumération des graphies de racine donne plusieurs kinds",
            "la graphie littérale d'une lecture enharmonique du noyau est déduite "
            "de l'empilement tertian du symbole, pas de la partition ; seule la "
            "partition atteste l'orthographe lue (ex. Fa♯ m.5 vs Sol♭ m.14)",
            "frontières sans trame écrite lisible : type écrit = sans_lecture_tertiane, "
            "jamais remplacé par le type MIDI",
            "le classement des trois types conserve son statut : vocabulaire "
            "historique, certification non établie, typage perceptif non évalué",
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
