#!/usr/bin/env python3
"""Garde-fou du cache pop sans doublons (chantier 55) — lecture seule, rejouable depuis le depot.

Verrouille l'invariant du chantier 55 : le cache reconstruit (intervalles exacts,
une passe) ne contient ni recouvrement d'intervalles, ni doublon par sha256,
ni le zip genius entier, son total est inferieur au total avant correction,
et chaque intervalle necessaire de la selection du lot de 100 y est couvert.

Ne lit que les rapports committes du chantier 55 (mesure.json avant,
rebuild.json avant/apres, rejeu.md) et ses propres cas synthetises en memoire.
Aucun acces au cache prive, aucun reseau.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MESURE_JSON = REPO / "corpus/pop/cache-audit/mesure.json"
REBUILD_JSON = REPO / "corpus/pop/cache-audit/rebuild.json"
REJEU_MD = REPO / "corpus/pop/cache-audit/rejeu.md"

# References figees du chantier 55 (mesures avant/apres committées).
REFERENCE_BEFORE_BYTES = 173310873  # 165,28 Mio (~166 Mio) : mesure.md / mesure.json
EXPECTED_AFTER_BYTES = 14888161     # rejeu.md / rebuild.json : 103 intervalles, une passe
EXPECTED_AFTER_FILES = 103
GENIUS_ZIP_NAME = "genius-clean.zip"
GENIUS_ZIP_BYTES = 169320360

INTERVAL_NAME_RE = re.compile(r"^(.+)-(\d+)-(\d+)-([0-9a-f]{64})\.bin$")
LEGACY_INTERVAL_NAME_RE = re.compile(r"^(.+)-(\d+)-(\d+)\.bin$")


class Failure:
    def __init__(self, code, message):
        self.code = code
        self.message = message

    def line(self):
        return f"FAIL {self.code}: {self.message}"


def archive_of(source):
    """genius et genius-queue sont deux buckets d'une meme archive distante."""
    return "genius" if source.startswith("genius") else source


def entry(source, name, start, end, sha256=None, nbytes=None):
    if nbytes is None:
        nbytes = end - start + 1
    return {"source": source, "name": name, "start": start, "end": end,
            "sha256": sha256, "bytes": nbytes}


def parse_interval_name(name):
    m = INTERVAL_NAME_RE.match(name)
    if m:
        return m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
    m = LEGACY_INTERVAL_NAME_RE.match(name)
    if m:
        return m.group(1), int(m.group(2)), int(m.group(3)), None
    return None


def merged_union(intervals):
    """Union fusionnee d'intervalles inclusifs [start, end] tries."""
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def union_bytes(intervals):
    return sum(end - start + 1 for start, end in merged_union(intervals))


def find_overlaps(entries):
    """Recouvrements octets entre intervalles d'une meme archive, nommes."""
    by_archive = {}
    for e in entries:
        if e["start"] is None:
            continue
        by_archive.setdefault(archive_of(e["source"]), []).append(e)
    overlaps = []
    for archive, items in by_archive.items():
        ordered = sorted(items, key=lambda e: (e["start"], e["end"]))
        for prev, cur in zip(ordered, ordered[1:]):
            shared = min(prev["end"], cur["end"]) - cur["start"] + 1
            if shared > 0:
                overlaps.append((archive, prev, cur, shared))
    return overlaps


def find_duplicate_sha(entries):
    by_sha = {}
    for e in entries:
        if e.get("sha256"):
            by_sha.setdefault(e["sha256"], []).append(e["name"])
    return {sha: names for sha, names in by_sha.items() if len(names) > 1}


def check_snapshot(entries, label, zip_bytes=GENIUS_ZIP_BYTES):
    """Invariant d'un cache mesure du nouveau regime : disjonction, sha uniques,
    pas de zip entier, spans coherents. Retourne la liste de Failure."""
    failures = []
    for archive, prev, cur, shared in find_overlaps(entries):
        failures.append(Failure(
            "OVERLAP",
            f"[{label}] recouvrement de {shared} o entre {prev['name']} et "
            f"{cur['name']} (archive {archive})"))
    for sha, names in find_duplicate_sha(entries).items():
        failures.append(Failure(
            "DUPLICATE_SHA",
            f"[{label}] sha256 {sha} partage par {len(names)} fichiers: "
            f"{', '.join(sorted(names))}"))
    for e in entries:
        if e["name"] == GENIUS_ZIP_NAME or (
                e["start"] == 0 and e["end"] is not None
                and e["end"] - e["start"] + 1 == zip_bytes):
            failures.append(Failure(
                "WHOLE_ZIP",
                f"[{label}] {e['name']} est l'archive genius entiere "
                f"({e['bytes']} o), interdite dans le cache sans doublons"))
        parsed = parse_interval_name(e["name"]) if e["name"].endswith(".bin") else None
        if parsed and e["start"] is not None:
            _, p_start, p_end, p_sha = parsed
            if (p_start, p_end) != (e["start"], e["end"]) or (
                    p_sha and e.get("sha256") and p_sha != e["sha256"]):
                failures.append(Failure(
                    "NAME_MISMATCH",
                    f"[{label}] nom {e['name']} incoherent avec "
                    f"[{e['start']}, {e['end']}] sha={e.get('sha256')}"))
        if e["start"] is not None and e["bytes"] != e["end"] - e["start"] + 1:
            failures.append(Failure(
                "SPAN_MISMATCH",
                f"[{label}] {e['name']}: {e['bytes']} o de fichier pour un span "
                f"de {e['end'] - e['start'] + 1} o"))
    return failures


def check_total_reduced(before_total, after_total, label=""):
    if after_total >= before_total:
        return [Failure(
            "TOTAL_NOT_REDUCED",
            f"[{label}] total apres correction {after_total} o >= total avant "
            f"correction {before_total} o ({before_total / 1048576:.2f} Mio)")]
    return []


def missing_needed(needed, entries):
    """Intervalles necessaires absents de l'union du cache mesure (par archive)."""
    by_archive = {}
    for e in entries:
        if e["start"] is not None:
            by_archive.setdefault(archive_of(e["source"]), []).append((e["start"], e["end"]))
    unions = {a: merged_union(iv) for a, iv in by_archive.items()}
    missing = []
    for source, start, end, name in needed:
        archive = archive_of(source)
        if not any(a <= start and end <= b for a, b in unions.get(archive, [])):
            missing.append((source, start, end, name))
    return missing


def check_coverage(needed, entries, label):
    return [Failure(
        "MISSING_NEEDED",
        f"[{label}] intervalle necessaire absent de tout cache mesure du "
        f"nouveau regime: [{start}, {end}] source={source} membre={name}")
        for source, start, end, name in missing_needed(needed, entries)]


def load_json(path, failures):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        failures.append(Failure("REPORT_MISSING", f"rapport committe absent: {path.relative_to(REPO)}"))
    except (OSError, ValueError) as exc:
        failures.append(Failure("REPORT_UNREADABLE", f"{path.relative_to(REPO)}: {exc}"))
    return None


def entries_from_mesure_files(files):
    entries = []
    for f in files:
        iv = f.get("interval")
        if iv:
            entries.append(entry(
                f["name"].rsplit("-", 2)[0] if "-" in f["name"] else f["name"],
                f["name"], iv["start"], iv["end_inclusive"], f.get("sha256"), f["bytes"]))
        else:
            entries.append(entry(f.get("component", ""), f["name"], None, None,
                                 f.get("sha256"), f["bytes"]))
    return entries


def entries_from_rebuild_after(files):
    entries = []
    for f in files:
        parsed = parse_interval_name(f["name"])
        if parsed is None:
            entries.append(entry("", f["name"], None, None, f.get("sha256"), f["bytes"]))
        else:
            source, start, end, sha = parsed
            entries.append(entry(source, f["name"], start, end, sha or f.get("sha256"), f["bytes"]))
    return entries


def needed_intervals(mesure):
    needed = []
    parts = mesure["needed_for_selection"]
    for mem in parts["main"]["members"]:
        start = mem.get("offset", mem.get("header_offset"))
        needed.append(("main", start, start + mem["exact_span_bytes"] - 1, mem["name"]))
    for mem in parts["genius_midi_members"]["members"]:
        start = mem.get("header_offset", mem.get("offset"))
        needed.append(("genius", start, start + mem["exact_span_bytes"] - 1, mem["name"]))
    row = parts["genius_matches_jsonl"]["row"]
    start = row.get("header_offset", row.get("offset"))
    needed.append(("genius", start, start + row["exact_span_bytes"] - 1, row["name"]))
    return needed


def check_declared_after(rebuild, failures):
    """Le rapport rebuild ne doit pas laisser apparaitre de recouvrement ni de
    doublon dans le nouveau cache, et ses totaux declares doivent concorder."""
    after = rebuild.get("after", {})
    if after.get("whole_genius_zip_present"):
        failures.append(Failure("WHOLE_ZIP", "[rebuild] whole_genius_zip_present=true dans le nouveau cache"))
    if after.get("duplicate_sha256"):
        failures.append(Failure("DUPLICATE_SHA", f"[rebuild] doublons declares: {after['duplicate_sha256']}"))
    if after.get("name_or_sha_mismatches"):
        failures.append(Failure("NAME_MISMATCH", f"[rebuild] incoherences declarees: {after['name_or_sha_mismatches']}"))
    for source, info in (after.get("by_source") or {}).items():
        if info.get("overlaps"):
            failures.append(Failure("OVERLAP", f"[rebuild] recouvrements declares source={source}: {info['overlaps']}"))
        if info.get("union_equals_sum") is False:
            failures.append(Failure("OVERLAP", f"[rebuild] union != somme pour source={source} (recouvrement)"))
    if after.get("union_equals_sum_overall") is False:
        failures.append(Failure("OVERLAP", "[rebuild] union != somme globale dans le nouveau cache"))


def check_rejeu_md(after_total, failures):
    """Le rapport de rejeu committe doit publier le meme total apres correction
    et un recouvrement nul par source dans son tableau d'union."""
    try:
        text = REJEU_MD.read_text(encoding="utf-8")
    except OSError as exc:
        failures.append(Failure("REPORT_MISSING", f"{REJEU_MD.relative_to(REPO)}: {exc}"))
        return
    row_re = re.compile(
        r"^\|\s*(?:\*\*)?(main|genius-queue|genius \(membres retenus\)|Total)(?:\*\*)?\s*\|\s*"
        r"(?:\*\*)?(\d[\d\s]*)(?:\*\*)?\s*\|\s*(?:\*\*)?(\d[\d\s]*)(?:\*\*)?\s*\|\s*"
        r"(?:\*\*)?(\d[\d\s]*)(?:\*\*)?\s*\|\s*(?:\*\*)?(\d[\d\s]*)(?:\*\*)?\s*\|",
        re.MULTILINE)
    seen_total = None
    for m in row_re.finditer(text):
        source = m.group(1)
        somme, union, recouvrement = (int(m.group(i).replace(" ", "")) for i in (3, 4, 5))
        if recouvrement != 0 or somme != union:
            failures.append(Failure(
                "OVERLAP",
                f"[rejeu.md] source={source}: somme={somme} union={union} "
                f"recouvrement={recouvrement} affiches dans le tableau d'union"))
        if source == "Total":
            seen_total = somme
    if seen_total is None:
        failures.append(Failure("REPORT_PARSE", "[rejeu.md] ligne Total du tableau d'union introuvable"))
    elif seen_total != after_total:
        failures.append(Failure(
            "TOTAL_MISMATCH",
            f"[rejeu.md] total affiche {seen_total} o != total du nouveau cache {after_total} o"))
    if f"{GENIUS_ZIP_NAME}` : absent" not in text and "zip entier 0" not in text:
        failures.append(Failure("REPORT_PARSE", "[rejeu.md] absence du zip entier non atteste_fige"))


def synthetic_cases():
    """Contre-cas fabriques en memoire : le rouge doit echouer avec le motif
    nomme, le cas juste doit passer. Aucun fichier, aucun reseau."""
    results = []

    def run(label, entries, before, needed, expect_code):
        failures = check_snapshot(entries, label)
        failures += check_total_reduced(before, sum(e["bytes"] for e in entries), label)
        failures += check_coverage(needed, entries, label)
        codes = [f.code for f in failures]
        if expect_code is None:
            ok = not failures
            detail = "passe" if ok else f"echec inattendu: {[f.line() for f in failures]}"
        else:
            ok = expect_code in codes
            detail = f"motif {expect_code} {'present' if ok else 'ABSENT'} (codes={codes})"
        results.append((ok, label, detail))

    sha_a, sha_b, sha_c = "a" * 64, "b" * 64, "c" * 64
    needed_ok = [("main", 100, 199, "membre-main"), ("genius", 100, 199, "membre-genius")]
    juste = [
        entry("main", f"main-100-199-{sha_a}.bin", 100, 199, sha_a),
        entry("genius", f"genius-100-199-{sha_b}.bin", 100, 199, sha_b),
        entry("genius", f"genius-300-399-{sha_c}.bin", 300, 399, sha_c),
    ]
    run("synthetique-juste", juste, 10_000, needed_ok, None)

    recouvrant = [
        entry("main", f"main-100-199-{sha_a}.bin", 100, 199, sha_a),
        entry("main", f"main-150-249-{sha_b}.bin", 150, 249, sha_b),
        entry("genius", f"genius-100-199-{sha_c}.bin", 100, 199, sha_c),
    ]
    run("synthetique-recouvrement", recouvrant, 10_000, needed_ok, "OVERLAP")

    doublon = [
        entry("main", f"main-100-199-{sha_a}.bin", 100, 199, sha_a),
        entry("main", f"main-300-399-{sha_a}.bin", 300, 399, sha_a),
        entry("genius", f"genius-100-199-{sha_c}.bin", 100, 199, sha_c),
    ]
    run("synthetique-doublon-sha", doublon, 10_000, needed_ok, "DUPLICATE_SHA")

    zip_entier_nom = juste + [entry("genius", GENIUS_ZIP_NAME, None, None, "d" * 64, GENIUS_ZIP_BYTES)]
    run("synthetique-zip-entier-nomme", zip_entier_nom, 10**12, needed_ok, "WHOLE_ZIP")

    zip_entier_intervalle = juste + [
        entry("genius", f"genius-0-{GENIUS_ZIP_BYTES - 1}-{'e' * 64}.bin",
              0, GENIUS_ZIP_BYTES - 1, "e" * 64)]
    run("synthetique-zip-entier-intervalle", zip_entier_intervalle, 10**12, needed_ok, "WHOLE_ZIP")

    gros = [entry("main", f"main-0-9999-{sha_a}.bin", 0, 9999, sha_a),
            entry("genius", f"genius-100-199-{sha_b}.bin", 100, 199, sha_b)]
    run("synthetique-total-non-reduit", gros, 5_000,
        [("genius", 100, 199, "membre-genius")], "TOTAL_NOT_REDUCED")

    trou = [entry("main", f"main-500-599-{sha_a}.bin", 500, 599, sha_a),
            entry("genius", f"genius-100-199-{sha_b}.bin", 100, 199, sha_b)]
    run("synthetique-intervalle-manquant", trou, 10_000, needed_ok, "MISSING_NEEDED")

    return results


def main():
    failures = []
    mesure = load_json(MESURE_JSON, failures)
    rebuild = load_json(REBUILD_JSON, failures)
    if mesure is None or rebuild is None:
        for f in failures:
            print(f.line())
        print("RESULT FAIL")
        return 1

    # --- Avant correction (reference figee, mesure.json) ---
    before_total = mesure["cache"]["total_bytes"]
    zip_bytes = mesure.get("genius_zip_whole_vs_needed", {}).get("zip_bytes", GENIUS_ZIP_BYTES)
    if before_total != REFERENCE_BEFORE_BYTES:
        failures.append(Failure(
            "REFERENCE_MISMATCH",
            f"total avant correction mesure.json={before_total} o, reference figee "
            f"du chantier 55={REFERENCE_BEFORE_BYTES} o (165,28 Mio)"))
    before_rebuild = rebuild.get("before", {}).get("cache_before", {})
    if before_rebuild.get("total_bytes") not in (None, before_total):
        failures.append(Failure(
            "REPORT_INCONSISTENT",
            f"rebuild.before total={before_rebuild.get('total_bytes')} != mesure total={before_total}"))
    if zip_bytes != GENIUS_ZIP_BYTES:
        failures.append(Failure("REFERENCE_MISMATCH", f"zip genius mesure={zip_bytes} o, attendu {GENIUS_ZIP_BYTES} o"))

    # --- Apres correction (nouveau cache, rebuild.json) ---
    after = rebuild["after"]
    after_entries = entries_from_rebuild_after(after["files"])
    after_total = after["total_bytes"]
    failures += check_snapshot(after_entries, "rebuild.after", zip_bytes)
    check_declared_after(rebuild, failures)
    failures += check_total_reduced(before_total, after_total, "rebuild.after")
    if after_total != sum(e["bytes"] for e in after_entries) or len(after_entries) != after["file_count"]:
        failures.append(Failure(
            "TOTAL_MISMATCH",
            f"[rebuild.after] total declare {after_total} o / {after['file_count']} fichiers "
            f"!= somme mesuree {sum(e['bytes'] for e in after_entries)} o / {len(after_entries)}"))
    if after_total != EXPECTED_AFTER_BYTES or len(after_entries) != EXPECTED_AFTER_FILES:
        failures.append(Failure(
            "TOTAL_MISMATCH",
            f"[rebuild.after] total={after_total} o, fichiers={len(after_entries)}; "
            f"attendu fige du chantier 55: {EXPECTED_AFTER_BYTES} o en {EXPECTED_AFTER_FILES} intervalles"))
    total_span = sum(e["end"] - e["start"] + 1 for e in after_entries if e["start"] is not None)
    total_union = union_bytes([(e["start"], e["end"]) for e in after_entries
                                if e["start"] is not None and archive_of(e["source"]) == "main"]) + \
        union_bytes([(e["start"], e["end"]) for e in after_entries
                      if e["start"] is not None and archive_of(e["source"]) == "genius"])
    if total_span != total_union:
        failures.append(Failure("OVERLAP", f"[rebuild.after] somme des spans {total_span} != union {total_union}"))

    # --- Couverture des intervalles necessaires de la selection du lot ---
    needed = needed_intervals(mesure)
    failures += check_coverage(needed, after_entries, "rebuild.after")

    # --- Rapport de rejeu committe ---
    check_rejeu_md(after_total, failures)

    print(f"avant: {before_total} o ({before_total / 1048576:.2f} Mio, {mesure['cache']['file_count']} fichiers mesures)")
    print(f"apres: {after_total} o ({after_total / 1048576:.2f} Mio, {len(after_entries)} fichiers mesures), "
          f"ecart {after_total - before_total} o")
    print(f"intervalles necessaires du lot: {len(needed)} "
          f"(main={sum(1 for n in needed if n[0] == 'main')}, "
          f"genius={sum(1 for n in needed if n[0] == 'genius')}), "
          f"manquants dans le nouveau cache: {len(missing_needed(needed, after_entries))}")

    # --- Contre-cas synthetise obligatoire (memoire seule) ---
    synth_failures = 0
    for ok, label, detail in synthetic_cases():
        print(f"SYNTH {'OK' if ok else 'FAIL'} {label}: {detail}")
        if not ok:
            synth_failures += 1
            failures.append(Failure("SYNTHETIC", f"{label}: {detail}"))

    for f in failures:
        print(f.line())
    print(f"RESULT {'FAIL' if failures else 'PASS'} ({len(failures)} echec(s), "
          f"{synth_failures} cas synthetise(s) en defaut)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
