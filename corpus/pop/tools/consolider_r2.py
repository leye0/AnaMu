#!/usr/bin/env python3
"""Consolide la recherche graduée R2 sur les annotations connaissance v1.

Entrées : corpus/pop/genre/annotations-connaissance.json (v1 consolidée) et
corpus/pop/genre/connaissance/r2-tranche-*.json (décisions R2 par tranche).
Vérifie que les items R2 couvrent exactement les seaux B/C de v1, aucun autre
identifiant, couples taxonomie valides, totaux cohérents. Écrit :

- corpus/pop/genre/annotations-connaissance-v2.json (état par chanson après R2)
- corpus/pop/genre/restes-apres-r2.json (79 hésitants + 12 inconnus, pour R3)
- corpus/pop/genre/connaissance-r2-rapport.md (transitions et restes nommés)

Aucun réseau. verification_independante=false partout ; les décisions R2 qui
départagent r57 restent des départages motivés non relus humainement.
"""
import gzip
import json
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
GENRE_DIR = RACINE / "corpus" / "pop" / "genre"


def main():
    taxonomie = json.loads((RACINE / "corpus/pop/genre-taxonomie.json").read_text(encoding="utf-8"))
    couples = {(f["id"], sg) for f in taxonomie["familles"] for sg in f["valeurs_admises_sous_genres"]}

    v1 = json.loads((GENRE_DIR / "annotations-connaissance.json").read_text(encoding="utf-8"))
    par_id = {a["chanson_id"]: dict(a) for a in v1["annotations"]}
    assert len(par_id) == 1331

    decisions = {}
    for numero in range(1, 7):
        r2 = json.loads((GENRE_DIR / "connaissance" / f"r2-tranche-{numero:02d}.json").read_text(encoding="utf-8"))
        items = r2["items"]
        compte = Counter(i["decision"] for i in items)
        assert r2["totaux"]["total"] == len(items), numero
        for cle in ("resolu", "reste_hesitant", "reste_inconnu"):
            assert r2["totaux"][cle] == compte[cle], (numero, cle)
        for item in items:
            cid = item["chanson_id"]
            assert cid not in decisions, cid
            avant = par_id[cid]
            assert avant["bucket"] in ("B_hesitant", "C_recherche"), cid
            assert item["bucket_avant"] == avant["bucket"], cid
            if item["decision"] == "resolu":
                assert (item["genre"], item["sous_genre"]) in couples, item
                assert item["preuves"], cid
            elif item["decision"] == "reste_hesitant":
                if item["genre"] is not None:
                    assert (item["genre"], item["sous_genre"]) in couples, item
            else:
                assert item["genre"] is None and item["sous_genre"] is None, cid
            for alt in item.get("alternatives", []):
                assert (alt["genre"], alt["sous_genre"]) in couples, alt
            decisions[cid] = item

    bc_v1 = {cid for cid, a in par_id.items() if a["bucket"] in ("B_hesitant", "C_recherche")}
    assert set(decisions) == bc_v1, (len(decisions), len(bc_v1))

    etats = []
    transitions = Counter()
    restes = []
    for cid, a in par_id.items():
        if a["bucket"] == "A_premier_coup":
            etat = {**a, "etat_apres_r2": "A_premier_coup", "genre_final": a["genre"],
                    "sous_genre_final": a["sous_genre"]}
            transitions[("A_premier_coup", "A_premier_coup")] += 1
        else:
            d = decisions[cid]
            cible = {"resolu": "resolu_R2", "reste_hesitant": "reste_hesitant_R3",
                     "reste_inconnu": "reste_inconnu_R3"}[d["decision"]]
            etat = {**a, "etat_apres_r2": cible, "genre_final": d["genre"],
                    "sous_genre_final": d["sous_genre"], "decision_r2": d}
            transitions[(a["bucket"], cible)] += 1
            if d["decision"] != "resolu":
                restes.append({
                    "chanson_id": cid, "titre": a["titre"], "artiste": a["artiste"],
                    "etat_apres_r2": cible, "genre_connaissance_r2": d["genre"],
                    "sous_genre_connaissance_r2": d["sous_genre"],
                    "alternatives": d.get("alternatives", []),
                    "confiance_r2": d["confiance"], "preuves_r2": d.get("preuves", []),
                    "note_r2": d.get("note", ""),
                    "prochaine_gradation": "R3_dossier_par_chanson_observables_midi_ou_ecoute_humaine",
                })
        etats.append(etat)

    comptes_etat = Counter(e["etat_apres_r2"] for e in etats)
    assert sum(comptes_etat.values()) == 1331
    familles_resolues = Counter(e["genre_final"] for e in etats if e["genre_final"])

    (GENRE_DIR / "annotations-connaissance-v2.json").write_text(json.dumps({
        "schema": "anamu-pop-connaissance-modele/v2-apres-r2",
        "date_consolidation": "2026-12-22",
        "methode": "connaissance_modele_non_relu_puis_recherche_interne_r2_non_relu",
        "verification_independante": False,
        "genere_par": "corpus/pop/tools/consolider_r2.py",
        "totaux": {"total": 1331, **{k: comptes_etat[k] for k in sorted(comptes_etat)}},
        "annotations": etats,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    (GENRE_DIR / "restes-apres-r2.json").write_text(json.dumps({
        "schema": "anamu-pop-restes-apres-r2/v1",
        "date": "2026-12-22",
        "total": len(restes),
        "items": restes,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lignes = [
        "# Connaissance genre/sous-genre après recherche graduée R2",
        "",
        "Date : 2026-12-22. Sources R2 : détail r57 par chanson, sources.json, catalogue,",
        "projections v2 du lot100 et analyses LLM quand applicables, connaissance approfondie.",
        "MusicBrainz abandonné (voir avancement.md). Toujours `verification_independante=false`.",
        "",
        "## États après R2 (partition fermée des 1331)",
        "",
    ]
    for etat in sorted(comptes_etat):
        lignes.append(f"- {etat} : {comptes_etat[etat]}")
    lignes += ["", "## Transitions v1 → après R2", ""]
    for (avant, apres), nombre in sorted(transitions.items()):
        lignes.append(f"- {avant} → {apres} : {nombre}")
    lignes += ["", "## Familles des chansons résolues (A + R2)", ""]
    for famille, nombre in familles_resolues.most_common():
        lignes.append(f"- {famille} : {nombre}")
    lignes += [
        "",
        "## Restes nommés pour R3",
        "",
        f"{len(restes)} chansons : {comptes_etat['reste_hesitant_R3']} hésitantes (frontières R2–R8, versions multiples, hybrides) "
        f"et {comptes_etat['reste_inconnu_R3']} inconnues (motif fermé). Détail chanson par chanson dans "
        "`restes-apres-r2.json`. Prochaine gradation : dossier par chanson avec observables MIDI du moteur "
        "(le catalogue privé lot-01) et, pour les versions multiples, identification de la version cataloguée ; "
        "à défaut, écoute humaine ciblée.",
        "",
        "## Limites",
        "",
        "- Les résolutions R2 qui départagent r57 reposent sur les règles de taxonomie R1–R8 appliquées à la connaissance des œuvres et aux observables du dépôt ; elles ne sont pas relues humainement.",
        "- Les critères d'inventaire MIDI de r57 (parts de guitares/synthés, pistes 808 nommées) se sont révélés trompeurs sur plusieurs départages documentés : les notes R2 le disent quand c'est le cas.",
        "",
    ]
    (GENRE_DIR / "connaissance-r2-rapport.md").write_text("\n".join(lignes), encoding="utf-8")

    print(f"total=1331 " + " ".join(f"{k}={v}" for k, v in sorted(comptes_etat.items())) +
          f" restes={len(restes)}")


if __name__ == "__main__":
    main()
