#!/usr/bin/env python3
"""Batch parallèle borné : lectures -> proses LLM depuis paquets culturels.

Réutilise PROMPT et l'appelant streaming de
``generer_texte_depuis_culturel.py``. Parallélisme réel borné par
--workers (défaut 4), journal horodaté par pièce, reprise idempotente :
une sortie ``<code>-depuis-culturel.md`` de plus de 1000 caractères avec
son sidecar n'est pas régénérée. Aucun titre/artiste n'est envoyé.
"""
import argparse
import importlib.util
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE / "analysis"))

_spec = importlib.util.spec_from_file_location(
    "gen_culturel", Path(__file__).with_name("generer_texte_depuis_culturel.py"))
_gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gen)

LECTURES_DEFAUT = RACINE / "analysis/.cache/gen49/out"
SORTIE_DEFAUT = RACINE / "corpus/pop/genre/analyses-depuis-culturel"


def traiter(args, cle, code, lecture_path):
    from anamu_analysis.cultural_elements import transform_file
    from anamu_analysis.musical_brief import musical_brief

    md_path = args.out_dir / f"{code}-depuis-culturel.md"
    json_path = args.out_dir / f"{code}-depuis-culturel.json"
    if md_path.exists() and md_path.stat().st_size > 1000 and json_path.exists():
        return code, "skip"
    paquet = transform_file(lecture_path)
    contexte = musical_brief(paquet)
    couvertes = sum(1 for s in paquet["couverture_rubriques_gemini"].values()
                    if s["statut"] == "couverte")
    phrases = len(paquet["blocs"]["identification"].get("phrases_horodatees") or [])
    t0 = time.time()
    try:
        texte, usage = _gen.appeler(cle, contexte, args.modele)
    except Exception as exc:
        return code, f"erreur {type(exc).__name__}: {str(exc)[:160]}"
    if len(texte) < 1000:
        return code, f"erreur reponse courte ({len(texte)} chars)"
    tmp = md_path.with_suffix(".md.tmp")
    tmp.write_text(texte, encoding="utf-8")
    tmp.rename(md_path)
    side = {"code": code, "entree": str(lecture_path),
            "brief_octets": len(contexte), "rubriques_couvertes": couvertes,
            "phrases_paroles": phrases, "modele": args.modele,
            "prompt": "aveugle_depuis_brief_musical_anglais_sans_titre_ni_artiste",
            "elapsed_s": round(time.time() - t0, 1), "chars": len(texte),
            "usage": usage}
    json_path.write_text(json.dumps(side, ensure_ascii=False, indent=1), encoding="utf-8")
    return code, f"fini chars={len(texte)} phrases={phrases} rubriques={couvertes}/10"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lectures-dir", type=Path, default=LECTURES_DEFAUT)
    ap.add_argument("--out-dir", type=Path, default=SORTIE_DEFAUT)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--modele", default=_gen.MODEL_DEFAUT)
    ap.add_argument("--codes", default=None, help="liste codes séparés par virgules (défaut: toutes les lectures)")
    args = ap.parse_args()

    if args.codes:
        codes = [c.strip() for c in args.codes.split(",") if c.strip()]
    else:
        codes = sorted(p.parent.name for p in args.lectures_dir.glob("*/lecture.json"))
    cle = json.loads(Path.home().joinpath(".local/share/opencode/auth.json").read_text(encoding="utf-8"))["openrouter"]["key"]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    print(f"BATCH {len(codes)} pièces, workers={args.workers}, modèle={args.modele}", flush=True)
    compteurs = {"fini": 0, "skip": 0, "erreur": 0}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(traiter, args, cle, code,
                               args.lectures_dir / code / "lecture.json"): code
                   for code in codes}
        for fut in as_completed(futures):
            code = futures[fut]
            try:
                code, statut = fut.result()
            except Exception as exc:
                code, statut = code, f"erreur {type(exc).__name__}: {str(exc)[:160]}"
            cle_statut = statut.split(" ")[0]
            compteurs[cle_statut if cle_statut in compteurs else "erreur"] = (
                compteurs.get(cle_statut if cle_statut in compteurs else "erreur", 0) + 1)
            print(f"[{code}] {statut}", flush=True)
    print(f"BATCH TERMINE {compteurs}", flush=True)


if __name__ == "__main__":
    main()
