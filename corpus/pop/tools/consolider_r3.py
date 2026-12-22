#!/usr/bin/env python3
"""Consolide la gradation R3 (dossiers focalisés) sur l'état v2.

Entrées : annotations-connaissance-v2.json, restes-apres-r2.json,
connaissance/r3-tranche-a.json (indices 0-45) et r3-tranche-b.json (46-90).
Vérifie la couverture exacte des 91 restes, couples taxonomie, totaux.
Écrit annotations-connaissance-v3.json, restes-apres-r3.json et
connaissance-r3-rapport.md. Aucun réseau, verification_independante=false.
"""
import json
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
GENRE_DIR = RACINE / "corpus" / "pop" / "genre"


def main():
    taxonomie = json.loads((RACINE / "corpus/pop/genre-taxonomie.json").read_text(encoding="utf-8"))
    couples = {(f["id"], sg) for f in taxonomie["familles"] for sg in f["valeurs_admises_sous_genres"]}

    v2 = json.loads((GENRE_DIR / "annotations-connaissance-v2.json").read_text(encoding="utf-8"))
    par_id = {a["chanson_id"]: dict(a) for a in v2["annotations"]}
    assert len(par_id) == 1331

    restes_r2 = json.loads((GENRE_DIR / "restes-apres-r2.json").read_text(encoding="utf-8"))["items"]
    assert len(restes_r2) == 91

    decisions = {}
    for nom in ("r3-tranche-a.json", "r3-tranche-b.json"):
        r3 = json.loads((GENRE_DIR / "connaissance" / nom).read_text(encoding="utf-8"))
        items = r3["items"]
        compte = Counter(i["decision"] for i in items)
        assert r3["totaux"]["total"] == len(items), nom
        for cle in ("resolu_R3", "reste_confirme"):
            assert r3["totaux"][cle] == compte[cle], (nom, cle)
        for item in items:
            cid = item["chanson_id"]
            assert cid not in decisions, cid
            assert par_id[cid]["etat_apres_r2"] in ("reste_hesitant_R3", "reste_inconnu_R3"), cid
            assert item["etat_avant_r3"] == par_id[cid]["etat_apres_r2"], cid
            if item["decision"] == "resolu_R3":
                assert (item["genre"], item["sous_genre"]) in couples, item
                assert item["preuves"], cid
            else:
                if item["genre"] is not None:
                    assert (item["genre"], item["sous_genre"]) in couples, item
            for alt in item.get("alternatives", []):
                assert (alt["genre"], alt["sous_genre"]) in couples, alt
            decisions[cid] = item

    assert set(decisions) == {r["chanson_id"] for r in restes_r2}

    etats = []
    restes = []
    for cid, a in par_id.items():
        if cid in decisions:
            d = decisions[cid]
            cible = "resolu_R3" if d["decision"] == "resolu_R3" else "reste_apres_r3"
            etat = {**a, "etat_avant_r3": a["etat_apres_r2"], "etat_final": cible,
                    "genre_final_r3": d["genre"], "sous_genre_final_r3": d["sous_genre"],
                    "decision_r3": d}
            if d["decision"] != "resolu_R3":
                restes.append({
                    "chanson_id": cid, "titre": a["titre"], "artiste": a["artiste"],
                    "etat_avant_r3": a["etat_apres_r2"],
                    "genre_connaissance_r3": d["genre"], "sous_genre_connaissance_r3": d["sous_genre"],
                    "alternatives": d.get("alternatives", []),
                    "midi_present": d.get("midi_present"),
                    "observables_midi": d.get("observables_midi", ""),
                    "preuves_r3": d.get("preuves", []),
                    "prochaine_etape": d.get("prochaine_etape_si_reste", ""),
                    "note_r3": d.get("note", ""),
                    "gradation_suivante": "ecoute_humaine_ciblee_ou_analyse_midi_complete_si_fichier_prive_disponible",
                })
        else:
            etat = {**a, "etat_final": a["etat_apres_r2"],
                    "genre_final_r3": a.get("genre_final"), "sous_genre_final_r3": a.get("sous_genre_final")}
        etats.append(etat)

    comptes = Counter(e["etat_final"] for e in etats)
    assert sum(comptes.values()) == 1331
    familles = Counter(e["genre_final_r3"] for e in etats if e["genre_final_r3"])

    (GENRE_DIR / "annotations-connaissance-v3.json").write_text(json.dumps({
        "schema": "anamu-pop-connaissance-modele/v3-apres-r3",
        "date_consolidation": "2026-12-22",
        "methode": "connaissance_modele_non_relu_puis_recherche_interne_r2_r3_non_relus",
        "verification_independante": False,
        "genere_par": "corpus/pop/tools/consolider_r3.py",
        "totaux": {"total": 1331, **{k: comptes[k] for k in sorted(comptes)}},
        "annotations": etats,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    (GENRE_DIR / "restes-apres-r3.json").write_text(json.dumps({
        "schema": "anamu-pop-restes-apres-r3/v1",
        "date": "2026-12-22",
        "total": len(restes),
        "items": restes,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lignes = [
        "# Connaissance genre/sous-genre après gradation R3",
        "",
        "Date : 2026-12-22. R3 = dossier focalisé par chanson : preuves R2, détail r57,",
        "observables MIDI calculés quand le fichier privé lot-01 est présent (8/46 moitié A, 0/45 moitié B),",
        "connaissance focalisée sur la frontière nommée. MusicBrainz abandonné.",
        "Toujours `verification_independante=false` : rien n'est promu sans relecture humaine.",
        "",
        "## États finaux (partition fermée des 1331)",
        "",
    ]
    for etat in sorted(comptes):
        lignes.append(f"- {etat} : {comptes[etat]}")
    resolues = comptes["A_premier_coup"] + comptes["resolu_R2"] + comptes["resolu_R3"]
    lignes += [f"- **Total résolu (genre+sous-genre nommés) : {resolues}**",
               f"- Reste à trancher : {comptes['reste_apres_r3']}", "",
               "## Familles des chansons résolues", ""]
    for famille, nombre in familles.most_common():
        lignes.append(f"- {famille} : {nombre}")
    lignes += [
        "",
        "## Les restes après R3 — ce qui trancherait",
        "",
        "Détail chanson par chanson dans `restes-apres-r3.json`. Familles de bloqueurs constatées :",
        "- durées chantées vs drop/couplet rappé non mesurables sans écoute chronométrée (R3/R4) ;",
        "- versions cataloguées ambiguës (démo/live/remix/instrumental) indistinguables depuis les métadonnées ;",
        "- frontières R3/R5 (chanté/rappé, pop_rb/rb_contemporain) sans mesure du phrasé au dépôt ;",
        "- chansons hors lot privé lot-01 : aucun MIDI disponible pour calcul, seuls les observables déclarés r57 existent.",
        "",
        "Prochaine gradation honnête : écoute humaine ciblée sur ces chansons (échantillon ou exhaustif selon décision),",
        "et/ou analyse MIDI complète des fichiers du catalogue privé quand ils seront matérialisés.",
        "En attendant, ces 46 restent nommés, jamais remplis par invention.",
        "",
    ]
    (GENRE_DIR / "connaissance-r3-rapport.md").write_text("\n".join(lignes), encoding="utf-8")

    print(f"total=1331 " + " ".join(f"{k}={v}" for k, v in sorted(comptes.items())) +
          f" resolues={resolues} restes={len(restes)}")


if __name__ == "__main__":
    main()
