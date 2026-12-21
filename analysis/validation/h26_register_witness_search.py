"""Recherche bornée de témoins d'échange exact/conjoint de registre (H26).

Balayage lecture seule, daté du 2026-12-20, réutilisant
``register_continuity`` tel quel (horizon 8, gabarits ``CHORD_TEMPLATES``
du détecteur) sur le périmètre déjà identifié — aucune source nouvelle
acquise, aucun statut promu par construction :

- sources écrites pinnées de l'exécution H26.h
  (``analysis/examples/harmonic-register-continuity-execution.md``) :
  trois chorals entiers (BWV 269, BWV 347, BWV 86/6), deux fenêtres de la
  fugue BWV 849 (m. 82 et m. 98) et la fenêtre m. 15 de Josquin,
  « À l'heure ». Chaque fichier est récupéré par son blob Git exact
  (API GitHub ``git/blobs``, empreinte sha1 de blob vérifiée) puis lu par
  le lecteur kern natif du dépôt (``read_kern``, PPQ 480, liaisons
  fusionnées) ; les fenêtres sont découpées aux ticks absolus documentés.
  Les barrières d'accord (accords non séparés) sont comptées et exclues
  des lignes : les tranches qui les couvrent ne portent pas ces lignes.
- les deux MIDI pédagogiques documentés en H26.h (empreintes Git du
  dépôt vérifiées contre celles publiées) ;
- les MIDI d'opéra présents au commit exécuté :
  ``corpus/opera/items/*/score.mid`` (scores complets du catalogue ;
  les ``vocal.mid`` extraits et les parties déballées de ``sources/``
  sont des sous-ensembles/membres de ces éditions, exclus du périmètre).

Pour chaque entrée, tranches de touches actives à lignes explicites
(écrit : spines kern ; MIDI : ``pitched_segments``, profil gm1, segments
aplatis comme la route ``tonal_continuation`` — aucun silence écrit n'est
inféré d'une absence MIDI).

Cibles de cette passe : les échanges réciproques déjà absents des
balayages documentés —

- **exact enregistré** : ``exchange_type == "exact_registered_swap"`` ;
- **conjoint** : au moins un chemin à plus de deux événements.

Chaque échange réciproque trouvé (exact ou conjoint, direct ou indirect)
est classé ``supported`` (``voice_exchanges`` du noyau) ou ``ambiguous``
(redistributions du noyau) avec ses motifs : fond stationnaire, doublures
extérieures des classes échangées aux extrémités, graphies croisées aux
extrémités, longueurs et hauteurs des chemins. Témoin positif = échange
classé ``supported`` par le noyau, exact ou conjoint. L'absence de témoin
sur une entrée ou sur le périmètre est rapportée comme absence bornée
datée sur ce périmètre balayé, jamais comme inexistence générale ni
comme réfutation du mécanisme.

Budget déclaré : horizon 8 tranches ; aucun plafond de tranches par
fichier ; tous les fichiers énumérés sont lus, les échecs de lecture ou
de récupération sont consignés avec leur raison. Sortie JSON sur stdout ;
aucun corpus modifié, aucun fichier MIDI/kern écrit dans le dépôt.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import tempfile
from collections import Counter
from hashlib import sha1
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.detectors import CHORD_TEMPLATES, pitched_segments  # noqa: E402
from anamu_analysis.kern_io import read_kern  # noqa: E402
from anamu_analysis.midi_io import read_midi  # noqa: E402
from anamu_analysis.register_continuity import register_continuity  # noqa: E402

HORIZON = 8
DATE = "2026-12-20"

#: (étiquette, dépôt, chemin amont, blob Git pinné en H26.h, fenêtres [(nom, début, fin)])
WRITTEN_SOURCES = [
    ("BWV269_chor001_integral", "craigsapp/bach-370-chorales", "kern/chor001.krn",
     "8a0a90b12008144fc4ec6ba7d99823b2b6a95355", [("integral", 0, None)]),
    ("BWV347_chor002_integral", "craigsapp/bach-370-chorales", "kern/chor002.krn",
     "9c295553bdc3c7a11be84dd3d71576c72ed6f94d", [("integral", 0, None)]),
    ("BWV86_6_chor004_integral", "craigsapp/bach-370-chorales", "kern/chor004.krn",
     "3b4fa800d7d03a36cd43837d61d8a3e2dd9e8939", [("integral", 0, None)]),
    ("BWV849_wtc1f04", "humdrum-tools/bach-wtc", "kern/wtc1f04.krn",
     "97b5e7b31b04643a0af49e24178b7a9e3988b4ea",
     [("m82", 155520, 155520 + 1920), ("m98", 186240, 186240 + 1920)]),
    ("Josquin_A_lheure_m15", "josquin-research-project/jrp-scores", "Jos/Jos2801-A_lheure.krn",
     "089bcf65cac1e23de27eae958ba1440dbd1ef3e1", [("m15", 80640, 80640 + 5760)]),
]

#: MIDI pédagogiques documentés en H26.h : (chemin dépôt, blob Git publié)
PEDAGOGICAL_MIDI = [
    ("docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
     "8f41d6c7c4aed04d3ac0dcbb8084ada742d68752"),
    ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
     "903eba91fc5867c8d6389a128cdbb040e8fef521"),
]


def git_blob_sha1(raw: bytes) -> str:
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def fetch_pinned_blob(repo: str, sha: str) -> bytes:
    """Récupère l'objet blob Git exact ; l'empreinte est revérifiée."""
    request = Request(
        f"https://api.github.com/repos/{repo}/git/blobs/{sha}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "anamu-h26-register-sweep"},
    )
    with urlopen(request, timeout=120) as response:
        payload = json.loads(response.read())
    raw = base64.b64decode(payload["content"])
    if git_blob_sha1(raw) != sha:
        raise ValueError(f"empreinte de blob revérifiée non concordante pour {repo}@{sha}")
    return raw


def written_frames_and_notes(score: dict, lo: int, hi: int):
    """Tranches écrites strictes : une note fusionnée maximum par spine.

    Les événements ``note`` de ``read_kern`` portent déjà les liaisons
    fusionnées ; les silences écrits littéraux viennent de
    ``written_events``. Les barrières d'accord sont comptées à part et
    leurs notes n'entrent pas dans les lignes.
    """
    part_tokens: dict[str, list[tuple[int, str]]] = {}
    for declaration in score["part_declarations"]:
        if declaration["kind"] == "part_name":
            part_tokens.setdefault(declaration["line"], []).append(
                (declaration["tick"], declaration["source_token"]))

    def part(line: str, tick: int):
        candidates = [tok for tk, tok in part_tokens.get(line, []) if tk <= tick]
        return candidates[-1] if candidates else None

    notes = []
    chord_barriers = 0
    for line, events in score["spines"].items():
        for event in events:
            if event["kind"] == "chord_barrier":
                if event["release_tick"] > lo and event["onset_tick"] < hi:
                    chord_barriers += 1
                continue
            pitches = {"diatonic": event["diatonic_index"], "key": event["midi_key"]}
            notes.append({
                "id": event["id"], "kind": "pitched", "line": line,
                "onset_tick": event["onset_tick"], "release_tick": event["release_tick"],
                "attack": True, "tie_chain_id": event["id"],
                "written_pitch": pitches, "concert_pitch": pitches,
                "staff": None, "part": part(line, event["onset_tick"]),
            })
    rests = []
    for event in score["written_events"]:
        if event["kind"] != "rest":
            continue
        none_pitch = {"diatonic": None, "key": None}
        rests.append({
            "id": event["id"], "kind": "rest", "line": event["line"],
            "onset_tick": event["onset_tick"], "release_tick": event["release_tick"],
            "attack": False, "tie_chain_id": None,
            "written_pitch": none_pitch, "concert_pitch": none_pitch,
            "staff": event.get("staff"), "part": part(event["line"], event["onset_tick"]),
        })

    window_notes = [n for n in notes if n["release_tick"] > lo and n["onset_tick"] < hi]
    bounds = sorted({lo, hi} | {min(hi, max(lo, t)) for n in window_notes
                                 for t in (n["onset_tick"], n["release_tick"])})
    frames = []
    for start, end in zip(bounds, bounds[1:]):
        if start >= end:
            continue
        active = [n for n in window_notes if n["onset_tick"] <= start and n["release_tick"] >= end]
        lines, line_ids, duplicate = {}, {}, False
        for note in active:
            if note["line"] in lines:
                duplicate = True
            lines[note["line"]] = note["concert_pitch"]["key"]
            line_ids[note["line"]] = note["id"]
        frames.append({
            "keys": sorted(n["concert_pitch"]["key"] for n in active),
            "lines": None if duplicate else lines,
            "span": [start, end],
            "ids": [n["id"] for n in active],
            "line_note_ids": None if duplicate else line_ids,
        })
    attacks = sum(1 for n in window_notes if lo <= n["onset_tick"] < hi)
    written_rests = sum(1 for r in rests if lo <= r["onset_tick"] < hi)
    return frames, notes + rests, {"attacks_in_window": attacks,
                                    "written_rest_events_in_window": written_rests,
                                    "chord_barriers_in_window": chord_barriers}


def exchange_record(row: dict, classification: str) -> dict:
    """Motifs d'un échange réciproque, tels que le noyau les a établis."""
    spelled = row.get("cross_endpoint_spelling") or []
    motifs = []
    if row.get("stationary_background"):
        held = sorted({z["line"] for z in row["stationary_background"]
                       if z.get("same_event") or z.get("same_written_tie_chain")})
        motifs.append(f"fond_stationnaire:{','.join(z['line'] for z in row['stationary_background'])}"
                      f"(tenu_ou_lié:{','.join(held) if held else 'aucun'})")
    else:
        motifs.append("fond_stationnaire_absent")
    doublings = row.get("other_lines_doubling_exchanged_classes") or []
    motifs.append("sans_doublure_extérieure_aux_extrémités" if not doublings
                  else f"doublures_extérieures_aux_extrémités:{','.join(doublings)}")
    if False in spelled:
        motifs.append("graphie_extrémités_contredite")
    elif spelled and all(v is True for v in spelled):
        motifs.append("graphies_extrémités_compatibles")
    else:
        motifs.append("graphie_extrémités_absente_ou_partielle")
    return {
        "classification": classification,
        "interpretation": row.get("interpretation"),
        "relation": row.get("relation"),
        "exchange_type": row.get("exchange_type"),
        "joint_path": any(len(path) > 2 for path in row.get("paths", [])),
        "lines": row.get("lines"),
        "span_ticks": row.get("span_ticks"),
        "exchanged_pitch_classes": row.get("exchanged_pitch_classes"),
        "path_lengths": [len(p) for p in row.get("paths", [])],
        "path_keys": [[e["key"] for e in p] for p in row.get("paths", [])],
        "path_event_ids": [[e["id"] for e in p] for p in row.get("paths", [])],
        "pair_motion": row.get("pair_motion"),
        "stationary_background": row.get("stationary_background"),
        "other_lines_doubling_exchanged_classes": doublings,
        "cross_endpoint_spelling": spelled,
        "outer_pitch_classes": row.get("outer_pitch_classes"),
        "outer_bass_keys": row.get("outer_bass_keys"),
        "alternative_context_span_count": len(row.get("alternative_context_spans") or []),
        "motifs": motifs,
    }


def analyse(entry: dict, frames: list, written_notes=()) -> dict:
    relation = register_continuity(frames, CHORD_TEMPLATES, written_notes, horizon=HORIZON)
    supported = [exchange_record(r, "supported") for r in relation["voice_exchanges"]]
    ambiguous = [exchange_record(r, "ambiguous") for r in relation["redistributions"]
                 if r.get("relation") == "reciprocal_voice_exchange_candidate"]
    exchanges = supported + ambiguous

    def is_target(record: dict) -> bool:
        return record["exchange_type"] == "exact_registered_swap" or record["joint_path"]

    entry.update({
        "status": "lu",
        "frames_examined": len(frames),
        "counts": relation["counts"],
        "register_transfers_supported": len(relation["register_transfers"]),
        "written_relays_supported": len(relation["written_relay_candidates"]),
        "exchanges_supported_all_types": len(supported),
        "exchanges_ambiguous_all_types": len(ambiguous),
        "target_exchanges_found": sum(1 for r in exchanges if is_target(r)),
        "target_witnesses_supported": [r for r in exchanges
                                        if r["classification"] == "supported" and is_target(r)],
        "target_exchanges_ambiguous": [r for r in exchanges
                                        if r["classification"] == "ambiguous" and is_target(r)],
        "supported_non_target_exchanges": [r for r in supported if not is_target(r)],
        "ambiguous_non_target_exchanges": [r for r in ambiguous if not is_target(r)],
    })
    return entry


def written_entries(tmp: Path) -> list[dict]:
    entries = []
    for label, repo, upstream_path, blob, windows in WRITTEN_SOURCES:
        entry = {"kind": "written_kern", "label": label, "upstream_repo": repo,
                 "upstream_path": upstream_path, "pinned_git_blob": blob}
        try:
            raw = fetch_pinned_blob(repo, blob)
        except Exception as exc:  # jamais masqué : la source sort du périmètre lu
            entries.append({**entry, "status": "recuperation_echec",
                            "reason": f"{type(exc).__name__}: {exc}", "frames_examined": 0,
                            "target_witnesses_supported": [], "target_exchanges_ambiguous": [],
                            "supported_non_target_exchanges": [], "ambiguous_non_target_exchanges": []})
            continue
        entry["fetched_git_blob"] = git_blob_sha1(raw)
        entry["fetched_bytes"] = len(raw)
        path = tmp / Path(upstream_path).name
        path.write_bytes(raw)
        try:
            score = read_kern(path)
        except Exception as exc:
            entries.append({**entry, "status": "lecture_echec",
                            "reason": f"{type(exc).__name__}: {exc}", "frames_examined": 0,
                            "target_witnesses_supported": [], "target_exchanges_ambiguous": [],
                            "supported_non_target_exchanges": [], "ambiguous_non_target_exchanges": []})
            continue
        for window_name, lo, hi in windows:
            end = score["end_tick"] if hi is None else hi
            frames, written_notes, counts = written_frames_and_notes(score, lo, end)
            window_entry = {**entry, "label": f"{label}:{window_name}",
                            "window_ticks": [lo, end], **counts}
            entries.append(analyse(window_entry, frames, written_notes))
    return entries


def midi_entry(path: Path, kind: str, extra: dict) -> dict:
    entry = {"kind": kind, "file": path.relative_to(ROOT).as_posix(),
             "git_blob": git_blob_sha1(path.read_bytes()), **extra}
    try:
        features = read_midi(path, "gm1")
    except Exception as exc:
        return {**entry, "status": "illisible", "reason": f"{type(exc).__name__}: {exc}",
                "frames_examined": 0, "target_witnesses_supported": [],
                "target_exchanges_ambiguous": [], "supported_non_target_exchanges": [],
                "ambiguous_non_target_exchanges": []}
    frames = [frame for segment in pitched_segments(features) for frame in segment]
    entry["notes_read"] = len(features["notes"])
    entry["ticks_per_quarter"] = features["ticks_per_quarter"]
    return analyse(entry, frames)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opera-limit", type=int, default=None,
                        help="limite le balayage opéra (développement seulement)")
    args = parser.parse_args()

    register_raw = (ROOT / "analysis/anamu_analysis/register_continuity.py").read_bytes()

    with _run_tempdir('h26-register-witness-search') as tmp:
        written = written_entries(Path(tmp))

    pedagogical = []
    for rel_path, published_blob in PEDAGOGICAL_MIDI:
        path = ROOT / rel_path
        entry = midi_entry(path, "midi_pedagogical", {"published_git_blob": published_blob})
        entry["blob_matches_published"] = entry["git_blob"] == published_blob
        pedagogical.append(entry)

    opera_paths = sorted(ROOT.glob("corpus/opera/items/*/score.mid"))
    if args.opera_limit is not None:
        opera_paths = opera_paths[: args.opera_limit]
    opera = [midi_entry(p, "midi_opera_score", {}) for p in opera_paths]

    entries = written + pedagogical + opera
    witnesses = [{**r, "entry": e.get("label") or e["file"], "entry_kind": e["kind"]}
                 for e in entries for r in e.pop("target_witnesses_supported")]
    target_ambiguous = [{**r, "entry": e.get("label") or e["file"], "entry_kind": e["kind"]}
                        for e in entries for r in e.pop("target_exchanges_ambiguous")]
    supported_non_target = [{**r, "entry": e.get("label") or e["file"], "entry_kind": e["kind"]}
                            for e in entries for r in e.pop("supported_non_target_exchanges")]
    ambiguous_non_target = [{**r, "entry": e.get("label") or e["file"], "entry_kind": e["kind"]}
                            for e in entries for r in e.pop("ambiguous_non_target_exchanges")]

    def verdict(records: list, kind: str) -> str:
        pool = [r for r in records if r["entry_kind"] == kind]
        if pool:
            return (f"{len(pool)} témoin(s) positif(s) classé(s) supported sur le périmètre "
                    f"{kind} balayé le {DATE} (voir liste) ; aucune généralisation au répertoire.")
        return (f"aucun témoin positif sur le périmètre {kind} balayé le {DATE} : absence "
                f"bornée à ce périmètre et à cet horizon, jamais inexistence générale ni "
                f"réfutation du mécanisme.")

    payload = {
        "date": DATE,
        "perimetre": {
            "written_kern_pinned_blobs": [
                {"label": label, "upstream": f"{repo}:{upstream_path}", "git_blob": blob,
                 "windows": windows}
                for label, repo, upstream_path, blob, windows in WRITTEN_SOURCES],
            "midi_pedagogical": [rel for rel, _ in PEDAGOGICAL_MIDI],
            "midi_opera": "corpus/opera/items/*/score.mid (scores complets du catalogue ; "
                          "vocal.mid et parties sources/ exclus comme sous-ensembles)",
            "opera_files_enumerated": len(opera_paths),
            "opera_limit_applied": args.opera_limit,
        },
        "mecanisme": {
            "module": "analysis/anamu_analysis/register_continuity.py",
            "git_blob": git_blob_sha1(register_raw),
            "horizon_frames": HORIZON,
            "templates": "CHORD_TEMPLATES (détecteur, route tonal_continuation)",
        },
        "budget": {
            "horizon_frames": HORIZON,
            "frame_cap_per_file": None,
            "files_enumerated": len(entries),
            "frames_examined_total": sum(e.get("frames_examined", 0) for e in entries),
        },
        "limites": [
            "classification supported/ambiguous produite par register_continuity tel quel ; "
            "aucun statut promu par la présente recherche",
            "doublures extérieures évaluées par le noyau aux deux extrémités seulement",
            "graphies croisées : explicites sur les sources écrites kern, absentes (None) sur MIDI — "
            "l'absence de graphie n'est pas une contradiction",
            "lignes = spines kern écrites ou correspondances track/channel MIDI non ambiguës ; "
            "aucune voix structurelle inférée",
            "MIDI : aucun silence écrit inféré ; les relais écrits n'y sont pas recherchés",
            "fenêtres écrites BWV 849/Josquin limitées aux mesures pinnées documentées en H26.h ; "
            "les chorals sont intégraux",
            "absence éventuelle = absence bornée datée sur le périmètre balayé à horizon 8, "
            "jamais inexistence générale ni réfutation du mécanisme",
        ],
        "conclusions_bornees": {
            kind: verdict(witnesses, kind)
            for kind in ("written_kern", "midi_pedagogical", "midi_opera_score")
        },
        "totaux": {
            "target_witnesses_supported": len(witnesses),
            "target_exact_supported": sum(1 for r in witnesses if r["exchange_type"] == "exact_registered_swap"),
            "target_joint_supported": sum(1 for r in witnesses if r["joint_path"]),
            "target_ambiguous": len(target_ambiguous),
            "supported_non_target": len(supported_non_target),
            "ambiguous_non_target": len(ambiguous_non_target),
            "ambiguous_motifs_par_categorie": dict(Counter(
                m.split(":")[0] for r in target_ambiguous for m in r["motifs"])),
        },
        "target_witnesses_supported": witnesses,
        "target_exchanges_ambiguous": target_ambiguous,
        "supported_non_target_exchanges": supported_non_target,
        "ambiguous_non_target_exchanges": ambiguous_non_target,
        "per_entry": [{k: v for k, v in e.items()} for e in entries],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
