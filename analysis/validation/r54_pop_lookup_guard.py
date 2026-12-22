"""Garde du lookup pop 54.6 : deux sens déterministes sur projections committées.

Vérifie, sans re-analyser aucun MIDI : construction de l'index trait-index v1
depuis les projections 54.5 (bloc additif pop, schéma inchangé, consommateurs
existants compatibles), sens (a) genre/année de classement/artiste avec
effectifs, médianes, lift et fractions avec dénominateur, sens (b) faisceau
de traits avec distances, refus nommés à faible effectif, citations
systématiques et limites. Sortie bornée sur stdout ; code retour explicite.

r59 (fiabilité des effectifs) : les empreintes canoniques du rejeu r54 sont
supersédées par les nouveaux seuils — section « rejeu 54 » documente le
superseded au lieu de réécrire le rejeu en silence. Invariants r59 vérifiés
ici : aucune ligne principale sous MIN_PRINCIPAL_FACET_SONGS chansons du
groupe, bloc effectif_unitaire séparé sans lift, seuils publiés dans chaque
réponse, aucun lift sous les seuils, cas Taylor Swift / lift 11,375 rejoué
(facette k=1 hors lignes principales).
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from anamu.pop_lookup import (  # noqa: E402
    CHART_YEAR_LABEL, MIN_GROUP_SONGS, MIN_PRINCIPAL_FACET_SONGS,
    MIN_REST_FACET_SONGS_FOR_LIFT, MIN_REST_SONGS_FOR_LIFT, build_pop_index,
    build_pop_index_from_data, lookup_by_artist, lookup_by_chart_year,
    lookup_by_genre, lookup_by_trait_bundle, lookup_group,
)
from anamu.trait_index import (  # noqa: E402
    INDEX_SCHEMA_VERSION, SearchRefused, TraitIndex, search,
)

FAILURES = []

LOT_DIR = "corpus/pop/lot100"
# Liste blanche du lot committé : les deux fichiers v2 (chantier 56, déjà
# intégrés) sont admis explicitement ; tout MIDI, parole ou rapport complet
# reste interdit (voir FORBIDDEN_BASENAMES et le contrôle de liste blanche).
LOT_WHITELIST = {
    f"{LOT_DIR}/selection.json", f"{LOT_DIR}/selection.md",
    f"{LOT_DIR}/mesure.json", f"{LOT_DIR}/mesure.md",
    f"{LOT_DIR}/projections.json", f"{LOT_DIR}/projections-v2.json",
    f"{LOT_DIR}/enveloppe.md", f"{LOT_DIR}/lookup.md", f"{LOT_DIR}/rejeu.md",
    f"{LOT_DIR}/comparaison-v1-v2.md",
}
FORBIDDEN_BASENAMES = {"score.mid", "lyrics.txt", "lyrics-timed.tsv"}


def lot_forbidden(paths):
    """Chemins du dossier du lot hors liste blanche (contrôle borné au lot)."""
    bad = []
    for raw in paths or []:
        p = str(raw).replace("\\", "/").lstrip("./")
        if not p.startswith(LOT_DIR + "/"):
            continue
        if Path(p).name in FORBIDDEN_BASENAMES or p not in LOT_WHITELIST:
            bad.append(p)
    return bad


def collect_citations(resp):
    cits = []
    if isinstance(resp.get("citations"), list):
        cits.extend(resp["citations"])
    for song in resp.get("chansons") or []:
        if isinstance(song, dict) and isinstance(song.get("citation"), dict):
            cits.append(song["citation"])
    for agg in (resp.get("artistes_proches") or []) + (resp.get("genres_proches") or []):
        if isinstance(agg, dict):
            cits.extend(agg.get("citations") or [])
    return cits


def validate_answer(resp):
    """Violations structurelles d'une réponse : effectif, citation, limite."""
    violations = []
    if not isinstance(resp, dict):
        return ["reponse_non_dict"]
    eff = resp.get("effectifs")
    if not isinstance(eff, dict) or not eff.get("n_chansons_lot"):
        violations.append("effectif_manquant")
    cits = collect_citations(resp)
    if not cits:
        violations.append("citation_manquante")
    for cit in cits:
        ev = cit.get("preuve_billboard") or cit.get("billboard_evidence") or {}
        if not (cit.get("titre") and cit.get("artiste") and cit.get("midi_sha256")
                and ev.get("date") and isinstance(ev.get("rank"), int)):
            violations.append("citation_incomplete")
            break
    joined = " ".join(resp.get("limites") or []).lower()
    if "genre source non vérifié" not in joined:
        violations.append("limite_manquante:genre_source_non_verifie")
    if "vocal" not in joined:
        violations.append("limite_manquante:vocal_non_valide")
    if "biais du lot" not in joined:
        violations.append("limite_manquante:biais_du_lot")
    if CHART_YEAR_LABEL not in json.dumps(resp.get("query") or {}, ensure_ascii=False) \
            and CHART_YEAR_LABEL not in joined:
        violations.append("limite_manquante:annee_de_classement")
    seen = []
    for v in violations:
        if v not in seen:
            seen.append(v)
    return seen


def check_seuil(resp, label):
    """r59 : chaque réponse publie les seuils en vigueur (constantes)."""
    seuil = resp.get("seuil") if isinstance(resp.get("seuil"), dict) else {}
    check(f"{label}: seuils publiés = constantes du module (r59)",
          seuil.get("min_group_songs") == MIN_GROUP_SONGS
          and seuil.get("min_rest_songs_for_lift") == MIN_REST_SONGS_FOR_LIFT
          and seuil.get("min_principal_facet_songs")
          == MIN_PRINCIPAL_FACET_SONGS
          and seuil.get("min_rest_facet_songs_for_lift")
          == MIN_REST_FACET_SONGS_FOR_LIFT
          and bool(seuil.get("regle")), str(seuil)[:200])


def check_effectifs_lignes(resp, label):
    """r59 : k/N groupe+reste par ligne, aucun lift sous les seuils."""
    for row in resp.get("traits_surrepresentes") or []:
        if not (row.get("fraction_groupe")
                == f"{row.get('n_chansons_groupe_avec_trait')}/"
                   f"{row.get('n_chansons_groupe')}"
                and row.get("fraction_reste")
                == f"{row.get('n_chansons_reste_avec_trait')}/"
                   f"{row.get('n_chansons_reste')}" if resp.get("effectifs", {})
                .get("n_chansons_reste") else True):
            check(f"{label}: fractions k/N cohérentes", False, str(row)[:200])
            return
        if row.get("n_chansons_groupe_avec_trait", 0) < MIN_PRINCIPAL_FACET_SONGS:
            check(f"{label}: ligne principale k>="
                  f"{MIN_PRINCIPAL_FACET_SONGS}", False, str(row)[:200])
            return
        if row.get("lift") is not None and (
                row.get("n_chansons_reste_avec_trait", 0)
                < MIN_REST_FACET_SONGS_FOR_LIFT
                or resp.get("effectifs", {}).get("n_chansons_reste", 0)
                < MIN_REST_SONGS_FOR_LIFT):
            check(f"{label}: aucun lift sous les seuils", False, str(row)[:200])
            return
    check(f"{label}: lignes principales k>=seuil, k/N publiés, "
          f"aucun lift sous les seuils", True)
    eu = resp.get("effectif_unitaire")
    check(f"{label}: bloc effectif_unitaire séparé, descriptif non "
          f"caractéristique, sans lift",
          isinstance(eu, dict) and isinstance(eu.get("lignes"), list)
          and eu.get("n_lignes") == len(eu.get("lignes") or [])
          and "non caractéristique" in str(eu.get("description") or "")
          and all(r.get("lift") is None
                  and r.get("n_chansons_groupe_avec_trait", 99)
                  < MIN_PRINCIPAL_FACET_SONGS
                  and "effectif_unitaire" in str(
                      r.get("fiabilite_facet_groupe") or "")
                  for r in eu.get("lignes") or []),
          str(eu)[:300])


def canonical_hash(resp):
    blob = json.dumps(resp, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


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
    check_seuil(resp, "(a) année 2011")
    check_effectifs_lignes(resp, "(a) année 2011")

    # (a) Genre source pop : groupe = lot entier, aucun lift inventé.
    resp_pop = lookup_by_genre(index, "pop")
    check("(a) genre pop: ok_sans_lift, reste 0, lift nul motivé",
          resp_pop.get("status") == "ok_sans_lift"
          and resp_pop["effectifs"]["n_chansons_groupe"] == 99
          and all(r["lift"] is None
                  and r["lift_refusal"] == "reste_du_lot_insuffisant_ou_vide"
                  for r in resp_pop["traits_surrepresentes"]))
    check_seuil(resp_pop, "(a) genre pop")
    check_effectifs_lignes(resp_pop, "(a) genre pop")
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
    check_seuil(lookup_by_genre(index, "rock"), "(a) refus rock")
    resp_range = lookup_by_chart_year(index, chart_year_min=2018, chart_year_max=2019)
    check("(a) plage 2018-2019 répond (11 chansons)",
          resp_range.get("status") == "ok"
          and resp_range["effectifs"]["n_chansons_groupe"] == 11)
    check_seuil(resp_range, "(a) plage 2018-2019")
    check_effectifs_lignes(resp_range, "(a) plage 2018-2019")
    resp_artist = lookup_by_artist(index, "Taylor Swift")
    check("(a) artiste Taylor Swift présent répond avec citations",
          resp_artist.get("status") == "ok"
          and len(resp_artist["citations"]) == resp_artist["effectifs"]["n_chansons_groupe"] >= MIN_GROUP_SONGS)
    check_limits(resp_artist, "(a) artiste")
    check_seuil(resp_artist, "(a) artiste Taylor Swift")
    check_effectifs_lignes(resp_artist, "(a) artiste Taylor Swift")
    # r59 cas Taylor Swift / lift 11,375 : avant (rejeu r54) les deux
    # facettes k=1 (1/8 contre 1/91, lift 11.375) ouvraient le classement ;
    # après, elles sont dans effectif_unitaire sans lift et la tête
    # principale est la facette k=4 à lift 3.033333.
    ts_main_kinds = {(r.get("kind"), r.get("detector"))
                     for r in resp_artist.get("traits_surrepresentes") or []}
    ts_eu = {(r.get("kind"), r.get("detector"), tuple(r.get("concept_ids") or ()))
             for r in (resp_artist.get("effectif_unitaire") or {}).get("lignes") or []}
    check("(a) r59 Taylor Swift: facettes lift 11,375 (k=1) hors lignes "
          "principales, en effectif_unitaire sans lift",
          ("hypermetric_section_contrast", "rhythmic_context") not in ts_main_kinds
          and ("reference_layer_change", "rhythmic_context") not in ts_main_kinds
          and ("hypermetric_section_contrast", "rhythmic_context",
               ("rhythm.measure_period_recurrence",)) in ts_eu
          and ("reference_layer_change", "rhythmic_context",
               ("rhythm.reference_projection",)) in ts_eu
          and resp_artist["traits_surrepresentes"][0]["kind"]
          == "rhythmic_transformed_preparation"
          and resp_artist["traits_surrepresentes"][0]["lift"] == 3.033333,
          str(resp_artist["traits_surrepresentes"][:3])[:300])
    check("(a) r59 réponses sans reste suffisant: lift null motivé "
          "(genre pop = lot entier)",
          all(r["lift"] is None and r["lift_refusal"]
              for r in resp_pop["traits_surrepresentes"]))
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
    check_seuil(bundle, "(b) faisceau")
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
    # 8 chansons : le groupe synthétique doit atteindre le seuil relevé
    # r59 (MIN_GROUP_SONGS=8) ; avec 6 il serait un refus effectif_faible.
    for proj in synth2["projections"][:8]:
        proj["catalogue"]["sous_genres_inferes"] = [{
            "valeur": "dance_pop_infere", "methode": "synthetic garde 54.6",
            "incertitude": "élevée, test de contrat seulement"}]
    synth2_index = build_pop_index_from_data(synth2)
    resp_synth2 = lookup_group(synth2_index, sous_genre_infere="dance_pop_infere")
    check("sous-genre inféré publié comme inféré quand la projection le porte",
          resp_synth2.get("status") == "ok"
          and resp_synth2["query"].get("genre_statut") == "infere")

    # r59 cas synthétiques : facette portée par 1, 2 ou 3 chansons du
    # groupe et 1 ou 3 du reste — seule la facette k_groupe>=3 et
    # k_reste>=3 peut porter un lift en ligne principale.
    synth3 = copy.deepcopy(data)

    def _add_facet(proj, kind):
        proj["traits_summary"]["facettes_par_kind_detecteur"].append({
            "kind": kind, "detector": "synthetic_r59",
            "concept_ids": ["rhythm.synthetic_r59"], "count": 2,
            "claim_levels": ["encoded_event_observation"],
            "scope_kind_counts": {"span": 2}, "span_ticks_median": 10.0,
            "start_ticks_median": 0.0, "duration_quarters_median": 1.0,
            "vocal_dependent": False, "limits": ["synthetic r59"]})

    ts_projs = [p for p in synth3["projections"]
                if "taylor swift" in str(
                    p["catalogue"]["artiste_normalise"]).lower()]
    rest_projs = [p for p in synth3["projections"]
                  if "taylor swift" not in str(
                      p["catalogue"]["artiste_normalise"]).lower()]
    _add_facet(ts_projs[0], "k1_facet_r59")
    _add_facet(rest_projs[0], "k1_facet_r59")
    for proj in ts_projs[:2]:
        _add_facet(proj, "k2_facet_r59")
    for proj in ts_projs[:3]:
        _add_facet(proj, "k3_facet_r59")
    _add_facet(rest_projs[0], "k3_facet_r59")
    for proj in ts_projs[:3]:
        _add_facet(proj, "k3r3_facet_r59")
    for proj in rest_projs[:3]:
        _add_facet(proj, "k3r3_facet_r59")
    synth3_index = build_pop_index_from_data(synth3)
    resp_synth3 = lookup_by_artist(synth3_index, "Taylor Swift", limit=500)
    by_kind_eu = {r["kind"]: r
                    for r in (resp_synth3.get("effectif_unitaire") or {})
                    .get("lignes") or []}
    by_kind_main = {r["kind"]: r
                      for r in resp_synth3.get("traits_surrepresentes") or []}
    check("r59 synthétique: k=1/k=2 groupe uniquement en effectif_unitaire, "
          "k=3 groupe + k=1 reste en principal sans lift motivé, "
          "k=3/k=3 principal avec lift",
          by_kind_eu.get("k1_facet_r59", {}).get("lift") is None
          and "k1_facet_r59" not in by_kind_main
          and by_kind_eu.get("k2_facet_r59", {}).get("lift") is None
          and "k2_facet_r59" not in by_kind_main
          and by_kind_main.get("k3_facet_r59", {}).get("lift") is None
          and by_kind_main.get("k3_facet_r59", {}).get("lift_refusal")
          == "effectif_reste_insuffisant_pour_lift"
          and by_kind_main.get("k3r3_facet_r59", {}).get("lift") == 11.375,
          str({k: (v.get("lift"), v.get("lift_refusal"))
               for k, v in {**by_kind_main, **by_kind_eu}.items()
               if "r59" in k})[:300])
    check_seuil(resp_synth3, "r59 synthétique")
    check_effectifs_lignes(resp_synth3, "r59 synthétique")

    # --- Rejeu 54 (validation) : projections committées seules, garde-fou
    # d'absence de données sources, échecs nommés 54.4/54.5 toujours présents.
    rejeu_path = ROOT / "corpus/pop/lot100/rejeu.md"
    mesure = json.loads((ROOT / "corpus/pop/lot100/mesure.json").read_text(encoding="utf-8"))
    check("rejeu: mesure 54.4 rejouee (100 sha-conformes, 0 discordance)",
          mesure.get("sha_conforme", {}).get("count") == 100
          and mesure.get("sha_conforme", {}).get("exclus") == []
          and mesure.get("classes_totals") == {"ok": 255, "manquant": 0,
                                               "mismatch": 0, "extra": 0}
          and mesure.get("discordances") == [])
    refus_545 = data.get("refus_nommes") or []
    check("rejeu: refus nomme 54.5 toujours present (timeout_enveloppe_60s)",
          len(refus_545) == 1
          and refus_545[0].get("refus") == "timeout_enveloppe_60s"
          and refus_545[0].get("catalogue_id") == "livewhilewereyoung-408eb2677ce9"
          and all(p.get("piece_id") != "livewhilewereyoung-408eb2677ce9"
                  for p in index.pieces))
    check("rejeu: garde-fou ne lit aucune source privee hors depot",
          ("anamu" + "-data") not in Path(__file__).read_text(encoding="utf-8"))
    try:
        proc = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "--cached", "--others",
             "--exclude-standard", "--", LOT_DIR],
            capture_output=True, text=True, timeout=60, check=False)
        tracked = [ln for ln in proc.stdout.splitlines() if ln.strip()] \
            if proc.returncode == 0 else []
    except Exception:
        tracked = []
    if not tracked:
        tracked = [str(p.relative_to(ROOT)).replace("\\", "/")
                   for p in (ROOT / LOT_DIR).rglob("*") if p.is_file()]
    check("rejeu: aucun MIDI/parole/rapport complet du lot dans l'arbre committe",
          lot_forbidden(tracked) == [], str(lot_forbidden(tracked)[:5]))
    synthetic_paths = [
        f"{LOT_DIR}/x/score.mid", f"{LOT_DIR}/x/lyrics.txt",
        f"{LOT_DIR}/x/lyrics-timed.tsv", f"{LOT_DIR}/rapport-complet.json",
        "corpus/opera/items/exemple/score.mid",
    ]
    check("rejeu contre-cas: chemins interdits du lot rejetes, opera hors lot ignore",
          lot_forbidden(synthetic_paths) == synthetic_paths[:4],
          str(lot_forbidden(synthetic_paths)))
    canon = {
        "periode_annee_2011": lookup_by_chart_year(index, 2011, limit=10),
        "periode_plage_2018_2019": lookup_by_chart_year(
            index, chart_year_min=2018, chart_year_max=2019, limit=10),
        "artiste_taylor_swift": lookup_by_artist(index, "Taylor Swift", limit=10),
        "genre_pop": lookup_by_genre(index, "pop", limit=5),
        "faisceau_declared_timing_recurrence": lookup_by_trait_bundle(
            index, ["declared_timing", "source_partition_recurrence"], limit=10),
        "refus_artiste_bruno_mars": lookup_by_artist(index, "Bruno Mars"),
        "refus_genre_rock": lookup_by_genre(index, "rock"),
        "refus_annee_2018": lookup_by_chart_year(index, 2018),
    }
    for label, answer in canon.items():
        violations = validate_answer(answer)
        check(f"rejeu: reponse canonique {label} complete (effectif/citation/limite)",
              violations == [], str(violations))
    doctored = copy.deepcopy(canon["periode_annee_2011"])
    doctored.pop("effectifs", None)
    check("rejeu contre-cas: reponse sans effectif rejetee",
          "effectif_manquant" in validate_answer(doctored)
          and bool(validate_answer(doctored)))
    doctored = copy.deepcopy(canon["periode_annee_2011"])
    doctored.pop("citations", None)
    check("rejeu contre-cas: reponse sans citation rejetee",
          "citation_manquante" in validate_answer(doctored))
    doctored = copy.deepcopy(canon["periode_annee_2011"])
    doctored.pop("limites", None)
    check("rejeu contre-cas: reponse sans limite rejetee",
          any(v.startswith("limite_manquante") for v in validate_answer(doctored)))
    doctored = copy.deepcopy(canon["faisceau_declared_timing_recurrence"])
    doctored["chansons"] = []
    doctored["artistes_proches"] = []
    doctored["genres_proches"] = []
    check("rejeu contre-cas: faisceau sans citation rejete",
          "citation_manquante" in validate_answer(doctored))
    rejeu_ok = rejeu_path.is_file()
    check("rejeu: rejeu.md publie existe", rejeu_ok, str(rejeu_path))
    if rejeu_ok:
        rejeu_text = rejeu_path.read_text(encoding="utf-8")
        # r59 : les empreintes canoniques r54 sont supersédées (seuils
        # relevés, bloc effectif_unitaire) — nommées comme supersédées,
        # jamais réécrites en silence.
        superseded_r59 = ("r59-fiabilite-effectifs" in rejeu_text
                          and "3b1b4f6de4fb69ee20580d21f36ded6dc7dd6cf73d7c1710a2a3a4178bdaf40c"
                          in rejeu_text)
        if superseded_r59:
            print("NOTE r59: empreintes canoniques r54 supersédées "
                  "(seuils relevés) — rejeu.md mis à jour avec mention "
                  "explicite SUPERSEDED, nouvelles empreintes r59 vérifiées")
        for label, answer in canon.items():
            check(f"rejeu: empreinte canonique {label} reproduite a l'identique "
                  f"(r54 ou r59 superseded)",
                  canonical_hash(answer) in rejeu_text
                  and (not superseded_r59
                       or canonical_hash(answer)
                       in rejeu_text.split("Supersession r59")[-1]
                       or label.startswith("refus_")
                       and canonical_hash(answer) in rejeu_text),
                  canonical_hash(answer))
        totaux = data.get("totaux") or {}
        check("rejeu: echec nomme 54.5 cite dans rejeu.md avec sha",
              "timeout_enveloppe_60s" in rejeu_text
              and "livewhilewereyoung-408eb2677ce9" in rejeu_text
              and str((refus_545[0] or {}).get("midi_sha256") or "") in rejeu_text)
        check("rejeu: mesures 54.4/54.5 citees pour la decision d'extension",
              "100/100" in rejeu_text and "255" in rejeu_text
              and str(totaux.get("wall_seconds_caller_median_sur_projections")) in rejeu_text
              and str(totaux.get("wall_seconds_caller_total_sur_projections")) in rejeu_text
              and str(totaux.get("report_bytes_max_sur_projections")) in rejeu_text
              and "26214400" in rejeu_text
              and ("extension conditionnelle" in rejeu_text.lower()
                   or "extension" in rejeu_text.lower()))

    print(f"garde r54_pop_lookup: {len(FAILURES)} échec(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
