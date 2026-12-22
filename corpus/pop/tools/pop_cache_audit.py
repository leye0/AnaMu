#!/usr/bin/env python3
"""Audit borné, en lecture seule, du cache de téléchargement pop existant.

Parcourt uniquement le dossier cache passé en --cache (une seule profondeur,
aucun suivi de sous-dossiers ni de liens symboliques, aucune écriture dans le
cache) et mesure, pour la sélection publiée du lot de 100 :

- octets totaux par composante (zip genius entier, intervalles main-*, autres) ;
- somme des spans main-* vs union des intervalles, recouvrements nommés ;
- doublons par sha256 de fichier (recalcul streaming) ;
- membres genius réellement nécessaires (index central du zip local lu en
  borné + en-têtes locaux mesurés) vs taille du zip entier ;
- octets exacts nécessaires à la sélection (membres main + membres genius +
  jsonl d'appariement), chiffrés séparément ;
- bourrage des groupes Range actuels (+65535 dans la formule de
  materialize.py, fusion <= 131072 octets entre membres voisins), estimé
  depuis les offsets du catalogue committé en reproduisant l'algorithme de
  regroupement de materialize.py.

Ce qui est mesuré (tailles et sha256 des fichiers du cache, index central et
en-têtes locaux du zip genius, en-têtes locaux des membres main lus dans les
spans du cache) est distingué dans le rapport de ce qui est estimé depuis le
catalogue (regroupement Range reproduit, ancres d'octets des membres main).

Sorties : --out (JSON) et le Markdown jumeau (--markdown-out, défaut :
même chemin avec suffixe .md). Aucun payload musical n'est publié.
"""
import argparse
import gzip
import hashlib
import json
import re
import struct
import time
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
CHUNK = 1024 * 1024
MAIN_NAME_RE = re.compile(r"^main-(\d+)-(\d+)\.bin$")
GENIUS_ZIP_NAME = "genius-clean.zip"
MATCHES_MEMBER = "Lyrics/genius_lyrics_cleaned_matches.jsonl"
# Constantes du regroupement actuel dans materialize.py (lignes du groupage).
GROUP_FORMULA_PADDING = 65535
GROUP_FUSION_MAX_GAP = 131072
GROUP_MAX_SPAN = 8 * 1024 * 1024


def check_deadline(deadline, timeout_seconds):
    if time.monotonic() > deadline:
        raise TimeoutError(f"Audit dépassé : timeout de {timeout_seconds} s atteint")


def sha256_stream(path, deadline, timeout_seconds):
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            check_deadline(deadline, timeout_seconds)
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def load_catalogue():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    entries = []
    for shard in manifest["entry_shards"]:
        path = PurePosixPath(shard["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Invalid shard path")
        data = (ROOT / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != shard["sha256"]:
            raise ValueError("Entry shard checksum mismatch")
        entries.extend(json.loads(gzip.decompress(data)))
    member_specs = {}
    for shard in manifest["source_member_shards"]:
        path = PurePosixPath(shard["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Invalid source-member shard path")
        data = (ROOT / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != shard["sha256"]:
            raise ValueError("Source-member shard checksum mismatch")
        member_specs.update(json.loads(gzip.decompress(data)))
    return manifest, entries, member_specs


def parse_local_header(fh, offset):
    """(name_len, extra_len) mesurés dans l'en-tête local à `offset`."""
    fh.seek(offset)
    fields = struct.unpack("<4s5H3L2H", fh.read(30))
    if fields[0] != b"PK\x03\x04":
        raise ValueError(f"Invalid ZIP local header at offset {offset}")
    return fields[-2], fields[-1]


def main_member_exact(spec, cache_intervals, cache_dir, deadline, timeout_seconds):
    """Octets exacts d'un membre main : en-tête local mesuré dans le span du
    cache qui le couvre quand c'est possible, sinon catalogue seul
    (30 + len(nom utf-8), extra_len supposé 0, marqué estimé)."""
    name_bytes = spec["name"].encode("utf-8")
    covering = [(s, e) for s, e in cache_intervals if s <= spec["offset"] <= e]
    if covering:
        check_deadline(deadline, timeout_seconds)
        start, _end = covering[0]
        span_path = cache_dir / f"main-{start}-{_end}.bin"
        with span_path.open("rb") as fh:
            name_len, extra_len = parse_local_header(fh, spec["offset"] - start)
            fh.seek(spec["offset"] - start + 30)
            local_name = fh.read(name_len)
        if local_name == name_bytes:
            header = 30 + name_len + extra_len
            return {
                "name": spec["name"], "offset": spec["offset"],
                "compressed_size": spec["compressed_size"], "size": spec["size"],
                "header_bytes": header,
                "exact_span_bytes": header + spec["compressed_size"],
                "header_source": "measured_local_header_in_cache_span",
            }
    header = 30 + len(name_bytes)
    return {
        "name": spec["name"], "offset": spec["offset"],
        "compressed_size": spec["compressed_size"], "size": spec["size"],
        "header_bytes": header,
        "exact_span_bytes": header + spec["compressed_size"],
        "header_source": "catalogue_name_len_extra_assumed_0",
    }


def reproduce_groups(specs):
    """Regroupement Range actuel de materialize.py, reproduit à l'identique
    sur les offsets du catalogue (estimé, pas un téléchargement)."""
    groups = []
    for spec in sorted(specs, key=lambda v: v["offset"]):
        end = (spec["offset"] + spec["compressed_size"] + 30
               + len(spec["name"].encode("utf-8")) + GROUP_FORMULA_PADDING)
        if groups and spec["offset"] <= groups[-1][1] + GROUP_FUSION_MAX_GAP \
                and end - groups[-1][0] <= GROUP_MAX_SPAN:
            groups[-1][1] = max(groups[-1][1], end)
            groups[-1][2].append(spec)
        else:
            groups.append([spec["offset"], end, [spec]])
    return groups


def audit(cache_dir, selection_path, timeout_seconds):
    deadline = time.monotonic() + timeout_seconds
    if not cache_dir.is_dir():
        raise ValueError(f"Cache directory not found: {cache_dir}")
    selection_raw = selection_path.read_bytes()
    selection = json.loads(selection_raw)
    song_ids = [s["catalogue_id"] for s in selection["songs"]]
    if len(song_ids) != len(set(song_ids)):
        raise ValueError("Duplicate identities in selection")
    _manifest, entries, member_specs = load_catalogue()
    by_id = {e["id"]: e for e in entries}
    unknown = [i for i in song_ids if i not in by_id]
    if unknown:
        raise ValueError("Selection identities absent from catalogue: " + ", ".join(unknown))
    selected = [by_id[i] for i in song_ids]
    main_entries = [e for e in selected if e["source"]["source"] == "lyrics-midi-main"]
    genius_entries = [e for e in selected if e["source"]["source"] == "lyrics-midi-genius"]

    # --- Inventaire borné : un seul niveau, aucun suivi. ---
    files = []  # dicts publiés
    intervals = []  # (start, end_inclusif, nom)
    not_followed = []
    for path in sorted(cache_dir.iterdir(), key=lambda p: p.name):
        check_deadline(deadline, timeout_seconds)
        if path.is_symlink() or not path.is_file():
            not_followed.append({"name": path.name, "reason": "directory_or_symlink_not_followed"})
            continue
        size = path.stat().st_size
        sha, streamed = sha256_stream(path, deadline, timeout_seconds)
        if streamed != size:
            raise ValueError(f"File changed size while hashing: {path.name}")
        if path.name == GENIUS_ZIP_NAME:
            component = "genius_zip"
        elif MAIN_NAME_RE.match(path.name):
            component = "main_intervals"
        else:
            component = "other"
        record = {"name": path.name, "component": component, "bytes": size, "sha256": sha}
        m = MAIN_NAME_RE.match(path.name)
        if m:
            start, end = int(m.group(1)), int(m.group(2))
            record["interval"] = {"start": start, "end_inclusive": end,
                                  "span_bytes_filename": end - start + 1}
            intervals.append((start, end, path.name))
        files.append(record)

    by_component = {}
    for comp in ("genius_zip", "main_intervals", "other"):
        subset = [f for f in files if f["component"] == comp]
        by_component[comp] = {"file_count": len(subset),
                              "bytes": sum(f["bytes"] for f in subset),
                              "names": [f["name"] for f in subset]}

    # --- Intervalles main : somme, union, recouvrements nommés. ---
    intervals.sort()
    sum_spans_filename = sum(e - s + 1 for s, e, _ in intervals)
    union_bytes = 0
    overlaps = []
    cur_s = cur_e = None
    for start, end, name in intervals:
        if cur_s is None:
            cur_s, cur_e = start, end
            continue
        if start <= cur_e + 1:
            if start <= cur_e:
                prev_name = next(n for s2, e2, n in intervals if s2 == cur_s and e2 == cur_e)
                overlaps.append({"files": [prev_name, name],
                                 "overlap_start": start, "overlap_end": min(end, cur_e),
                                 "overlap_bytes": min(end, cur_e) - start + 1})
            cur_e = max(cur_e, end)
        else:
            union_bytes += cur_e - cur_s + 1
            cur_s, cur_e = start, end
    if cur_s is not None:
        union_bytes += cur_e - cur_s + 1
    size_mismatches = [
        {"name": f["name"], "file_bytes": f["bytes"],
         "span_bytes_filename": f["interval"]["span_bytes_filename"]}
        for f in files if f["component"] == "main_intervals"
        and f["bytes"] != f["interval"]["span_bytes_filename"]]

    # --- Doublons par sha256 de fichier. ---
    by_sha = defaultdict(list)
    for f in files:
        by_sha[f["sha256"]].append(f)
    dup_groups = []
    for sha in sorted(by_sha):
        group = by_sha[sha]
        if len(group) > 1:
            dup_groups.append({
                "sha256": sha,
                "files": sorted(f["name"] for f in group),
                "file_bytes": group[0]["bytes"],
                "wasted_bytes_if_keep_one": group[0]["bytes"] * (len(group) - 1),
            })
    dup_wasted = sum(g["wasted_bytes_if_keep_one"] for g in dup_groups)

    # --- Membres main nécessaires (catalogue + en-têtes mesurés au cache). ---
    main_names = sorted({m for e in main_entries
                         for m in (e["source"]["midi_member"], e["source"]["lyrics_member"])},
                        key=lambda n: member_specs[n]["offset"] if n in member_specs else 0)
    missing_main = [n for n in main_names if n not in member_specs]
    if missing_main:
        raise ValueError("Main members absent from catalogue: " + ", ".join(missing_main))
    cache_intervals = [(s, e) for s, e, _ in intervals]
    main_members = [main_member_exact(member_specs[n], cache_intervals, cache_dir,
                                      deadline, timeout_seconds) for n in main_names]
    main_exact = sum(m["exact_span_bytes"] for m in main_members)

    # --- Groupes Range actuels reproduits (estimé depuis le catalogue). ---
    specs = [member_specs[n] for n in main_names]
    reproduced = reproduce_groups(specs)
    exact_by_offset = {m["offset"]: m["exact_span_bytes"] for m in main_members}
    group_rows = []
    total_gaps = total_trailing = 0
    for start, end, group_specs in reproduced:
        exact_in_group = sum(exact_by_offset[s["offset"]] for s in group_specs)
        gaps = sum(group_specs[i + 1]["offset"]
                   - (group_specs[i]["offset"] + exact_by_offset[group_specs[i]["offset"]])
                   for i in range(len(group_specs) - 1))
        last = group_specs[-1]
        last_exact_end_exclusive = last["offset"] + exact_by_offset[last["offset"]]
        trailing = (end + 1) - last_exact_end_exclusive  # Range inclusif : end est inclus
        total_gaps += gaps
        total_trailing += trailing
        group_rows.append({
            "start": start, "end_inclusive": end, "span_bytes": end - start + 1,
            "member_count": len(group_specs),
            "exact_member_bytes": exact_in_group,
            "inter_member_gap_bytes": gaps,
            "trailing_padding_bytes": trailing,
            "cache_file": f"main-{start}-{end}.bin",
            "cache_file_present": (cache_dir / f"main-{start}-{end}.bin").is_file(),
        })
    group_span_sum = sum(g["span_bytes"] for g in group_rows)
    cache_group_names = {f["name"] for f in files if f["component"] == "main_intervals"}
    reproduced_names = {g["cache_file"] for g in group_rows}

    # --- Zip genius : index central local + en-têtes locaux mesurés. ---
    genius_zip_path = cache_dir / GENIUS_ZIP_NAME
    genius_midi_names = sorted({e["source"]["midi_member"] for e in genius_entries})
    genius = {"present": genius_zip_path.is_file(), "zip_bytes": None, "member_count": None,
              "needed_midi_members": [], "matches_jsonl": None, "missing": []}
    if genius["present"]:
        genius["zip_bytes"] = genius_zip_path.stat().st_size
        with genius_zip_path.open("rb") as fh, zipfile.ZipFile(genius_zip_path) as zf:
            genius["member_count"] = len(zf.infolist())
            for label, names in (("midi", genius_midi_names), ("jsonl", [MATCHES_MEMBER])):
                for name in names:
                    check_deadline(deadline, timeout_seconds)
                    try:
                        info = zf.getinfo(name)
                    except KeyError:
                        genius["missing"].append(name)
                        continue
                    name_len, extra_len = parse_local_header(fh, info.header_offset)
                    row = {
                        "name": name, "header_offset": info.header_offset,
                        "header_bytes": 30 + name_len + extra_len,
                        "compressed_size": info.compress_size, "size": info.file_size,
                        "exact_span_bytes": 30 + name_len + extra_len + info.compress_size,
                        "header_source": "measured_local_and_central_headers",
                    }
                    if label == "midi":
                        genius["needed_midi_members"].append(row)
                    else:
                        genius["matches_jsonl"] = row
    genius_midi_exact = sum(m["exact_span_bytes"] for m in genius["needed_midi_members"])
    jsonl_exact = genius["matches_jsonl"]["exact_span_bytes"] if genius["matches_jsonl"] else 0
    genius_needed = genius_midi_exact + jsonl_exact

    total_cache = sum(f["bytes"] for f in files)
    total_needed = main_exact + genius_needed
    return {
        "schema": "anamu-pop-cache-audit/v1",
        "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "corpus/pop/tools/pop_cache_audit.py",
        "read_only": True,
        "bounded_scope": {
            "cache_directory": str(cache_dir),
            "traversal": "single_level_iterdir_only_no_recursion_no_symlink_following",
            "entries_not_followed": not_followed,
            "timeout_seconds": timeout_seconds,
        },
        "inputs": {
            "selection_path": str(selection_path),
            "selection_sha256": hashlib.sha256(selection_raw).hexdigest(),
            "selection_bytes": len(selection_raw),
            "selection_song_count": len(song_ids),
            "selection_catalogue_ids": song_ids,
        },
        "cache": {
            "total_bytes": total_cache,
            "file_count": len(files),
            "by_component": by_component,
            "files": files,
            "main_intervals": {
                "count": len(intervals),
                "sum_span_bytes_filename": sum_spans_filename,
                "sum_file_bytes": by_component["main_intervals"]["bytes"],
                "union_bytes": union_bytes,
                "sum_minus_union_bytes": sum_spans_filename - union_bytes,
                "overlaps": overlaps,
                "filename_span_vs_file_size_mismatches": size_mismatches,
            },
            "duplicates_by_sha256": {
                "duplicate_group_count": len(dup_groups),
                "groups": dup_groups,
                "total_wasted_bytes_if_keep_one_copy": dup_wasted,
            },
        },
        "needed_for_selection": {
            "basis": ("Membres désignés par les 100 entrées de la sélection dans le "
                      "catalogue committé ; octets exacts = en-tête local (30 + nom + "
                      "extra) + taille compressée de chaque membre, sans aucun "
                      "inter-member gap ni bourrage terminal."),
            "main": {
                "song_count": len(main_entries),
                "distinct_member_count": len(main_members),
                "exact_span_bytes": main_exact,
                "compressed_payload_bytes": sum(m["compressed_size"] for m in main_members),
                "local_header_bytes": sum(m["header_bytes"] for m in main_members),
                "uncompressed_size_bytes": sum(m["size"] for m in main_members),
                "members": main_members,
            },
            "genius_midi_members": {
                "song_count": len(genius_entries),
                "distinct_member_count": len(genius["needed_midi_members"]),
                "exact_span_bytes": genius_midi_exact,
                "compressed_payload_bytes": sum(m["compressed_size"] for m in genius["needed_midi_members"]),
                "local_header_bytes": sum(m["header_bytes"] for m in genius["needed_midi_members"]),
                "uncompressed_size_bytes": sum(m["size"] for m in genius["needed_midi_members"]),
                "missing_from_zip": [n for n in genius_midi_names
                                     if n not in {m["name"] for m in genius["needed_midi_members"]}],
                "members": genius["needed_midi_members"],
            },
            "genius_matches_jsonl": {
                "member": MATCHES_MEMBER,
                "exact_span_bytes": jsonl_exact,
                "row": genius["matches_jsonl"],
                "note": ("Membre zip indivisible : pour apparier les paroles des "
                         "chansons genius retenues, materialize.py lit ce membre "
                         "entier ; son span compressé exact est donc nécessaire tel quel."),
            },
            "total_exact_needed_bytes": total_needed,
            "totals_by_part": {
                "main_members": main_exact,
                "genius_midi_members": genius_midi_exact,
                "genius_matches_jsonl": jsonl_exact,
            },
        },
        "genius_zip_whole_vs_needed": {
            "zip_present": genius["present"],
            "zip_bytes": genius["zip_bytes"],
            "zip_member_count": genius["member_count"],
            "needed_exact_span_bytes": genius_needed,
            "needed_midi_exact_span_bytes": genius_midi_exact,
            "needed_jsonl_exact_span_bytes": jsonl_exact,
            "unneeded_bytes_if_only_needed_downloaded": (
                genius["zip_bytes"] - genius_needed) if genius["zip_bytes"] is not None else None,
            "missing_needed_members": genius["missing"],
        },
        "current_range_groups_estimate": {
            "status": "estimated_from_catalogue_offsets_reproducing_materialize_grouping",
            "grouping_rule": {
                "trailing_formula_padding_bytes": GROUP_FORMULA_PADDING,
                "fusion_gap_max_bytes": GROUP_FUSION_MAX_GAP,
                "max_group_span_bytes": GROUP_MAX_SPAN,
                "note": ("materialize.py ajoute 65535 à la fin exacte du dernier "
                         "membre du groupe puis télécharge en Range inclusif "
                         "bytes=start-end : le bourrage terminal réellement "
                         "téléchargé vaut donc 65536 octets par groupe."),
            },
            "group_count": len(group_rows),
            "groups_with_multiple_members": sum(1 for g in group_rows if g["member_count"] > 1),
            "span_sum_bytes": group_span_sum,
            "exact_member_bytes_in_groups": sum(g["exact_member_bytes"] for g in group_rows),
            "inter_member_gap_bytes_total": total_gaps,
            "trailing_padding_bytes_total": total_trailing,
            "total_padding_and_gaps_bytes": group_span_sum - main_exact,
            "reproduced_group_files_match_cache_main_files": reproduced_names == cache_group_names,
            "cache_main_files_not_reproduced": sorted(cache_group_names - reproduced_names),
            "reproduced_groups_not_in_cache": sorted(reproduced_names - cache_group_names),
            "groups": group_rows,
        },
        "root_cause": {
            "cache_total_bytes": total_cache,
            "genius_zip_bytes": by_component["genius_zip"]["bytes"],
            "genius_share_of_cache": (
                by_component["genius_zip"]["bytes"] / total_cache if total_cache else None),
            "genius_unneeded_bytes": (
                genius["zip_bytes"] - genius_needed) if genius["zip_bytes"] is not None else None,
            "main_span_sum_bytes": by_component["main_intervals"]["bytes"],
            "main_padding_and_gaps_bytes": group_span_sum - main_exact,
            "main_inter_member_gap_bytes": total_gaps,
            "main_trailing_padding_bytes": total_trailing,
            "other_bytes": by_component["other"]["bytes"],
            "summary": (
                "Cause racine : le zip genius entier est téléchargé (materialize.py "
                "retrieve() sans Range) alors que seuls ses "
                f"{len(genius_midi_names)} membres MIDI retenus et le jsonl "
                "d'appariement servent au lot ; secondairement, chaque groupe Range "
                "main actuel paie un bourrage terminal (65536 octets réellement "
                "téléchargés par groupe) et les inter-membres fusionnés (gap "
                "<= 131072 octets)."),
        },
        "measured_vs_estimated": {
            "measured": [
                "tailles et sha256 (streaming) de chaque fichier du dossier cache",
                "intervalles main-* par nom de fichier, union et recouvrements",
                "index central du zip genius local (nombre de membres, offsets, "
                "tailles compressées) et en-têtes locaux lus à ces offsets",
                "en-têtes locaux des membres main lus dans les spans du cache",
            ],
            "estimated_from_catalogue": [
                "regroupement Range reproduit depuis les offsets du catalogue "
                "committé (algorithme de materialize.py relu, groupes ci-dessus) : "
                "le total d'octets du cache main est lui mesuré et confronte le "
                "reproduit (reproduced_group_files_match_cache_main_files)",
                "members main sans span couvrant dans le cache : en-tête supposé "
                "30 + len(nom utf-8), extra_len = 0, header_source explicite",
            ],
            "assumptions_named": [
                "Les spans genius exacts sont les spans compressés du zip source "
                "(en-tête local + payload compressé), pas les tailles décompressées.",
                "Aucun membre nécessaire n'est supposé présent sans preuve : les "
                "absents sont nommés dans missing / missing_from_zip.",
            ],
        },
        "honesty": [
            "Audit en lecture seule : aucun fichier du cache n'est modifié, créé ou supprimé.",
            "Les octets nécessaires sont calculés pour la sélection publiée du lot de 100, pas pour le catalogue entier.",
            "Le jsonl d'appariement genius est un membre zip indivisible de 41,6 Mio décompressés quand lu en entier par materialize.py ; son span compressé exact est compté nécessaire.",
        ],
    }


def render_markdown(report):
    cache = report["cache"]
    needed = report["needed_for_selection"]
    genius = report["genius_zip_whole_vs_needed"]
    groups = report["current_range_groups_estimate"]
    root = report["root_cause"]
    lines = [
        "# Audit du cache de téléchargement pop existant — mesure figée (lecture seule)",
        "",
        f"Mesuré le {report['measured_at']} (UTC) par `corpus/pop/tools/pop_cache_audit.py` "
        f"(timeout {report['bounded_scope']['timeout_seconds']} s), parcours borné au seul "
        f"dossier `{report['bounded_scope']['cache_directory']}` (un niveau, aucun suivi de "
        "lien/sous-dossier). Aucun fichier du cache modifié ni supprimé.",
        "",
        "## Composition du cache (mesuré)",
        "",
        "| Composante | Fichiers | Octets |",
        "|---|---:|---:|",
        f"| Zip genius entier (`genius-clean.zip`) | {cache['by_component']['genius_zip']['file_count']} | {cache['by_component']['genius_zip']['bytes']} |",
        f"| Intervalles main (`main-*.bin`) | {cache['by_component']['main_intervals']['file_count']} | {cache['by_component']['main_intervals']['bytes']} |",
        f"| Autres | {cache['by_component']['other']['file_count']} | {cache['by_component']['other']['bytes']} |",
        f"| **Total** | **{cache['file_count']}** | **{cache['total_bytes']}** |",
        "",
        "## Intervalles main : somme vs union (mesuré, par noms de fichiers)",
        "",
        f"- Nombre d'intervalles : {cache['main_intervals']['count']}.",
        f"- Somme des spans (noms de fichiers) : {cache['main_intervals']['sum_span_bytes_filename']} octets ; "
        f"somme des tailles de fichiers : {cache['main_intervals']['sum_file_bytes']} octets.",
        f"- Union des intervalles : {cache['main_intervals']['union_bytes']} octets ; "
        f"somme − union : {cache['main_intervals']['sum_minus_union_bytes']} octet(s).",
        f"- Recouvrements : {len(cache['main_intervals']['overlaps'])}"
        + (" ." if not cache['main_intervals']['overlaps'] else
           " — " + "; ".join(f"{o['files'][0]} ∩ {o['files'][1]} = {o['overlap_bytes']} o" for o in cache['main_intervals']['overlaps'])),
        f"- Écarts span (nom) vs taille de fichier : {len(cache['main_intervals']['filename_span_vs_file_size_mismatches'])}.",
        "",
        "## Doublons par sha256 de fichier (mesuré)",
        "",
    ]
    dups = cache["duplicates_by_sha256"]
    if dups["duplicate_group_count"]:
        lines.append(f"- {dups['duplicate_group_count']} groupe(s) de doublons ; "
                     f"octets gaspillés si une seule copie gardée : {dups['total_wasted_bytes_if_keep_one_copy']} o.")
        for g in dups["groups"]:
            lines.append(f"  - `{g['sha256']}` : {', '.join(g['files'])} ({g['file_bytes']} o chacun).")
    else:
        lines.append("- Aucun doublon sha256 entre fichiers du cache.")
    lines += [
        "",
        "## Octets nécessaires exacts pour la sélection du lot de 100",
        "",
        "| Part | Exact (span compressé + en-tête local) | Payload compressé | Décompressé |",
        "|---|---:|---:|---:|",
        f"| Membres main ({needed['main']['distinct_member_count']} membres, {needed['main']['song_count']} chansons) | {needed['main']['exact_span_bytes']} | {needed['main']['compressed_payload_bytes']} | {needed['main']['uncompressed_size_bytes']} |",
        f"| Membres genius MIDI ({needed['genius_midi_members']['distinct_member_count']} membres, {needed['genius_midi_members']['song_count']} chansons) | {needed['genius_midi_members']['exact_span_bytes']} | {needed['genius_midi_members']['compressed_payload_bytes']} | {needed['genius_midi_members']['uncompressed_size_bytes']} |",
        f"| Jsonl d'appariement genius (1 membre indivisible) | {needed['genius_matches_jsonl']['exact_span_bytes']} | {needed['genius_matches_jsonl']['row']['compressed_size'] if needed['genius_matches_jsonl']['row'] else 0} | {needed['genius_matches_jsonl']['row']['size'] if needed['genius_matches_jsonl']['row'] else 0} |",
        f"| **Total nécessaire exact** | **{needed['total_exact_needed_bytes']}** | | |",
        "",
        f"Membres genius nécessaires absents du zip local : {genius['missing_needed_members'] or 'aucun'}.",
        "",
        "## Cause racine du gonflement (chiffrée)",
        "",
        f"- **Archive genius entière vs membres retenus (dominant, mesuré)** : "
        f"{genius['zip_bytes']} o téléchargés pour {genius['needed_exact_span_bytes']} o "
        f"exactement nécessaires ({genius['needed_midi_exact_span_bytes']} o de membres MIDI + "
        f"{genius['needed_jsonl_exact_span_bytes']} o de jsonl), soit "
        f"{genius['unneeded_bytes_if_only_needed_downloaded']} o inutiles ({root['genius_share_of_cache']:.1%} du cache). "
        f"Le zip compte {genius['zip_member_count']} membres pour "
        f"{needed['genius_midi_members']['distinct_member_count'] + 1} retenus.",
        f"- **Bourrage + fusion des groupes Range main actuels (estimé depuis le catalogue, "
        f"algorithme de materialize.py reproduit)** : {groups['group_count']} groupes couvrent "
        f"{groups['span_sum_bytes']} o pour {groups['exact_member_bytes_in_groups']} o de membres "
        f"exacts, soit {groups['total_padding_and_gaps_bytes']} o d'excédent dont "
        f"{groups['trailing_padding_bytes_total']} o de bourrage terminal "
        f"(constante 65535 dans la formule, 65536 o réellement inclus par le Range inclusif, "
        f"par groupe) et {groups['inter_member_gap_bytes_total']} o d'inter-membres fusionnés "
        f"(gap ≤ 131072 o). Groupes reproduits == fichiers main du cache : "
        f"{groups['reproduced_group_files_match_cache_main_files']}.",
        "",
        "## Mesuré vs estimé",
        "",
        "- **Mesuré** : tailles/sha256 des fichiers du cache, intervalles et union par noms, "
        "index central du zip genius local et en-têtes locaux (genius et main dans les spans), "
        "spans exacts des membres nécessaires.",
        "- **Estimé** : regroupement Range reproduit depuis les offsets du catalogue committé "
        "(le total des octets main du cache est mesuré et confronte le reproduit) ; tout membre "
        "main sans en-tête mesurable serait marqué `catalogue_name_len_extra_assumed_0` dans "
        "le JSON (extra_len supposé 0).",
        "",
        "## Rejeu",
        "",
        "```bash",
        "timeout 120 python3 corpus/pop/tools/pop_cache_audit.py "
        "--cache ~/projects/anamu-data/pop/cache "
        "--selection corpus/pop/lot100/selection.json "
        "--out corpus/pop/cache-audit/mesure.json",
        "```",
        "",
        "Sorties déterministes hors horodatage `measured_at`. Le détail par membre "
        "(offsets, en-têtes, spans exacts) et par groupe Range est dans `mesure.json`.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True,
                        help="dossier cache canonique (parcours borné, lecture seule)")
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--markdown-out", type=Path, default=None,
                        help="défaut : --out avec suffixe .md")
    parser.add_argument("--timeout-seconds", type=int, default=120)
    args = parser.parse_args()
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds doit être > 0")
    cache_dir = args.cache.expanduser().resolve()
    selection_path = args.selection.resolve()
    report = audit(cache_dir, selection_path, args.timeout_seconds)
    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    md_out = args.markdown_out or out.with_suffix(".md")
    md_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.write_text(render_markdown(report), encoding="utf-8")
    print(f"Cache audit: {report['cache']['total_bytes']} o ({report['cache']['file_count']} fichiers) ; "
          f"nécessaire exact {report['needed_for_selection']['total_exact_needed_bytes']} o -> {out}, {md_out}")


if __name__ == "__main__":
    main()
