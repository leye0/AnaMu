"""Garde du lookup pop 54.6 : deux sens déterministes sur projections committées.

Vérifie, sans re-analyser aucun MIDI : construction de l'index trait-index v1
depuis les projections 54.5 (bloc additif pop, schéma inchangé, consommateurs
existants compatibles), sens (a) genre/année de classement/artiste avec
effectifs, médianes, lift et fractions avec dénominateur, sens (b) faisceau
de traits avec distances, refus nommés à faible effectif, citations
systématiques et limites. Sortie bornée sur stdout ; code retour explicite.
"""
import copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from anamu.pop_lookup import (  # noqa: E402
    CHART_YEAR_LABEL, MIN_GROUP_SONGS, build_pop_index,
    build_pop_index_from_data, lookup_by_artist, lookup_by_chart_year,
    lookup_by_genre, lookup_by_trait_bundle, lookup_group,
)
from anamu.trait_index import (  # noqa: E402
    INDEX_SCHEMA_VERSION, SearchRefused, TraitIndex, search,
)

FAILURES = []


def check(label, condition, detail=""):
    status = "OK" if condition else "ÉCHEC"
    print(f"[{status}] {label}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def check_citation(cit, label):
    check(f"{label}: titre+artiste",
          bool(cit.get("titre")) and bool(cit.get("artiste")), str(cit)[:200])
    check(f"{label}: sha256 MIDI", bool(cit.get("midi_sha256")), str(cit)[:200])
    ev = cit.get("preuve_billboard") or {}
    check(f"{label}: preuve Billboard datée",
          bool(ev.get("date")) and isinstance(ev.get("rank"), int), str(ev))
    check(f"{label}: année libellée année de classement",
          cit.get("chart_year_label") == CHART_YEAR_LABEL
          and cit.get("annee_de_classement") is not None)


def check_limits(resp, label):
    joined = " ".join(resp.get("limites") or [])
    check(f"{label}: limite genre source non vérifié",
          "genre source non vérifié" in joined.lower())
    check(f"{label}: limite vocal non validé", "vocal" in joined.lower())
    check(f"{label}: limite biais du lot", "biais du lot" in joined.lower())
    check(f"{label}: année de classement libellée",
          CHART_YEAR_LABEL in json.dumps(resp.get("query") or {}, ensure_ascii=False)
          or CHART_YEAR_LABEL in joined)


def main():
    proj_path = ROOT / "corpus/pop/lot100/projections.json"
    data = json.loads(proj_path.read_text(encoding="utf-8"))
    index = build_pop_index(proj_path)
    check("index v1 construit depuis les projections (99 pièces)",
          index.schema_version == INDEX_SCHEMA_VERSION and len(index.pieces) == 99,
          f"{index.schema_version} {len(index.pieces)}")
    check("refus 54.5 conservé nommé dans build_errors",
          any(e.get("error") == "timeout_enveloppe_60s" for e in index.build_errors))
    check("bloc pop additif présent, clés cœur intactes",
          all("pop" in p and "traits" in p and "report" in p for p in index.pieces)
          and all(p["pop"].get("midi_sha256") for p in index.pieces))
    check("année de classement portée par le bloc pop",
          all(p["pop"].get("chart_year_label") == CHART_YEAR_LABEL
              for p in index.pieces))
    fingerprint = index.fingerprint()
    check("index reconstruit déterministe (fingerprint identique)",
          build_pop_index(proj_path).fingerprint() == fingerprint)

    # Round-trip save/load + consommateur existant search.
    tmp_root = Path(os.environ.get(
        "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
    tmp = Path(sys.argv[1]) if len(sys.argv) > 1 else tmp_root / "r54_pop_lookup_guard_index.json"
    try:
        index.save(tmp)
        loaded = TraitIndex.load(tmp)
        check("save/load v1 préserve schéma, fingerprint et bloc pop",
              loaded.schema_version == INDEX_SCHEMA_VERSION
              and loaded.fingerprint() == fingerprint
              and all("pop" in p for p in loaded.pieces))
        intent = {"schema_version": "1.0", "style_frame": "sequence",
                  "form": "song", "instrumentation": ["piano"],
                  "duration": {"target_seconds": 120},
                  "tonality": {"tonic": "C", "mode": "major"},
                  "desired_motifs_traits": ["sequence"], "constraints": [],
                  "lockings": {}, "acceptance_criteria": ["garde 54.6"]}
        try:
            result = search(loaded, intent, limit=2)
            check("search existant fonctionne sur l'index pop",
                  result.get("status") == "ok")
        except SearchRefused as exc:
            check("search existant répond (refus nommé licite, pas de crash)",
                  "no_relevant_piece" in str(exc), str(exc)[:200])
    finally:
        tmp.unlink(missing_ok=True)

    # (a) Année de classement 2011 : effectifs, médianes, lift, fractions.
    resp = lookup_by_chart_year(index, 2011, limit=10)
    check("(a) année de classement 2011 répond",
          resp.get("status") == "ok"
          and resp["effectifs"]["n_chansons_groupe"] == 16
          and resp["effectifs"]["n_chansons_reste"] == 83
          and resp["effectifs"]["n_chansons_lot"] == 99,
          str(resp.get("effectifs")))
    row = resp["traits_surrepresentes"][0]
    for field in ("n_chansons_groupe_avec_trait", "n_chansons_groupe",
                  "fraction_groupe", "n_chansons_reste_avec_trait",
                  "n_chansons_reste", "fraction_reste", "lift",
                  "mediane_compte_par_chanson_avec_trait",
                  "mediane_span_ticks"):
        check(f"(a) ligne porte {field}", field in row, str(row)[:200])
    check("(a) fractions avec dénominateur cohérentes",
          row["fraction_groupe"] == f"{row['n_chansons_groupe_avec_trait']}/{row['n_chansons_groupe']}"
          and row["fraction_reste"] == f"{row['n_chansons_reste_avec_trait']}/{row['n_chansons_reste']}")
    if row["n_chansons_reste_avec_trait"]:
        expected = round((row["n_chansons_groupe_avec_trait"] / 16)
                         / (row["n_chansons_reste_avec_trait"] / 83), 6)
        check("(a) lift recalculé indépendamment", row["lift"] == expected,
              f"{row['lift']} != {expected}")
    lifts = [r["lift"] for r in resp["traits_surrepresentes"] if r["lift"] is not None]
    check("(a) tri lift décroissant publié respecté",
          lifts == sorted(lifts, reverse=True))
    check("(a) citations du groupe complètes (16)",
          len(resp["citations"]) == 16)
    check_citation(resp["citations"][0], "(a) citation groupe")
    check_limits(resp, "(a) année 2011")
    check("(a) aucun symbole pour-cent dans la réponse",
          "%" not in json.dumps(resp, ensure_ascii=False))
    check("(a) déterministe (seconde réponse identique)",
          lookup_by_chart_year(index, 2011, limit=10) == resp)

    # (a) Genre source pop : groupe = lot entier, aucun lift inventé.
    resp_pop = lookup_by_genre(index, "pop")
    check("(a) genre pop: ok_sans_lift, reste 0, lift nul motivé",
          resp_pop.get("status") == "ok_sans_lift"
          and resp_pop["effectifs"]["n_chansons_groupe"] == 99
          and all(r["lift"] is None
                  and r["lift_refusal"] == "reste_du_lot_insuffisant_ou_vide"
                  for r in resp_pop["traits_surrepresentes"]))
    # (a) Faibles effectifs : refus nommés sans lift.
    for label, refused in (
        ("genre rock (1 chanson)", lookup_by_genre(index, "rock")),
        ("année 2018 (4 chansons)", lookup_by_chart_year(index, 2018)),
        ("artiste Bruno Mars (4 chansons)", lookup_by_artist(index, "Bruno Mars")),
        ("artiste absent", lookup_by_artist(index, "Artiste Inexistant XYZ")),
        ("genre absent", lookup_by_genre(index, "genre_inexistant_xyz")),
        ("année absente", lookup_by_chart_year(index, 1990)),
    ):
        check(f"(a) refus nommé — {label}",
              refused.get("status") == "refus"
              and bool(refused.get("refusal_code"))
              and "traits_surrepresentes" not in refused
              and "effectifs" in refused, str(refused)[:200])
    check(f"(a) seuil publié = {MIN_GROUP_SONGS}",
          lookup_by_genre(index, "rock")["seuil"]["min_group_songs"] == MIN_GROUP_SONGS)
    resp_range = lookup_by_chart_year(index, chart_year_min=2018, chart_year_max=2019)
    check("(a) plage 2018-2019 répond (11 chansons)",
          resp_range.get("status") == "ok"
          and resp_range["effectifs"]["n_chansons_groupe"] == 11)
    resp_artist = lookup_by_artist(index, "Taylor Swift")
    check("(a) artiste Taylor Swift présent répond avec citations",
          resp_artist.get("status") == "ok"
          and len(resp_artist["citations"]) == resp_artist["effectifs"]["n_chansons_groupe"] >= MIN_GROUP_SONGS)
    check_limits(resp_artist, "(a) artiste")
    resp_inf = lookup_group(index, sous_genre_infere="pop_rock_invente_xyz")
    check("(a) sous-genre inféré absent: refus nommé, rien d'inventé",
          resp_inf.get("status") == "refus"
          and resp_inf.get("refusal_code") == "sous_genre_infere_non_disponible")

    # (b) Faisceau de traits : distances, effectifs, limites, citations.
    bundle = lookup_by_trait_bundle(
        index, ["declared_timing", "source_partition_recurrence"], limit=5)
    check("(b) faisceau répond", bundle.get("status") == "ok")
    check("(b) effectifs publiés",
          bundle["effectifs"]["n_chansons_lot"] == 99
          and bundle["effectifs"]["n_chansons_avec_au_moins_un_trait"] >= 1)
    first = bundle["chansons"][0]
    check("(b) distance déterministe expliquée",
          first["distance"] == round(
              1 - first["matched_count"] / first["requested_count"], 6)
          and first["matched_traits"] and "distance" in bundle["methodologie"])
    dists = [c["distance"] for c in bundle["chansons"]]
    check("(b) tri distance croissante", dists == sorted(dists))
    check_citation(first["citation"], "(b) chanson en tête")
    check("(b) artistes/genres proches publiés avec effectifs",
          bool(bundle["artistes_proches"]) and bool(bundle["genres_proches"])
          and all("n_chansons" in a for a in bundle["artistes_proches"])
          and all(g.get("genre_source_non_verifie") for g in bundle["genres_proches"]))
    check_citation(bundle["artistes_proches"][0]["citations"][0],
                   "(b) citation artiste proche")
    check_limits(bundle, "(b) faisceau")
    check("(b) aucun symbole pour-cent dans la réponse",
          "%" not in json.dumps(bundle, ensure_ascii=False))
    check("(b) déterministe (seconde réponse identique)",
          lookup_by_trait_bundle(index, ["declared_timing",
                                         "source_partition_recurrence"],
                                 limit=5) == bundle)
    for label, refused in (
        ("faisceau vide", lookup_by_trait_bundle(index, [])),
        ("aucune concordance", lookup_by_trait_bundle(index, ["trait_inexistant_xyz"])),
    ):
        check(f"(b) refus nommé — {label}",
              refused.get("status") == "refus" and bool(refused.get("refusal_code")))

    # Vocal + sous-genre inféré : cas synthétiques sur projections copiées.
    synth = copy.deepcopy(data)
    for proj in synth["projections"][:6]:
        proj["traits_summary"]["facettes_par_kind_detecteur"].append({
            "kind": "vocal_only_kind", "detector": "synthetic_detector",
            "concept_ids": ["voice.synthetic"], "count": 3,
            "claim_levels": ["encoded_event_observation"],
            "scope_kind_counts": {"span": 3}, "span_ticks_median": 10.0,
            "start_ticks_median": 0.0, "duration_quarters_median": 1.0,
            "vocal_dependent": True, "limits": ["synthetic"]})
    synth_index = build_pop_index_from_data(synth)
    refused_vocal = lookup_by_trait_bundle(synth_index, ["vocal_only_kind"])
    check("vocal_dependent exclu du lookup principal (refus nommé)",
          refused_vocal.get("status") == "refus"
          and refused_vocal.get("refusal_code")
          == "faisceau_vocal_uniquement_exclus")
    included_vocal = lookup_by_trait_bundle(
        synth_index, ["vocal_only_kind"], include_vocal_dependent=True)
    check("vocal_dependent inclus seulement sur demande explicite",
          included_vocal.get("status") == "ok"
          and "vocal" in " ".join(included_vocal["limites"]).lower())
    synth2 = copy.deepcopy(data)
    for proj in synth2["projections"][:6]:
        proj["catalogue"]["sous_genres_inferes"] = [{
            "valeur": "dance_pop_infere", "methode": "synthetic garde 54.6",
            "incertitude": "élevée, test de contrat seulement"}]
    synth2_index = build_pop_index_from_data(synth2)
    resp_synth2 = lookup_group(synth2_index, sous_genre_infere="dance_pop_infere")
    check("sous-genre inféré publié comme inféré quand la projection le porte",
          resp_synth2.get("status") == "ok"
          and resp_synth2["query"].get("genre_statut") == "infere")

    print(f"garde r54_pop_lookup: {len(FAILURES)} échec(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
