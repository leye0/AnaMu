"""Recherche de témoin de résolution directe H11.c sur MIDI réels (lecture seule).

Inventaire borné : ``docs/courses/**/*.mid`` + ``corpus/opera/**/score.mid``
présents au commit exécuté (nombres énumérés dans la sortie). Réutilise
``anamu.harmony.augmented_midi.inventory_midi_direct_witnesses`` /
``analyze_sequence`` sans changer la sémantique directe (offset 1,
``direct_collection``) / différée (offset 2). La contre-fenêtre synthétique
``DIRECT_WINDOW`` ne compte jamais comme témoin : seuls les fichiers MIDI
réels sont lus. Chaque fichier figure avec son nombre de fenêtres
augmentées, zéro inclus ; tout témoin positif cite fichier, temps
d'attaque (ticks), collection source, destination (racine et mode),
basis=direct_collection et offset=1. Aucun témoin : résultat négatif écrit
tel quel, H11.c non promue (``h11c_promoted`` reste False ; aucun registre
global n'est modifié par ce parcours).

Sortie JSON sur stdout ; aucun MIDI modifié, aucun corpus créé.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from anamu.harmony.augmented_midi import inventory_midi_direct_witnesses

ROOT = Path(__file__).resolve().parents[2]


def discover_files() -> list[Path]:
    courses = sorted((ROOT / "docs/courses").rglob("*.mid"))
    opera = sorted((ROOT / "corpus/opera").rglob("score.mid"))
    return courses + opera


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="limite le balayage (développement)")
    args = parser.parse_args()
    files = discover_files()
    if args.limit is not None:
        files = files[: args.limit]
    payload = inventory_midi_direct_witnesses(files)
    courses = [p for p in files if p.relative_to(ROOT).as_posix().startswith("docs/courses/")]
    opera = [p for p in files if "corpus/opera/" in p.relative_to(ROOT).as_posix()]
    payload["scope"] = {
        "docs_courses_mid": len(courses),
        "opera_score_mid": len(opera),
        "total_files_discovered": len(files),
    }
    payload["limits"] = [
        "tranches build_slices (notes actives aux attaques) ; collections dédupliquées consécutivement par analyze_sequence",
        "collection augmentée exacte seulement ; destination = triade majeure/mineure exacte du successeur immédiat (offset 1) ou du suivant (offset 2)",
        "hauteurs MIDI nues : graphie conventionnelle sixfour, classes de hauteur seules pour l'analyse ; aucune fonction affirmée",
        "notes sans fin de clé exclues (aucune fin inventée) ; fichiers illisibles rapportés en status/errors, jamais fabriqués",
    ]
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
