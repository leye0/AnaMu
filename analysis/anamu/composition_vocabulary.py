"""Chargement et validation du vocabulaire de composition r47 (chantier 47).

Lit le registre versionné ``analysis/knowledge/composition_vocabulary.json``
(``anamu.composition-vocabulary/1``, livré par la tâche
``r47-hierarchie-hv-vocabulaire``) et expose les seules opérations dont le
planificateur a besoin :

- sélection d'unités **prouvées** (refus nommé d'une unité hypothèse,
  inconnue ou sans preuve) ;
- citation ``{unit_id, concept_id, evidence_ref}`` vérifiable : le couple
  (unité, concept) doit exister dans ``units_prouvees`` et l'``evidence_ref``
  (``path``/``line``/``concept_id``) doit correspondre à une preuve déclarée
  de l'unité ;
- appariement de concepts portés par un trait (``trait_index``) vers les
  unités prouvées qui les contiennent.

Aucune théorie musicale n'est dupliquée ici : ce module ne connaît que le
registre, ses statuts (``prouve`` / ``hypothese_a_verifier`` /
``not_promues`` / catalogue sans combinatoire) et ses preuves. Le garde-fou
complet du registre reste ``analysis/validation/r47_vocabulary_guard.py`` ;
celui-ci valide en plus, au chargement, que rien d'hypothèse ou de non promu
n'a été promu dans les unités prouvées.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

VOCABULARY_SCHEMA_VERSION = "anamu.composition-vocabulary/2"
SUPPORTED_VOCABULARY_SCHEMA_VERSIONS = frozenset({
    "anamu.composition-vocabulary/1",
    "anamu.composition-vocabulary/2",
})
PROMOTION_DECISIONS_SCHEMA_VERSION = "anamu.composition-promotion-decisions/1"

# Concepts hors du langage MIDI symbolique prouvé : jamais citables comme
# prouvés, même s'ils apparaissaient un jour dans une unité.
HORS_PERIMETRE_PREFIXES = ("audio.", "spectral")
HORS_PERIMETRE_FRAGMENTS = ("spectral", "microtonal")


def default_vocabulary_path() -> Path:
    return Path(__file__).resolve().parents[1] / "knowledge" / "composition_vocabulary.json"


class VocabularyRejected(ValueError):
    """Registre illisible/invalide ou sélection prouvée refusée nommément."""


def default_promotion_decisions_path() -> Path:
    return Path(__file__).resolve().parents[1] / "knowledge" / "composition_promotion_decisions.json"


def _is_hors_perimetre(concept_id: str) -> bool:
    return concept_id.startswith(HORS_PERIMETRE_PREFIXES) or any(
        frag in concept_id for frag in HORS_PERIMETRE_FRAGMENTS)


@dataclass(frozen=True)
class CompositionVocabulary:
    version: str
    units_prouvees: tuple[Mapping[str, Any], ...]
    unites_hypotheses: tuple[Mapping[str, Any], ...]
    relations: tuple[Mapping[str, Any], ...] = ()
    not_promues_concepts: frozenset = frozenset()
    catalogue_concepts: Mapping[str, str] = field(default_factory=dict)
    source_path: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------------ index
    @property
    def units_by_id(self) -> dict[str, Mapping[str, Any]]:
        return {str(u.get("id")): u for u in self.units_prouvees}

    @property
    def hypothesis_ids(self) -> frozenset:
        return frozenset(str(u.get("id")) for u in self.unites_hypotheses)

    @property
    def proven_concept_ids(self) -> frozenset:
        out: set[str] = set()
        for unit in self.units_prouvees:
            out.update(str(c) for c in unit.get("concept_ids") or [])
        return frozenset(out)

    @property
    def hypothesis_concept_ids(self) -> frozenset:
        out: set[str] = set()
        for unit in self.unites_hypotheses:
            out.update(str(c) for c in unit.get("concept_ids") or [])
        return frozenset(out)

    def classify_concept(self, concept_id: str) -> str:
        """Statut d'un concept au vocabulaire : prouve / hypothese /
        non_promu / catalogue_sans_unite / inconnu. Hors périmètre d'abord :
        un concept spectral/audio n'est jamais « prouvé » ici."""
        if _is_hors_perimetre(concept_id):
            return "hors_perimetre"
        if concept_id in self.proven_concept_ids:
            return "prouve"
        if concept_id in self.hypothesis_concept_ids:
            return "hypothese_a_verifier"
        if concept_id in self.not_promues_concepts:
            return "non_promu"
        if concept_id in self.catalogue_concepts:
            return "catalogue_sans_unite"
        return "inconnu"

    # --------------------------------------------------------------- citations
    def citation_for(self, unit_id: str, concept_id: str) -> dict[str, Any]:
        """Citation vérifiable d'une unité prouvée pour un de ses concepts.

        Lève ``VocabularyRejected`` pour unité hypothèse/inconnue, concept
        hors de l'unité, ou absence de preuve déclarée pour ce concept.
        """
        if unit_id in self.hypothesis_ids:
            raise VocabularyRejected(
                f"unite hypothese_a_verifier non citable comme prouvee : {unit_id}")
        unit = self.units_by_id.get(unit_id)
        if unit is None:
            raise VocabularyRejected(f"unite de vocabulaire inconnue : {unit_id}")
        if concept_id not in [str(c) for c in unit.get("concept_ids") or []]:
            raise VocabularyRejected(
                f"concept {concept_id!r} absent de l'unite prouvee {unit_id!r}")
        status = self.classify_concept(concept_id)
        if status != "prouve":
            raise VocabularyRejected(
                f"concept {concept_id!r} non prouve ({status}) dans l'unite {unit_id!r}")
        proof = next((p for p in unit.get("preuves") or []
                      if str(p.get("concept_id")) == concept_id), None)
        if proof is None:
            raise VocabularyRejected(
                f"unite {unit_id!r} sans preuve declaree pour {concept_id!r}")
        evidence_ref = {"path": str(proof.get("path")), "line": proof.get("line"),
                        "concept_id": concept_id}
        return {"unit_id": unit_id, "concept_id": concept_id,
                "evidence_ref": evidence_ref, "status": "prouve"}

    def select_units(self, unit_ids: Sequence[str]) -> list[Mapping[str, Any]]:
        """Sélection prouvée stricte (même refus que ``citation_for``)."""
        selected: list[Mapping[str, Any]] = []
        for unit_id in unit_ids:
            if unit_id in self.hypothesis_ids:
                raise VocabularyRejected(
                    f"unite hypothese_a_verifier non selectionnable comme prouvee : {unit_id}")
            unit = self.units_by_id.get(unit_id)
            if unit is None:
                raise VocabularyRejected(f"unite de vocabulaire inconnue : {unit_id}")
            if not unit.get("preuves"):
                raise VocabularyRejected(
                    f"unite sans preuve refusee en selection prouvee : {unit_id}")
            selected.append(unit)
        return selected

    def units_for_concepts(self, concept_ids: Sequence[str]) -> list[dict[str, Any]]:
        """Citations des unités prouvées contenant au moins un concept donné.

        Une citation par unité, sur le premier concept fourni qu'elle contient
        (ordre d'entrée conservé). Aucun concept hypothèse/non promu/hors
        périmètre ne produit de citation.
        """
        wanted = [str(c) for c in concept_ids]
        out: list[dict[str, Any]] = []
        for unit_id, unit in self.units_by_id.items():
            held = [str(c) for c in unit.get("concept_ids") or []]
            match = next((c for c in wanted if c in held), None)
            if match is not None:
                out.append(self.citation_for(unit_id, match))
        return out

    # -------------------------------------------------------------- validation
    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.version not in SUPPORTED_VOCABULARY_SCHEMA_VERSIONS:
            errors.append(f"schema_version {self.version!r} hors versions supportées")
        seen: set[str] = set()
        for unit in self.units_prouvees:
            uid = str(unit.get("id"))
            if uid in seen:
                errors.append(f"unite prouvee dupliquee : {uid}")
            seen.add(uid)
            if uid in self.hypothesis_ids:
                errors.append(f"unite a la fois prouvee et hypothese : {uid}")
            concepts = [str(c) for c in unit.get("concept_ids") or []]
            if not concepts:
                errors.append(f"unite prouvee sans concept : {uid}")
            preuves = unit.get("preuves") or []
            if not preuves:
                errors.append(f"unite prouvee sans preuve : {uid}")
            for concept in concepts:
                if _is_hors_perimetre(concept):
                    errors.append(f"concept hors perimetre promu : {uid} -> {concept}")
                elif concept in self.hypothesis_concept_ids:
                    errors.append(f"concept hypothese promu : {uid} -> {concept}")
                elif concept in self.not_promues_concepts:
                    errors.append(f"concept non promu promu : {uid} -> {concept}")
            for proof in preuves:
                if str(proof.get("concept_id")) not in concepts:
                    errors.append(
                        f"preuve hors unite : {uid} -> {proof.get('concept_id')!r}")
        known = set(self.units_by_id) | set(self.hypothesis_ids)
        for rel in self.relations:
            for side in ("from_unite", "to_unite"):
                if rel.get(side) not in known:
                    errors.append(f"relation {rel.get('id')!r} : {side}={rel.get(side)!r} inconnu")
        errors.extend(self._validate_promotions_r48())
        return errors

    def _validate_promotions_r48(self) -> list[str]:
        """r48 : tout concept promu (hors les 56 concepts déjà en unités r47)
        doit figurer au registre de décisions avec double preuve relue :
        décision ``promu_double_preuve``, témoin (path/line/concept_id),
        unité prouvée nommée, statut inventaire ``prouve``, non hors périmètre.
        Les vocabulaires /1 (antérieurs à r48) ne sont pas soumis à cette
        exigence nouvelle ; les /2 le sont."""
        if self.version != VOCABULARY_SCHEMA_VERSION:
            return []
        errors: list[str] = []
        try:
            decisions_data = json.loads(
                default_promotion_decisions_path().read_text(encoding="utf-8"))
        except Exception as exc:  # registre absent/illisible : promotion /2 refusée
            return [f"registre de decisions r48 illisible : {exc}"]
        if decisions_data.get("schema_version") != PROMOTION_DECISIONS_SCHEMA_VERSION:
            errors.append("registre de decisions r48 : schema_version invalide")
        by_concept: dict[str, Mapping[str, Any]] = {}
        for entry in decisions_data.get("decisions") or []:
            if isinstance(entry, Mapping) and entry.get("concept_id"):
                cid = str(entry["concept_id"])
                if cid in by_concept:
                    errors.append(f"decision r48 dupliquee : {cid}")
                by_concept[cid] = entry
        promoted = {str(c) for u in self.units_prouvees for c in u.get("concept_ids") or []}
        for unit in self.units_prouvees:
            promo = unit.get("promotion_r48")
            for concept in [str(c) for c in unit.get("concept_ids") or []]:
                if promo and str(promo.get("concept_id", concept)) == concept:
                    entry = promo
                elif concept in by_concept and by_concept[concept].get("decision") == "promu_double_preuve" \
                        and by_concept[concept].get("unite_prouvee_nommee") == str(unit.get("id")):
                    entry = by_concept[concept]
                else:
                    continue
                dec = by_concept.get(concept)
                if dec is None:
                    errors.append(f"concept promu sans decision r48 nommee : {concept}")
                elif dec.get("decision") != "promu_double_preuve":
                    errors.append(f"concept promu sans double preuve r48 : {concept} ({dec.get('decision')})")
                elif dec.get("statut_inventaire") != "prouve":
                    errors.append(f"concept promu non prouve a l'inventaire r48 : {concept}")
                elif _is_hors_perimetre(concept) or dec.get("hors_perimetre"):
                    errors.append(f"concept hors perimetre promu r48 : {concept}")
                elif not (dec.get("temoin") or {}).get("path") or not (dec.get("temoin") or {}).get("line") \
                        or (dec.get("temoin") or {}).get("concept_id") != concept \
                        or not dec.get("unite_prouvee_nommee"):
                    errors.append(f"temoin de double preuve r48 incomplet : {concept}")
                promo_ref = (promo or {}).get("temoin") or {}
                dec_ref = dec.get("temoin") or {}
                if promo_ref and (str(promo_ref.get("path")) != str(dec_ref.get("path"))
                                  or promo_ref.get("line") != dec_ref.get("line")):
                    errors.append(f"temoin promo/decision divergent r48 : {concept}")
        return errors

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], *, source_path: Optional[str] = None
                  ) -> "CompositionVocabulary":
        if not isinstance(data, Mapping) or data.get("schema_version") not in SUPPORTED_VOCABULARY_SCHEMA_VERSIONS:
            got = data.get("schema_version") if isinstance(data, Mapping) else type(data).__name__
            raise VocabularyRejected(
                f"vocabulaire invalide : schema_version {got!r} hors {sorted(SUPPORTED_VOCABULARY_SCHEMA_VERSIONS)!r}")
        not_promues = frozenset(str(e.get("concept_id")) for e in data.get("not_promues") or []
                                if isinstance(e, Mapping) and e.get("concept_id"))
        catalogue: dict[str, str] = {}
        for entry in data.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []:
            if isinstance(entry, Mapping) and entry.get("concept_id"):
                catalogue[str(entry["concept_id"])] = str(entry.get("statut_inventaire") or "")
        vocab = cls(
            version=str(data["schema_version"]),
            units_prouvees=tuple(u for u in data.get("units_prouvees") or [] if isinstance(u, Mapping)),
            unites_hypotheses=tuple(u for u in data.get("unites_hypotheses") or [] if isinstance(u, Mapping)),
            relations=tuple(r for r in data.get("relations") or [] if isinstance(r, Mapping)),
            not_promues_concepts=not_promues,
            catalogue_concepts=catalogue,
            source_path=source_path,
            raw=dict(data),
        )
        errors = vocab.validate()
        if errors:
            raise VocabularyRejected("vocabulaire r47 invalide : " + "; ".join(errors[:8]))
        return vocab


def load_vocabulary(path: Optional[Any] = None) -> CompositionVocabulary:
    """Charge le registre versionné (défaut : ``knowledge/composition_vocabulary.json``).

    ``path`` peut être un chemin ou un mapping déjà chargé (validation incluse).
    """
    if isinstance(path, Mapping):
        return CompositionVocabulary.from_dict(path)
    location = Path(path) if path is not None else default_vocabulary_path()
    try:
        data = json.loads(location.read_text(encoding="utf-8"))
    except OSError as exc:
        raise VocabularyRejected(f"vocabulaire r47 illisible ({location}) : {exc}") from exc
    except ValueError as exc:
        raise VocabularyRejected(f"vocabulaire r47 illisible ({location}) : JSON invalide : {exc}") from exc
    return CompositionVocabulary.from_dict(data, source_path=str(location))
