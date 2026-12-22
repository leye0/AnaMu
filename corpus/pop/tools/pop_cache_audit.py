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

Modes rebuild/purge explicites (chantier 55, jamais implicites) :
- ``--verify-lot01 DIR`` : vérification sha256 streaming de chaque fichier
  matérialisé de ``DIR/items/<id>/`` contre ``DIR/manifest.json`` (le manifeste
  du lot matérialisé, dont les entries portent les sha256 publiés). Le premier
  mismatch (absent, taille, sha256 divergent, surplus non publié) est nommé
  et arrête tout immédiatement : purge interdite, aucun fichier purgé.
- ``--purge-cache DIR`` : supprime explicitement, un par un, chaque fichier
  régulier de ``DIR`` figurant dans la liste purgée publiée (noms + octets),
  seulement après une vérification lot-01 à 100 %. Jamais de suppression
  récursive : le dossier est conservé, sous-dossiers et liens refusés.
- ``--rebuild`` (avec ``--destination``, ``--cache``, ``--selection`` et
  ``--lot01``) : purge explicite si la vérification lot-01 est à 100 %, puis
  reconstruction du cache par ``materialize.py`` (intervalles exacts) vers une
  destination temporaire sous TMPDIR, mesure du nouveau cache (union des
  intervalles par source == somme des tailles, invariant sans doublon, aucun
  zip entier), et publication d'un rapport avec mesures avant/après en octets
  et sha de ``lot-01/manifest.json`` et de son inventaire complet avant/après.
  ``lot-01`` n'est jamais écrit.
"""
import argparse
import gzip
import hashlib
import json
import re
import struct
import subprocess
import sys
import time
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
CHUNK = 1024 * 1024
MAIN_NAME_RE = re.compile(r"^main-(\d+)-(\d+)\.bin$")
NEW_CACHE_NAME_RE = re.compile(
    r"^(main|genius|genius-queue)-(\d+)-(\d+)-([0-9a-f]{64})\.bin$")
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


class Lot01Mismatch(Exception):
    """Premier mismatch lot-01 : chemin, cause et attendus publiés."""

    def __init__(self, path, cause, expected_sha256=None, expected_bytes=None,
                 actual_sha256=None, actual_bytes=None):
        super().__init__(f"{path}: {cause}")
        self.path, self.cause = path, cause
        self.expected_sha256, self.expected_bytes = expected_sha256, expected_bytes
        self.actual_sha256, self.actual_bytes = actual_sha256, actual_bytes


def inventory_lot01(lot01_dir, deadline, timeout_seconds):
    """(manifeste_sha256, inventaire) : sha256 streaming de manifest.json et,
    pour chaque fichier régulier sous items/<id>/ (hors metadata.json, hors
    manifeste racine), son sha256 et sa taille. Borné à items/<id>/<fichier>,
    aucun suivi de symlink, aucun sous-dossier profond."""
    manifest_path = lot01_dir / "manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise Lot01Mismatch(str(manifest_path), "missing_or_symlink_manifest")
    manifest_sha, manifest_bytes = sha256_stream(manifest_path, deadline, timeout_seconds)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise Lot01Mismatch(str(manifest_path), "manifest_without_entries")
    items_dir = lot01_dir / "items"
    if not items_dir.is_dir():
        raise Lot01Mismatch(str(items_dir), "missing_items_directory")
    inv = {}
    for path in sorted(items_dir.rglob("*")):
        check_deadline(deadline, timeout_seconds)
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(lot01_dir).as_posix()
        sha, streamed = sha256_stream(path, deadline, timeout_seconds)
        inv[rel] = {"sha256": sha, "bytes": streamed}
    def combined(table):
        h = hashlib.sha256()
        for rel in sorted(table):
            h.update(f"{rel}\t{table[rel]['sha256']}\t{table[rel]['bytes']}\n".encode())
        return h.hexdigest()
    return manifest_sha, manifest_bytes, inv, combined(inv), manifest


def verify_lot01(lot01_dir, timeout_seconds):
    """100 % des fichiers matérialisés sha-conformes au manifeste du lot.
    Lève Lot01Mismatch au premier écart (entrée ou surplus inventorié)."""
    deadline = time.monotonic() + timeout_seconds
    lot01_dir = Path(lot01_dir).expanduser().resolve()
    manifest_sha, manifest_bytes, inv, inv_sha, manifest = inventory_lot01(
        lot01_dir, deadline, timeout_seconds)
    expected = {}
    for entry in manifest["entries"]:
        item_id = entry.get("id", "")
        for name, spec in entry.get("files", {}).items():
            expected[f"items/{item_id}/{name}"] = (spec["sha256"], spec["bytes"])
    checked = []
    for rel in sorted(expected):
        exp_sha, exp_bytes = expected[rel]
        if rel not in inv:
            raise Lot01Mismatch(rel, "published_file_missing",
                                exp_sha, exp_bytes, None, None)
        actual = inv[rel]
        if actual["bytes"] != exp_bytes:
            raise Lot01Mismatch(rel, "size_mismatch", exp_sha, exp_bytes,
                                actual["sha256"], actual["bytes"])
        if actual["sha256"] != exp_sha:
            raise Lot01Mismatch(rel, "sha256_mismatch", exp_sha, exp_bytes,
                                actual["sha256"], actual["bytes"])
        checked.append(rel)
    for rel in sorted(inv):
        if rel.endswith("/metadata.json"):
            continue
        if rel not in expected:
            raise Lot01Mismatch(rel, "unpublished_surplus_file",
                                None, None, inv[rel]["sha256"], inv[rel]["bytes"])
    return {
        "lot01_directory": str(lot01_dir),
        "manifest_sha256": manifest_sha, "manifest_bytes": manifest_bytes,
        "inventory_sha256": inv_sha,
        "inventory_file_count": len(inv),
        "published_file_count": len(expected),
        "verified_file_count": len(checked),
        "verified_bytes": sum(inv[r]["bytes"] for r in checked),
        "conformance_percent": 100,
        "checked_paths": checked,
        "inventory": inv,
    }


def list_cache_files(cache_dir, deadline, timeout_seconds):
    """Inventaire borné un niveau : fichiers réguliers (sha streaming),
    refuse sous-dossiers et symlinks nommément (jamais suivis)."""
    if not cache_dir.is_dir():
        raise ValueError(f"Cache directory not found: {cache_dir}")
    files, refused = [], []
    for path in sorted(cache_dir.iterdir(), key=lambda p: p.name):
        check_deadline(deadline, timeout_seconds)
        if path.is_symlink() or not path.is_file():
            refused.append({"name": path.name,
                            "reason": "directory_or_symlink_not_purged_or_followed"})
            continue
        sha, streamed = sha256_stream(path, deadline, timeout_seconds)
        files.append({"name": path.name, "bytes": streamed, "sha256": sha})
    return files, refused


def purge_explicit(cache_dir, timeout_seconds):
    """Supprime fichier par fichier la liste explicite (noms + octets).
    L'inventaire est figé avant toute suppression ; chaque unlink est borné
    au nom inventorié. Aucun rmtree, aucun glob."""
    deadline = time.monotonic() + timeout_seconds
    cache_dir = Path(cache_dir).expanduser().resolve()
    files, refused = list_cache_files(cache_dir, deadline, timeout_seconds)
    if refused:
        raise ValueError(f"Purge refusée, entrées non supprimables nommées : {refused}")
    purged = []
    for record in files:
        path = cache_dir / record["name"]
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Purge arrêtée avant suppression inattendue : {path}")
        path.unlink()
        purged.append(record)
    remaining, _ = list_cache_files(cache_dir, deadline, timeout_seconds)
    if remaining:
        raise ValueError(f"Purge incomplète, restants : {[r['name'] for r in remaining]}")
    return {"cache_directory": str(cache_dir), "purged_files": purged,
            "purged_bytes": sum(r["bytes"] for r in purged),
            "purged_file_count": len(purged), "remaining_files": remaining}


def measure_new_cache(cache_dir, timeout_seconds):
    """Union par source == somme des tailles ; sha embarqué == sha mesuré ;
    aucun doublon sha ; aucun zip entier."""
    deadline = time.monotonic() + timeout_seconds
    files, refused = list_cache_files(Path(cache_dir), deadline, timeout_seconds)
    by_source, intervals_by_source, mismatch = {}, {}, []
    seen_sha = {}
    dup_sha = []
    for record in files:
        m = NEW_CACHE_NAME_RE.match(record["name"])
        if not m:
            mismatch.append({**record, "cause": "name_outside_new_cache_scheme"})
            continue
        source, start, end, embedded = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
        span = end - start + 1
        bad = []
        if span != record["bytes"]:
            bad.append(f"filename_span_{span}_!=_file_bytes_{record['bytes']}")
        if embedded != record["sha256"]:
            bad.append("embedded_sha256_!=_measured_sha256")
        if bad:
            mismatch.append({**record, "cause": ";".join(bad)})
        intervals_by_source.setdefault(source, []).append((start, end, record["name"]))
        by_source.setdefault(source, {"file_count": 0, "bytes": 0})
        by_source[source]["file_count"] += 1
        by_source[source]["bytes"] += record["bytes"]
        if record["sha256"] in seen_sha:
            dup_sha.append(record["sha256"])
        seen_sha[record["sha256"]] = record["name"]
    per_source = {}
    for source, ivs in sorted(intervals_by_source.items()):
        ivs.sort()
        union = sum_span = 0
        cur_s = cur_e = None
        overlaps = []
        for start, end, name in ivs:
            sum_span += end - start + 1
            if cur_s is None:
                cur_s, cur_e = start, end
                continue
            if start <= cur_e:
                overlaps.append({"overlap_bytes": min(end, cur_e) - start + 1,
                                 "files": [name]})
                cur_e = max(cur_e, end)
            elif start == cur_e + 1:
                cur_e = end
            else:
                union += cur_e - cur_s + 1
                cur_s, cur_e = start, end
        if cur_s is not None:
            union += cur_e - cur_s + 1
        per_source[source] = {"file_count": len(ivs), "sum_file_bytes": by_source[source]["bytes"],
                              "sum_span_bytes": sum_span, "union_bytes": union,
                              "overlaps": overlaps,
                              "union_equals_sum": union == by_source[source]["bytes"] == sum_span}
    total = sum(f["bytes"] for f in files)
    return {"cache_directory": str(cache_dir), "total_bytes": total,
            "file_count": len(files), "files": files, "refused": refused,
            "by_source": per_source,
            "union_equals_sum_overall": all(v["union_equals_sum"] for v in per_source.values()) and not mismatch,
            "name_or_sha_mismatches": mismatch, "duplicate_sha256": sorted(set(dup_sha)),
            "whole_genius_zip_present": (Path(cache_dir) / GENIUS_ZIP_NAME).exists()}


def run_materialize_rehearsal(selection_path, cache_dir, timeout_seconds):
    """materialize.py borné vers un dossier tampon sous TMPDIR (hors chantier)."""
    import os
    import shutil
    import tempfile
    tmp_root = Path(os.environ.get("TMPDIR") or
                    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    sandbox = Path(tempfile.mkdtemp(prefix="r55-materialize-", dir=str(tmp_root)))
    dest = sandbox / "lot-reconstructed"
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "materialize.py"),
             "--destination", str(dest), "--cache", str(cache_dir),
             "--selection", str(Path(selection_path).resolve())],
            capture_output=True, text=True, timeout=timeout_seconds)
        if proc.returncode != 0:
            raise RuntimeError(f"materialize.py exit {proc.returncode}: "
                               f"{proc.stdout[-2000:]} {proc.stderr[-2000:]}")
        manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        stats = manifest.get("cache_download_intervals", {})
        return {"stdout_tail": proc.stdout.strip().splitlines()[-6:],
                "cache_download_intervals": stats,
                "reconstructed_manifest_sha256": hashlib.sha256(
                    (dest / "manifest.json").read_bytes()).hexdigest()}
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def render_rebuild_markdown(report):
    v = report["lot01_verification"]
    b = report["before"]; a = report["after"]; p = report["purge"]
    lines = [
        "# Rebuild borné du cache pop et purge explicite — chantier 55",
        "",
        f"Reconstruit le {report['rebuilt_at']} (UTC) par `corpus/pop/tools/pop_cache_audit.py --rebuild`.",
        "La purge n'a eu lieu qu'après vérification sha256 streaming à 100 % des fichiers "
        "matérialisés de `lot-01/` contre son manifeste ; le premier mismatch aurait arrêté "
        "tout sans purger un fichier. Aucune suppression récursive : liste explicite ci-dessous.",
        "",
        "## Vérification lot-01 avant purge (bloquante)",
        "",
        f"- Manifeste du lot : sha256 `{v['manifest_sha256']}` ({v['manifest_bytes']} o), "
        f"inventaire sha256 `{v['inventory_sha256']}` ({v['inventory_file_count']} fichiers inventoriés).",
        f"- Fichiers publiés vérifiés : {v['verified_file_count']}/{v['published_file_count']} "
        f"({v['conformance_percent']} %), {v['verified_bytes']} o vérifiés en streaming.",
        "",
        "## Avant / après (octets)",
        "",
        "| | Fichiers | Octets |",
        "|---|---:|---:|",
        f"| Cache avant (audit de référence, mesuré avant purge) | {b['cache_before']['file_count']} | {b['cache_before']['total_bytes']} |",
        f"| Cache purgé (liste explicite) | {p['purged_file_count']} | {p['purged_bytes']} |",
        f"| Cache reconstruit (intervalles exacts, nouveau régime) | {a['file_count']} | {a['total_bytes']} |",
        "",
        f"- Avant : zip genius entier {b['cache_before']['by_component'][0]['bytes'] if b['cache_before']['by_component'] else 0} o "
        f"dans la mesure d'audit ; voir `cache-audit/mesure.md` pour la décomposition d'origine "
        f"({b['cache_before']['total_bytes']} o au total).",
        f"- Après : union des intervalles par source égale à la somme des tailles de fichiers : "
        f"{a['union_equals_sum_overall']} ; doublons sha256 : {a['duplicate_sha256'] or 'aucun'} ; "
        f"zip genius entier présent : {a['whole_genius_zip_present']}.",
        "",
        "### Détail par source (nouveau cache)",
        "",
        "| Source | Fichiers | Somme (o) | Union (o) | Égalité |",
        "|---|---:|---:|---:|---|",
    ]
    for src, row in sorted(a["by_source"].items()):
        lines.append(f"| {src} | {row['file_count']} | {row['sum_file_bytes']} | {row['union_bytes']} | {row['union_equals_sum']} |")
    lines += [
        "",
        "Distribution du nouveau régime publiée par materialize.py :",
        f"- `cache_download_intervals` : {json.dumps(report['materialize']['cache_download_intervals'], sort_keys=True)}",
        "",
        "## Intégrité lot-01 avant/après",
        "",
        f"- Manifeste avant : `{b['lot01_before']['manifest_sha256']}` ; après : `{report['lot01_after']['manifest_sha256']}` "
        f"({'identique' if b['lot01_before']['manifest_sha256'] == report['lot01_after']['manifest_sha256'] else 'DIVERGENT'}).",
        f"- Inventaire avant : `{b['lot01_before']['inventory_sha256']}` ; après : `{report['lot01_after']['inventory_sha256']}` "
        f"({'identique' if b['lot01_before']['inventory_sha256'] == report['lot01_after']['inventory_sha256'] else 'DIVERGENT'}).",
        f"- Fichiers vérifiés après reconstruction : {report['lot01_after']['verified_file_count']}/{report['lot01_after']['published_file_count']}.",
        "",
        "## Liste purgée explicite (noms + octets)",
        "",
        "| Fichier | Octets | sha256 |",
        "|---|---:|---|",
    ]
    for r in p["purged_files"]:
        lines.append(f"| `{r['name']}` | {r['bytes']} | `{r['sha256']}` |")
    lines += [
        "",
        f"Total purgé : {p['purged_file_count']} fichiers, {p['purged_bytes']} o. "
        "Chaque suppression est un `unlink` borné au nom inventorié ; le dossier cache est conservé.",
        "",
        "## Rejeu",
        "",
        "```bash",
        "timeout 600 python3 corpus/pop/tools/pop_cache_audit.py --verify-lot01 ~/projects/anamu-data/pop/lot-01",
        "timeout 120 python3 corpus/pop/tools/pop_cache_audit.py --cache ~/projects/anamu-data/pop/cache \\",
        "  --selection corpus/pop/lot100/selection.json --out corpus/pop/cache-audit/mesure.json",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=None,
                        help="dossier cache canonique (parcours borné, lecture seule)")
    parser.add_argument("--selection", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--markdown-out", type=Path, default=None,
                        help="défaut : --out avec suffixe .md")
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--verify-lot01", type=Path, default=None,
                        help="vérification sha256 streaming du lot matérialisé (lecture seule, bloquante avant purge)")
    parser.add_argument("--purge-cache", type=Path, default=None,
                        help="purge explicite fichier par fichier ; exige --verify-lot01 passé à 100 pct")
    parser.add_argument("--lot01", type=Path, default=None,
                        help="lot matérialisé à vérifier avant purge (avec --rebuild)")
    parser.add_argument("--rebuild", action="store_true",
                        help="purge explicite puis reconstruction du cache par materialize.py (jamais implicite)")
    parser.add_argument("--destination", type=Path, default=None,
                        help="destination temporaire de la reconstruction (avec --rebuild)")
    args = parser.parse_args()
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds doit être > 0")

    if args.verify_lot01 is not None and not (args.rebuild or args.purge_cache):
        try:
            result = verify_lot01(args.verify_lot01.expanduser(), args.timeout_seconds)
        except Lot01Mismatch as exc:
            print(f"LOT01 MISMATCH (purge interdite, 0 fichier purgé) : {exc.path} — {exc.cause} "
                  f"attendu sha256={exc.expected_sha256} bytes={exc.expected_bytes} ; "
                  f"observé sha256={exc.actual_sha256} bytes={exc.actual_bytes}", file=sys.stderr)
            raise SystemExit(2)
        print(f"lot-01 vérifié : {result['verified_file_count']}/{result['published_file_count']} fichiers "
              f"({result['verified_bytes']} o) sha-conformes ; manifeste {result['manifest_sha256']} ; "
              f"inventaire {result['inventory_sha256']}")
        return

    if args.rebuild:
        if not (args.cache and args.selection and args.lot01 and args.destination and args.out):
            parser.error("--rebuild exige --cache, --selection, --lot01, --destination et --out")
        deadline = time.monotonic() + args.timeout_seconds
        cache_dir = args.cache.expanduser().resolve()
        lot01_dir = args.lot01.expanduser().resolve()
        selection_path = args.selection.resolve()
        try:
            before_audit = audit(cache_dir, selection_path, args.timeout_seconds)
            verification = verify_lot01(lot01_dir, args.timeout_seconds)
        except Lot01Mismatch as exc:
            print(f"LOT01 MISMATCH (purge interdite, 0 fichier purgé) : {exc.path} — {exc.cause} "
                  f"attendu sha256={exc.expected_sha256} bytes={exc.expected_bytes} ; "
                  f"observé sha256={exc.actual_sha256} bytes={exc.actual_bytes}", file=sys.stderr)
            raise SystemExit(2)
        lot01_before = {"manifest_sha256": verification["manifest_sha256"],
                        "manifest_bytes": verification["manifest_bytes"],
                        "inventory_sha256": verification["inventory_sha256"],
                        "inventory_file_count": verification["inventory_file_count"]}
        cache_before = {"total_bytes": before_audit["cache"]["total_bytes"],
                        "file_count": before_audit["cache"]["file_count"],
                        "by_component": [{"component": c, "bytes": v["bytes"],
                                          "file_count": v["file_count"]}
                                         for c, v in sorted(before_audit["cache"]["by_component"].items())],
                        "files": before_audit["cache"]["files"]}
        purge = purge_explicit(cache_dir, args.timeout_seconds)
        materialize = run_materialize_rehearsal(selection_path, cache_dir, args.timeout_seconds)
        after = measure_new_cache(cache_dir, args.timeout_seconds)
        after_verify = verify_lot01(lot01_dir, args.timeout_seconds)
        lot01_after = {"manifest_sha256": after_verify["manifest_sha256"],
                       "manifest_bytes": after_verify["manifest_bytes"],
                       "inventory_sha256": after_verify["inventory_sha256"],
                       "inventory_file_count": after_verify["inventory_file_count"],
                       "verified_file_count": after_verify["verified_file_count"],
                       "published_file_count": after_verify["published_file_count"]}
        if lot01_before["manifest_sha256"] != lot01_after["manifest_sha256"] or \
                lot01_before["inventory_sha256"] != lot01_after["inventory_sha256"]:
            raise RuntimeError("lot-01 a changé pendant le rebuild — voir lot01_before/after")
        if not after["union_equals_sum_overall"] or after["duplicate_sha256"] or after["whole_genius_zip_present"]:
            raise RuntimeError(f"Nouveau cache invalide : {after['union_equals_sum_overall']}, "
                               f"doublons={after['duplicate_sha256']}, zip={after['whole_genius_zip_present']}")
        report = {"schema": "anamu-pop-cache-rebuild/v1",
                  "rebuilt_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "tool": "corpus/pop/tools/pop_cache_audit.py --rebuild",
                  "lot01_verification": {k: v for k, v in verification.items() if k != "inventory"},
                  "before": {"cache_before": cache_before, "lot01_before": lot01_before},
                  "purge": purge, "after": after, "lot01_after": lot01_after,
                  "materialize": materialize}
        out = args.out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        md_out = args.markdown_out or (ROOT / "cache-audit" / "rebuild.md")
        md_out.parent.mkdir(parents=True, exist_ok=True)
        md_out.write_text(render_rebuild_markdown(report), encoding="utf-8")
        print(f"Rebuild: avant {cache_before['total_bytes']} o -> purgé {purge['purged_bytes']} o "
              f"-> reconstruit {after['total_bytes']} o ({after['file_count']} fichiers) ; "
              f"lot-01 manifeste {lot01_after['manifest_sha256']}, inventaire {lot01_after['inventory_sha256']}")
        return

    if args.purge_cache is not None:
        if args.verify_lot01 is None:
            parser.error("--purge-cache exige --verify-lot01 (vérification à 100 % avant purge)")
        try:
            verify_lot01(args.verify_lot01.expanduser(), args.timeout_seconds)
        except Lot01Mismatch as exc:
            print(f"LOT01 MISMATCH (purge interdite, 0 fichier purgé) : {exc.path} — {exc.cause}", file=sys.stderr)
            raise SystemExit(2)
        result = purge_explicit(args.purge_cache.expanduser(), args.timeout_seconds)
        print(f"Purge explicite : {result['purged_file_count']} fichiers, {result['purged_bytes']} o supprimés un par un.")
        return

    if not (args.cache and args.selection and args.out):
        parser.error("--cache, --selection et --out sont requis hors modes explicites")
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
