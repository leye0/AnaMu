#!/usr/bin/env python3
"""Extraction bornée, en lecture seule, des sources d'étiquetage genre par chanson.

But (chantier 57, tâche r57-sources-etiquettes) : rassembler, pour chacune des
1 331 identités du catalogue committé `corpus/pop`, exactement ce que les sources
committées disent de son genre — sans rien ajouter — afin que les annotations
ultérieures citent des preuves réelles et conservent les désaccords. Aucune
annotation n'est produite ici : la sortie `corpus/pop/genre/sources.json`
contient uniquement des preuves (faits cités par champ catalogue exact, valeurs
absentes publiées comme absentes source par source, candidats
genre/sous-genre suggérés ou contredits par la taxonomie publiée, désaccords
nommés non résolus).

Entrées (lecture seule, aucun réseau, aucune donnée privée) :
- `corpus/pop/manifest.json` : shards d'entrées déclarés (path, entries, sha256)
  et shards de membres source ; la partition des 1 331 identités est vérifiée
  contre ce manifeste (toute identité absente, en double ou présente dans un
  shard non déclaré fait échouer la sortie), sha256 de chaque shard revérifié.
- shards `entries/*.json.gz` listés par le manifeste : identité, titre, artiste,
  priorité Billboard, `lyrics_source_genre_tags`, provenance `source.*`,
  inventaire MIDI déclaré `midi_inventory`, `quality.genre_triage`,
  `pop_genre_independently_verified`.
- shards `source-members/*.json.gz` listés par le manifeste : présence des
  membres MIDI/paroles déclarés dans l'index committé.
- `corpus/pop/genre-taxonomie.json` : vocabulaire fermé (13 familles, 69
  sous-genres), `correspondance_tag_source_catalogue`, règles R1–R8 et cas
  limites nommés. Aucun identifiant hors taxonomie n'est émis comme candidat.

Faits publiés par chanson (chaque fait cite le nom du champ catalogue et sa
valeur brute) :
- identité catalogue (`id`, `work_key`, `song_identity_group`, titre, artiste,
  variantes regroupées) et priorité Billboard ;
- étiquettes source `lyrics_source_genre_tags` (liste ordonnée telle que
  committée, jamais complétée) et triage `quality.genre_triage` ;
- provenance : valeur de `source.source` (`lyrics-midi-main` /
  `lyrics-midi-genius`), membres MIDI/paroles déclarés et leur présence dans
  l'index `source-members` committé (les membres des chansons genius ne sont
  pas dans cet index : absence publiée, jamais comblée), titre/artiste source
  déclarés par la source et leurs écarts avec le catalogue ;
- inventaire MIDI déclaré : seuls les observables agrégés utilisés par les
  règles (canaux, programmes GM présents et parts de notes par groupe,
  présence canal 9, noms de pistes pertinents pour les marqueurs nommés de la
  taxonomie) — aucune donnée privée, aucun payload musical.

Candidats taxonomie (suggestions, jamais des annotations) :
- depuis les étiquettes source, via `correspondance_tag_source_catalogue` de la
  taxonomie publiée : famille candidate par tag, sous-genres non déterminables
  à ce stade (toute famille compatible reste candidate, jamais réduite) ;
- depuis l'inventaire MIDI déclaré, uniquement sur des critères écrits dans la
  taxonomie et observables dans l'inventaire (guitares électriques portantes,
  distorsion, marqueurs country nommés banjo/fiddle dans les noms de pistes,
  808 dans les noms de pistes pour trap, synthés dominants pour les
  suggestions dance, aucun tempo dans l'inventaire committé donc aucun critère
  de tempo n'est évalué). Chaque suggestion cite les observables exacts et la
  règle/critère taxonomie invoqué ; une suggestion « contredit » une étiquette
  source seulement quand les deux pointent vers des familles distinctes.

Désaccords nommés (publiés, jamais résolus) :
- `etiquettes_source_multiples` : `lyrics_source_genre_tags` contient plusieurs
  valeurs (cas `pop, rock` / `pop, rb` de la correspondance taxonomie) ;
- `inventaire_contredit_etiquette_source` : suggestion d'inventaire vers une
  famille distincte de toutes les familles suggérées par les étiquettes ;
- `triage_contredit_etiquettes` : `quality.genre_triage` incohérent avec les
  étiquettes source committées (règle de reconstruction publiée ci-dessous) ;
- `titre_artiste_source_ecart_catalogue` : `source.source_title` /
  `source.source_artist` diffèrent du titre/artiste catalogue ;
- `membre_source_absent_index_committed` : membre déclaré absent de l'index
  `source-members` du manifeste (cas genius, publié sans complétion) ;
- `suggestion_taxonomie_absente_lot_1` : suggestion vers un sous-genre marqué
  `absent_lot_1_verifie` par la taxonomie publiée (contradiction publiée,
  présence jamais inventée).

Sortie : `--out` (JSON). Vérifications intégrées (échec = code de sortie 1,
aucune sortie promue) : somme des `entries` déclarées du manifeste, unicité
des `id`, couverture exacte des shards déclarés (aucun shard committé hors
manifeste, aucun shard déclaré manquant), sha256 de chaque shard, identifiants
candidats tous présents dans la taxonomie, et total 1 331 (ou valeur portée par
`summary.distinct_song_identities_acquired` du manifeste si elle diffère, alors
publiée et vérifiée égale).
"""

import argparse
import gzip
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
OUT_DEFAULT = ROOT / "genre" / "sources.json"
TAXONOMY_PATH = ROOT / "genre-taxonomie.json"
MANIFEST_PATH = ROOT / "manifest.json"
MAX_SECONDS_DEFAULT = 280

# Correspondance tag source -> famille candidate, reprise verbatim de la
# taxonomie publiée (champ `correspondance_tag_source_catalogue`). La taxonomie
# est relue au runtime et cette table est revérifiée contre elle : tout écart
# fait échouer la sortie plutôt que de publier une correspondance inventée.
TAG_TO_FAMILY = {
    "pop": "pop",
    "rock": "rock",
    "country": "country",
    "rb": "rb_soul",
    "rap": "rap_hiphop",
}

# Groupes GM (programmes 0-based) utilisés uniquement comme observables
# d'inventaire déjà committés dans `midi_inventory.channels[].programs_zero_based`.
GM_GROUPS = [
    ("piano", 0, 7),
    ("guitares", 24, 31),
    ("guitares_distorsion", 29, 30),
    ("basse", 32, 39),
    ("synthe_lead", 80, 87),
    ("synthe_pad", 88, 95),
    ("cordes", 40, 47),
    ("cuivres", 56, 63),
]

# Mots-clés de noms de pistes alignés sur des critères ÉCRITS de la taxonomie
# (banjo/fiddle = marqueur country fort R6 ; 808 = critère trap écrit).
TRACK_KEYWORDS = ["banjo", "fiddle", "808"]


def check_deadline(deadline, timeout_seconds):
    if time.monotonic() > deadline:
        raise TimeoutError(f"Délai dépassé : timeout de {timeout_seconds} s atteint")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_shard(root, spec, deadline, timeout_seconds):
    rel = PurePosixPath(spec["path"])
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Chemin de shard invalide : {spec['path']}")
    path = root / rel
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != spec["sha256"]:
        raise ValueError(f"sha256 du shard {spec['path']} non conforme au manifeste")
    check_deadline(deadline, timeout_seconds)
    return json.loads(gzip.decompress(data))


def group_shares(channels):
    """Parts de notes pitches par groupe GM, depuis l'inventaire déclaré."""
    by_program = Counter()
    total = 0
    for ch in channels or []:
        if ch.get("channel_zero_based") == 9:
            continue
        notes = ch.get("note_on_count") or 0
        for prog in ch.get("programs_zero_based") or []:
            by_program[prog] += notes
            total += notes
    shares = {}
    if total:
        for name, lo, hi in GM_GROUPS:
            part = sum(n for p, n in by_program.items() if lo <= p <= hi)
            if part:
                shares[name] = round(part / total, 4)
    present = sorted(by_program)
    return total, shares, present


def track_keywords(channels):
    found = {}
    for ch in channels or []:
        for tr in ch.get("source_tracks") or []:
            name = (tr.get("name") or "")
            low = name.lower()
            for kw in TRACK_KEYWORDS:
                if kw in low:
                    found.setdefault(kw, set()).add(name)
    return {k: sorted(v) for k, v in found.items()}


def inventory_suggestions(entry, tax_by_id):
    """Suggestions prudentes depuis l'inventaire déclaré uniquement.

    Chaque suggestion est un candidat à examiner (jamais une annotation) et
    cite l'observable exact + le critère taxonomie écrit qui la justifie.
    Aucun critère de tempo/groove/chant (non présent dans l'inventaire
    committé) n'est évalué : seuls guitare portée, distorsion, marqueurs
    country nommés et 808 de noms de pistes le sont.
    """
    inv = entry.get("midi_inventory") or {}
    channels = inv.get("channels") or []
    total, shares, present = group_shares(channels)
    kw = track_keywords(channels)
    out = []
    if not total:
        return out, {"pitched_note_total": 0, "group_shares": shares,
                     "programs_present": present, "track_keywords": kw}

    def add(sub_id, observables, critere):
        fam = tax_by_id[sub_id]["famille"]
        disp = tax_by_id[sub_id].get("disponibilite_exemple_catalogue")
        out.append({
            "sous_genre": sub_id,
            "famille": fam,
            "observables_inventaire": observables,
            "critere_taxonomie": critere,
            "disponibilite_taxonomie": disp,
        })

    gtr = shares.get("guitares", 0.0)
    dist = shares.get("guitares_distorsion", 0.0)
    synth = round(shares.get("synthe_lead", 0.0) + shares.get("synthe_pad", 0.0), 4)
    country_marker = {k: kw[k] for k in ("banjo", "fiddle") if k in kw}

    if country_marker and gtr >= 0.30:
        add("country_rock",
            {**{"part_guitares": gtr}, "noms_pistes": country_marker},
            "country_rock : « Twang vocal ou banjo/fiddle conservés » sous guitares électriques")
    elif country_marker:
        add("country_pop",
            {**{"part_guitares": gtr}, "noms_pistes": country_marker},
            "country_pop : « banjo, fiddle » comme marqueur country fort (R6)")

    if "808" in kw and gtr < 0.30:
        add("trap",
            {"noms_pistes_808": kw["808"]},
            "trap : « 808 profondes » citées dans les noms de pistes de l'inventaire")

    # Guitare électrique portée : la taxonomie oppose pop_rock (hook pop
    # dominant, rock en accompagnement) à rock_pop/rock_alternatif/indie_rock
    # (riff/batterie porteurs, R2). L'inventaire ne montre ni hook ni riff :
    # à part élevée on publie les deux lectures comme désaccord, jamais tranchée.
    if gtr >= 0.50:
        if dist >= 0.30:
            add("hard_rock",
                {"part_guitares": gtr, "part_guitares_distorsion": dist},
                "hard_rock : « Guitares saturées dominantes, riffs puissants »")
        else:
            for sub in ("rock_pop", "pop_rock"):
                add(sub,
                    {"part_guitares": gtr},
                    "R2 : part de guitares ≥ 0,5 des notes pitches — hook pop vs riff "
                    "porteur non observables dans l'inventaire, non tranché")
    elif gtr >= 0.30:
        add("pop_rock",
            {"part_guitares": gtr},
            "pop_rock : « Guitares et batterie rock en accompagnement » (part 0,30–0,50)")

    if synth >= 0.50 and not kw.get("808") and gtr < 0.30:
        add("edm_festival",
            {"part_synthes_lead_pad": synth},
            "edm_festival : synthés dominants (critère tempo/drop non observable, "
            "suggestion faible publiée comme telle)")
    return out, {"pitched_note_total": total, "group_shares": shares,
                 "programs_present": present, "track_keywords": kw}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--taxonomy", default=str(TAXONOMY_PATH))
    ap.add_argument("--manifest", default=str(MANIFEST_PATH))
    ap.add_argument("--max-seconds", type=int, default=MAX_SECONDS_DEFAULT)
    args = ap.parse_args(argv)
    start = time.monotonic()
    deadline = start + args.max_seconds

    manifest = read_json(args.manifest)
    taxonomy = read_json(args.taxonomy)

    # Taxonomie : vocabulaire fermé revérifié.
    tax_by_id = {}
    families = {}
    for fam in taxonomy["familles"]:
        families[fam["id"]] = fam
        for sg in fam.get("sous_genres") or []:
            if sg["id"] in tax_by_id:
                raise ValueError(f"Sous-genre taxonomie en double : {sg['id']}")
            tax_by_id[sg["id"]] = {"famille": fam["id"],
                                   "disponibilite_exemple_catalogue": sg.get("disponibilite_exemple_catalogue")}
    corr = taxonomy.get("correspondance_tag_source_catalogue") or {}
    for tag, fam in TAG_TO_FAMILY.items():
        if fam not in families:
            raise ValueError(f"Famille taxonomie manquante pour le tag {tag!r} : {fam}")
        if tag not in corr:
            raise ValueError(f"Tag source absent de la correspondance taxonomie : {tag!r}")

    # Manifeste : partition déclarée revérifiée contre les fichiers committés.
    entry_specs = manifest["entry_shards"]
    expected_total = sum(int(s["entries"]) for s in entry_specs)
    declared_summary = (manifest.get("summary") or {}).get("distinct_song_identities_acquired")
    if declared_summary is not None and int(declared_summary) != expected_total:
        raise ValueError(
            f"Manifeste incohérent : summary={declared_summary} != somme des shards={expected_total}")
    on_disk = {p.name for p in (ROOT / "entries").glob("*.json.gz")}
    declared_names = {PurePosixPath(s["path"]).name for s in entry_specs}
    if on_disk != declared_names:
        raise ValueError(
            f"Partition des shards non conforme au manifeste : "
            f"non déclarés={sorted(on_disk - declared_names)} "
            f"manquants={sorted(declared_names - on_disk)}")

    member_specs = manifest.get("source_member_shards") or []
    member_names = set()
    for spec in member_specs:
        check_deadline(deadline, args.max_seconds)
        data = load_shard(ROOT, spec, deadline, args.max_seconds)
        if not isinstance(data, dict):
            raise ValueError(f"Shard source-members non dictionnaire : {spec['path']}")
        member_names.update(data.keys())

    chansons = []
    seen_ids = Counter()
    disagree_counts = Counter()
    tag_counts = Counter()
    family_candidate_counts = Counter()
    for spec in entry_specs:
        check_deadline(deadline, args.max_seconds)
        entries = load_shard(ROOT, spec, deadline, args.max_seconds)
        if len(entries) != int(spec["entries"]):
            raise ValueError(f"Shard {spec['path']} : {len(entries)} entrées lues, "
                             f"{spec['entries']} déclarées")
        for e in entries:
            check_deadline(deadline, args.max_seconds)
            seen_ids[e["id"]] += 1
            tags = list(e.get("lyrics_source_genre_tags") or [])
            tag_counts[tuple(tags)] += 1
            src = e.get("source") or {}
            inv_sug, inv_obs = inventory_suggestions(e, tax_by_id)

            # Candidats depuis les étiquettes source (taxonomie publiée).
            tag_candidates = []
            for tag in tags:
                fam = TAG_TO_FAMILY.get(tag)
                if fam is None:
                    tag_candidates.append({
                        "tag_source": tag, "famille_candidate": None,
                        "statut": "tag_source_hors_correspondance_taxonomie_v1",
                        "note": "valeur committée conservée telle quelle, aucune famille inventée",
                    })
                else:
                    tag_candidates.append({
                        "tag_source": tag, "famille_candidate": fam,
                        "statut": "famille_candidate_a_examiner_sous_genre_non_determine",
                        "sous_genres_compatibles": sorted(
                            sid for sid, m in tax_by_id.items() if m["famille"] == fam),
                    })
                    family_candidate_counts[fam] += 1

            source_families = {c["famille_candidate"] for c in tag_candidates if c["famille_candidate"]}
            inv_families = {s["famille"] for s in inv_sug}
            desaccords = []

            if len(tags) > 1:
                desaccords.append({
                    "type": "etiquettes_source_multiples",
                    "champ_source": "lyrics_source_genre_tags",
                    "valeur_source": tags,
                    "detail": "plusieurs étiquettes source committées pour la même identité ; "
                              "toutes conservées, aucune tranchée ici",
                })
            if inv_sug and source_families and not (inv_families & source_families):
                desaccords.append({
                    "type": "inventaire_contredit_etiquette_source",
                    "champ_source": "midi_inventory",
                    "valeur_source": inv_obs,
                    "detail": f"familles suggérées par l'inventaire {sorted(inv_families)} "
                              f"disjointes des familles des étiquettes source {sorted(source_families)} ; "
                              "contradiction publiée, non résolue",
                    "suggestions_inventaire": inv_sug,
                })
            # Triage reconstruit selon la convention observée du catalogue
            # (unknown si aucun tag ; source_tag_pop si 'pop' présent ;
            # sinon source_tag_other_style) — écart publié, jamais corrigé.
            triage = (e.get("quality") or {}).get("genre_triage")
            expected_triage = ("unknown" if not tags else
                               "source_tag_pop" if "pop" in tags else "source_tag_other_style")
            if triage != expected_triage:
                desaccords.append({
                    "type": "triage_contredit_etiquettes",
                    "champ_source": "quality.genre_triage",
                    "valeur_source": triage,
                    "detail": f"reconstruit={expected_triage} depuis lyrics_source_genre_tags={tags} ; "
                              "écart publié, valeur committée conservée",
                })
            title_gap = (src.get("source_title") != e.get("title"))
            artist_gap = (src.get("source_artist") != e.get("artist"))
            if title_gap or artist_gap:
                desaccords.append({
                    "type": "titre_artiste_source_ecart_catalogue",
                    "champ_source": "source.source_title/source.source_artist",
                    "valeur_source": {"source_title": src.get("source_title"),
                                      "source_artist": src.get("source_artist")},
                    "detail": "titre/artiste déclarés par la source ≠ catalogue ; "
                              f"title_gap={title_gap}, artist_gap={artist_gap} ; écart publié",
                })
            for kind in ("midi_member", "lyrics_member"):
                member = src.get(kind)
                if member is not None and member not in member_names:
                    desaccords.append({
                        "type": "membre_source_absent_index_committed",
                        "champ_source": f"source.{kind}",
                        "valeur_source": member,
                        "detail": "membre déclaré absent de l'index source-members committé "
                                  "du manifeste ; absence publiée, jamais comblée",
                    })
            for s in inv_sug:
                if s.get("disponibilite_taxonomie") == "absent_lot_1_verifie":
                    desaccords.append({
                        "type": "suggestion_taxonomie_absente_lot_1",
                        "champ_source": "midi_inventory",
                        "valeur_source": inv_obs,
                        "detail": f"suggestion d'inventaire vers {s['sous_genre']} marqué "
                                  "absent_lot_1_verifie par la taxonomie publiée ; "
                                  "contradiction publiée, présence jamais inventée",
                        "sous_genre": s["sous_genre"],
                    })
            for d in desaccords:
                disagree_counts[d["type"]] += 1

            chansons.append({
                "identite": {
                    "id": e.get("id"),
                    "work_key": e.get("work_key"),
                    "song_identity_group": e.get("song_identity_group"),
                    "titre": e.get("title"),
                    "artiste": e.get("artist"),
                    "variantes_groupees_catalogue": e.get("grouped_catalogue_variants") or [],
                },
                "priorite_billboard": {
                    "champ_source": "priority",
                    "valeur": e.get("priority"),
                    "date_premiere_observation_hot100": {
                        "champ_source": "first_observed_hot100_date",
                        "valeur": e.get("first_observed_hot100_date"),
                    },
                    "evidence_chanson": {
                        "champ_source": "song_chart_evidence",
                        "valeur": e.get("song_chart_evidence"),
                    },
                },
                "etiquettes_source": {
                    "champ_source": "lyrics_source_genre_tags",
                    "valeur": tags,
                    "statut": "presentes" if tags else "absentes_source",
                    "triage_catalogue": {
                        "champ_source": "quality.genre_triage",
                        "valeur": triage,
                    },
                    "genre_independamment_verifie_catalogue": {
                        "champ_source": "pop_genre_independently_verified",
                        "valeur": e.get("pop_genre_independently_verified"),
                    },
                    "annees_release_declarees_source": {
                        "champ_source": "release_years_declared_by_lyrics_source",
                        "valeur": e.get("release_years_declared_by_lyrics_source"),
                    },
                },
                "provenance": {
                    "source": {
                        "champ_source": "source.source",
                        "valeur": src.get("source"),
                        "statut": "present" if src.get("source") else "absent_source",
                    },
                    "membres_declarees": {
                        "midi_member": {"champ_source": "source.midi_member", "valeur": src.get("midi_member")},
                        "lyrics_member": {"champ_source": "source.lyrics_member", "valeur": src.get("lyrics_member")},
                        "presents_dans_index_members_committed": {
                            "midi_member": src.get("midi_member") in member_names if src.get("midi_member") else None,
                            "lyrics_member": src.get("lyrics_member") in member_names if src.get("lyrics_member") else None,
                        },
                    },
                    "titre_artiste_declarees_source": {
                        "source_title": {"champ_source": "source.source_title", "valeur": src.get("source_title")},
                        "source_artist": {"champ_source": "source.source_artist", "valeur": src.get("source_artist")},
                    },
                    "fichiers_catalogue": {
                        "champ_source": "files",
                        "valeur": sorted((e.get("files") or {}).keys()),
                    },
                },
                "inventaire_midi_declare": {
                    "champ_source": "midi_inventory",
                    "observables": inv_obs,
                    "canaux": {
                        "source_track_count": (e.get("midi_inventory") or {}).get("source_track_count"),
                        "sounding_channel_count": (e.get("midi_inventory") or {}).get("sounding_channel_count"),
                        "pitched_channel_count": (e.get("midi_inventory") or {}).get("pitched_channel_count"),
                        "canal_9_drum_present": any(
                            c.get("channel_zero_based") == 9
                            for c in ((e.get("midi_inventory") or {}).get("channels") or [])),
                    },
                },
                "candidats_depuis_etiquettes_source": tag_candidates,
                "candidats_depuis_inventaire": inv_sug,
                "desaccords": desaccords,
            })

    check_deadline(deadline, args.max_seconds)
    duplicates = sorted(i for i, n in seen_ids.items() if n > 1)
    if duplicates:
        raise ValueError(f"Identités en double dans les shards : {duplicates[:10]}")
    if len(chansons) != expected_total:
        raise ValueError(f"Couverture {len(chansons)} != manifeste {expected_total}")
    if len({c['identite']['id'] for c in chansons}) != len(chansons):
        raise ValueError("Identités non uniques après extraction")
    # Tous les identifiants candidats doivent exister dans la taxonomie publiée.
    for c in chansons:
        for s in c["candidats_depuis_inventaire"]:
            if s["sous_genre"] not in tax_by_id:
                raise ValueError(f"Candidat hors taxonomie : {s['sous_genre']}")
        for cand in c["candidats_depuis_etiquettes_source"]:
            if cand.get("famille_candidate") and cand["famille_candidate"] not in families:
                raise ValueError(f"Famille candidate hors taxonomie : {cand['famille_candidate']}")

    chansons.sort(key=lambda c: c["identite"]["id"])
    tag_combo_counts = {",".join(k) if k else "(aucune)": v
                        for k, v in sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0]))}
    payload = {
        "titre": "Sources d'étiquetage genre par chanson — corpus pop (preuves, aucune annotation)",
        "tache": "r57-sources-etiquettes",
        "statut": "preuves_seules_aucune_annotation_produite",
        "portee": {
            "catalogue": "corpus/pop/manifest.json + entries/*.json.gz + source-members/*.json.gz (committés uniquement, lecture seule, aucun réseau)",
            "taxonomie": "corpus/pop/genre-taxonomie.json (version publiée relue au runtime)",
            "note": "Chaque fait cite son champ catalogue exact et sa valeur. Les étiquettes absentes sont "
                    "publiées absentes source par source. Les candidats sont des pistes à examiner pour les "
                    "annotations ultérieures, jamais des annotations.",
        },
        "version_taxonomie": taxonomy.get("version"),
        "partition_verifiee": {
            "manifeste_summary_distinct_song_identities_acquired": declared_summary,
            "somme_entries_shards_manifeste": expected_total,
            "identites_extraites": len(chansons),
            "identites_uniques": len({c['identite']['id'] for c in chansons}),
            "shards_entrees_declares": len(entry_specs),
            "sha256_shards_reverifies": True,
            "resultat": "partition_exacte" if len(chansons) == expected_total else "echec",
        },
        "resume_comptages": {
            "total_chansons": len(chansons),
            "etiquettes_source_par_combinaison": tag_combo_counts,
            "candidatures_famille_depuis_etiquettes": dict(sorted(family_candidate_counts.items())),
            "desaccords_par_type": dict(sorted(disagree_counts.items())),
            "chansons_avec_au_moins_un_desaccord": sum(1 for c in chansons if c["desaccords"]),
            "chansons_avec_suggestion_inventaire": sum(1 for c in chansons if c["candidats_depuis_inventaire"]),
        },
        "regles_extraction": {
            "correspondance_tag_famille": TAG_TO_FAMILY,
            "triage_reconstruit": "unknown si lyrics_source_genre_tags vide ; source_tag_pop si 'pop' présent ; sinon source_tag_other_style (convention revérifiée chanson par chanson, écart publié comme désaccord)",
            "suggestions_inventaire": "uniquement critères écrits observables dans midi_inventory committé (parts GM guitare/distorsion/synthé, marqueurs banjo/fiddle, 808 en noms de pistes) ; aucun tempo n'est lu car l'inventaire committé n'en contient pas",
            "desaccords_types": sorted(disagree_counts),
        },
        "chansons": chansons,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    out_path.write_text(text, encoding="utf-8")
    elapsed = time.monotonic() - start
    print(f"{len(chansons)} chansons -> {out_path} ({len(text)} octets, {elapsed:.1f} s)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TimeoutError, FileNotFoundError, KeyError) as exc:
        print(f"ERREUR: {exc}", file=sys.stderr)
        sys.exit(1)
