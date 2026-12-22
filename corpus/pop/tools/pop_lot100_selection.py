#!/usr/bin/env python3
"""Publish the deterministic 100-song lot selection from the committed catalogue.

Reads only corpus/pop/manifest.json and corpus/pop/entries/*.json.gz
(sha-verified against the manifest). No private data, no musical run.

Filters, applied sequentially (each catalog entry gets its first failing
reason; standalone failing counts are also published):
  1. priority == "song_top5"
  2. "pop" in lyrics_source_genre_tags (source tag, exact string "pop")
  3. midi_inventory.sounding_channel_count >= 3
  4. sha256 of files."score.mid" present in the catalogue entry

Eligible entries are ordered by:
  first_observed_hot100_date (ISO date, ascending; nulls last),
  normalized artist (NFKD, diacritic/case/punctuation folded),
  normalized title (same folding), catalogue id.
The first 100 are retained; the rest are excluded as "beyond_cut".

Usage:
  python3 corpus/pop/tools/pop_lot100_selection.py           # regenerate
  python3 corpus/pop/tools/pop_lot100_selection.py --check   # verify only
"""
import argparse
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "lot100"
SELECTION_JSON = OUT_DIR / "selection.json"
SELECTION_MD = OUT_DIR / "selection.md"
LOT_SIZE = 100

FILTER_STEPS = [
    ("priority_song_top5", "priority != 'song_top5'"),
    ("genre_tag_pop_in_lyrics_source", "'pop' absent from lyrics_source_genre_tags"),
    ("sounding_channel_count_gte_3", "midi_inventory.sounding_channel_count < 3 or missing"),
    ("midi_sha256_present", "files.score.mid.sha256 missing"),
]


def normalize(text):
    """NFKD, strip combining marks, casefold, punctuation -> space, collapse."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    folded = re.sub(r"[^0-9a-z]+", " ", stripped.casefold())
    return " ".join(folded.split())


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def load_catalogue():
    manifest_path = ROOT / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    entries = []
    for shard in manifest["entry_shards"]:
        rel = PurePosixPath(shard["path"])
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"Invalid shard path: {shard['path']}")
        data = (ROOT / rel).read_bytes()
        if sha256_hex(data) != shard["sha256"]:
            raise ValueError(f"Entry shard checksum mismatch: {shard['path']}")
        shard_entries = json.loads(gzip.decompress(data))
        if len(shard_entries) != shard["entries"]:
            raise ValueError(f"Entry count mismatch in shard: {shard['path']}")
        entries.extend(shard_entries)
    if len(entries) != manifest["summary"]["distinct_song_identities_acquired"]:
        raise ValueError("Catalogue entry count mismatch vs manifest summary")
    return manifest, sha256_hex(manifest_bytes), entries


def first_failing_step(entry):
    if entry.get("priority") != "song_top5":
        return "priority_song_top5"
    if "pop" not in (entry.get("lyrics_source_genre_tags") or []):
        return "genre_tag_pop_in_lyrics_source"
    count = (entry.get("midi_inventory") or {}).get("sounding_channel_count")
    if not isinstance(count, int) or count < 3:
        return "sounding_channel_count_gte_3"
    if not ((entry.get("files") or {}).get("score.mid") or {}).get("sha256"):
        return "midi_sha256_present"
    return None


def order_key(entry):
    date = entry.get("first_observed_hot100_date") or ""
    return (date == "", date, normalize(entry.get("artist")),
            normalize(entry.get("title")), entry.get("id") or "")


def published_song(entry, rank):
    first_date = entry.get("first_observed_hot100_date")
    chart = entry.get("song_chart_evidence") or {}
    return {
        "rank_in_lot": rank,
        "catalogue_id": entry.get("id"),
        "title": entry.get("title"),
        "artist": entry.get("artist"),
        "priority": entry.get("priority"),
        "midi_sha256": ((entry.get("files") or {}).get("score.mid") or {}).get("sha256"),
        "midi_bytes": ((entry.get("files") or {}).get("score.mid") or {}).get("bytes"),
        "billboard_evidence": {
            "date": chart.get("date"),
            "rank": chart.get("rank"),
            "artist": chart.get("artist"),
            "title": chart.get("title"),
        },
        "first_observed_hot100_date": first_date,
        "chart_year_label": "année de classement / première observation Hot 100",
        "chart_year": int(first_date[:4]) if first_date else None,
        "lyrics_source_genre_tags": list(entry.get("lyrics_source_genre_tags") or []),
        "pop_genre_independently_verified": bool(
            entry.get("pop_genre_independently_verified")),
        "release_date_independently_verified": bool(
            entry.get("release_date_independently_verified")),
        "release_years_declared_by_lyrics_source": list(
            entry.get("release_years_declared_by_lyrics_source") or []),
        "genre_triage": (entry.get("quality") or {}).get("genre_triage"),
        "sounding_channel_count": (entry.get("midi_inventory") or {}).get(
            "sounding_channel_count"),
    }


def build_selection(manifest, manifest_sha256, entries):
    step_reasons = dict(FILTER_STEPS)
    funnel = []
    remaining = entries
    for name, reason in FILTER_STEPS:
        kept = []
        rejected = 0
        for entry in remaining:
            # Sequential funnel: re-evaluate this step only on survivors of
            # the previous steps.
            if name == "priority_song_top5":
                ok = entry.get("priority") == "song_top5"
            elif name == "genre_tag_pop_in_lyrics_source":
                ok = "pop" in (entry.get("lyrics_source_genre_tags") or [])
            elif name == "sounding_channel_count_gte_3":
                count = (entry.get("midi_inventory") or {}).get("sounding_channel_count")
                ok = isinstance(count, int) and count >= 3
            else:
                ok = bool(((entry.get("files") or {}).get("score.mid") or {}).get("sha256"))
            if ok:
                kept.append(entry)
            else:
                rejected += 1
        funnel.append({
            "step": name,
            "criterion": reason,
            "input_count": len(remaining),
            "retained_count": len(kept),
            "rejected_at_this_step": rejected,
        })
        remaining = kept

    eligible = sorted(remaining, key=order_key)
    retained = eligible[:LOT_SIZE]
    songs = [published_song(entry, i + 1) for i, entry in enumerate(retained)]

    exclusions_sequential = Counter()
    for entry in entries:
        failing = first_failing_step(entry)
        if failing is not None:
            exclusions_sequential[failing] += 1
    exclusions_sequential["beyond_cut_rank_gt_100"] = len(eligible) - len(retained)

    standalone = {}
    standalone["priority_song_top5"] = sum(
        1 for e in entries if e.get("priority") != "song_top5")
    standalone["genre_tag_pop_in_lyrics_source"] = sum(
        1 for e in entries
        if "pop" not in (e.get("lyrics_source_genre_tags") or []))
    standalone["sounding_channel_count_gte_3"] = sum(
        1 for e in entries
        if not isinstance((e.get("midi_inventory") or {}).get("sounding_channel_count"), int)
        or (e.get("midi_inventory") or {}).get("sounding_channel_count") < 3)
    standalone["midi_sha256_present"] = sum(
        1 for e in entries
        if not ((e.get("files") or {}).get("score.mid") or {}).get("sha256"))

    excluded_eligible = [
        {
            "rank_in_full_eligible_order": LOT_SIZE + i + 1,
            "catalogue_id": e.get("id"),
            "title": e.get("title"),
            "artist": e.get("artist"),
            "first_observed_hot100_date": e.get("first_observed_hot100_date"),
            "midi_sha256": ((e.get("files") or {}).get("score.mid") or {}).get("sha256"),
            "reason": "eligible_but_beyond_the_100_cut",
        }
        for i, e in enumerate(eligible[LOT_SIZE:])
    ]

    years = [s["chart_year"] for s in songs if s["chart_year"] is not None]
    return {
        "schema": "anamu-pop-lot100-selection/v1",
        "source_catalogue": {
            "manifest_path": "corpus/pop/manifest.json",
            "manifest_sha256": manifest_sha256,
            "manifest_bytes": len((ROOT / "manifest.json").read_bytes()),
            "entry_shards": len(manifest["entry_shards"]),
            "catalogue_entries": len(entries),
            "chart_evidence_quality": manifest["selection"].get("chart_evidence_quality"),
        },
        "filters": {
            "ordered_steps": [
                {"step": name, "criterion": reason} for name, reason in FILTER_STEPS
            ],
            "genre_rule": "'pop' in lyrics_source_genre_tags (exact source tag)",
            "channel_rule": "midi_inventory.sounding_channel_count >= 3",
            "sha_rule": "files.score.mid.sha256 present in the catalogue entry",
        },
        "ordering": {
            "rule": ("first_observed_hot100_date ascending (ISO date, "
                     "nulls last), normalized artist, normalized title, "
                     "catalogue id"),
            "normalization": ("NFKD decomposition, combining marks stripped, "
                              "casefold, non [0-9a-z] runs folded to one "
                              "space, outer spaces trimmed"),
            "take": f"first {LOT_SIZE} eligible entries",
        },
        "funnel": funnel,
        "exclusions_sequential_first_reason": {
            name: exclusions_sequential.get(name, 0)
            for name, _ in FILTER_STEPS
        } | {"beyond_cut_rank_gt_100": exclusions_sequential["beyond_cut_rank_gt_100"]},
        "exclusions_standalone_each_filter": standalone,
        "eligible_before_cut": len(eligible),
        "retained_count": len(retained),
        "shortfall_below_100": max(0, LOT_SIZE - len(retained)),
        "cutoff": (
            {
                "last_retained": {
                    "catalogue_id": retained[-1].get("id"),
                    "first_observed_hot100_date": retained[-1].get(
                        "first_observed_hot100_date"),
                },
                "first_excluded": (
                    {
                        "catalogue_id": eligible[LOT_SIZE].get("id"),
                        "first_observed_hot100_date": eligible[LOT_SIZE].get(
                            "first_observed_hot100_date"),
                    } if len(eligible) > LOT_SIZE else None
                ),
            } if retained else None
        ),
        "chart_year_span_retained": (
            {"min": min(years), "max": max(years)} if years else None
        ),
        "honesty": {
            "genre": ("lyrics_source_genre_tags are source tags published "
                      "as-is; pop_genre_independently_verified is carried "
                      "per song (false throughout when the catalogue says so)"),
            "year_label": "année de classement / première observation Hot 100",
            "year_is_not_release_year": True,
            "release_years_declared_by_lyrics_source_carried_separately": True,
            "chart_evidence": ("song_chart_evidence comes from the manifest's "
                               "third-party mirror (see chart_evidence_quality)"),
        },
        "selection_bias": (
            "This lot is the most-charted (song_top5), best-tagged "
            "('pop' in the lyrics source tags) and best-transcribed "
            "(>=3 sounding channels, MIDI sha256 present, earliest first "
            "Hot 100 observations) slice of the committed corpus. It is "
            "not a representative sample of the corpus, of the Hot 100, "
            "or of pop music; every downstream chantier-54 deliverable "
            "must carry this bias."
        ),
        "selection_bias_fr": (
            "Biais de sélection : tranche la plus chartée (song_top5), "
            "la mieux étiquetée ('pop' dans les étiquettes de la source "
            "de paroles) et la mieux transcrite (>=3 canaux sonores, "
            "sha256 MIDI présent, premières observations Hot 100 les "
            "plus anciennes) du corpus committé. Ni échantillon "
            "représentatif du corpus, ni du Hot 100, ni de la pop ; à "
            "porter dans chaque livrable ultérieur du chantier."
        ),
        "excluded_eligible_beyond_cut": excluded_eligible,
        "songs": songs,
    }


def render_markdown(sel):
    src = sel["source_catalogue"]
    lines = []
    lines.append("# Lot 100 pop Billboard — sélection publiée (chantier 54)")
    lines.append("")
    lines.append("Sélection déterministe et rejouable depuis le seul catalogue "
                 "committé (`manifest.json` + `entries/*.json.gz`, sha256 des "
                 "shards vérifiés contre le manifeste). Aucune donnée privée, "
                 "aucun run musical. Générée par "
                 "`corpus/pop/tools/pop_lot100_selection.py` ; régénérer avec "
                 "`python3 corpus/pop/tools/pop_lot100_selection.py`, vérifier "
                 "avec `--check`.")
    lines.append("")
    lines.append("## Source")
    lines.append("")
    lines.append(f"- Manifeste : `corpus/pop/manifest.json`, sha256 "
                 f"`{src['manifest_sha256']}` ({src['manifest_bytes']} octets), "
                 f"{src['entry_shards']} shards d'entrées, "
                 f"{src['catalogue_entries']} entrées catalogue.")
    lines.append(f"- Qualité de la preuve Billboard (manifeste) : "
                 f"`{src['chart_evidence_quality']}`.")
    lines.append("")
    lines.append("## Filtres (séquentiels) et entonnoir")
    lines.append("")
    lines.append("| Étape | Critère | En entrée | Retenues | Rejetées à cette étape |")
    lines.append("|---|---|---:|---:|---:|")
    for row in sel["funnel"]:
        lines.append(f"| `{row['step']}` | {row['criterion']} | "
                     f"{row['input_count']} | {row['retained_count']} | "
                     f"{row['rejected_at_this_step']} |")
    lines.append("")
    lines.append("Ordre de prise (stable) : première observation Hot 100 "
                 "croissante (`first_observed_hot100_date`, NULL en dernier), "
                 "artiste normalisé (NFKD, diacritiques/casse/ponctuation "
                 "repliés), titre normalisé, id catalogue. Prise des "
                 f"{sel['retained_count']} premières ; éligibles avant coupe : "
                 f"**{sel['eligible_before_cut']}**"
                 + (f" — écart sous 100 : {sel['shortfall_below_100']} "
                    "(aucun assouplissement silencieux des critères)"
                    if sel["shortfall_below_100"] else "")
                 + ".")
    cutoff = sel["cutoff"]
    if cutoff and cutoff["last_retained"] and cutoff["first_excluded"]:
        lines.append("")
        lines.append(f"Coupe : dernière retenue `{cutoff['last_retained']['catalogue_id']}` "
                     f"({cutoff['last_retained']['first_observed_hot100_date']}) ; "
                     f"première exclue au-delà de la coupe "
                     f"`{cutoff['first_excluded']['catalogue_id']}` "
                     f"({cutoff['first_excluded']['first_observed_hot100_date']}).")
    lines.append("")
    lines.append("## Motifs d'exclusion (premier motif séquentiel ; effectifs autonomes par filtre)")
    lines.append("")
    lines.append("| Motif | Nombre |")
    lines.append("|---|---:|")
    for name, count in sel["exclusions_sequential_first_reason"].items():
        lines.append(f"| `{name}` | {count} |")
    lines.append("")
    lines.append("Effectifs autonomes (chaque filtre pris isolément sur les "
                 f"{src['catalogue_entries']} entrées) :")
    lines.append("")
    lines.append("| Filtre | Échouent ce filtre seul |")
    lines.append("|---|---:|")
    for name, count in sel["exclusions_standalone_each_filter"].items():
        lines.append(f"| `{name}` | {count} |")
    lines.append("")
    lines.append("**Biais de sélection (à porter dans chaque livrable ultérieur "
                 "du chantier)** : ce lot est la tranche la plus chartée "
                 "(top 5 Billboard), la mieux étiquetée (`pop` dans les "
                 "étiquettes de la source de paroles) et la mieux transcrite "
                 "(≥ 3 canaux sonores, sha256 MIDI présent, premières "
                 "observations Hot 100 les plus anciennes après les filtres) "
                 "du corpus committé. Ce n'est ni un échantillon représentatif "
                 "du corpus, ni du Hot 100, ni de la pop.")
    lines.append("")
    span = sel["chart_year_span_retained"]
    if span:
        lines.append(f"Années de classement / première observation Hot 100 "
                     f"des retenues : {span['min']}–{span['max']}.")
        lines.append("")
    lines.append("## Honnêtetés")
    lines.append("")
    lines.append("- Genre : étiquettes source telles quelles "
                 "(`lyrics_source_genre_tags`), statut "
                 "`pop_genre_independently_verified` porté par chanson ; "
                 "aucun genre promu.")
    lines.append("- Année libellée « année de classement / première "
                 "observation Hot 100 » ; ce n'est jamais une année de sortie. "
                 "Les années déclarées par la source de paroles "
                 "(`release_years_declared_by_lyrics_source`) sont portées "
                 "séparément, non vérifiées de façon indépendante.")
    lines.append("- Preuve Billboard : `song_chart_evidence` du catalogue "
                 "(date/rang, miroir tiers — voir qualité ci-dessus).")
    lines.append("")
    lines.append(f"## Les {sel['retained_count']} identités retenues")
    lines.append("")
    lines.append("| Rang | Id catalogue | Titre | Artiste | sha256 MIDI | Preuve Billboard (date / rang) | Année de classement / première observation Hot 100 | Genre source |")
    lines.append("|---:|---|---|---|---|---|---|---|")
    for song in sel["songs"]:
        ev = song["billboard_evidence"]
        lines.append(
            f"| {song['rank_in_lot']} | `{song['catalogue_id']}` | "
            f"{song['title']} | {song['artist']} | `{song['midi_sha256']}` | "
            f"{ev['date']} / {ev['rank']} | {song['chart_year']} "
            f"({song['first_observed_hot100_date']}) | "
            f"{', '.join(song['lyrics_source_genre_tags'])} |")
    lines.append("")
    lines.append("## Éligibles au-delà de la coupe")
    lines.append("")
    if sel["excluded_eligible_beyond_cut"]:
        lines.append("| Rang complet | Id catalogue | Titre | Artiste | Première observation Hot 100 | sha256 MIDI | Motif |")
        lines.append("|---:|---|---|---|---|---|---|")
        for ex in sel["excluded_eligible_beyond_cut"]:
            lines.append(
                f"| {ex['rank_in_full_eligible_order']} | "
                f"`{ex['catalogue_id']}` | {ex['title']} | {ex['artist']} | "
                f"{ex['first_observed_hot100_date']} | `{ex['midi_sha256']}` | "
                f"{ex['reason']} |")
    else:
        lines.append("Aucune.")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify regeneration matches published files")
    args = parser.parse_args()

    manifest, manifest_sha256, entries = load_catalogue()
    selection = build_selection(manifest, manifest_sha256, entries)
    json_text = json.dumps(selection, ensure_ascii=False, indent=2) + "\n"
    md_text = render_markdown(selection)

    if args.check:
        problems = []
        for path, expected in ((SELECTION_JSON, json_text),
                               (SELECTION_MD, md_text)):
            if not path.exists():
                problems.append(f"missing: {path}")
            elif path.read_text(encoding="utf-8") != expected:
                problems.append(f"stale (regeneration differs): {path}")
        if problems:
            for problem in problems:
                print(problem, file=sys.stderr)
            return 1
        print(f"OK: {SELECTION_JSON} and {SELECTION_MD} match a fresh "
              f"deterministic regeneration from the committed catalogue "
              f"({selection['retained_count']} retained of "
              f"{selection['eligible_before_cut']} eligible).")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SELECTION_JSON.write_text(json_text, encoding="utf-8")
    SELECTION_MD.write_text(md_text, encoding="utf-8")
    print(f"Wrote {SELECTION_JSON} and {SELECTION_MD}: "
          f"{selection['retained_count']} retained of "
          f"{selection['eligible_before_cut']} eligible.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
