#!/usr/bin/env python3
"""Générateur LLM aval : paquet culturel -> prose type analyse aveugle.

Contrat (même discipline que les analyses aveugles existantes :
``llm_analyse_aveugle_par.py``) :
- prompt **aveugle** : aucun titre, aucun artiste, aucune métadonnée
  identifiante ne sont envoyés ;
- entrée unique : le JSON culturel borné produit par
  ``anamu_analysis.cultural_elements`` (faits du moteur, sourcés cours,
  alternatives et limites conservées) ;
- gabarit 10 rubriques du §3.1 de ``new_chantiers.md`` ;
- garde-fous : chaque affirmation doit renvoyer à un fait du paquet
  (span/effectif) ; rubrique non couverte (`limite_a_rendre`) rendue
  comme limite nommée, jamais comme prose inventée ; programmes GM =
  déclarés, pas instruments prouvés ; voix chantée jamais affirmée
  sans paroles horodatées ; centres concurrents présentés, pas tranchés
  au-delà de ce que le paquet tranche déjà.

Modèle par défaut : google/gemini-4-carbon (même que les aveugles de
référence), via OpenRouter, clé lue dans
``~/.local/share/opencode/auth.json`` (jamais en argument).
Sortie : ``<code>-depuis-culturel.md`` + sidecar ``.json`` (usage, modèle).
Aucun fichier tiers dans le dépôt : les sorties restent versionnables
comme les autres analyses textuelles.
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE / "analysis"))

MODEL_DEFAUT = "google/gemini-4-carbon"

PROMPT = """Tu es un analyste musical expert. Tu recibes ci-dessous un paquet d'éléments culturels extraits d'un fichier MIDI par un moteur d'analyse (faits datés, sourcés cours universitaires, avec leurs limites). Tu ne dois écrire QUE depuis ces éléments.

Règles strictes :
- Aveugle : aucun titre ni artiste ne te sont fournis ; n'essaie pas d'identifier l'œuvre.
- Chaque affirmation doit pouvoir renvoyer à un fait du paquet (span en mm:ss ou ticks, effectif, statut). Si un fait n'y est pas, écris-le comme limite nommée plutôt que de l'inventer.
- Les programmes GM sont des déclarations du fichier, pas des instruments prouvés : dis « programme GM déclaré » et ses noms GM1, jamais « on entend un saxophone » comme fait acoustique.
- Une piste/canal déclaré n'est pas une voix chantée : n'attribue pas de rôle chanté sans phrases de paroles horodatées présentes dans le paquet.
- Les centres tonals concurrents publiés sont présentés comme alternatives ; n'en tranche aucun au-delà du centre déjà tranché dans le paquet.
- La densité encodée n'est pas le volume sonore ni un climax perçu : formule conditionnellement.
- Les limites du paquet (trous culturels, portées) sont ta section certitude : rends-les telles quelles.

Produis une analyse complète en français, avec les 10 rubriques :
1. Identification (tempo écrit, mesure, durée, caractère borné aux faits)
2. Structure section par section (datée)
3. Mélodie / lignes (registre, ambitus, motifs datés)
4. Harmonie (cycles nommés datés, degrés sous centre tranché ou alternatives)
5. Rythme et groove (surfaces GM canal 9, backbeat mesuré si présent)
6. Orchestration du rendu MIDI (programmes déclarés nommés, artefacts bornés)
7. Dynamique, texture et climax (densité datée, conditionnel)
8. Paroles (phrases horodatées si présentes ; sinon limite nommée)
9. Synthèse critique (forces/limites déductibles des faits ci-dessus)
10. Niveau de certitude (certain / probable / hors-périmètre, depuis les statuts du paquet)

Précis, dense, français. Horodatages mm:ss partout où le paquet en donne. Ne cite aucun fait absent du paquet."""


def appeler(cle: str, contexte_json: str, modele: str):
    payload = {
        "model": modele,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "text", "text": "PAQUET CULTUREL (JSON) :\n" + contexte_json}]}],
        "max_tokens": 16000, "temperature": 0.2, "stream": True,
        "stream_options": {"include_usage": True},
        "reasoning": {"effort": "low", "exclude": True},
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                 "X-Title": "AnaMu texte depuis paquet culturel"})
    texte, usage = [], None
    with urllib.request.urlopen(req, timeout=900) as rep:
        for raw in rep:
            ligne = raw.decode("utf-8", "replace").strip()
            if not ligne.startswith("data:"):
                continue
            data = ligne[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except Exception:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            for ch in obj.get("choices") or []:
                txt = (ch.get("delta") or ch.get("message") or {}).get("content") or ""
                texte.append(txt)
    return "".join(texte), usage


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("lecture_json", type=Path, help="lecture.json du moteur (compact ou non)")
    ap.add_argument("--code", default=None, help="code de sortie (défaut: stem de lecture_json)")
    ap.add_argument("--out-dir", type=Path, default=RACINE / "corpus/pop/genre/analyses-depuis-culturel")
    ap.add_argument("--modele", default=MODEL_DEFAUT)
    args = ap.parse_args()

    from anamu_analysis.cultural_elements import transform_file
    paquet = transform_file(args.lecture_json)
    code = args.code or args.lecture_json.stem
    contexte = json.dumps(paquet, ensure_ascii=False)
    print(f"[{code}] paquet culturel: {len(contexte)} octets, rubriques couvertes "
          f"{sum(1 for s in paquet['couverture_rubriques_gemini'].values() if s['statut']=='couverte')}/10",
          flush=True)
    cle = json.loads(Path.home().joinpath(".local/share/opencode/auth.json").read_text(encoding="utf-8"))["openrouter"]["key"]
    t0 = time.time()
    print(f"[{code}] APPEL {args.modele}", flush=True)
    texte, usage = appeler(cle, contexte, args.modele)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"{code}-depuis-culturel.md").write_text(texte, encoding="utf-8")
    side = {"code": code, "entree": str(args.lecture_json),
            "paquet_octets": len(contexte), "modele": args.modele,
            "prompt": "aveugle_depuis_paquet_culturel_sans_titre_ni_artiste",
            "elapsed_s": round(time.time() - t0, 1), "chars": len(texte),
            "usage": usage}
    (args.out_dir / f"{code}-depuis-culturel.json").write_text(
        json.dumps(side, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{code}] FINI chars={len(texte)} elapsed={side['elapsed_s']}s -> {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
