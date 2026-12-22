"""Lookup bidirectionnel déterministe sur le lot pop Billboard (chantier 54).

Module mince au-dessus de :mod:`anamu.trait_index` (schéma
``anamu.trait-index/1`` inchangé) : l'index du lot se construit depuis les
projections committées de 54.5 (``corpus/pop/lot100/projections.json``,
rapports complets purgés — aucune ré-analyse, aucun MIDI lu), puis sert les
deux sens de consultation sur le lot exclusivement :

(a) groupe → traits : pour un genre source, une année ou plage d'années de
    classement, ou un artiste présent dans le lot, les facettes de traits
    surreprésentées dans le groupe par rapport au reste du lot, avec effectif
    de chansons concernées, médianes et lift — jamais un pourcentage sans son
    dénominateur, jamais un lift sous le seuil publié ;
(b) traits → groupe : à partir d'un faisceau de traits, les chansons, artistes
    et genres sources les plus proches, avec distances déterministes et
    explicables, effectifs et limites.

Garanties opposables :

* déterminisme : mêmes projections → mêmes réponses, tris stables publiés ;
  aucun score LLM, aucun classement non reproductible ;
* chaque réponse cite ses sources : titre, artiste, sha256 du MIDI et preuve
  Billboard datée (date, rang) — jamais de passage copié d'une œuvre source ;
* l'année est toujours libellée « année de classement » (première observation
  Hot 100), jamais année de sortie ;
* aucun pourcentage n'est publié sans son dénominateur (fractions ``k/N``
  publiées partout, aucun symbole pour-cent dans les réponses JSON) ;
* fiabilité par effectifs (r59) : une ligne principale ne porte que des
  facettes portées par au moins ``MIN_PRINCIPAL_FACET_SONGS`` (3) chansons
  du groupe ; les facettes sous ce seuil sont publiées à part, dans le bloc
  ``effectif_unitaire`` (descriptive, non caractéristique, aucun lift) — le
  tri principal ne peut donc plus être dominé par un lift fondé sur 1 ou 2
  chansons (cas Taylor Swift / lift 11,375 du rejeu r54 : ``1/8`` contre
  ``1/91``, sorti des lignes principales en r59) ;
* effectif trop faible → refus nommé (``effectif_faible`` et consorts), pas
  de lift inventé ; reste du lot trop faible pour un lift → ``lift`` nul avec
  motif nommé, pas de division par zéro déguisée en infinité ; un lift n'est
  publié que si la facette est portée par au moins
  ``MIN_REST_FACET_SONGS_FOR_LIFT`` (3) chansons du reste ;
* seuils publiés dans chaque réponse (bloc ``seuil``, constantes du module) :
  ``MIN_GROUP_SONGS`` relevé de 5 à 8 et ``MIN_REST_SONGS_FOR_LIFT`` de 5 à
  20 pour le corpus entier — en dessous de 8 chansons, une facette à k=3
  resterait la majorité d'un micro-groupe et un lift y serait du bruit ; le
  reste d'au moins 20 chansons borne à 5 points l'effet d'une chanson sur
  la proportion du reste. Le seuil de groupe 8 est le relèvement maximal
  qui préserve le cas canonique Taylor Swift (8 chansons) rejoué par la
  garde r54/r59 ; les groupes de 5 à 7 chansons deviennent des refus
  nommés ``effectif_faible`` (élargir la requête). Sur le corpus entier
  (1 331 identités), ces bornes restent petites devant les effectifs
  visés (genres, décennies, artistes récurrents) ;
* les traits ``vocal_dependent`` sont exclus du lookup principal par défaut
  (identification vocale non validée sur MIDI seul) ; inclus seulement sur
  demande explicite, avec la limite répétée dans la réponse ;
* un sous-genre inféré n'est servi que s'il est présent comme inféré dans les
  projections (méthode et incertitude publiées) ; sinon refus nommé — aucune
  inférence de genre n'est fabriquée ici ;
* limites dans chaque réponse concernée : genre source non vérifié, vocal non
  validé, biais de sélection du lot (tranche la plus chartée/mieux étiquetée/
  mieux transcrite, non représentative).

Les métadonnées pop (genre source, année de classement, artiste normalisé,
preuve Billboard, sha256 MIDI) transitent par un bloc additif ``pop`` de
chaque pièce indexée, attaché via
:func:`anamu.trait_index.attach_extra_block` ; le schéma trait-index v1 et ses
consommateurs existants (``search``, ``save``/``load``) restent compatibles :
la clé inconnue est ignorée par ``search`` et préservée telle quelle.

API pure (voir ``corpus/pop/lot100/lookup.md`` pour la CLI bornée) :
:func:`build_pop_index`, :func:`lookup_by_genre`,
:func:`lookup_by_chart_year`, :func:`lookup_by_artist`,
:func:`lookup_by_trait_bundle` et le cœur générique :func:`lookup_group`.
Chaque fonction accepte un ``TraitIndex``, un dict de projections ou un
chemin vers ``projections.json``. Les refus sont rendus en dicts de statut
``refus`` (code nommé) ; passer ``strict=True`` lève alors
:class:`PopLookupRefused`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence, Union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu.trait_index import (  # noqa: E402
    INDEX_SCHEMA_VERSION, TraitIndex, attach_extra_block, slugify,
)
from anamu.trait_index import _functions_for, _trait_match_score  # noqa: E402

__all__ = [
    "POP_LOOKUP_SCHEMA_VERSION", "DEFAULT_PROJECTIONS_PATH",
    "MIN_GROUP_SONGS", "MIN_REST_SONGS_FOR_LIFT",
    "MIN_PRINCIPAL_FACET_SONGS", "MIN_REST_FACET_SONGS_FOR_LIFT",
    "CHART_YEAR_LABEL",
    "PopLookupRefused", "build_pop_index", "build_pop_index_from_data",
    "citation_for_piece", "lookup_group", "lookup_by_genre",
    "lookup_by_chart_year", "lookup_by_artist", "lookup_by_trait_bundle",
    "find_closest_songs", "main",
]

POP_LOOKUP_SCHEMA_VERSION = "anamu.pop-lookup/1"
DEFAULT_PROJECTIONS_PATH = Path(__file__).resolve().parents[2] / (
    "corpus/pop/lot100/projections.json")
CHART_YEAR_LABEL = "année de classement"
# Seuils r59, revus à la hausse pour le corpus entier (r54 : groupe 5, reste
# 5) et publiés dans chaque réponse (bloc ``seuil``). Justification dans la
# doc du module : groupe minimum 8, reste minimum pour un lift 20, facette
# principale minimum 3 chansons du groupe, facette du reste minimum 3
# chansons pour un lift.
MIN_GROUP_SONGS = 8
MIN_REST_SONGS_FOR_LIFT = 20
MIN_PRINCIPAL_FACET_SONGS = 3
MIN_REST_FACET_SONGS_FOR_LIFT = 3

GENRE_LIMIT = (
    "Genre source non vérifié indépendamment : les étiquettes de genre source "
    "sont publiées telles quelles (pop_genre_independently_verified=False), "
    "aucun genre n'est promu.")
VOCAL_LIMIT = (
    "Traits vocal_dependent exclus du lookup principal par défaut : "
    "l'identification vocale n'est pas validée sur MIDI seul (vocal non "
    "validé) ; les inclure demande include_vocal_dependent=True explicite.")
VOCAL_INCLUDED_LIMIT = (
    "Traits vocal_dependent inclus à la demande explicite : identification "
    "vocale non validée sur MIDI seul (vocal non validé), résultats à "
    "pondérer avec cette limite.")
YEAR_LIMIT = (
    "Année toujours libellée « année de classement » (première observation "
    "Hot 100), jamais année de sortie ; les années de sortie déclarées par "
    "la source de paroles restent séparées et non vérifiées.")
BIAS_LIMIT = (
    "Biais du lot : tranche la plus chartée (song_top5), la mieux étiquetée "
    "(pop dans les étiquettes de la source de paroles) et la mieux transcrite "
    "(sounding_channel_count >= 3, sha256 MIDI présent, premières "
    "observations Hot 100 les plus anciennes) — ni un échantillon "
    "représentatif du corpus, ni du Hot 100, ni de la pop.")
REPETITION_LIMIT = (
    "Répétitions mesurées seulement ; jamais nommées couplet/refrain ni "
    "promues en forme.")
PROVENANCE_LIMIT = (
    "Index construit depuis les projections committées de 54.5 (rapports "
    "complets purgés) : aucune ré-analyse, aucun MIDI lu ; les facettes sont "
    "au niveau agrégé kind/détecteur de la projection.")
MEDIAN_NOTE = (
    "Médiane des comptes portée sur les chansons du groupe portant la "
    "facette (absents exclus) ; médianes span/start/durée = médiane des "
    "médianes publiées par la projection pour ces chansons.")

IndexLike = Union[TraitIndex, Mapping[str, Any], str, Path]


def _seuil_block() -> dict:
    """Bloc ``seuil`` publié dans chaque réponse (constantes du module)."""
    return {
        "min_group_songs": MIN_GROUP_SONGS,
        "min_rest_songs_for_lift": MIN_REST_SONGS_FOR_LIFT,
        "min_principal_facet_songs": MIN_PRINCIPAL_FACET_SONGS,
        "min_rest_facet_songs_for_lift": MIN_REST_FACET_SONGS_FOR_LIFT,
        "regle": "En dessous du seuil d'effectif du groupe, la réponse est "
                 "un refus nommé sans aucun lift ; une ligne principale "
                 "exige une facette portée par au moins "
                 "min_principal_facet_songs chansons du groupe (les "
                 "facettes sous ce seuil sont publiées à part dans le bloc "
                 "effectif_unitaire, descriptif non caractéristique, sans "
                 "lift) ; un lift exige un reste d'au moins "
                 "min_rest_songs_for_lift chansons et une facette portée "
                 "par au moins min_rest_facet_songs_for_lift chansons du "
                 "reste, sinon lift nul avec motif nommé.",
    }


class PopLookupRefused(ValueError):
    """Refus nommé du lookup pop (code explicite en tête du message)."""


def _lot_limits(index: TraitIndex, extra: Sequence[str] = ()) -> list[str]:
    limits = [GENRE_LIMIT, YEAR_LIMIT, BIAS_LIMIT, REPETITION_LIMIT,
              PROVENANCE_LIMIT]
    declared = getattr(index, "pop_lot_limits", None)
    if isinstance(declared, list):
        for item in declared:
            if isinstance(item, str) and item and item not in limits:
                limits.append(item)
    for item in extra:
        if item not in limits:
            limits.append(item)
    return limits


def _num(value: Any) -> Optional[float]:
    return float(value) if isinstance(value, (int, float)) else None


def _median(values: Sequence[Any]) -> Optional[float]:
    vals = [float(v) for v in values if isinstance(v, (int, float))]
    return float(statistics.median(vals)) if vals else None


def _first(mapping: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if mapping.get(key) is not None:
            return mapping[key]
    return None


def _pop_block(proj: Mapping[str, Any], projections_path: Optional[Path],
               projections_sha: Optional[str]) -> dict:
    cat = proj.get("catalogue") if isinstance(proj.get("catalogue"), Mapping) else {}
    billboard = (_first(cat, "billboard_evidence", "preuve_billboard")
                 or _first(proj, "billboard_evidence", "preuve_billboard") or {})
    if not isinstance(billboard, dict):
        billboard = {}
    genre_tags = (_first(cat, "genre_source_tags", "genre_tags",
                          "lyrics_source_genre_tags")
                  or _first(proj, "genre_source_tags", "genre_tags") or [])
    if isinstance(genre_tags, str):
        genre_tags = [genre_tags]
    inferred = (_first(cat, "sous_genres_inferes", "inferred_subgenres")
                or _first(proj, "sous_genres_inferes", "inferred_subgenres") or [])
    summary = proj.get("traits_summary") if isinstance(
        proj.get("traits_summary"), Mapping) else {}
    return {
        "catalogue_id": proj.get("catalogue_id"),
        "rank_in_lot": proj.get("rank_in_lot"),
        "titre": _first(cat, "titre", "title") or proj.get("title"),
        "artiste": _first(cat, "artiste", "artist") or proj.get("artist"),
        "artiste_normalise": (
            _first(cat, "artiste_normalise", "artist_normalized")
            or slugify(_first(cat, "artiste", "artist") or "")),
        "genre_source_tags": [str(g) for g in genre_tags],
        "genre_source_non_verifie": True,
        "genre_triage": cat.get("genre_triage"),
        "sous_genres_inferes": [dict(s) for s in inferred
                                if isinstance(s, Mapping)],
        "chart_year": _first(cat, "chart_year", "annee_de_classement"),
        "chart_year_label": CHART_YEAR_LABEL,
        "first_observed_hot100_date": cat.get("first_observed_hot100_date"),
        "billboard_evidence": {
            "date": billboard.get("date"),
            "rank": billboard.get("rank"),
            "artist": billboard.get("artist") or billboard.get("artiste"),
            "title": billboard.get("title") or billboard.get("titre"),
        },
        "midi_sha256": _first(proj, "midi_sha256") or cat.get("midi_sha256"),
        "midi_bytes_catalogue": proj.get("midi_bytes_catalogue"),
        "sounding_channel_count": cat.get("sounding_channel_count"),
        "traits_total_projection": summary.get("traits_total"),
        "source": "projections committées 54.5",
        "projections_path": (str(projections_path) if projections_path else None),
        "projections_file_sha256": projections_sha,
        "limites": [GENRE_LIMIT, YEAR_LIMIT,
                    "MIDI seul analysé au niveau traits (54.5) ; biais de "
                    "sélection du lot hérité de 54.3/54.4."],
    }


def _trait_from_facet(catalogue_id: str, facet: Mapping[str, Any],
                      input_fingerprint: Optional[str]) -> dict:
    kind = str(facet.get("kind") or "unknown")
    detector = str(facet.get("detector") or "unknown")
    concepts = [str(c) for c in (facet.get("concept_ids") or [])]
    scope_counts = facet.get("scope_kind_counts") or {}
    scope_kind = "unknown"
    if isinstance(scope_counts, Mapping) and scope_counts:
        scope_kind = sorted(scope_counts.items(),
                            key=lambda kv: (-int(kv[1]), str(kv[0])))[0][0]
    claim_levels = facet.get("claim_levels") or []
    trait_id = ":".join([
        str(catalogue_id), slugify(kind), slugify(detector),
        slugify(" ".join(concepts))[:48] or "sans_concept",
    ])
    limits = [str(x) for x in (facet.get("limits") or [])]
    limits.append(
        "Facette agrégée au niveau projection 54.5 (compte de traits porté "
        "par 'count') ; identifiants d'observations individuels non portés "
        "par la projection.")
    return {
        "trait_id": trait_id,
        "kind": kind,
        "detector": detector,
        "concept_ids": concepts,
        "scope_kind": str(scope_kind),
        "claim_level": str(claim_levels[0]) if claim_levels else "unknown",
        "evidence_observation_ids": [],
        "source_observation_index": None,
        "functions_derived": _functions_for(facet),
        "functions_derivation": "token_match:kind/detector/concept_ids",
        "limits": limits,
        "limits_state": "projection_agregat",
        "evidence_state": "projection_agregat",
        "input_fingerprint": input_fingerprint,
        "count": facet.get("count"),
        "vocal_dependent": bool(facet.get("vocal_dependent")),
        "span_ticks_median": facet.get("span_ticks_median"),
        "start_ticks_median": facet.get("start_ticks_median"),
        "duration_quarters_median": facet.get("duration_quarters_median"),
    }


def build_pop_index_from_data(data: Mapping[str, Any], *,
                              projections_path: Optional[Path] = None,
                              projections_sha: Optional[str] = None) -> TraitIndex:
    """Construit l'index v1 du lot depuis un dict de projections 54.5."""
    projections = data.get("projections")
    if not isinstance(projections, list):
        raise PopLookupRefused(
            "projections_invalid: liste 'projections' attendue dans les "
            "projections committées 54.5")
    rows = [p for p in projections if isinstance(p, Mapping) and p.get("statut") != "refus"]
    rows.sort(key=lambda p: (p.get("rank_in_lot") is None,
                             p.get("rank_in_lot") or 0,
                             str(p.get("catalogue_id") or "")))
    pieces: list[dict] = []
    for proj in rows:
        catalogue_id = str(proj.get("catalogue_id") or "")
        prov = proj.get("provenance") if isinstance(
            proj.get("provenance"), Mapping) else {}
        input_fp = prov.get("input_fingerprint")
        summary = proj.get("traits_summary") if isinstance(
            proj.get("traits_summary"), Mapping) else {}
        facets = summary.get("facettes_par_kind_detecteur") or proj.get("facettes") or []
        traits = [_trait_from_facet(catalogue_id, f, input_fp)
                  for f in facets if isinstance(f, Mapping)]
        pop = _pop_block(proj, projections_path, projections_sha)
        env = proj.get("enveloppe_run") if isinstance(
            proj.get("enveloppe_run"), Mapping) else {}
        pieces.append({
            "piece_id": catalogue_id or None,
            "title": pop["titre"],
            "declared": {
                "domain": None,
                "form": None,
                "instrumentation": [],
                "tonality": {},
                "source_ref": catalogue_id,
                "provenance": "pop_projection_54_5",
            },
            "rights": {
                "status": "unknown_unverified",
                "basis": None,
                "declared_by": None,
                "limits": ["Droits non déclarés pour ce lot privé : ne pas "
                           "réutiliser commercialement sans vérification "
                           "distincte."],
            },
            "report": {
                "path": ("corpus/pop/lot100/projections.json "
                         "(projection committée 54.5, rapport complet purgé)"),
                "file_sha256": projections_sha,
                "file_bytes": (projections_path.stat().st_size
                               if projections_path and projections_path.is_file() else None),
                "evidence_level": env.get("evidence_level") or "traits",
                "schema_version": prov.get("report_schema_version"),
                "input_fingerprint": input_fp,
                "input_fingerprints": {"midi": pop["midi_sha256"]},
                "midi_sha256": pop["midi_sha256"],
                "input_modalities": {"midi": {"sha256": pop["midi_sha256"]}},
                "limits": [str(x) for x in (proj.get("limites") or [])],
                "complete_piece_analysis": False,
                "attested_scales_dom": [],
            },
            "midi_sha256": pop["midi_sha256"],
            "input_fingerprints": {"midi": pop["midi_sha256"]},
            "on_demand": None,
            "traits": traits,
            "trait_count": len(traits),
            "projection_traits_total": summary.get("traits_total"),
        })
    pieces = [p for p in pieces if p["piece_id"]]
    pieces.sort(key=lambda p: p["piece_id"])
    index = TraitIndex(pieces=pieces)
    for piece in pieces:
        pop = next(p for p in rows if str(p.get("catalogue_id")) == piece["piece_id"])
        attach_extra_block(index, piece["piece_id"], "pop",
                           _pop_block(pop, projections_path, projections_sha))
    refus = data.get("refus_nommes") if isinstance(data.get("refus_nommes"), list) else []
    for entry in refus:
        if isinstance(entry, Mapping):
            index.build_errors.append({
                "catalogue_id": entry.get("catalogue_id"),
                "rank_in_lot": entry.get("rank_in_lot"),
                "error": entry.get("refus") or entry.get("error") or "refus",
                "statut": "refus",
                "midi_sha256": entry.get("midi_sha256"),
                "detail": str(entry.get("detail") or "")[:300],
            })
    honesty = data.get("honesty") if isinstance(data.get("honesty"), Mapping) else {}
    extra_limits = [honesty.get("selection_bias_fr"), honesty.get("selection_bias")]
    index.pop_lot_limits = [x for x in extra_limits if isinstance(x, str) and x]
    index.pop_projections_schema = data.get("schema")
    return index


def build_pop_index(projections_path: Optional[Union[str, Path]] = None) -> TraitIndex:
    """Construit l'index v1 du lot depuis ``projections.json`` (défaut : lot100)."""
    path = Path(projections_path) if projections_path else DEFAULT_PROJECTIONS_PATH
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, Mapping):
        raise PopLookupRefused(f"projections_invalid: {path} n'est pas un objet JSON")
    sha = "sha256:" + hashlib.sha256(raw).hexdigest()
    return build_pop_index_from_data(data, projections_path=path, projections_sha=sha)


def _coerce_index(source: IndexLike) -> TraitIndex:
    if isinstance(source, TraitIndex):
        return source
    if isinstance(source, Mapping):
        if isinstance(source.get("projections"), list):
            return build_pop_index_from_data(source)
        if source.get("schema_version") == INDEX_SCHEMA_VERSION:
            return TraitIndex.from_dict(source)
        raise PopLookupRefused(
            "index_source_invalid: dict ni projections 54.5 ni trait-index v1")
    if isinstance(source, (str, Path)):
        path = Path(source)
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, Mapping) and isinstance(data.get("projections"), list):
            return build_pop_index(path)
        return TraitIndex.from_dict(data)
    raise PopLookupRefused(f"index_source_invalid: type {type(source).__name__} non admis")


def _pop_of(piece: Mapping[str, Any]) -> dict:
    pop = piece.get("pop")
    return dict(pop) if isinstance(pop, Mapping) else {}


def citation_for_piece(piece: Mapping[str, Any]) -> dict:
    """Citation systématique d'une pièce du lot (titre, artiste, sha, preuve)."""
    pop = _pop_of(piece)
    billboard = pop.get("billboard_evidence") if isinstance(
        pop.get("billboard_evidence"), Mapping) else {}
    title = pop.get("titre") or piece.get("title")
    artist = pop.get("artiste")
    return {
        "catalogue_id": pop.get("catalogue_id") or piece.get("piece_id"),
        "piece_id": piece.get("piece_id"),
        "rang_lot": pop.get("rank_in_lot"),
        "title": title,
        "titre": title,
        "artist": artist,
        "artiste": artist,
        "artiste_normalise": pop.get("artiste_normalise"),
        "midi_sha256": pop.get("midi_sha256") or piece.get("midi_sha256"),
        "billboard_evidence": dict(billboard),
        "preuve_billboard": dict(billboard),
        "chart_year": pop.get("chart_year"),
        "annee_de_classement": pop.get("chart_year"),
        "chart_year_label": CHART_YEAR_LABEL,
        "first_observed_hot100_date": pop.get("first_observed_hot100_date"),
        "genre_source_tags": list(pop.get("genre_source_tags") or []),
    }


def _primary_artist_slug(display: Any, normalised: Any) -> str:
    text = str(display or "")
    primary = re.split(r"\bfeaturing\b|\bfeat\.?\b", text, flags=re.I)[0]
    return slugify(primary) or slugify(normalised)


def _artist_matches(piece: Mapping[str, Any], query_slug: str) -> bool:
    pop = _pop_of(piece)
    full = slugify(pop.get("artiste_normalise") or "")
    primary = _primary_artist_slug(pop.get("artiste"), pop.get("artiste_normalise"))
    if not query_slug:
        return False
    return (query_slug == full or query_slug == primary
            or bool(full) and full.startswith(query_slug + "_"))


def _genre_mode(piece: Mapping[str, Any], genre_slug: str) -> Optional[str]:
    pop = _pop_of(piece)
    for tag in pop.get("genre_source_tags") or []:
        if slugify(tag) == genre_slug:
            return "source"
    for entry in pop.get("sous_genres_inferes") or []:
        if isinstance(entry, Mapping) and slugify(entry.get("valeur")) == genre_slug:
            return "infere"
    return None


def _facet_key(trait: Mapping[str, Any]) -> tuple:
    concepts = tuple(sorted(slugify(c) for c in (trait.get("concept_ids") or [])))
    return (slugify(trait.get("kind")), slugify(trait.get("detector")), concepts)


def _piece_facets(piece: Mapping[str, Any], include_vocal: bool) -> list[dict]:
    return [t for t in (piece.get("traits") or [])
            if include_vocal or not t.get("vocal_dependent")]


def _select_group(index: TraitIndex, *, genre: Optional[str] = None,
                  artist: Optional[str] = None, chart_year: Optional[int] = None,
                  chart_year_min: Optional[int] = None,
                  chart_year_max: Optional[int] = None,
                  sous_genre_infere: Optional[str] = None):
    pieces = list(index.pieces)
    genre_slug = slugify(genre) if genre else None
    inferred_slug = slugify(sous_genre_infere) if sous_genre_infere else None
    artist_slug = slugify(artist) if artist else None
    modes: dict[str, str] = {}
    selected: list[dict] = []
    for piece in pieces:
        pop = _pop_of(piece)
        year = pop.get("chart_year")
        if chart_year is not None and year != chart_year:
            continue
        if chart_year_min is not None and not (isinstance(year, int) and year >= chart_year_min):
            continue
        if chart_year_max is not None and not (isinstance(year, int) and year <= chart_year_max):
            continue
        if artist_slug and not _artist_matches(piece, artist_slug):
            continue
        mode = None
        if genre_slug:
            mode = _genre_mode(piece, genre_slug)
            if mode is None:
                continue
        if inferred_slug:
            mode = _genre_mode(piece, inferred_slug)
            if mode != "infere":
                continue
        if mode:
            modes[str(piece.get("piece_id"))] = mode
        selected.append(piece)
    return selected, modes


def _finish(result: dict, strict: bool) -> dict:
    if strict and result.get("status") == "refus":
        raise PopLookupRefused(
            f"{result.get('refusal_code')}: {result.get('refusal_reason')}")
    return result


def lookup_group(source: IndexLike, *, genre: Optional[str] = None,
                 artist: Optional[str] = None, chart_year: Optional[int] = None,
                 chart_year_min: Optional[int] = None,
                 chart_year_max: Optional[int] = None,
                 sous_genre_infere: Optional[str] = None,
                 include_vocal_dependent: bool = False,
                 limit: int = 20, strict: bool = False) -> dict:
    """Sens (a) générique : traits surreprésentés d'un groupe vs reste du lot."""
    index = _coerce_index(source)
    lot = list(index.pieces)
    vocal_limits = [VOCAL_INCLUDED_LIMIT if include_vocal_dependent else VOCAL_LIMIT]
    base_query = {
        "genre": genre,
        "sous_genre_infere": sous_genre_infere,
        "artist": artist,
        "chart_year": chart_year,
        "chart_year_min": chart_year_min,
        "chart_year_max": chart_year_max,
        "chart_year_label": CHART_YEAR_LABEL,
        "include_vocal_dependent": include_vocal_dependent,
    }

    def refusal(code: str, reason: str, group: list, rest: list,
                extra_limits: Sequence[str] = ()) -> dict:
        return _finish({
            "schema_version": POP_LOOKUP_SCHEMA_VERSION,
            "direction": "groupe_vers_traits",
            "status": "refus",
            "refusal_code": code,
            "refusal_reason": reason,
            "query": base_query,
            "effectifs": {
                "n_chansons_lot": len(lot),
                "n_chansons_groupe": len(group),
                "n_chansons_reste": len(rest),
            },
            "seuil": _seuil_block(),
            "citations": [citation_for_piece(p) for p in group],
            "limites": _lot_limits(index, [*vocal_limits, *extra_limits]),
        }, strict)

    if not lot:
        return refusal("index_vide",
                       "Index vide : aucune pièce du lot à interroger.", [], [])
    if chart_year_min is not None and chart_year_max is not None \
            and chart_year_min > chart_year_max:
        return refusal("requete_invalide",
                       "Borne minimale d'année de classement supérieure à la "
                       "borne maximale.", [], lot)
    if genre is None and sous_genre_infere is None and artist is None \
            and chart_year is None and chart_year_min is None \
            and chart_year_max is None:
        return refusal("requete_vide",
                       "Aucun filtre (genre source, artiste, année de "
                       "classement) : groupe non défini.", [], lot)
    group, modes = _select_group(
        index, genre=genre, artist=artist, chart_year=chart_year,
        chart_year_min=chart_year_min, chart_year_max=chart_year_max,
        sous_genre_infere=sous_genre_infere)
    group_ids = {str(p.get("piece_id")) for p in group}
    rest = [p for p in lot if str(p.get("piece_id")) not in group_ids]
    inferred_used = bool(sous_genre_infere) or "infere" in modes.values()
    genre_limits = []
    if inferred_used:
        genre_limits.append(
            "Sous-genre inféré publié comme inféré, avec méthode et "
            "incertitude portées par la projection ; jamais présenté comme "
            "genre source.")
    if not group:
        if sous_genre_infere:
            return refusal(
                "sous_genre_infere_non_disponible",
                "Aucun sous-genre inféré de cette valeur dans les projections "
                "committées : aucune méthode d'inférence n'est publiée dans "
                "54.5 pour ce lot, incertitude totale — aucun sous-genre "
                "n'est inventé.", group, rest, genre_limits)
        if genre:
            return refusal("genre_source_absent_du_lot",
                           f"Genre source {genre!r} absent des étiquettes "
                           "source du lot.", group, rest, genre_limits)
        if artist:
            return refusal("artiste_absent_du_lot",
                           f"Artiste {artist!r} absent du lot (artiste "
                           "normalisé / artiste principal).", group, rest,
                           genre_limits)
        return refusal("annee_de_classement_absente_du_lot",
                       "Aucune chanson du lot dans cette année de classement "
                       "(première observation Hot 100).", group, rest,
                       genre_limits)
    if len(group) < MIN_GROUP_SONGS:
        return refusal(
            "effectif_faible",
            f"Groupe de {len(group)} chanson(s) ({len(group)}/{MIN_GROUP_SONGS} "
            "minimum publié) : effectif trop faible, aucun lift n'est "
            "publié. Élargir la requête (plage d'années de classement, "
            "artiste présent avec au moins le seuil) ou renoncer.",
            group, rest, genre_limits)

    def facet_map(pieces: list) -> dict:
        out: dict[tuple, dict] = {}
        for piece in pieces:
            for trait in _piece_facets(piece, include_vocal_dependent):
                key = _facet_key(trait)
                slot = out.setdefault(key, {
                    "kind": trait.get("kind"), "detector": trait.get("detector"),
                    "concept_ids": list(trait.get("concept_ids") or []),
                    "vocal_dependent": bool(trait.get("vocal_dependent")),
                    "pieces": [], "counts": [], "spans": [], "starts": [],
                    "durations": [],
                })
                slot["pieces"].append(piece)
                slot["vocal_dependent"] = slot["vocal_dependent"] or bool(
                    trait.get("vocal_dependent"))
                for field, dest in (("count", "counts"),
                                    ("span_ticks_median", "spans"),
                                    ("start_ticks_median", "starts"),
                                    ("duration_quarters_median", "durations")):
                    val = trait.get(field)
                    if isinstance(val, (int, float)):
                        slot[dest].append(float(val))
        return out

    group_facets = facet_map(group)
    rest_facets = facet_map(rest)
    rest_ok = len(rest) >= MIN_REST_SONGS_FOR_LIFT
    rows: list[dict] = []
    effectif_unitaire_rows: list[dict] = []
    for key, slot in group_facets.items():
        rslot = rest_facets.get(key)
        n_group = len(slot["pieces"])
        n_rest = len(rslot["pieces"]) if rslot else 0
        is_principal = n_group >= MIN_PRINCIPAL_FACET_SONGS
        lift: Optional[float] = None
        lift_refusal: Optional[str] = None
        if not is_principal:
            lift_refusal = "effectif_unitaire_ou_paire_dans_le_groupe"
        elif not rest_ok:
            lift_refusal = "reste_du_lot_insuffisant_ou_vide"
        elif n_rest == 0:
            lift_refusal = "trait_absent_du_reste_du_lot"
        elif n_rest < MIN_REST_FACET_SONGS_FOR_LIFT:
            lift_refusal = "effectif_reste_insuffisant_pour_lift"
        else:
            prop_rest = n_rest / len(rest)
            lift = round((n_group / len(group)) / prop_rest, 6) if prop_rest else None
            if lift is None:
                lift_refusal = "trait_absent_du_reste_du_lot"
        row = {
            "kind": slot["kind"],
            "detector": slot["detector"],
            "concept_ids": slot["concept_ids"],
            "vocal_dependent": slot["vocal_dependent"],
            "n_chansons_groupe_avec_trait": n_group,
            "n_chansons_groupe": len(group),
            "fraction_groupe": f"{n_group}/{len(group)}",
            "proportion_groupe": round(n_group / len(group), 6),
            "n_chansons_reste_avec_trait": n_rest,
            "n_chansons_reste": len(rest),
            "fraction_reste": f"{n_rest}/{len(rest)}" if rest else "0/0",
            "proportion_reste": round(n_rest / len(rest), 6) if rest else None,
            "lift": lift,
            "lift_refusal": lift_refusal,
            "mediane_compte_par_chanson_avec_trait": _median(slot["counts"]),
            "mediane_compte_reste_avec_trait": (
                _median(rslot["counts"]) if rslot else None),
            "mediane_span_ticks": _median(slot["spans"]),
            "mediane_start_ticks": _median(slot["starts"]),
            "mediane_duration_quarters": _median(slot["durations"]),
            "fiabilite_facet_groupe": (
                "au_moins_min_principal_facet_songs_chansons_du_groupe"
                if is_principal else
                "effectif_unitaire: descriptif, non caractéristique du "
                "groupe (sous le seuil principal)"),
            "exemples_citations": [citation_for_piece(p)
                                   for p in slot["pieces"][:3]],
        }
        if is_principal:
            rows.append(row)
        else:
            effectif_unitaire_rows.append(row)
    sort_key = lambda r: (  # noqa: E731
        r["lift"] is None,
        -(r["lift"] or 0.0),
        -r["proportion_groupe"],
        -r["n_chansons_groupe_avec_trait"],
        slugify(r["kind"]), slugify(r["detector"]),
        tuple(slugify(c) for c in r["concept_ids"]),
    )
    rows.sort(key=sort_key)
    effectif_unitaire_rows.sort(key=lambda r: (
        -r["n_chansons_groupe_avec_trait"],
        -r["proportion_groupe"],
        slugify(r["kind"]), slugify(r["detector"]),
        tuple(slugify(c) for c in r["concept_ids"]),
    ))
    capped = max(1, min(int(limit), 500))
    effectif_unitaire = {
        "description": "Facettes portées par moins de "
                       "min_principal_facet_songs chansons du groupe : "
                       "publées à part, descriptives et non "
                       "caractéristiques du groupe, sans lift (garantie "
                       "r59 : aucune ligne principale sous le seuil).",
        "lignes": effectif_unitaire_rows,
        "n_lignes": len(effectif_unitaire_rows),
    }
    status = "ok" if rest_ok else "ok_sans_lift"
    result = {
        "schema_version": POP_LOOKUP_SCHEMA_VERSION,
        "direction": "groupe_vers_traits",
        "index_schema_version": INDEX_SCHEMA_VERSION,
        "status": status,
        "refusal_code": None,
        "query": {**base_query,
                  "genre_statut": ("infere" if inferred_used else
                                   ("source_non_verifie" if genre else None))},
        "effectifs": {
            "n_chansons_lot": len(lot),
            "n_chansons_groupe": len(group),
            "n_chansons_reste": len(rest),
            "n_facette_traits_considerees": len(group_facets),
            "n_lignes_rendues": min(capped, len(rows)),
            "n_lignes_principales": len(rows),
            "n_lignes_effectif_unitaire": len(effectif_unitaire_rows),
        },
        "seuil": _seuil_block(),
        "mediane_traits_total_groupe": _median(
            [_num(_pop_of(p).get("traits_total_projection")) for p in group]),
        "mediane_traits_total_reste": _median(
            [_num(_pop_of(p).get("traits_total_projection")) for p in rest]),
        "traits_surrepresentes": rows[:capped],
        "effectif_unitaire": effectif_unitaire,
        "citations": [citation_for_piece(p) for p in group],
        "methodologie": {
            "lift": "proportion des chansons du groupe portant la facette "
                    "divisée par la proportion des chansons du reste du lot "
                    "la portant ; publié seulement si le groupe atteint "
                    "min_principal_facet_songs chansons pour la facette, "
                    "le reste min_rest_songs_for_lift chansons et la "
                    "facette min_rest_facet_songs_for_lift chansons du "
                    "reste ; dénominateurs publiés dans chaque ligne.",
            "medianes": MEDIAN_NOTE,
            "tri": "lignes principales : lift décroissant (lift nul en "
                   "dernier), proportion du groupe décroissante, effectif "
                   "décroissant, puis kind, detector, concept_ids "
                   "lexicographiques ; bloc effectif_unitaire : effectif "
                   "du groupe décroissant (1 puis 2), proportion, puis kind, "
                   "detector, concept_ids — jamais de lift dans ce bloc.",
            "effectif_unitaire": "facettes sous le seuil principal "
                                 "publiées à part, descriptives et non "
                                 "caractéristiques, sans lift.",
            "vocal_dependent": ("exclus du lookup principal" if
                                not include_vocal_dependent else
                                "inclus sur demande explicite, pondérés par "
                                "la limite publiée"),
        },
        "limites": _lot_limits(index, [*vocal_limits, *genre_limits]),
    }
    if not rest_ok:
        result["lift_refusal_global"] = "reste_du_lot_insuffisant_ou_vide"
        result["limites"] = result["limites"] + [
            "Reste du lot insuffisant ou vide pour ce groupe : aucun lift "
            "n'est publié (lift nul avec motif nommé), seuls les effectifs, "
            "fractions avec dénominateur et médianes du groupe sont rendus."]
    return result


def lookup_by_genre(source: IndexLike, genre: str, *,
                    include_vocal_dependent: bool = False,
                    limit: int = 20, strict: bool = False) -> dict:
    """Sens (a) par genre source (sous-genre inféré : voir ``sous_genre_infere``)."""
    return lookup_group(source, genre=genre,
                        include_vocal_dependent=include_vocal_dependent,
                        limit=limit, strict=strict)


def lookup_by_artist(source: IndexLike, artist: str, *,
                     include_vocal_dependent: bool = False,
                     limit: int = 20, strict: bool = False) -> dict:
    """Sens (a) par artiste présent dans le lot (normalisé ou principal)."""
    return lookup_group(source, artist=artist,
                        include_vocal_dependent=include_vocal_dependent,
                        limit=limit, strict=strict)


def lookup_by_chart_year(source: IndexLike, chart_year: Optional[int] = None, *,
                         chart_year_min: Optional[int] = None,
                         chart_year_max: Optional[int] = None,
                         genre: Optional[str] = None,
                         artist: Optional[str] = None,
                         include_vocal_dependent: bool = False,
                         limit: int = 20, strict: bool = False) -> dict:
    """Sens (a) par année de classement ou plage d'années de classement."""
    return lookup_group(source, genre=genre, artist=artist,
                        chart_year=chart_year, chart_year_min=chart_year_min,
                        chart_year_max=chart_year_max,
                        include_vocal_dependent=include_vocal_dependent,
                        limit=limit, strict=strict)


def _requested_match(requested: str, piece_traits: Sequence[Mapping[str, Any]]):
    best: Optional[tuple] = None
    for trait in piece_traits:
        pts, how = _trait_match_score(requested, trait)
        if pts and (best is None or pts > best[0]
                    or (pts == best[0]
                        and str(trait.get("trait_id")) < str(best[2].get("trait_id")))):
            best = (pts, how, trait)
    return best


def lookup_by_trait_bundle(source: IndexLike, traits: Sequence[str], *,
                           include_vocal_dependent: bool = False,
                           limit: int = 10, strict: bool = False) -> dict:
    """Sens (b) : chansons/artistes/genres les plus proches d'un faisceau."""
    index = _coerce_index(source)
    lot = list(index.pieces)
    requested_raw = [str(t) for t in (traits or []) if str(t).strip()]
    vocal_limits = [VOCAL_INCLUDED_LIMIT if include_vocal_dependent else VOCAL_LIMIT]
    capped = max(1, min(int(limit), 100))

    def attach_aliases(result: dict) -> dict:
        return result

    def refusal(code: str, reason: str, extra: Optional[dict] = None) -> dict:
        result = {
            "schema_version": POP_LOOKUP_SCHEMA_VERSION,
            "direction": "traits_vers_groupe",
            "index_schema_version": INDEX_SCHEMA_VERSION,
            "status": "refus",
            "refusal_code": code,
            "refusal_reason": reason,
            "query": {
                "traits": requested_raw,
                "chart_year_label": CHART_YEAR_LABEL,
                "include_vocal_dependent": include_vocal_dependent,
            },
            "effectifs": {"n_chansons_lot": len(lot)},
            "seuil": _seuil_block(),
            "limites": _lot_limits(index, vocal_limits),
        }
        if extra:
            result.update(extra)
        return _finish(result, strict)

    if not lot:
        return refusal("index_vide", "Index vide : aucune pièce du lot.")
    if not requested_raw:
        return refusal("faisceau_vide",
                       "Faisceau de traits vide : aucun trait demandé, "
                       "aucune distance n'est calculée.")
    all_traits = [t for p in lot for t in (p.get("traits") or [])]
    vocal_only = [r for r in requested_raw
                  if any(_trait_match_score(r, t)[0] > 0
                         and t.get("vocal_dependent") for t in all_traits)
                  and not any(_trait_match_score(r, t)[0] > 0
                              and not t.get("vocal_dependent") for t in all_traits)]
    if not include_vocal_dependent and len(vocal_only) == len(requested_raw):
        return refusal(
            "faisceau_vocal_uniquement_exclus",
            "Tous les traits demandés ne correspondent qu'à des facettes "
            "vocal_dependent : exclues du lookup principal (vocal non "
            "validé). Relancer avec include_vocal_dependent=True explicite "
            "pour un résultat exploratoire borné par la limite publiée.",
            {"traits_exclus_vocal_dependent": vocal_only})
    effective = [r for r in requested_raw
                 if include_vocal_dependent or r not in vocal_only]
    scored: list[dict] = []
    per_song_distance: dict[str, float] = {}
    for piece in lot:
        traits_considered = _piece_facets(piece, include_vocal_dependent)
        matched: list[dict] = []
        missing: list[str] = []
        for req in effective:
            best = _requested_match(req, traits_considered)
            if best:
                pts, how, trait = best
                matched.append({
                    "requested": req, "points": pts, "match": how,
                    "trait_id": trait.get("trait_id"), "kind": trait.get("kind"),
                    "detector": trait.get("detector"),
                    "concept_ids": list(trait.get("concept_ids") or []),
                    "vocal_dependent": bool(trait.get("vocal_dependent")),
                    "count_in_projection": trait.get("count"),
                })
            else:
                missing.append(req)
        distance = round(1.0 - len(matched) / len(effective), 6) if effective else 1.0
        per_song_distance[str(piece.get("piece_id"))] = distance
        if matched:
            scored.append({
                "distance": distance,
                "matched_count": len(matched),
                "requested_count": len(effective),
                "matched_traits": matched,
                "missing_traits": missing,
                "missing_count": len(missing),
                "citation": citation_for_piece(piece),
                "piece_id": piece.get("piece_id"),
            })
    if not scored:
        return refusal(
            "aucune_concordance",
            "Aucune chanson du lot ne porte un trait concordant avec le "
            "faisceau (hors facettes vocal_dependent exclues) : aucune "
            "distance n'est inventée.",
            {"traits_effectifs": effective,
             "traits_exclus_vocal_dependent": vocal_only})
    scored.sort(key=lambda s: (
        s["distance"], -s["matched_count"],
        str(s["citation"].get("catalogue_id") or s["piece_id"] or ""),
        str(s["citation"].get("midi_sha256") or ""),
    ))
    for rank, entry in enumerate(scored[:capped], start=1):
        entry["rank"] = rank
    by_artist: dict[str, list] = {}
    by_genre: dict[str, list] = {}
    for piece in lot:
        pop = _pop_of(piece)
        dist = per_song_distance[str(piece.get("piece_id"))]
        by_artist.setdefault(slugify(pop.get("artiste_normalise")), []).append(
            (dist, piece))
        for tag in pop.get("genre_source_tags") or []:
            by_genre.setdefault(slugify(tag), []).append((dist, piece))

    def aggregate(groups: dict, key_name: str, label_field: str,
                  extra_fields) -> list:
        rows = []
        for key, items in groups.items():
            dists = [d for d, _ in items]
            row = {
                key_name: key,
                label_field: key,
                "n_chansons": len(items),
                "distance_moyenne": round(statistics.fmean(dists), 6),
                "distance_minimale": min(dists),
                "distance_maximale": max(dists),
                "citations": [citation_for_piece(p) for _, p in items[:5]],
                "n_citations_rendues": min(5, len(items)),
            }
            row.update(extra_fields(items))
            rows.append(row)
        rows.sort(key=lambda r: (r["distance_moyenne"], r["distance_minimale"],
                                 -r["n_chansons"], str(r[key_name])))
        return rows

    artists_rows = aggregate(
        by_artist, "artiste_normalise", "artiste_normalise",
        lambda items: {
            "artiste": _pop_of(items[0][1]).get("artiste"),
            "artiste_normalise": _pop_of(items[0][1]).get("artiste_normalise"),
        })
    genres_rows = aggregate(
        by_genre, "genre_source", "genre_source",
        lambda items: {"genre_source_non_verifie": True})
    result = {
        "schema_version": POP_LOOKUP_SCHEMA_VERSION,
        "direction": "traits_vers_groupe",
        "index_schema_version": INDEX_SCHEMA_VERSION,
        "status": "ok",
        "refusal_code": None,
        "query": {
            "traits": requested_raw,
            "traits_effectifs": effective,
            "traits_exclus_vocal_dependent": vocal_only,
            "chart_year_label": CHART_YEAR_LABEL,
            "include_vocal_dependent": include_vocal_dependent,
        },
        "effectifs": {
            "n_chansons_lot": len(lot),
            "n_chansons_avec_au_moins_un_trait": len(scored),
            "n_traits_demandes_effectifs": len(effective),
        },
        "seuil": _seuil_block(),
        "chansons": scored[:capped],
        "artistes_proches": artists_rows[:capped],
        "genres_proches": genres_rows[:capped],
        "methodologie": {
            "distance": "1 - matched_count / requested_count_effectif "
                        "(0 = faisceau entièrement porté, 1 = aucun trait "
                        "porté) ; concordance par le même score de jetons "
                        "que trait_index.search (_trait_match_score).",
            "tri_chansons": "distance croissante, matched_count décroissant, "
                            "catalogue_id, sha256 MIDI — tri stable publié.",
            "tri_agregats": "distance moyenne croissante (sur toutes les "
                            "chansons du groupe dans le lot), puis distance "
                            "minimale, effectif décroissant, clé.",
            "citations_par_agregat": "5 premières chansons du groupe par "
                                     "rang de lot ; effectif total publié "
                                     "à côté (n_chansons).",
        },
        "limites": _lot_limits(index, vocal_limits),
    }
    if vocal_only and not include_vocal_dependent:
        result["limites"] = result["limites"] + [
            "Traits exclus pour cause vocal_dependent retirés du faisceau "
            f"effectif : {sorted(set(vocal_only))} (vocal non validé)."]
    return attach_aliases(result)


def find_closest_songs(source: IndexLike, traits: Sequence[str], **kwargs) -> dict:
    """Alias de :func:`lookup_by_trait_bundle` (sens traits → chansons)."""
    return lookup_by_trait_bundle(source, traits, **kwargs)


def _load_source(projections: Optional[str]):
    return build_pop_index(projections) if projections else build_pop_index()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="anamu-pop-lookup",
        description="Lookup bidirectionnel déterministe sur le lot pop "
                    "Billboard (projections 54.5, trait-index v1).")
    parser.add_argument("--projections", type=str, default=None,
                        help="Chemin projections.json (défaut : lot100 committé)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_group_args(p):
        p.add_argument("--include-vocal", action="store_true",
                       help="Inclure les facettes vocal_dependent (limite publiée)")
        p.add_argument("--limit", type=int, default=20)
        p.add_argument("--strict", action="store_true",
                       help="Lever une erreur nommée au lieu d'un dict refus")

    g = sub.add_parser("genre", help="Sens (a) par genre source")
    g.add_argument("genre")
    add_group_args(g)
    gi = sub.add_parser("sous-genre-infere",
                        help="Sens (a) par sous-genre inféré publié comme tel")
    gi.add_argument("sous_genre")
    add_group_args(gi)
    a = sub.add_parser("artiste", help="Sens (a) par artiste présent dans le lot")
    a.add_argument("artiste", nargs="+")
    add_group_args(a)
    y = sub.add_parser("annee-de-classement",
                       help="Sens (a) par année de classement ou plage")
    y.add_argument("annee", type=int, nargs="?", default=None)
    y.add_argument("--min", type=int, default=None, dest="annee_min")
    y.add_argument("--max", type=int, default=None, dest="annee_max")
    add_group_args(y)
    grp = sub.add_parser("groupe", help="Sens (a) générique par filtres combinés")
    grp.add_argument("--genre", default=None)
    grp.add_argument("--artiste", default=None)
    grp.add_argument("--annee-de-classement", type=int, default=None, dest="annee")
    grp.add_argument("--min", type=int, default=None, dest="annee_min")
    grp.add_argument("--max", type=int, default=None, dest="annee_max")
    add_group_args(grp)
    t = sub.add_parser("traits", help="Sens (b) par faisceau de traits")
    t.add_argument("traits", nargs="+")
    t.add_argument("--include-vocal", action="store_true")
    t.add_argument("--limit", type=int, default=10)
    t.add_argument("--strict", action="store_true")
    b = sub.add_parser("build-index",
                       help="Écrire l'index trait-index v1 du lot (JSON)")
    b.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "build-index":
            index = _load_source(args.projections)
            index.save(args.out)
            result = {
                "schema_version": POP_LOOKUP_SCHEMA_VERSION,
                "status": "ok",
                "index_schema_version": INDEX_SCHEMA_VERSION,
                "out": str(args.out),
                "n_pieces": len(index.pieces),
                "n_build_errors": len(index.build_errors),
                "index_fingerprint": index.fingerprint(),
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        index = _load_source(args.projections)
        if args.cmd == "genre":
            result = lookup_by_genre(index, args.genre,
                                     include_vocal_dependent=args.include_vocal,
                                     limit=args.limit, strict=args.strict)
        elif args.cmd == "sous-genre-infere":
            result = lookup_group(index, sous_genre_infere=args.sous_genre,
                                  include_vocal_dependent=args.include_vocal,
                                  limit=args.limit, strict=args.strict)
        elif args.cmd == "artiste":
            result = lookup_by_artist(index, " ".join(args.artiste),
                                      include_vocal_dependent=args.include_vocal,
                                      limit=args.limit, strict=args.strict)
        elif args.cmd == "annee-de-classement":
            result = lookup_by_chart_year(
                index, args.annee, chart_year_min=args.annee_min,
                chart_year_max=args.annee_max,
                include_vocal_dependent=args.include_vocal,
                limit=args.limit, strict=args.strict)
        elif args.cmd == "groupe":
            result = lookup_group(
                index, genre=args.genre, artist=args.artiste,
                chart_year=args.annee, chart_year_min=args.annee_min,
                chart_year_max=args.annee_max,
                include_vocal_dependent=args.include_vocal,
                limit=args.limit, strict=args.strict)
        else:
            result = lookup_by_trait_bundle(
                index, args.traits, include_vocal_dependent=args.include_vocal,
                limit=args.limit, strict=args.strict)
    except PopLookupRefused as exc:
        print(json.dumps({
            "schema_version": POP_LOOKUP_SCHEMA_VERSION,
            "status": "refus",
            "refusal_code": str(exc).split(":", 1)[0],
            "refusal_reason": str(exc),
            "chart_year_label": CHART_YEAR_LABEL,
        }, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in ("ok", "ok_sans_lift") else 2


if __name__ == "__main__":
    raise SystemExit(main())
