#!/usr/bin/env python3
r"""Normalisation des clés de recherche MusicBrainz du catalogue pop (chantier 101.1).

Pour chacune des 1 331 identités du catalogue committé `corpus/pop`, produit
une ligne de requêtes MusicBrainz normalisées dans
`corpus/pop/genre/musicbrainz-requetes.json`. Aucun appel réseau, aucune
résolution MusicBrainz, aucun genre attribué : ce script génère seulement
les requêtes candidates (stratégies ISRC puis titre+artiste de
`new_chantiers.md` §2.3), à exécuter au lot 101.2/101.3.

Entrées (lecture seule) :
- `corpus/pop/manifest.json` : `summary.distinct_song_identities_acquired`
  (total attendu) et `entry_shards` (path, entries, sha256 de chaque shard).
  Le sha256 de chaque shard est revérifié avant lecture.
- les shards `corpus/pop/entries/*.json.gz` listés par le manifeste : champs
  lus `id`, `work_key`, `title`, `artist`, plus recherche récursive d'un
  champ ISRC dans l'entrée entière (aucun champ ISRC n'existe dans le
  catalogue actuel : recherche conservée pour rester fidèle au contrat).

Règles de normalisation (déterministes, appliquées dans cet ordre) :
- texte : suppression des caractères invisibles de type `Cf` (ex. U+200B),
  apostrophes typographiques (’ ‘ ` ´) ramenées à `'`, trim, espaces
  multiples réduits à une seule espace ; pour la forme normalisée :
  décomposition NFKD sans marques combinantes (accents retirés), minuscules.
- titre : retrait itératif des groupes finaux entre parenthèses/crochets
  classés suffixe de version — contenu égal ou commençant par une version
  Taylor (« taylor's version »), « remaster(ed) », ou commençant par
  live/acoustic/radio edit/extended version/demo/instrumental — ou marqueur
  featuring (feat./ft./featuring). Les autres groupes finaux sont des
  sous-titres porteurs du titre (« Habits (Stay High) ») et sont conservés.
  Les suffixes hors parenthèses (« - remastered », « Radio Edit » en fin de
  titre nu) ne sont pas retirés : seuls les suffixes entre parenthèses/
  crochets entrent dans la règle. Un marqueur feat./ft./featuring en ligne
  dans le titre coupe le titre principal à ce marqueur ; la suite est
  consignée comme artistes featuring quand elle est séparable.
  Les segments retirés sont consignés dans `suffixes_retires`.
- artiste : le marqueur featuring (`featuring`, `feat.`, `ft.`) sépare
  l'artiste principal (avant le marqueur) des artistes featuring (après,
  séparés sur `&`, `,` puis `and`, chaque nom normalisé). Le biton `&` est
  conservé tel quel dans `artiste_principal_normalise` quand il précède le
  marqueur (cocrédit « David Guetta & Bebe Rexha ») : il ne sépare pas un
  featuring, mais la ligne est alors marquée `artiste_featuring_non_separe`.
  Même motif pour un cocrédit en ` x ` ou « with » non séparé par marqueur.
- ISRC : recherche récursive d'une clé contenant « isrc » (casse libre) dans
  l'entrée ; valeur non vide retenue, chemin JSON consigné dans la
  provenance. Sinon `isrc` vaut null et le motif `isrc_absent_source` est
  porté — jamais d'ISRC inventé.

Requêtes émises par ligne (`requetes`), dans l'ordre des stratégies §2.3 :
1. `isrc` si un ISRC a été trouvé : `isrc:<code>` ;
2. `titre_artiste` : `recording:"<titre normalise>" AND artist:"<artiste
   principal normalise>"` (chaînes Lucene échappées : `\` et `"` doublés) ;
3. variante `titre_artiste` sans retrait de featuring, émise seulement si un
   featuring a été retiré du titre ou de l'artiste : titre avant retrait du
   featuring en ligne et crédit artiste complet normalisé (marqueur inclus).

Sortie : JSON trié par `chanson_id`, écrit en UTF-8, indentation 2, newline
final — rejeu à l'octet près tant que les entrées ne changent pas. La
partition est fermée : le script échoue bruyamment si le total lu diffère de
`summary.distinct_song_identities_acquired`, si un id est en double, si un
titre ou un artiste est vide après normalisation, ou si un sha256 de shard
du manifeste ne correspond pas au fichier lu.

Rejeu (sans réseau) :
    python3 corpus/pop/tools/normalisation_musicbrainz.py
    python3 corpus/pop/tools/normalisation_musicbrainz.py --out <rejeu>.json
    sha256sum corpus/pop/genre/musicbrainz-requetes.json <rejeu>.json
"""

import argparse
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
MANIFEST_DEFAULT = ROOT / "manifest.json"
OUT_DEFAULT = ROOT / "genre" / "musicbrainz-requetes.json"

FEATURING_MARKER = re.compile(
    r"\b(?:featuring|feat\.|ft\.|feat|ft)(?=\s|$)", re.IGNORECASE
)
INLINE_TITLE_FEATURING = re.compile(
    r"\s*[-–—]?\s*\b(?:featuring|feat\.|ft\.|feat|ft)(?=\s|$)", re.IGNORECASE
)
TRAILING_GROUP = re.compile(r"\s*[\(\[]([^\[\]\(\)]*)[\)\]]\s*$")
VERSION_PREFIXES = (
    "live",
    "acoustic",
    "radio edit",
    "extended version",
    "demo",
    "instrumental",
)
TYPO_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'", "ʼ": "'"})


def clean_text(text: str) -> str:
    """Supprime les invisibles Cf, ramène les apostrophes, trim et espaces."""
    without_invisible = "".join(
        ch for ch in text if unicodedata.category(ch) != "Cf"
    )
    unified = without_invisible.translate(TYPO_APOSTROPHES)
    return re.sub(r"\s+", " ", unified).strip()


def strip_accents_lower(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    return without_marks.lower()


def normalise(text: str) -> str:
    return strip_accents_lower(clean_text(text))


def escape_lucene_phrase(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def split_featuring_names(segment: str) -> list:
    parts = re.split(r"\s*&\s*|\s*\+\s*|,\s*|\s+and\s+", segment.strip())
    names = []
    for part in parts:
        name = normalise(part)
        if name and name not in names:
            names.append(name)
    return names


def is_version_suffix(inner_normalised: str) -> bool:
    inner = inner_normalised.strip()
    if "taylor's version" in inner or inner.startswith("taylor"):
        return True
    if "remaster" in inner:
        return True
    return any(
        inner == prefix or inner.startswith(prefix + " ")
        for prefix in VERSION_PREFIXES
    )


def normalise_title(raw_title: str):
    """Retourne (titre_normalise, suffixes_retires, noms_featuring_titre,
    titre_avant_featuring_en_ligne_normalise)."""
    work = clean_text(raw_title)
    removed = []

    while True:
        match = TRAILING_GROUP.search(work)
        if not match:
            break
        inner = match.group(1).strip()
        inner_norm = strip_accents_lower(inner)
        is_featuring = bool(FEATURING_MARKER.search(inner))
        if is_featuring or is_version_suffix(inner_norm):
            removed.append(inner)
            work = work[: match.start()].strip()
        else:
            break

    featuring_names = []
    # Un groupe featuring final déjà retiré ci-dessus alimente les noms.
    for segment in removed:
        if FEATURING_MARKER.search(segment):
            after = FEATURING_MARKER.split(segment, maxsplit=1)[-1].lstrip(". ")
            featuring_names.extend(split_featuring_names(after))

    before_inline = normalise(work)
    inline = INLINE_TITLE_FEATURING.search(work)
    title_before_inline_cut = before_inline
    if inline:
        after = work[inline.end() :].lstrip(". ")
        principal = normalise(work[: inline.start()])
        removed.append(clean_text(work[inline.start() :].lstrip("-–— ")))
        for name in split_featuring_names(after):
            if name not in featuring_names:
                featuring_names.append(name)
        return principal, removed, featuring_names, title_before_inline_cut
    return before_inline, removed, featuring_names, title_before_inline_cut


def normalise_artist(raw_artist: str):
    """Retourne (principal_normalise, complets_normalise, noms_featuring)."""
    work = clean_text(raw_artist)
    complete = normalise(work)
    marker = FEATURING_MARKER.search(work)
    if not marker:
        return complete, complete, []
    principal = normalise(work[: marker.start()])
    featuring_names = split_featuring_names(work[marker.end() :].lstrip(". "))
    return principal, complete, featuring_names


def find_isrc(entry: dict):
    """Recherche récursive d'une clé contenant « isrc » ; (valeur, chemin)."""
    results = []

    def walk(node, path):
        if isinstance(node, dict):
            for key in sorted(node.keys()):
                value = node[key]
                child_path = f"{path}.{key}" if path else key
                if "isrc" in key.lower() and isinstance(value, str) and value.strip():
                    results.append((value.strip(), child_path))
                walk(value, child_path)
        elif isinstance(node, list):
            for index, item in enumerate(node):
                walk(item, f"{path}[{index}]")

    walk(entry, "")
    if not results:
        return None, None
    return results[0]


def has_unseparated_co_credit(principal_normalise: str) -> bool:
    return (
        " & " in f" {principal_normalise} "
        or " x " in f" {principal_normalise} "
        or " with " in f" {principal_normalise} "
    )


def build_line(entry: dict, shard_relpath: str) -> dict:
    titre_normalise, suffixes_retires, titre_featuring, titre_sans_retrait = (
        normalise_title(entry["title"])
    )
    principal, complet, artiste_featuring = normalise_artist(entry["artist"])
    if not titre_normalise or not principal:
        raise SystemExit(
            f"ERREUR: titre ou artiste vide après normalisation pour {entry['id']!r}"
        )

    featuring = []
    for name in titre_featuring + artiste_featuring:
        if name not in featuring:
            featuring.append(name)

    isrc_value, isrc_path = find_isrc(entry)
    requetes = []
    if isrc_value:
        requetes.append({"strategie": "isrc", "requete": f"isrc:{isrc_value}"})
    requetes.append(
        {
            "strategie": "titre_artiste",
            "requete": (
                f'recording:"{escape_lucene_phrase(titre_normalise)}"'
                f' AND artist:"{escape_lucene_phrase(principal)}"'
            ),
        }
    )
    featuring_retire = bool(titre_featuring or artiste_featuring)
    if featuring_retire:
        requetes.append(
            {
                "strategie": "titre_artiste",
                "requete": (
                    f'recording:"{escape_lucene_phrase(titre_sans_retrait)}"'
                    f' AND artist:"{escape_lucene_phrase(complet)}"'
                ),
            }
        )

    champs_absents = []
    if not isrc_value:
        champs_absents.append("isrc_absent_source")
    if has_unseparated_co_credit(principal):
        champs_absents.append("artiste_featuring_non_separe")

    return {
        "chanson_id": entry["id"],
        "work_key": entry["work_key"],
        "titre_original": entry["title"],
        "artiste_original": entry["artist"],
        "titre_normalise": titre_normalise,
        "artiste_principal_normalise": principal,
        "artistes_featuring": featuring,
        "isrc": isrc_value,
        "requetes": requetes,
        "champs_absents": champs_absents,
        "suffixes_retires": suffixes_retires,
        "provenance": {
            "manifest": "corpus/pop/manifest.json",
            "shard": f"corpus/pop/{shard_relpath}",
            "champs_lus": ["id", "work_key", "title", "artist"],
            "recherche_isrc_recursive": "cles contenant 'isrc' (casse libre) sur l'entree entiere",
            "chemin_isrc": isrc_path,
        },
    }


def load_entries(manifest_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_total = manifest["summary"]["distinct_song_identities_acquired"]
    lines = []
    seen_ids = set()
    for shard in manifest["entry_shards"]:
        shard_path = ROOT / shard["path"]
        digest = hashlib.sha256(shard_path.read_bytes()).hexdigest()
        if digest != shard["sha256"]:
            raise SystemExit(
                f"ERREUR: sha256 du shard {shard['path']} != manifeste "
                f"({digest} != {shard['sha256']})"
            )
        with gzip.open(shard_path, "rt", encoding="utf-8") as handle:
            entries = json.load(handle)
        if len(entries) != shard["entries"]:
            raise SystemExit(
                f"ERREUR: shard {shard['path']} : {len(entries)} entrées lues, "
                f"{shard['entries']} déclarées au manifeste"
            )
        for entry in entries:
            if entry["id"] in seen_ids:
                raise SystemExit(f"ERREUR: id en double {entry['id']!r}")
            seen_ids.add(entry["id"])
            lines.append(build_line(entry, shard["path"]))
    lines.sort(key=lambda line: line["chanson_id"])
    if len(lines) != expected_total:
        raise SystemExit(
            f"ERREUR: partition non fermée : {len(lines)} lignes produites, "
            f"{expected_total} déclarées au manifeste"
        )
    return lines, expected_total


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--manifest",
        type=Path,
        default=MANIFEST_DEFAULT,
        help="manifeste du catalogue (défaut: corpus/pop/manifest.json)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=OUT_DEFAULT,
        help="fichier de sortie JSON (défaut: corpus/pop/genre/musicbrainz-requetes.json)",
    )
    args = parser.parse_args(argv)

    lines, total = load_entries(args.manifest)
    payload = json.dumps(lines, ensure_ascii=False, indent=2) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(payload, encoding="utf-8")

    motifs = Counter()
    for line in lines:
        motifs.update(line["champs_absents"])
    print(f"total={len(lines)} (manifeste: {total})")
    print(f"avec_isrc={sum(1 for line in lines if line['isrc'])}")
    print(f"avec_featuring_retire={sum(1 for line in lines if line['artistes_featuring'])}")
    print(f"avec_suffixe_version_retire={sum(1 for line in lines if line['suffixes_retires'])}")
    for motif in sorted(motifs):
        print(f"champs_absents.{motif}={motifs[motif]}")
    print(f"requetes_total={sum(len(line['requetes']) for line in lines)}")
    print(f"ecrit={args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
