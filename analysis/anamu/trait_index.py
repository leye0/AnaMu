"""Index de rapports de traits et recherche d'inspiration (r32, chantier 41).

À partir d'un ``Intent`` (:mod:`anamu.composition_intent`), ce module retrouve
dans les rapports de traits produits par l'outil 1 (``analyse-piece`` du CLI
``anamu_analysis``, niveau **traits seuls** par défaut) les traits et pièces
pertinents dont s'inspirer. L'index ne consomme que les facettes légères des
traits (:func:`anamu_analysis.traits.trait_facets`) : aucun payload
``observed`` n'est copié, aucune evidence complète n'est expansée — l'expansion
d'un trait cité se fait à la demande, explicitement, via
:func:`anamu_analysis.traits.expand_report`.

Garanties opposables :

* chaque suggestion cite traits et pièces sources (IDs, empreintes de
  rapport et de fichier, droits déclarés ou explicitement inconnus, limites) ;
* alerte ``similarity_single_source`` quand tous les traits retenus proviennent
  d'une seule œuvre source identifiable ;
* pièce inspirante absente de l'index : analyse à la demande par l'outil 1
  **après** vérification d'un accès licite déclaré (statut + base + déclarant,
  fichier MIDI lisible), puis indexation du rapport produit ; à défaut, refus
  explicite motivé — jamais de lancement sans droit ;
* index vide : échec explicite (:class:`TraitIndexEmpty`), jamais de
  référence inventée ;
* classement déterministe et explicable (barème publié ci-dessous) ; un LLM
  peut *proposer* une reformulation de recherche, elle n'entre jamais dans le
  score ;
* aucune copie de passage : les suggestions ne portent que des abstractions
  (``plan``, ``motif_transformable``, ``texture``) dérivées du kind/detecteur/
  portée/concepts du trait.

Contraintes transversales (chantiers 42/43) : toute analyse à la demande passe
uniquement par le CLI ``analyse-piece`` existant, qui l'exécute sous
l'enveloppe bornée intégrée (sérialisation un-à-la-fois via verrou, RAM ≤ 50 %
et CPU ≤ 50 % en pic mesuré, plafond temps 60 s / rapport par défaut 25 Mio,
espace temporaire imposé purgé/quota du chantier 42). Ce module ne lance donc
jamais de run lourd en parallèle (aucun ``--allow-parallel-heavy``), vérifie les
métriques publiées de l'enveloppe (``resource-caps.json``) et refuse — arrêt
propre, jamais de contournement — si un plafond est dépassé ou si les
métriques manquent. Il ne modifie ni les traits ni les statuts publiés.

Barème déterministe du classement (par pièce, plafond par critère) :
trait désiré exact (facette du trait = demande) 30, tous jetons présents 20,
recouvrement partiel 5 par jeton commun (plafonné à 15 par trait demandé) ;
forme déclarée concordante 15 ; instrumentation déclarée : 15 × indice de
Jaccard ; mode tonal déclaré concordant 10 ; tonique déclarée concordante 5 ;
fonction dérivée concordante 10 par fonction commune (plafonné à 20) ;
jetons de ``style_frame`` présents dans les facettes déclarées/dérivées de la
pièce ou des traits 2 par jeton (plafonné à 10). Les concordances de traits
passent par les groupes de synonymes FR→EN explicites ``SYNONYM_GROUPS``
(égalité de jeton entier, jamais de sous-chaîne). Tri par paliers : pièces
avec traits/fonctions concordants d'abord, puis score décroissant, nombre de
traits concordants, ``piece_id``, empreinte du rapport. Une pièce sans trait
concordant n'a jamais de trait cité au hasard (``declared_facets_only``).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Sequence

__all__ = [
    "INDEX_SCHEMA_VERSION", "MAX_REPORT_BYTES", "MAX_WALL_SECONDS",
    "SCORE_WEIGHTS", "TraitIndexError", "TraitIndexEmpty", "SearchRefused",
    "OnDemandRefused", "PieceDeclaration", "TraitIndex", "build_index",
    "index_from_reports", "search", "ensure_piece_indexed",
    "expand_cited_trait", "abstraction_for_trait", "slugify", "main",
    "attach_extra_block", "CORE_PIECE_KEYS",
]

INDEX_SCHEMA_VERSION = "anamu.trait-index/1"
MAX_REPORT_BYTES = 26_214_400  # 25 Mio (chantier 43)
MAX_WALL_SECONDS = 60.0
MAX_SUBPROCESS_SECONDS = MAX_WALL_SECONDS + 30.0  # marge d'enveloppe+copie

SCORE_WEIGHTS = {
    "trait_exact": 30,
    "trait_all_tokens": 20,
    "trait_partial_per_token": 5,
    "trait_partial_cap": 15,
    "form_declared_match": 15,
    "instrumentation_jaccard": 15,
    "mode_declared_match": 10,
    "tonic_declared_match": 5,
    "function_match_each": 10,
    "function_match_cap": 20,
    "style_token_each": 2,
    "style_token_cap": 10,
}

ALLOWED_RIGHTS_STATUS = frozenset({
    "public_domain", "licensed_declared", "owner_provided",
    "course_material_declared", "institutional_declared",
})
_RIGHTS_UNKNOWN = {
    "status": "unknown_unverified",
    "basis": None,
    "declared_by": None,
    "limits": ["Droits non déclarés pour cette pièce indexée : ne pas la "
               "réutiliser commercialement sans vérification distincte."],
}

# Fonctions dérivées des traits : correspondance explicite jeton -> fonction.
# Dérivation déterministe à partir de kind/detector/concept_ids uniquement ;
# un trait sans jeton connu n'a aucune fonction dérivée (jamais inventée).
_FUNCTION_TOKENS = {
    "cadence": "cadential_closure",
    "dominant": "dominante",
    "tonic": "tonique",
    "sequence": "sequential",
    "imitation": "imitative",
    "canon": "imitative",
    "fugue": "imitative",
    "pedal": "pedal_point",
    "pedale": "pedal_point",
    "modulation": "modulatory",
    "tonicization": "modulatory",
    "suspension": "suspensive",
    "ostinato": "ostinato",
    "variation": "variational",
    "reprise": "recapitulative",
    "recapitulation": "recapitulative",
    "diminution": "diminutive",
    "augmentation": "augmentative",
}
_STOP_TOKENS = frozenset({"de", "du", "des", "la", "le", "les", "et", "a",
                          "au", "aux", "en", "un", "une"})
# Groupes de synonymes déterministes FR (vocabulaire Intent) -> jetons des
# facettes (kinds/detectors/concepts du moteur, majoritairement en anglais).
# Un jeton ne concorde que par égalité de jeton entier (jamais de sous-chaîne).
SYNONYM_GROUPS = (
    frozenset({"cadence_authentique", "cadence", "authentique", "authentic",
               "cadential", "closure"}),
    frozenset({"contrepoint", "counterpoint"}),
    frozenset({"imitation", "imitative", "canon", "fugue", "entry"}),
    frozenset({"modulation", "modulatory", "tonicization"}),
    frozenset({"point_de_pedale", "pedale", "pedal"}),
    frozenset({"reprise_du_theme", "reprise", "recapitulation",
               "restatement", "return", "recurrence"}),
    frozenset({"sequence", "sequential"}),
    frozenset({"variation_thematique", "variation", "variational",
               "variations", "transformed", "transformation"}),
    frozenset({"thematique", "thematic"}),
    frozenset({"dominante", "dominant"}),
    frozenset({"tonique", "tonic"}),
)


def _expand_tokens(tokens: Sequence[str]) -> set:
    out = {t for t in tokens if t and t not in _STOP_TOKENS}
    for group in SYNONYM_GROUPS:
        if out & group:
            out |= group
    return out


def _facet_tokens(trait: Mapping[str, Any]) -> set:
    toks: set = set()
    for v in (trait.get("kind"), trait.get("detector"),
              *(trait.get("concept_ids") or [])):
        toks.update(p for p in slugify(v).split("_") if p)
    return toks - _STOP_TOKENS


_ABSTRACTION_KINDS = (
    ("plan", ("phrase", "cadence", "section", "form", "period", "arrival",
              "closure", "hierarchy")),
    ("motif_transformable", ("motif", "cell", "ostinato", "sequence",
                             "cell_sequence", "variation", "imitation",
                             "canon", "entry", "recurrence", "transformed")),
)


def slugify(text: Any) -> str:
    """Minuscule sans accents, séparateurs -> ``_`` (recherche déterminée)."""
    if text is None:
        return ""
    s = unicodedata.normalize("NFKD", str(text))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Za-z0-9]+", "_", s.lower())
    return s.strip("_")


def _tokens(*values: Any) -> list[str]:
    out: list[str] = []
    for v in values:
        if isinstance(v, (list, tuple, set, frozenset)):
            for item in v:
                out.extend(_tokens(item))
        elif v is not None:
            s = slugify(v)
            if s and s not in out:
                out.append(s)
    return out


def _functions_for(facets: Mapping[str, Any]) -> list[str]:
    toks = set(_tokens(facets.get("kind"), facets.get("detector"),
                       facets.get("concept_ids")))
    # Les jetons composés (kind_a_b) sont aussi découpés en morceaux.
    flat = set(toks)
    for t in list(toks):
        flat.update(p for p in t.split("_") if p)
    funcs = sorted({_FUNCTION_TOKENS[t] for t in flat if t in _FUNCTION_TOKENS})
    return funcs


def abstraction_for_trait(facets: Mapping[str, Any]) -> dict:
    """Abstraction transformable d'un trait — jamais un passage copié."""
    kind = facets.get("kind") or "unknown"
    detector = facets.get("detector") or "unknown"
    scope = facets.get("scope_kind") or "unknown"
    blob = slugify(f"{kind} {detector}")
    atype = "texture"
    verbs = ("transposer, séquencer ou varier ses propres matériaux",)
    for name, keys in _ABSTRACTION_KINDS:
        if any(k in blob for k in keys):
            atype = name
            break
    if atype == "plan":
        verbs = ("réutiliser la fonction organisationnelle (départ, tension, "
                 "arrivée) avec ses propres notes",)
    elif atype == "motif_transformable":
        verbs = ("transformer le motif abstrait (transposition, inversion, "
                 "augmentation/diminution, séquence)",)
    funcs = _functions_for(facets)
    desc = (f"[{atype}] {kind} via {detector} (portée {scope}"
            + (f", fonctions {', '.join(funcs)}" if funcs else "")
            + f") — inspiration limitée à l'abstraction : {verbs[0]} ; "
              "aucun passage source n'est repris.")
    return {
        "type": atype,
        "description": desc,
        "source_passage_copied": False,
        "transform_hint": verbs[0],
    }


class TraitIndexError(ValueError):
    """Erreur nommée de l'index de traits (code explicite en tête du message)."""


class TraitIndexEmpty(TraitIndexError):
    """Recherche sur un index vide : échec explicite, rien n'est inventé."""


class SearchRefused(TraitIndexError):
    """Recherche impossible (aucune pièce pertinente) : refus explicite."""


class OnDemandRefused(TraitIndexError):
    """Analyse à la demande refusée ou arrêtée proprement (motif nommé)."""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


@dataclass(frozen=True)
class PieceDeclaration:
    """Métadonnées déclarées d'une pièce (jamais inférées par le code).

    ``rights`` : ``{status, basis, declared_by}`` ; ``domain``, ``form``,
    ``instrumentation``, ``tonality`` (``{tonic, mode}``) sont déclarés par
    le déclarant et cités comme tels. Absents = inconnus, jamais devinés.
    """

    piece_id: Optional[str] = None
    title: Optional[str] = None
    domain: Optional[str] = None
    form: Optional[str] = None
    instrumentation: tuple = ()
    tonality: Mapping = field(default_factory=dict)
    rights: Mapping = field(default_factory=dict)
    source_ref: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "PieceDeclaration":
        if not data:
            return cls()
        if not isinstance(data, Mapping):
            raise TraitIndexError(
                f"declaration_invalid: déclaration non objet ({type(data).__name__})")
        rights = data.get("rights") if isinstance(data.get("rights"), Mapping) else {}
        instr = data.get("instrumentation") or ()
        if isinstance(instr, str):
            instr = (instr,)
        tonality = data.get("tonality") if isinstance(data.get("tonality"), Mapping) else {}
        return cls(
            piece_id=data.get("piece_id") or data.get("id"),
            title=data.get("title"),
            domain=data.get("domain"),
            form=data.get("form"),
            instrumentation=tuple(str(x) for x in instr),
            tonality=dict(tonality),
            rights=dict(rights),
            source_ref=data.get("source_ref"),
        )

    def rights_block(self) -> dict:
        status = str(self.rights.get("status") or "").strip().lower()
        basis = self.rights.get("basis")
        declared_by = self.rights.get("declared_by")
        if status in ALLOWED_RIGHTS_STATUS and basis and str(basis).strip() \
                and declared_by and str(declared_by).strip():
            return {
                "status": status,
                "basis": str(basis).strip(),
                "declared_by": str(declared_by).strip(),
                "limits": list(self.rights.get("limits") or []),
            }
        return dict(_RIGHTS_UNKNOWN)

    def to_dict(self) -> dict:
        return {
            "piece_id": self.piece_id,
            "title": self.title,
            "domain": self.domain,
            "form": self.form,
            "instrumentation": list(self.instrumentation),
            "tonality": dict(self.tonality),
            "rights": self.rights_block(),
            "source_ref": self.source_ref,
        }


@dataclass
class TraitIndex:
    pieces: list = field(default_factory=list)  # liste de dicts pièce
    build_errors: list = field(default_factory=list)
    schema_version: str = INDEX_SCHEMA_VERSION

    def __bool__(self) -> bool:
        return bool(self.pieces)

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "score_weights": dict(SCORE_WEIGHTS),
            "pieces": self.pieces,
            "build_errors": self.build_errors,
            "index_fingerprint": self.fingerprint(),
        }

    def fingerprint(self) -> str:
        raw = json.dumps(
            {"pieces": self.pieces, "build_errors": self.build_errors},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TraitIndex":
        if not isinstance(data, Mapping) or data.get("schema_version") != INDEX_SCHEMA_VERSION:
            raise TraitIndexError(
                f"index_schema_refused: schéma {data.get('schema_version')!r} "
                f"!= {INDEX_SCHEMA_VERSION!r}")
        pieces = data.get("pieces")
        if not isinstance(pieces, list):
            raise TraitIndexError("index_invalid: 'pieces' liste attendue")
        return cls(pieces=pieces,
                   build_errors=list(data.get("build_errors") or []))

    def save(self, path: Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False,
                                     indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: Path) -> "TraitIndex":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def piece_ids(self) -> list[str]:
        return [p["piece_id"] for p in self.pieces]

    def find_by_midi_sha256(self, sha: str) -> Optional[dict]:
        # Les empreintes MIDI du moteur sont des hex nus ; _sha256_file
        # préfixe « sha256: » — normaliser des deux côtés.
        bare = sha.split(":", 1)[-1]
        wanted = {sha, bare, "sha256:" + bare}
        for piece in self.pieces:
            candidates = {piece.get("midi_sha256")}
            candidates.update((piece.get("input_fingerprints") or {}).values())
            if wanted & {c for c in candidates if c}:
                return piece
        return None


CORE_PIECE_KEYS = frozenset({
    "piece_id", "title", "declared", "rights", "report", "midi_sha256",
    "input_fingerprints", "on_demand", "traits", "trait_count",
})


def attach_extra_block(index: "TraitIndex", piece_id: str, key: str,
                       block: Mapping[str, Any]) -> dict:
    """Attach additive metadata block ``key`` to one indexed piece.

    Extension additive du schéma ``anamu.trait-index/1`` : le bloc (ex. ``pop``
    pour les métadonnées corpus portées par :mod:`anamu.pop_lookup`) vit sous
    une clé top-level nouvelle de la pièce, sans toucher aux clés cœur
    (:data:`CORE_PIECE_KEYS`) ni au ``schema_version``. Les consommateurs
    existants (``search``, ``from_dict``/``save``) ignorent la clé inconnue et
    la préservent telle quelle. Refus nommé si la clé est invalide, déjà prise
    par le cœur, ou si la pièce est absente — jamais d'écrasement silencieux.
    """
    if not isinstance(index, TraitIndex):
        raise TraitIndexError("index_invalid: TraitIndex attendu")
    if not key or not isinstance(key, str) or key in CORE_PIECE_KEYS:
        raise TraitIndexError(
            f"extra_block_key_refused: clé {key!r} vide ou réservée au cœur")
    if not isinstance(block, Mapping):
        raise TraitIndexError("extra_block_invalid: bloc non objet attendu")
    for piece in index.pieces:
        if piece.get("piece_id") == piece_id:
            if key in piece:
                raise TraitIndexError(
                    f"extra_block_already_present: clé {key!r} déjà présente "
                    f"pour {piece_id} ; aucun écrasement silencieux")
            piece[key] = dict(block)
            return piece
    raise TraitIndexError(f"extra_block_piece_absent: pièce {piece_id!r} absente de l'index")


def _piece_from_report(report_path: Path, declaration: PieceDeclaration,
                       *, on_demand: Optional[dict] = None,
                       stored_report: Optional[str] = None) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from anamu_analysis.traits import read_report, report_trait_facets

    report = read_report(report_path)
    facets = report_trait_facets(report)
    file_sha = _sha256_file(report_path)
    input_fp = report.input_fingerprint
    piece_id = declaration.piece_id or (
        "piece-" + (input_fp or file_sha).split(":")[-1][:16])
    # Échelle DOM attestée seulement si le rapport la porte (assemblage full).
    attested: list[str] = []
    prov = report.provenance if isinstance(report.provenance, dict) else {}
    assemblage = prov.get("assemblage") if isinstance(prov.get("assemblage"), dict) else {}
    for row in assemblage.get("scales_attested") or []:
        if isinstance(row, dict) and row.get("state") == "attested":
            attested.append(str(row.get("scale")))
    traits: list[dict] = []
    for f in facets:
        traits.append({
            "trait_id": f["trait_id"],
            "kind": f["kind"],
            "detector": f["detector"],
            "concept_ids": list(f["concept_ids"]),
            "scope_kind": f["scope_kind"],
            "claim_level": f["claim_level"],
            "evidence_observation_ids": list(f["evidence_observation_ids"]),
            "source_observation_index": f["source_observation_index"],
            "functions_derived": _functions_for(f),
            "functions_derivation": "token_match:kind/detector/concept_ids",
            "limits": list(f["limits"]),
            "limits_state": f["limits_state"],
            "evidence_state": f["evidence_state"],
            "input_fingerprint": f["input_fingerprint"],
            "abstraction": abstraction_for_trait(f),
        })
    modalities = report.input_modalities if isinstance(report.input_modalities, dict) else {}
    midi_sha = None
    fps = dict(report.input_fingerprints or {})
    if isinstance(modalities.get("midi"), dict):
        midi_sha = modalities["midi"].get("sha256") or fps.get("midi")
    return {
        "piece_id": piece_id,
        "title": declaration.title,
        "declared": {
            "domain": declaration.domain,
            "form": declaration.form,
            "instrumentation": list(declaration.instrumentation),
            "tonality": dict(declaration.tonality),
            "source_ref": declaration.source_ref,
            "provenance": "declared_by_declarant" if (
                declaration.domain or declaration.form
                or declaration.instrumentation or declaration.tonality)
            else "not_declared",
        },
        "rights": declaration.rights_block(),
        "report": {
            "path": stored_report or str(report_path),
            "file_sha256": file_sha,
            "file_bytes": report_path.stat().st_size,
            "evidence_level": report.evidence_level,
            "schema_version": report.schema_version,
            "input_fingerprint": input_fp,
            "input_fingerprints": fps,
            "midi_sha256": midi_sha,
            "input_modalities": modalities,
            "limits": list(report.limits or []),
            "complete_piece_analysis": report.complete_piece_analysis,
            "attested_scales_dom": sorted(attested),
        },
        "midi_sha256": midi_sha,
        "input_fingerprints": fps,
        "on_demand": on_demand,
        "traits": traits,
        "trait_count": len(traits),
    }


def _iter_report_files(sources: Sequence[Path]) -> list[Path]:
    out: list[Path] = []
    for src in sources:
        p = Path(src)
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            out.extend(sorted(p.rglob("traits.json")))
            out.extend(sorted(q for q in p.rglob("*.json")
                              if q.name not in ("traits.json", "resource-caps.json",
                                                 "piece-declaration.json")
                              and q not in out))
        else:
            raise TraitIndexError(f"index_source_missing: {p}")
    # Déduplication en conservant l'ordre.
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in out:
        if str(p) not in seen:
            seen.add(str(p))
            uniq.append(p)
    return uniq


def index_from_reports(report_paths: Sequence[Path],
                       declarations: Optional[Mapping[str, Any]] = None,
                       *, on_demand_by_path: Optional[Mapping[str, dict]] = None,
                       start: Optional["TraitIndex"] = None) -> TraitIndex:
    """Indexe des rapports de traits explicites (traits seuls par défaut).

    ``declarations`` mappe un chemin de rapport (ou un ``piece_id``) vers une
    déclaration ; un ``piece-declaration.json`` voisin d'un rapport est lu à
    défaut. Les duplications exactes (même empreinte de rapport) sont écartées
    avec trace dans ``build_errors``/compteur. Les fichiers illisibles ou hors
    schéma traits sont consignés, jamais inventés.
    """
    declarations = declarations or {}
    on_demand_by_path = on_demand_by_path or {}
    index = start if start is not None else TraitIndex()
    seen: dict[str, str] = {}
    for piece in index.pieces:
        seen[piece["report"]["input_fingerprint"]] = piece["piece_id"]
    for raw_path in report_paths:
        path = Path(raw_path)
        decl_data = declarations.get(str(path)) or declarations.get(path.name)
        if decl_data is None and (path.parent / "piece-declaration.json").is_file():
            decl_data = json.loads(
                (path.parent / "piece-declaration.json").read_text(encoding="utf-8"))
        declaration = PieceDeclaration.from_dict(decl_data)
        try:
            piece = _piece_from_report(
                path, declaration,
                on_demand=on_demand_by_path.get(str(path)))
        except Exception as exc:  # rapport illisible/hors schéma : trace, pas d'invention
            index.build_errors.append({
                "path": str(path), "error": f"{type(exc).__name__}: {exc}"[:300],
            })
            continue
        fp = piece["report"]["input_fingerprint"]
        if fp in seen:
            index.build_errors.append({
                "path": str(path), "error": "duplicate_report_fingerprint",
                "duplicate_of_piece_id": seen[fp], "input_fingerprint": fp,
            })
            continue
        seen[fp] = piece["piece_id"]
        index.pieces.append(piece)
    index.pieces.sort(key=lambda p: (p["piece_id"], p["report"]["input_fingerprint"] or ""))
    return index


def build_index(sources: Sequence[Path],
                declarations: Optional[Mapping[str, Any]] = None,
                *, start: Optional["TraitIndex"] = None) -> TraitIndex:
    """Construit un index à partir de dossiers/fichiers de rapports de traits."""
    return index_from_reports(_iter_report_files(sources), declarations, start=start)


def _resolve_intent(intent: Any) -> Any:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from anamu.composition_intent import Intent, validate_intent
    if isinstance(intent, Intent):
        return intent
    if isinstance(intent, Mapping):
        return validate_intent(dict(intent))
    raise SearchRefused(f"intent_invalid: Intent attendu, reçu {type(intent).__name__}")


def _trait_match_score(requested: str, trait: Mapping[str, Any]) -> tuple[int, str]:
    req = slugify(requested)
    facet_values = {slugify(trait.get("kind")), slugify(trait.get("detector"))}
    facet_values.update(slugify(c) for c in trait.get("concept_ids") or [])
    req_tokens = [t for t in req.split("_") if t and t not in _STOP_TOKENS]
    expanded = _expand_tokens([req] + req_tokens)
    if req in facet_values or expanded & facet_values:
        return SCORE_WEIGHTS["trait_exact"], "exact"
    facet_tokens = _expand_tokens(sorted(_facet_tokens(trait)))
    common = [t for t in req_tokens
              if t in facet_tokens or (_expand_tokens([t]) & facet_tokens)]
    if req_tokens and len(common) == len(req_tokens):
        return SCORE_WEIGHTS["trait_all_tokens"], "all_tokens"
    if common:
        return min(SCORE_WEIGHTS["trait_partial_cap"],
                   SCORE_WEIGHTS["trait_partial_per_token"] * len(common)), \
            f"partial:{','.join(common)}"
    return 0, "none"


def _score_piece(intent: Any, piece: Mapping[str, Any]) -> dict:
    breakdown: dict[str, Any] = {}
    notes: list[str] = []
    # 1. Traits désirés contre facettes des traits de la pièce.
    trait_points = 0
    matched: list[dict] = []
    for req in intent.desired_motifs_traits:
        if req.startswith("motif:"):
            notes.append(f"motif libre {req!r} : aucun trait codé ne le porte "
                         "exactement ; seuls les jetons communs comptent")
        best: Optional[tuple] = None
        for trait in piece["traits"]:
            pts, how = _trait_match_score(req, trait)
            if pts and (best is None or pts > best[0]):
                best = (pts, how, trait)
        if best:
            trait_points += best[0]
            matched.append({"requested": req, "points": best[0],
                            "match": best[1], "trait": best[2]})
    breakdown["desired_traits"] = trait_points
    # 2. Forme déclarée.
    declared = piece.get("declared") or {}
    declared_form = slugify(declared.get("form"))
    if declared_form:
        breakdown["form_declared"] = SCORE_WEIGHTS["form_declared_match"] \
            if declared_form == slugify(intent.form) else 0
    else:
        breakdown["form_declared"] = 0
        notes.append("forme de la pièce non déclarée : 0 point, jamais inférée")
    # 3. Instrumentation déclarée (Jaccard).
    piece_instr = {slugify(i) for i in declared.get("instrumentation") or []}
    intent_instr = {slugify(i) for i in intent.instrumentation}
    if piece_instr:
        inter = piece_instr & intent_instr
        union = piece_instr | intent_instr
        breakdown["instrumentation_declared"] = round(
            SCORE_WEIGHTS["instrumentation_jaccard"] * len(inter) / len(union), 2) if union else 0
        if not inter:
            notes.append(f"aucun instrument déclaré commun "
                         f"(pièce={sorted(piece_instr)})")
    else:
        breakdown["instrumentation_declared"] = 0
        notes.append("instrumentation de la pièce non déclarée : 0 point")
    # 4. Tonalité déclarée.
    tonality = declared.get("tonality") or {}
    mode_pts = 0
    tonic_pts = 0
    if tonality.get("mode"):
        mode_pts = SCORE_WEIGHTS["mode_declared_match"] if \
            slugify(tonality["mode"]) == slugify(intent.tonality.get("mode")) else 0
    else:
        notes.append("mode/échelle de la pièce non déclaré : 0 point tonal")
    if tonality.get("tonic"):
        tonic_pts = SCORE_WEIGHTS["tonic_declared_match"] if \
            slugify(tonality["tonic"]) == slugify(intent.tonality.get("tonic")) else 0
    breakdown["mode_declared"] = mode_pts
    breakdown["tonic_declared"] = tonic_pts
    # 5. Fonctions dérivées des traits concordant avec les traits demandés.
    wanted_funcs: set[str] = set()
    for req in intent.desired_motifs_traits:
        for tok in slugify(req).split("_"):
            if tok in _FUNCTION_TOKENS:
                wanted_funcs.add(_FUNCTION_TOKENS[tok])
    piece_funcs: set[str] = set()
    for trait in piece["traits"]:
        piece_funcs.update(trait.get("functions_derived") or [])
    func_common = sorted(wanted_funcs & piece_funcs)
    breakdown["functions_derived"] = min(
        SCORE_WEIGHTS["function_match_cap"],
        SCORE_WEIGHTS["function_match_each"] * len(func_common))
    # 6. Jetons de style_frame.
    style_toks = [t for t in slugify(intent.style_frame).split("_")
                  if len(t) >= 4 and t not in _STOP_TOKENS]
    hay = set(_tokens(declared.get("domain"), declared.get("form"),
                      declared.get("instrumentation"),
                      list((declared.get("tonality") or {}).values()),
                      piece.get("attested_scales_dom") or
                      piece["report"].get("attested_scales_dom")))
    for trait in piece["traits"]:
        hay.update(_tokens(trait.get("kind"), trait.get("detector"),
                           trait.get("concept_ids"),
                           trait.get("functions_derived")))
    hay_expanded = _expand_tokens(sorted(hay))
    style_common = sorted({t for t in style_toks
                           if t in hay_expanded
                           or _expand_tokens([t]) & hay_expanded})
    breakdown["style_frame_tokens"] = min(
        SCORE_WEIGHTS["style_token_cap"],
        SCORE_WEIGHTS["style_token_each"] * len(style_common))
    score = round(sum(v for v in breakdown.values() if isinstance(v, (int, float))), 2)
    return {
        "score": score,
        "breakdown": breakdown,
        "notes": notes,
        "matched": matched,
        "function_common": func_common,
        "style_common": style_common,
    }


def _citation(piece: Mapping[str, Any], trait: Mapping[str, Any]) -> dict:
    return {
        "trait_id": trait["trait_id"],
        "kind": trait.get("kind"),
        "detector": trait.get("detector"),
        "concept_ids": list(trait.get("concept_ids") or []),
        "scope_kind": trait.get("scope_kind"),
        "functions_derived": list(trait.get("functions_derived") or []),
        "abstraction": trait.get("abstraction"),
        "provenance": {
            "piece_id": piece["piece_id"],
            "evidence_observation_ids": list(
                trait.get("evidence_observation_ids") or []),
            "trait_input_fingerprint": trait.get("input_fingerprint"),
            "report_input_fingerprint": piece["report"].get("input_fingerprint"),
            "report_file_sha256": piece["report"].get("file_sha256"),
            "report_path": piece["report"].get("path"),
            "midi_sha256": piece.get("midi_sha256"),
        },
        "limits": list(trait.get("limits") or []),
    }


def search(index: TraitIndex, intent: Any, *, limit: int = 5,
           traits_per_piece: int = 5,
           reformulation: Optional[Callable[[dict], Any]] = None) -> dict:
    """Recherche déterministe des traits/pièces inspirants pour un Intent.

    ``reformulation`` (LLM optionnel) peut *proposer* une reformulation :
    elle est consignée mais n'entre jamais dans le score ni le classement.
    """
    if not isinstance(index, TraitIndex):
        raise SearchRefused("index_invalid: TraitIndex attendu")
    if not index.pieces:
        raise TraitIndexEmpty(
            "trait_index_empty: index vide — recherche impossible ; aucune "
            "référence ne sera inventée. Indexer d'abord des rapports de "
            "traits (build_index) ou analyser une pièce à la demande "
            "(ensure_piece_indexed, droits vérifiés).")
    resolved = _resolve_intent(intent)
    proposal: dict[str, Any] = {"proposed": False, "used_for_scoring": False}
    if reformulation is not None:
        try:
            raw = reformulation(resolved.to_dict())
            proposal = {
                "proposed": True,
                "used_for_scoring": False,
                "reformulation": raw if isinstance(raw, (dict, list, str))
                else str(raw)[:500],
                "note": "Proposition consignée à titre indicatif ; le "
                        "classement reste déterministe et n'utilise que "
                        "l'Intent validé.",
            }
        except Exception as exc:
            proposal = {"proposed": False, "used_for_scoring": False,
                        "error": f"{type(exc).__name__}: {exc}"[:300]}
    scored: list[dict] = []
    for piece in index.pieces:
        result = _score_piece(resolved, piece)
        if result["score"] <= 0:
            continue
        # Traits cités : ceux concordant avec une demande, sinon les traits
        # portant les fonctions communes, puis les premiers traits stables.
        cited_traits: list[Mapping[str, Any]] = []
        seen_ids: set[str] = set()
        for m in sorted(result["matched"], key=lambda m: -m["points"]):
            t = m["trait"]
            if t["trait_id"] not in seen_ids:
                cited_traits.append(t)
                seen_ids.add(t["trait_id"])
        if not cited_traits and result["function_common"]:
            for t in piece["traits"]:
                if set(t.get("functions_derived") or []) & \
                        set(result["function_common"]):
                    cited_traits.append(t)
                    seen_ids.add(t["trait_id"])
                    if len(cited_traits) >= traits_per_piece:
                        break
        # Aucun trait concordant : ne jamais citer les premiers traits au
        # hasard. La pièce peut rester suggérée pour ses facettes déclarées
        # concordantes, avec cited_traits vide et mention explicite.
        cited_traits = cited_traits[:traits_per_piece]
        scored.append({
            "piece_id": piece["piece_id"],
            "title": piece.get("title"),
            "score": result["score"],
            "score_breakdown": result["breakdown"],
            "score_notes": result["notes"],
            "matched_requests": [
                {"requested": m["requested"], "points": m["points"],
                 "match": m["match"], "trait_id": m["trait"]["trait_id"]}
                for m in result["matched"]],
            "functions_common": result["function_common"],
            "declared": piece.get("declared"),
            "rights": piece.get("rights"),
            "report_fingerprint": piece["report"].get("input_fingerprint"),
            "report_file_sha256": piece["report"].get("file_sha256"),
            "report_bytes": piece["report"].get("file_bytes"),
            "midi_sha256": piece.get("midi_sha256"),
            "piece_limits": list(piece["report"].get("limits") or []),
            "attested_scales_dom": piece["report"].get("attested_scales_dom"),
            "_sort_matched": len(result["matched"]),
            "_sort_has_trait": bool(result["matched"] or result["function_common"]),
            "cited_traits": [_citation(piece, t) for t in cited_traits],
            "declared_facets_only": not cited_traits,
        })
    if not scored:
        raise SearchRefused(
            "no_relevant_piece: aucune pièce indexée ne correspond aux "
            "critères de l'Intent (score déterministe nul partout) ; aucune "
            "référence n'est inventée. Élargir l'index (analyse à la demande "
            "d'une pièce licite) ou réviser l'Intent.")
    # Palier déterministe : les pièces avec traits/fonctions concordants
    # précèdent les correspondances déclarées seules, puis score, puis
    # nombre de demandes concordantes, puis piece_id/empreinte.
    scored.sort(key=lambda r: (not r["_sort_has_trait"], -r["score"],
                               -r["_sort_matched"], r["piece_id"],
                               r["report_fingerprint"] or ""))
    suggestions = scored[:max(1, int(limit))]
    for rank, s in enumerate(suggestions, start=1):
        s["rank"] = rank
        s.pop("_sort_matched", None)
        s.pop("_sort_has_trait", None)
        if s.get("declared_facets_only"):
            s["score_notes"] = list(s["score_notes"]) + [
                "Aucun trait concordant cité pour cette pièce : score porté "
                "par les seules facettes déclarées concordantes."]
    alerts: list[dict] = []
    cited_piece_ids = []
    for s in suggestions:
        for c in s["cited_traits"]:
            cited_piece_ids.append(s["piece_id"])
    if cited_piece_ids and len(set(cited_piece_ids)) == 1:
        only = suggestions[0]
        alerts.append({
            "code": "similarity_single_source",
            "severity": "high",
            "piece_id": only["piece_id"],
            "report_input_fingerprint": only["report_fingerprint"],
            "report_file_sha256": only["report_file_sha256"],
            "cited_trait_ids": [c["trait_id"] for c in only["cited_traits"]],
            "message": "Tous les traits retenus proviennent d'une seule œuvre "
                       "source identifiable : risque de proximité/similarité. "
                       "N'utiliser que des abstractions (plans, motifs "
                       "transformables, textures) et diversifier les sources "
                       "avant toute réalisation dérivée.",
            "source_passage_copied": False,
        })
    return {
        "schema_version": INDEX_SCHEMA_VERSION,
        "status": "ok",
        "intent_sha256": resolved.canonical_sha256(),
        "intent": resolved.to_dict(),
        "reformulation": proposal,
        "index_fingerprint": index.fingerprint(),
        "pieces_indexed": len(index.pieces),
        "score_weights": dict(SCORE_WEIGHTS),
        "suggestions": suggestions,
        "alerts": alerts,
        "limits": [
            "Classement déterministe sur facettes traits seuls ; la pertinence "
            "musicale fine reste à relire par un humain.",
            "Forme, instrumentation, tonalité et domaine ne comptent que "
            "déclarés ; les fonctions sont dérivées des kinds/concepts cités.",
            "Aucun passage source n'est cité : seules des abstractions "
            "transformables sont proposées.",
        ],
    }


def expand_cited_trait(report_path: Path, trait_id: str, *, observations: Any) -> dict:
    """Expansion à la demande d'UN trait cité (jamais par la recherche)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from anamu_analysis.traits import expand_report, read_report, to_json_value
    report = read_report(Path(report_path))
    expanded = expand_report(report, observations=observations,
                             trait_ids=[trait_id])
    return to_json_value(expanded)


@dataclass
class _OnDemandOutcome:
    status: str
    piece: Optional[dict] = None
    metrics: dict = field(default_factory=dict)
    refusal: Optional[str] = None
    already_indexed: bool = False


def ensure_piece_indexed(
    index: TraitIndex,
    midi_path: Path,
    *,
    declaration: Optional[Mapping[str, Any]] = None,
    index_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
    env: Optional[Mapping[str, str]] = None,
    keep_run_dir: bool = False,
) -> dict:
    """Analyse à la demande (outil 1) d'une pièce absente, droits vérifiés.

    Ordre imposé : (1) accès licite déclaré complet, (2) fichier MIDI lisible
    (``MThd``), (3) déduplication par empreinte, (4) run CLI borné sérialisé
    (enveloppe intégrée, aucun ``--allow-parallel-heavy``), (5) vérification
    métriques/taille/quota, (6) copie du rapport traits dans ``index_dir`` et
    indexation. Tout écart = refus explicite nommé, index inchangé.
    """
    declaration_obj = PieceDeclaration.from_dict(declaration)
    rights = declaration_obj.rights_block()
    if rights["status"] == "unknown_unverified":
        raise OnDemandRefused(
            "rights_unverified: accès licite non établi (déclaration de droits "
            "complète requise : status ∈ "
            f"{sorted(ALLOWED_RIGHTS_STATUS)} + basis + declared_by) ; aucune "
            "analyse lancée, index inchangé.")
    if not isinstance(index, TraitIndex):
        raise OnDemandRefused("index_invalid: TraitIndex attendu")
    midi = Path(midi_path)
    if midi.suffix.lower() not in (".mid", ".midi"):
        raise OnDemandRefused(
            f"on_demand_input_refused: entrée {midi} — l'outil 1 "
            "(analyse-piece) attend un MIDI ; un MusicXML seul ne déclenche "
            "pas d'analyse à la demande ici.")
    if not midi.is_file():
        raise OnDemandRefused(f"on_demand_input_missing: {midi} illisible/absent")
    try:
        with midi.open("rb") as fh:
            magic = fh.read(4)
    except OSError as exc:
        raise OnDemandRefused(f"on_demand_input_unreadable: {exc}") from None
    if magic != b"MThd":
        raise OnDemandRefused(
            "on_demand_input_not_midi: en-tête MThd absent ; fichier non "
            "analysable par l'outil 1, refus explicite.")
    midi_sha = _sha256_file(midi)
    existing = index.find_by_midi_sha256(midi_sha)
    if existing is not None:
        return {"status": "already_indexed", "already_indexed": True,
                "piece_id": existing["piece_id"],
                "midi_sha256": midi_sha,
                "report_input_fingerprint": existing["report"].get("input_fingerprint"),
                "metrics": None,
                "note": "Pièce déjà indexée (empreinte MIDI concordante) : "
                        "aucun run relancé."}
    if index_dir is None:
        raise OnDemandRefused(
            "on_demand_index_dir_missing: --index-dir requis pour conserver "
            "le rapport produit avant indexation.")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from anamu_analysis.run_workspace import (measure_runs, resolve_run_root)
    run_root = resolve_run_root()
    quota_before = measure_runs(run_root)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    run_out = run_root / "r32-trait-index-on-demand" / f"{stamp}-{os.getpid()}"
    run_out.parent.mkdir(parents=True, exist_ok=True)
    cli_env = dict(os.environ if env is None else env)
    cli_env.setdefault("TMPDIR", str(run_root))
    cli_env.setdefault("PYTHONPATH",
                       str(Path(__file__).resolve().parents[1])
                       + (os.pathsep + cli_env["PYTHONPATH"]
                          if cli_env.get("PYTHONPATH") else ""))
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        cli_env.setdefault(var, "1")
    command = [sys.executable, "-m", "anamu_analysis", "analyse-piece",
               str(midi.resolve()), "--evidence", "traits",
               "--format", "json", "--out", str(run_out),
               "--resource-caps-mode", "auto",
               "--resource-ram-fraction", "0.5",
               "--resource-cpu-fraction", "0.5",
               "--resource-time-ceiling-seconds", "60",
               "--resource-size-ceiling-bytes", str(MAX_REPORT_BYTES)]
    # Neutralisation explicite de tout contournement parallèle hérité de l'env.
    cli_env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    started = time.monotonic()
    try:
        if runner is not None:
            proc = runner(command, env=cli_env,
                          timeout=MAX_SUBPROCESS_SECONDS,
                          capture_output=True, text=True)
        else:
            proc = subprocess.run(command, env=cli_env,
                                  timeout=MAX_SUBPROCESS_SECONDS,
                                  capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        shutil.rmtree(run_out, ignore_errors=True)
        raise OnDemandRefused(
            "on_demand_timeout: analyse à la demande dépassée (> "
            f"{MAX_SUBPROCESS_SECONDS:g} s côté appelant ; plafond enveloppe "
            "60 s) — arrêt propre, aucun run parallèle de contournement, "
            "rapport partiel non promu/non indexé.") from None
    wall = time.monotonic() - started
    exit_code = getattr(proc, "returncode", 1)
    stderr_tail = (getattr(proc, "stderr", "") or "")[-2000:]
    traits_path = run_out / "traits.json"
    caps_path = run_out / "resource-caps.json"

    def _refuse(code: str, detail: str) -> dict:
        raise OnDemandRefused(f"{code}: {detail} (exit={exit_code})")

    if exit_code != 0 or not traits_path.is_file():
        # Ne pas promouvoir de rapport partiel ; purger l'espace du run.
        shutil.rmtree(run_out, ignore_errors=True)
        _refuse("on_demand_run_failed",
                "run borné en échec (voir codes enveloppe 124/125/126/127 le "
                f"cas échéant) ; aucun rapport indexé. stderr_tail={stderr_tail!r}")
    report_bytes = traits_path.stat().st_size
    if report_bytes > MAX_REPORT_BYTES:
        shutil.rmtree(run_out, ignore_errors=True)
        _refuse("on_demand_report_over_budget",
                f"rapport traits de {report_bytes} o > budget "
                f"{MAX_REPORT_BYTES} o (25 Mio)")
    if not caps_path.is_file():
        shutil.rmtree(run_out, ignore_errors=True)
        _refuse("envelope_metrics_missing",
                "resource-caps.json absent : métriques RAM/CPU/temps non "
                "publiées, analyse non admise à l'index")
    try:
        caps = json.loads(caps_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        shutil.rmtree(run_out, ignore_errors=True)
        _refuse("envelope_metrics_unreadable", str(exc))
    # run_bounded écrit la métrique enveloppe ; normaliser ram/cpu % total.
    # resource-caps.json est le résultat brut de run_bounded : les % sont
    # calculés ici depuis caps (totaux détectés), jamais supposés.
    caps_block = caps.get("caps") if isinstance(caps.get("caps"), dict) else {}
    ram_total = caps_block.get("ram_total_bytes") or caps.get("ram_total_bytes")
    cpu_total = caps_block.get("cpu_total_cores") or caps.get("cpu_total_cores")
    peak_ram = caps.get("peak_ram_bytes")
    peak_cpu_cores = caps.get("peak_interval_cpu_cores")
    metrics = {
        "status": caps.get("status"),
        "mechanism": caps.get("mechanism") or caps.get("mode"),
        "wall_seconds_measured_by_caller": round(wall, 3),
        "wall_seconds": caps.get("wall_seconds"),
        "peak_ram_bytes": peak_ram,
        "ram_total_bytes": ram_total,
        "peak_ram_percent_total": round(100.0 * float(peak_ram) / float(ram_total), 4)
        if peak_ram is not None and ram_total else None,
        "peak_interval_cpu_cores": peak_cpu_cores,
        "cpu_total_cores": cpu_total,
        "peak_interval_cpu_percent_capacity":
            round(100.0 * float(peak_cpu_cores) / float(cpu_total), 4)
            if peak_cpu_cores is not None and cpu_total else None,
        "mean_cpu_cores": caps.get("mean_cpu_cores"),
        "mean_cpu_percent_capacity": round(
            100.0 * float(caps["mean_cpu_cores"]) / float(cpu_total), 4)
            if caps.get("mean_cpu_cores") is not None and cpu_total else None,
        "memory_max_bytes": caps_block.get("memory_max_bytes"),
        "cpu_quota_cores_cap": caps_block.get("cpu_quota_cores"),
        "report_bytes": report_bytes,
        "exit_code": exit_code,
    }
    # Le resource-caps.json du CLI est le résumé _peak_summary (déjà en %).
    ram_pct = metrics["peak_ram_percent_total"]
    cpu_pct = metrics["peak_interval_cpu_percent_capacity"]
    caps_wall = metrics["wall_seconds"]
    problems: list[str] = []
    if ram_pct is None or float(ram_pct) > 50.0:
        problems.append(f"RAM pic {ram_pct}% > 50% ou non publiée")
    if cpu_pct is None or float(cpu_pct) > 50.0:
        problems.append(f"CPU pic intervalle {cpu_pct}% > 50% ou non publiée")
    if caps_wall is None or float(caps_wall) > MAX_WALL_SECONDS:
        problems.append(f"temps mural enveloppe {caps_wall}s > 60s ou non publié")
    if float(caps_wall or 0) > MAX_WALL_SECONDS:
        problems.append("dépassement temps enveloppe")
    if problems:
        shutil.rmtree(run_out, ignore_errors=True)
        _refuse("envelope_ceiling_exceeded", "; ".join(sorted(set(problems))))
    dest_dir = Path(index_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    stored_name = slugify(declaration_obj.piece_id) or midi_sha.split(":")[-1][:16]
    stored = dest_dir / f"{stored_name}-traits.json"
    if stored.resolve() != traits_path.resolve():
        if stored.exists():
            stored.unlink()
        shutil.copyfile(traits_path, stored)
    if not keep_run_dir:
        shutil.rmtree(run_out, ignore_errors=True)
    quota_after = measure_runs(run_root)
    metrics["quota_temporaires_avant_bytes"] = quota_before["evictable_bytes"]
    metrics["quota_temporaires_apres_bytes"] = quota_after["evictable_bytes"]
    metrics["quota_bytes"] = quota_after["quota_bytes"]
    metrics["within_quota"] = quota_after["evictable_bytes"] <= quota_after["quota_bytes"]
    on_demand = {
        "tool": "anamu_analysis analyse-piece (outil 1)",
        "command": [c if not c.startswith("/") else Path(c).name for c in command],
        "rights_verified": rights,
        "midi_sha256": midi_sha,
        "metrics": metrics,
    }
    before_ids = set(index.piece_ids())
    index_from_reports([stored], {str(stored): declaration}, start=index,
                       on_demand_by_path={str(stored): on_demand})
    new_pieces = [p for p in index.pieces if p["piece_id"] not in before_ids]
    if not new_pieces:
        idx_err = index.build_errors[-1] if index.build_errors else {}
        raise OnDemandRefused(
            "on_demand_indexation_failed: rapport produit non indexé "
            f"({idx_err}) ; métriques={metrics}")
    piece = new_pieces[-1]
    return {
        "status": "indexed",
        "already_indexed": False,
        "piece_id": piece["piece_id"],
        "midi_sha256": midi_sha,
        "report_input_fingerprint": piece["report"].get("input_fingerprint"),
        "stored_report": str(stored),
        "metrics": metrics,
        "quota_within": metrics["within_quota"],
    }


def _load_json_arg(value: str) -> Any:
    p = Path(value)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(value)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="anamu-trait-index",
        description="Index de rapports de traits et recherche d'inspiration (deterministe).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="Construire un index depuis des dossiers de rapports.")
    b.add_argument("sources", nargs="+", type=Path)
    b.add_argument("--declarations", type=Path,
                   help="JSON {chemin_rapport_ou_piece_id: déclaration}")
    b.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("search", help="Rechercher traits/pièces pour un Intent JSON.")
    s.add_argument("--index", type=Path, required=True)
    s.add_argument("--intent", type=Path, required=True,
                   help="Fichier JSON Intent (validateur composition_intent)")
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--out", type=Path)
    e = sub.add_parser("ensure-piece",
                       help="Analyser à la demande une pièce absente (droits vérifiés) puis l'indexer.")
    e.add_argument("--index", type=Path, required=True)
    e.add_argument("--midi", type=Path, required=True)
    e.add_argument("--declaration", type=Path, required=True,
                   help="JSON {piece_id,title,domain,form,instrumentation,tonality,rights{status,basis,declared_by}}")
    e.add_argument("--index-dir", type=Path, required=True,
                   help="Dossier où conserver le rapport traits produit")
    e.add_argument("--keep-run-dir", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "build":
            declarations = None
            if args.declarations:
                declarations = json.loads(args.declarations.read_text(encoding="utf-8"))
            index = build_index(args.sources, declarations)
            if not index.pieces:
                print(json.dumps({"event": "trait_index_empty",
                                  "build_errors": index.build_errors},
                                 ensure_ascii=False), file=sys.stderr)
                return 2
            index.save(args.out)
            print(json.dumps({"pieces": index.piece_ids(),
                              "index_fingerprint": index.fingerprint(),
                              "build_errors": index.build_errors},
                             ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "search":
            index = TraitIndex.load(args.index)
            intent_data = json.loads(args.intent.read_text(encoding="utf-8"))
            result = search(index, intent_data, limit=args.limit)
            text = json.dumps(result, ensure_ascii=False, indent=2)
            if args.out:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(text, encoding="utf-8")
            print(text)
            return 0
        index = TraitIndex.load(args.index) if args.index.is_file() else TraitIndex()
        declaration = json.loads(args.declaration.read_text(encoding="utf-8"))
        result = ensure_piece_indexed(
            index, args.midi, declaration=declaration,
            index_dir=args.index_dir, keep_run_dir=args.keep_run_dir)
        index.save(args.index)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (TraitIndexError, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"event": "trait_index_refused", "detail": str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
