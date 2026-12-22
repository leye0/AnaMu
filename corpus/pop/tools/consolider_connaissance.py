#!/usr/bin/env python3
"""Consolide les annotations genre « connaissance du modèle » (tranches 1-6).

Lit corpus/pop/genre/connaissance/tranche-*.json, vérifie la partition fermée
des 1331 identités du catalogue (ordre des entry_shards du manifeste), la
validité taxonomique de chaque couple (genre, sous_genre) et les totaux par
seau, confronte chaque annotation à la couverture r57 committée
(corpus/pop/genre/couverture.json, champ annotations), puis écrit :

- corpus/pop/genre/annotations-connaissance.json (couche consolidée)
- corpus/pop/genre/file-recherche.json (seaux B et C à traiter aux tiers suivants)
- corpus/pop/genre/connaissance-rapport.md (comptages et confrontation)

Aucun réseau. Aucune annotation n'est promue : verification_independante=false
partout, les désaccords avec r57 sont comptés, jamais résolus en silence.
"""
import gzip
import json
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
GENRE_DIR = RACINE / "corpus" / "pop" / "genre"
MANIFEST = RACINE / "corpus" / "pop" / "manifest.json"
TAXONOMIE = RACINE / "corpus" / "pop" / "genre-taxonomie.json"
LOT100 = RACINE / "corpus" / "pop" / "lot100" / "selection.json"


def charger_ids_catalogue():
    manifeste = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ids = []
    for shard in manifeste["entry_shards"]:
        with gzip.open(RACINE / "corpus" / "pop" / shard["path"], "rt", encoding="utf-8") as fh:
            for entree in json.load(fh):
                ids.append(entree["id"])
    return ids


def main():
    taxonomie = json.loads(TAXONOMIE.read_text(encoding="utf-8"))
    couples_valides = set()
    for famille in taxonomie["familles"]:
        for sous_genre in famille["valeurs_admises_sous_genres"]:
            couples_valides.add((famille["id"], sous_genre))

    ids_catalogue = charger_ids_catalogue()
    assert len(ids_catalogue) == 1331, len(ids_catalogue)
    assert len(set(ids_catalogue)) == 1331

    annotations = []
    for numero in range(1, 7):
        chemin = GENRE_DIR / "connaissance" / f"tranche-{numero:02d}.json"
        tranche = json.loads(chemin.read_text(encoding="utf-8"))
        lignes = tranche["annotations"]
        totaux_declares = tranche["totaux"]
        compte = Counter(a["bucket"] for a in lignes)
        assert compte["A_premier_coup"] + compte["B_hesitant"] + compte["C_recherche"] == len(lignes)
        assert totaux_declares["total"] == len(lignes), (numero, totaux_declares)
        for bucket in ("A_premier_coup", "B_hesitant", "C_recherche"):
            assert totaux_declares[bucket] == compte[bucket], (numero, bucket)
        for ligne in lignes:
            if ligne["genre"] is not None:
                assert (ligne["genre"], ligne["sous_genre"]) in couples_valides, ligne
            else:
                assert ligne["sous_genre"] is None and ligne["motif_inconnu"], ligne
            if ligne["bucket"] == "B_hesitant":
                assert ligne["alternatives"], ligne
                for alt in ligne["alternatives"]:
                    assert (alt["genre"], alt["sous_genre"]) in couples_valides, alt
            annotations.append(ligne)

    ids_connaissance = [a["chanson_id"] for a in annotations]
    assert ids_connaissance == ids_catalogue, "partition/ordre des 1331 differents du catalogue"

    # Confrontation r57 (couverture committée, annotations par chanson).
    couverture = json.loads((GENRE_DIR / "couverture.json").read_text(encoding="utf-8"))
    r57 = {a["identite_chanson"]: a for a in couverture["annotations"]}
    assert set(r57) == set(ids_catalogue)

    lot100 = json.loads(LOT100.read_text(encoding="utf-8"))
    ids_lot100 = {ch["catalogue_id"] for ch in lot100["songs"]}

    confrontation = {}
    file_recherche = []
    for a in annotations:
        ref = r57[a["chanson_id"]]
        ref_genre, ref_sous = ref.get("genre"), ref.get("sous_genre")
        cle = a["bucket"]
        confrontation.setdefault(cle, Counter())
        if a["genre"] is None:
            issue = "connaissance_inconnue"
        elif ref_genre is None or ref_genre == "inconnu_motive":
            issue = "r57_inconnu_connaissance_documentee"
        elif a["genre"] != ref_genre:
            alts = {(alt["genre"], alt["sous_genre"]) for alt in a.get("alternatives", [])}
            issue = "accord_via_alternative" if (ref_genre, ref_sous) in alts else "desaccord_famille"
        elif a["sous_genre"] == ref_sous:
            issue = "accord_genre_et_sous_genre"
        else:
            alts = {(alt["genre"], alt["sous_genre"]) for alt in a.get("alternatives", [])}
            issue = "accord_via_alternative" if (ref_genre, ref_sous) in alts else "accord_famille_desaccord_sous_genre"
        confrontation[cle][issue] += 1
        if a["bucket"] in ("B_hesitant", "C_recherche"):
            if a["bucket"] == "C_recherche":
                raison = "chanson_non_reconnue_par_le_modele"
                tier_suivant = "TIER3_musicbrainz_pacing_correct_puis_controle_humain"
            elif issue in ("desaccord_famille", "r57_inconnu_connaissance_documentee"):
                raison = "hesitation_ou_desaccord_avec_r57"
                tier_suivant = "TIER3_musicbrainz_pacing_correct_puis_controle_humain"
            elif issue == "accord_via_alternative":
                raison = "alternative_connaissance_correspond_a_r57_a_departager"
                tier_suivant = "TIER2b_departage_humain_ou_musicbrainz"
            else:
                raison = "frontiere_sous_genre_ou_famille_non_tranchee"
                tier_suivant = "TIER2b_departage_humain_ou_musicbrainz"
            file_recherche.append({
                "chanson_id": a["chanson_id"],
                "titre": a["titre"],
                "artiste": a["artiste"],
                "bucket": a["bucket"],
                "genre_connaissance": a["genre"],
                "sous_genre_connaissance": a["sous_genre"],
                "alternatives": a.get("alternatives", []),
                "confiance": a["confiance"],
                "confrontation_r57": issue,
                "r57_genre": ref_genre,
                "r57_sous_genre": ref_sous,
                "dans_lot100": a["chanson_id"] in ids_lot100,
                "raison": raison,
                "tier_suivant": tier_suivant,
            })

    file_recherche.sort(key=lambda x: (not x["dans_lot100"], -x["confiance"], x["chanson_id"]))
    totaux_seaux = Counter(a["bucket"] for a in annotations)
    familles_a = Counter(a["genre"] for a in annotations if a["bucket"] == "A_premier_coup")

    couche = {
        "schema": "anamu-pop-connaissance-modele/v1",
        "date_consolidation": "2026-12-22",
        "methode": "connaissance_modele_non_relu",
        "verification_independante": False,
        "genere_par": "corpus/pop/tools/consolider_connaissance.py",
        "sources": [
            "corpus/pop/genre/connaissance/tranche-01.json..tranche-06.json",
            "corpus/pop/genre-taxonomie.json v1.0.0",
            "corpus/pop/manifest.json (entry_shards)",
        ],
        "totaux": {
            "total": len(annotations),
            "A_premier_coup": totaux_seaux["A_premier_coup"],
            "B_hesitant": totaux_seaux["B_hesitant"],
            "C_recherche": totaux_seaux["C_recherche"],
            "dans_lot100": sum(1 for a in annotations if a["chanson_id"] in ids_lot100),
        },
        "annotations": annotations,
    }
    (GENRE_DIR / "annotations-connaissance.json").write_text(
        json.dumps(couche, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    (GENRE_DIR / "file-recherche.json").write_text(json.dumps({
        "schema": "anamu-pop-file-recherche/v1",
        "date": "2026-12-22",
        "genere_par": "corpus/pop/tools/consolider_connaissance.py",
        "regle_de_tri": "lot100 d'abord, puis confiance décroissante",
        "total": len(file_recherche),
        "items": file_recherche,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lignes = [
        "# Annotations connaissance du modèle — consolidation des 1331 chansons pop",
        "",
        "Date : 2026-12-22. Méthode : connaissance du modèle, aucun réseau, aucune écoute,",
        "aucune vérification indépendante (`verification_independante=false` partout).",
        "Couche additive : les annotations r57, l'étiquette source et la taxonomie sont inchangées.",
        "Régénération : `python3 corpus/pop/tools/consolider_connaissance.py`.",
        "",
        "## Seaux (partition fermée des 1331)",
        "",
        f"- **A_premier_coup : {totaux_seaux['A_premier_coup']}** — chanson précise reconnue, genre+sous-genre du premier coup.",
        f"- **B_hesitant : {totaux_seaux['B_hesitant']}** — reconnue ou artiste au style certain, mais hésitation consignée avec alternatives.",
        f"- **C_recherche : {totaux_seaux['C_recherche']}** — chanson non reconnue, genre null avec motif fermé.",
        f"- Total vérifié : {len(annotations)} (ids = catalogue, ordre des entry_shards).",
        f"- Dans le lot de 100 : {sum(1 for a in annotations if a['chanson_id'] in ids_lot100)} chansons.",
        "",
        "## Familles du seau A",
        "",
    ]
    for famille, nombre in familles_a.most_common():
        lignes.append(f"- {famille} : {nombre}")
    lignes += ["", "## Confrontation à la couverture r57 (par seau)", ""]
    for bucket in ("A_premier_coup", "B_hesitant", "C_recherche"):
        lignes.append(f"### {bucket}")
        lignes.append("")
        for issue, nombre in sorted(confrontation[bucket].items()):
            lignes.append(f"- {issue} : {nombre}")
        lignes.append("")
    lignes += [
        "## Recherche graduée ensuite",
        "",
        "- **TIER2 (fait, ce rapport)** : confrontation systématique à r57. Les désaccords ne sont pas résolus.",
        "- **TIER2b** : les B dont une alternative correspond à r57 (`accord_via_alternative`) — départage par MusicBrainz correctement cadencé ou contrôle humain.",
        "- **TIER3** : MusicBrainz sur les B/C restants avec pacing strict (≥1,1 s entre requêtes, backoff long sur 503, cache privé du pilote vague 2 réutilisé).",
        "- **TIER4** : échantillon de contrôle relu humainement, comme déjà exigé par le chantier 57.",
        "",
        f"La file ordonnée (lot100 d'abord) est dans `file-recherche.json` : {len(file_recherche)} items.",
        "",
        "## Limites",
        "",
        "- La connaissance du modèle reconnaît surtout les titres célèbres ; les chansons précises moins connues sont en B (style d'artiste) ou C, jamais en A.",
        "- Le seau B est large : il contient autant des frontières réelles de taxonomie (pop/dance, pop_rb/rb_contemporain, pop_rock/rock_pop) que des chansons non reconnues d'artistes au style homogène — la note de chaque annotation le dit.",
        "- Aucune de ces annotations ne vaut vérification indépendante ; elles ne doivent pas être citées comme « genre vérifié ».",
        "",
    ]
    (GENRE_DIR / "connaissance-rapport.md").write_text("\n".join(lignes), encoding="utf-8")

    print(f"total={len(annotations)} A={totaux_seaux['A_premier_coup']} "
          f"B={totaux_seaux['B_hesitant']} C={totaux_seaux['C_recherche']} "
          f"file_recherche={len(file_recherche)}")


if __name__ == "__main__":
    main()
