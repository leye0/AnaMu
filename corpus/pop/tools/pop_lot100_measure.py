#!/usr/bin/env python3
"""Mesure de réconciliation en lecture seule du lot pop borné (lot-01/).

Pour les 100 identités de la sélection publiée, recalcule en streaming le
sha256 et la taille de chaque fichier présent dans lot-01/items/<identité>/
et les confronte aux octets/sha256 attendus du catalogue (manifest.json +
shards d'entrées vérifiés). Classes publiées par fichier :
ok / manquant / mismatch / extra. Aucune écriture dans lot-01/, aucune
réparation : toute discordance est nommée, jamais corrigée silencieusement.

Sorties (métadonnées et empreintes seulement, aucun payload) :
  corpus/pop/lot100/mesure.json et mesure.md

Usage :
  python3 pop_lot100_measure.py            # produit les deux sorties datées
  python3 pop_lot100_measure.py --check    # recalcule et confronte à la
                                            # mesure publiée (sans écrire)
"""
import argparse
import collections
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import sys
import time

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
CHUNK = 1024 * 1024
ROLES = ("score.mid", "lyrics.txt", "lyrics-timed.tsv")
# metadata.json est écrit par materialize.py dans chaque dossier d'item ;
# ce n'est pas un fichier-rôle : il n'est ni attendu ni extra, juste signalé.
NON_ROLE_KNOWN = {"metadata.json"}
SHA_TRUNC = 12


def sha256_stream(path):
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def trunc(sha):
    return sha[:SHA_TRUNC] if sha else None


def load_catalogue(manifest_path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = []
    for shard in manifest["entry_shards"]:
        path = PurePosixPath(shard["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Invalid shard path")
        data = (ROOT / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != shard["sha256"]:
            raise ValueError("Entry shard checksum mismatch")
        entries.extend(json.loads(gzip.decompress(data)))
    if len(entries) != manifest["summary"]["distinct_song_identities_acquired"]:
        raise ValueError("Entry count mismatch")
    return manifest, {e["id"]: e for e in entries}


def measure(selection_path, manifest_path, lot_dir):
    started = time.monotonic()
    catalogue_manifest, by_id = load_catalogue(manifest_path)
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    songs = selection["songs"]
    ids = [s["catalogue_id"] for s in songs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate identities in selection")
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ValueError("Selection identities absent from catalogue: "
                         + ", ".join(unknown))

    items_root = lot_dir / "items"
    per_role = {r: {"expected": 0, "present": 0, "ok": 0, "manquant": 0,
                    "mismatch": 0, "extra": 0,
                    "expected_bytes": 0, "observed_bytes": 0}
                for r in ROLES}
    discordances = []
    identities = []
    observed_sha_by_role = {r: collections.defaultdict(list) for r in ROLES}

    def discord(item_id, role, cls, expected_bytes, expected_sha,
                observed_bytes, observed_sha):
        discordances.append({
            "catalogue_id": item_id, "role": role, "class": cls,
            "expected_bytes": expected_bytes,
            "expected_sha256_trunc": trunc(expected_sha),
            "observed_bytes": observed_bytes,
            "observed_sha256_trunc": trunc(observed_sha),
        })

    for song in songs:
        item_id = song["catalogue_id"]
        entry = by_id[item_id]
        expected_files = entry["files"]
        folder = items_root / item_id
        files_report = {}
        sha_conforme = True

        # Discordance catalogue/sélection éventuelle : nommée, pas réparée.
        if song.get("midi_sha256") and expected_files.get("score.mid", {}).get("sha256") != song["midi_sha256"]:
            discord(item_id, "score.mid", "mismatch_catalogue_selection",
                    expected_files.get("score.mid", {}).get("bytes"),
                    expected_files.get("score.mid", {}).get("sha256"),
                    None, song["midi_sha256"])
            sha_conforme = False

        for role in ROLES:
            spec = expected_files.get(role)
            if spec is None:
                continue
            per_role[role]["expected"] += 1
            per_role[role]["expected_bytes"] += spec["bytes"]
            path = folder / role
            if not path.is_file():
                per_role[role]["manquant"] += 1
                sha_conforme = False
                files_report[role] = {"class": "manquant",
                                      "expected_bytes": spec["bytes"],
                                      "expected_sha256": spec["sha256"],
                                      "observed_bytes": None,
                                      "observed_sha256": None}
                discord(item_id, role, "manquant", spec["bytes"],
                        spec["sha256"], None, None)
                continue
            sha, size = sha256_stream(path)
            per_role[role]["present"] += 1
            per_role[role]["observed_bytes"] += size
            observed_sha_by_role[role][sha].append(item_id)
            if sha == spec["sha256"] and size == spec["bytes"]:
                cls = "ok"
                per_role[role]["ok"] += 1
            else:
                cls = "mismatch"
                per_role[role]["mismatch"] += 1
                sha_conforme = False
                discord(item_id, role, "mismatch", spec["bytes"],
                        spec["sha256"], size, sha)
            files_report[role] = {"class": cls,
                                  "expected_bytes": spec["bytes"],
                                  "expected_sha256": spec["sha256"],
                                  "observed_bytes": size,
                                  "observed_sha256": sha}

        # Fichiers présents hors manifeste pour cette identité (hors metadata.json).
        extras = []
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if not path.is_file() or path.name in expected_files \
                        or path.name in NON_ROLE_KNOWN:
                    continue
                sha, size = sha256_stream(path)
                extras.append({"role": path.name, "bytes": size,
                               "sha256": sha})
                if path.name in per_role:
                    per_role[path.name]["extra"] += 1
                # Toute discordance est aussi listée hors compteur par rôle
                # pour les noms de fichiers inattendus.
                discord(item_id, path.name, "extra", None, None, size, sha)
        identities.append({
            "catalogue_id": item_id,
            "title": entry.get("title"),
            "artist": entry.get("artist"),
            "rank_in_lot": song.get("rank_in_lot"),
            "priority": entry.get("priority"),
            "lyrics_source_genre_tags": entry.get("lyrics_source_genre_tags", []),
            "first_observed_hot100_date": entry.get("first_observed_hot100_date"),
            "chart_year": (int(entry["first_observed_hot100_date"][:4])
                           if entry.get("first_observed_hot100_date") else None),
            "files": files_report,
            "extra_files": extras,
            "metadata_json_present": (folder / "metadata.json").is_file(),
            "sha_conforme": sha_conforme,
        })

    for role in ROLES:
        if role in per_role:
            per_role[role]["delta_bytes"] = \
                per_role[role]["observed_bytes"] - per_role[role]["expected_bytes"]

    # Dossiers d'items présents hors sélection : extra nommés.
    extra_identity_dirs = []
    if items_root.is_dir():
        for path in sorted(items_root.iterdir()):
            if path.is_dir() and path.name not in set(ids):
                extra_identity_dirs.append(path.name)
                discord(path.name, "(dossier)", "extra", None, None, None, None)

    duplicates = {}
    for role, by_sha in observed_sha_by_role.items():
        groups = [{"sha256": sha, "sha256_trunc": trunc(sha),
                   "catalogue_ids": sorted(group)}
                  for sha, group in sorted(by_sha.items()) if len(group) > 1]
        duplicates[role] = groups

    # Effectifs : priorité Billboard, étiquette de genre source, année de classement.
    by_priority = collections.Counter(i["priority"] for i in identities)
    by_genre_tag = collections.Counter()
    for i in identities:
        for tag in i["lyrics_source_genre_tags"]:
            by_genre_tag[tag] += 1
    by_genre_combo = collections.Counter(
        "+".join(i["lyrics_source_genre_tags"]) or "(aucune)"
        for i in identities)
    by_chart_year = collections.Counter(
        str(i["chart_year"]) if i["chart_year"] is not None else "(inconnue)"
        for i in identities)

    # Les 22 candidats invalides du catalogue manifeste : refus nommés s'ils
    # entraient dans le lot (présence par work_key dans la sélection ou lot-01).
    selection_work_keys = {by_id[i].get("work_key") for i in ids}
    lot_work_keys = set()
    for i in identities:
        meta = folder_meta(lot_dir, i["catalogue_id"])
        if meta and meta.get("work_key"):
            lot_work_keys.add(meta["work_key"])
    invalid_candidates = []
    for failure in catalogue_manifest.get("failures", []):
        wk = failure.get("work_key")
        in_lot = wk in selection_work_keys or wk in lot_work_keys
        invalid_candidates.append({
            "work_key": wk, "member": failure.get("member"),
            "reason": failure.get("reason"),
            "present_in_lot": bool(in_lot),
            "disposition": "refus_nomé" if in_lot else "hors_lot",
        })

    conformes = [i["catalogue_id"] for i in identities if i["sha_conforme"]]
    exclus = [{"catalogue_id": i["catalogue_id"], "title": i["title"],
               "artist": i["artist"],
               "classes": sorted({f["class"] for f in i["files"].values()
                                  if f["class"] != "ok"}),
               "refus": "exclu_de_l_analyse_bornée_54_5"}
              for i in identities if not i["sha_conforme"]]

    lot_manifest_path = lot_dir / "manifest.json"
    lot_manifest_sha, lot_manifest_bytes = (sha256_stream(lot_manifest_path)
                                            if lot_manifest_path.is_file()
                                            else (None, None))

    duration = round(time.monotonic() - started, 3)
    return {
        "schema": "anamu-pop-lot100-mesure/v1",
        "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "read_only": True,
        "measurement_duration_s": duration,
        "inputs": {
            "catalogue_manifest": "corpus/pop/manifest.json",
            "catalogue_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "selection": "corpus/pop/lot100/selection.json",
            "selection_sha256": hashlib.sha256(selection_path.read_bytes()).hexdigest(),
            "selection_identity_count": len(ids),
            "lot_dir": str(lot_dir),
            "lot_manifest_sha256": lot_manifest_sha,
            "lot_manifest_bytes": lot_manifest_bytes,
        },
        "counts_by_role": per_role,
        "totals": {
            "expected_files": sum(r["expected"] for r in per_role.values()),
            "present_files": sum(r["present"] for r in per_role.values()),
            "expected_bytes": sum(r["expected_bytes"] for r in per_role.values()),
            "observed_bytes": sum(r["observed_bytes"] for r in per_role.values()),
        },
        "classes_totals": {
            "ok": sum(r["ok"] for r in per_role.values()),
            "manquant": sum(1 for d in discordances if d["class"] == "manquant"),
            "mismatch": sum(1 for d in discordances
                            if d["class"].startswith("mismatch")),
            "extra": sum(1 for d in discordances if d["class"] == "extra")},
        "discordances": discordances,
        "extra_identity_dirs": extra_identity_dirs,
        "duplicate_sha256_by_role": duplicates,
        "effectifs": {
            "par_priorite_billboard": dict(sorted(by_priority.items(), key=lambda kv: str(kv[0]))),
            "par_etiquette_genre_source": dict(sorted(by_genre_tag.items())),
            "par_combinaison_etiquettes_genre_source": dict(sorted(by_genre_combo.items())),
            "par_annee_de_classement_premiere_observation_hot100": dict(sorted(by_chart_year.items())),
            "annee_de_classement_n_est_pas_annee_de_sortie": True,
            "genre_source_non_verifie_independamment": True,
        },
        "sha_conforme": {
            "count": len(conformes),
            "catalogue_ids": conformes,
            "exclus": exclus,
            "definition": "tous les fichiers-rôles attendus présents et sha256+octets conformes au catalogue ; une classe extra seule n'exclut pas",
        },
        "invalid_catalogue_candidates": {
            "count": len(invalid_candidates),
            "candidates": invalid_candidates,
            "present_in_lot_count": sum(1 for c in invalid_candidates if c["present_in_lot"]),
        },
        "identities": identities,
        "honesty": {
            "genre": "étiquettes de genre source publiées telles quelles, non vérifiées indépendamment",
            "year_label": "année de classement / première observation Hot 100, jamais année de sortie",
            "lot_is_sha_conforme_subset_only": True,
            "selection_bias": selection.get("selection_bias"),
        },
    }


def folder_meta(lot_dir, item_id):
    path = lot_dir / "items" / item_id / "metadata.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def render_md(m):
    lines = []
    a = lines.append
    a("# Mesure de réconciliation du lot pop borné (lot-01) — lecture seule")
    a("")
    a(f"Mesurée le {m['measured_at']} (UTC), avant tout run d'analyse du lot. "
      "Aucune écriture ni réparation dans `lot-01/` pendant la mesure ; "
      "sha256 recalculés en streaming.")
    a("")
    a(f"Entrées : catalogue `{m['inputs']['catalogue_manifest']}` "
      f"(sha256 `{m['inputs']['catalogue_manifest_sha256'][:12]}…`), sélection "
      f"`{m['inputs']['selection']}` (sha256 `{m['inputs']['selection_sha256'][:12]}…`), "
      f"lot `{m['inputs']['lot_dir']}`. Identités : {m['inputs']['selection_identity_count']}.")
    a("")
    a("## Comptages par rôle : observés vs attendus du catalogue")
    a("")
    a("| Rôle | Attendus | Présents | ok | manquant | mismatch | extra | Octets attendus | Octets observés | Δ |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for role, r in m["counts_by_role"].items():
        a(f"| {role} | {r['expected']} | {r['present']} | {r['ok']} | {r['manquant']} | "
          f"{r['mismatch']} | {r['extra']} | {r['expected_bytes']} | {r['observed_bytes']} | {r['delta_bytes']:+d} |")
    t = m["totals"]
    a(f"| **Total** | **{t['expected_files']}** | **{t['present_files']}** | "
      f"**{m['classes_totals']['ok']}** | **{m['classes_totals']['manquant']}** | "
      f"**{m['classes_totals']['mismatch']}** | **{m['classes_totals']['extra']}** | "
      f"**{t['expected_bytes']}** | **{t['observed_bytes']}** | **{t['observed_bytes']-t['expected_bytes']:+d}** |")
    a("")
    a("## Discordances nommées (ok/manquant/mismatch/extra)")
    a("")
    if m["discordances"]:
        a("| Identité | Rôle | Classe | Octets attendus | sha attendu (tronqué) | Octets observés | sha observé (tronqué) |")
        a("|---|---|---|---:|---|---:|---|")
        for d in m["discordances"]:
            a(f"| {d['catalogue_id']} | {d['role']} | {d['class']} | "
              f"{d['expected_bytes'] if d['expected_bytes'] is not None else '—'} | "
              f"{d['expected_sha256_trunc'] or '—'} | "
              f"{d['observed_bytes'] if d['observed_bytes'] is not None else '—'} | "
              f"{d['observed_sha256_trunc'] or '—'} |")
    else:
        a("Aucune discordance : tous les fichiers-rôles attendus sont présents "
          "et sha256-conformes, aucun fichier extra.")
    a("")
    a("## Doublons de sha256 entre chansons (par rôle)")
    a("")
    any_dup = False
    for role, groups in m["duplicate_sha256_by_role"].items():
        if groups:
            any_dup = True
            for g in groups:
                a(f"- {role} sha `{g['sha256_trunc']}…` partagé par : "
                  + ", ".join(g["catalogue_ids"]))
    if not any_dup:
        a("Aucun doublon de sha256 observé entre chansons, pour aucun rôle.")
    a("")
    a("## Effectifs")
    a("")
    e = m["effectifs"]
    a("- Par priorité Billboard : " + ", ".join(f"{k}={v}" for k, v in e["par_priorite_billboard"].items()))
    a("- Par étiquette de genre source (non vérifiée indépendamment) : "
      + ", ".join(f"{k}={v}" for k, v in e["par_etiquette_genre_source"].items()))
    a("- Par combinaison d'étiquettes source : "
      + ", ".join(f"{k}={v}" for k, v in e["par_combinaison_etiquettes_genre_source"].items()))
    a("- Par année de classement (première observation Hot 100 — jamais l'année de sortie) : "
      + ", ".join(f"{k}={v}" for k, v in e["par_annee_de_classement_premiere_observation_hot100"].items()))
    a("")
    a("## Sous-ensemble sha-conforme (lot analysé en 54.5)")
    a("")
    sc = m["sha_conforme"]
    a(f"Effectif réel sha-conforme : **{sc['count']}/{m['inputs']['selection_identity_count']}**. "
      "Les identités manquant/mismatch sont exclues de l'analyse bornée par les refus nommés ci-dessous.")
    a("")
    if sc["exclus"]:
        for x in sc["exclus"]:
            a(f"- REFUS {x['catalogue_id']} ({x['artist']} — {x['title']}) : classes "
              + ", ".join(x["classes"]))
    else:
        a("Aucune exclusion : les 100 identités sont sha-conformes.")
    a("")
    ic = m["invalid_catalogue_candidates"]
    a("## Candidats invalides du manifeste catalogue")
    a("")
    a(f"{ic['count']} candidats en échec dans le manifeste catalogue ; "
      f"{ic['present_in_lot_count']} présent(s) dans le lot (refus nommés ci-dessous le cas échéant). "
      "Le détail (work_key, membre, raison) est dans mesure.json.")
    for c in ic["candidates"]:
        if c["present_in_lot"]:
            a(f"- REFUS {c['work_key']} : présent dans le lot — {c['reason']}")
    a("")
    a("## Honnêtetés")
    a("")
    a("- Genre source non vérifié indépendamment ; année de classement jamais année de sortie.")
    a(f"- Biais de sélection (rappel) : {m['honesty']['selection_bias']}")
    a("- `metadata.json` par item est l'artefact de matérialisation, pas un fichier-rôle : "
      "ni attendu ni extra (sa présence est signalée par identité dans mesure.json).")
    a("- Mesure en métadonnées et empreintes seulement : aucun payload MIDI/parole dans le dépôt.")
    a("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path,
                        default=ROOT / "lot100" / "selection.json")
    parser.add_argument("--catalogue", type=Path, default=ROOT / "manifest.json")
    parser.add_argument("--lot-dir", type=Path,
                        default=Path.home() / "projects" / "anamu-data" / "pop" / "lot-01")
    parser.add_argument("--out-json", type=Path, default=ROOT / "lot100" / "mesure.json")
    parser.add_argument("--out-md", type=Path, default=ROOT / "lot100" / "mesure.md")
    parser.add_argument("--check", action="store_true",
                        help="recalcule et confronte à la mesure publiée, sans écrire")
    args = parser.parse_args()
    lot_dir = args.lot_dir.expanduser().resolve()
    for out in (args.out_json, args.out_md):
        resolved = out.resolve()
        if resolved == lot_dir or lot_dir in resolved.parents:
            parser.error(f"Sortie refusée dans le lot en lecture seule : {resolved}")
    result = measure(args.selection.resolve(), args.catalogue.resolve(), lot_dir)
    if args.check:
        if not args.out_json.is_file():
            print(f"CHECK FAIL: mesure publiée absente : {args.out_json}", file=sys.stderr)
            return 1
        published = json.loads(args.out_json.read_text(encoding="utf-8"))
        for key in ("measured_at", "measurement_duration_s"):
            published.pop(key, None)
            result.pop(key, None)
        if published != result:
            print("CHECK FAIL: la mesure recalculée diffère de la mesure publiée.",
                  file=sys.stderr)
            for key in sorted(set(published) | set(result)):
                if published.get(key) != result.get(key):
                    print(f"  clé divergente : {key}", file=sys.stderr)
            return 1
        if not args.out_md.is_file():
            print(f"CHECK FAIL: rapport absent : {args.out_md}", file=sys.stderr)
            return 1
        print(f"CHECK OK: {result['counts_by_role']} "
              f"sha-conformes={result['sha_conforme']['count']}/"
              f"{result['inputs']['selection_identity_count']} "
              f"discordances={len(result['discordances'])}")
        return 0
    args.out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    args.out_md.write_text(render_md(result), encoding="utf-8")
    print(f"Mesure publiée : {args.out_json} + {args.out_md} "
          f"(sha-conformes {result['sha_conforme']['count']}/"
          f"{result['inputs']['selection_identity_count']}, "
          f"discordances {len(result['discordances'])}, "
          f"durée {result['measurement_duration_s']} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
