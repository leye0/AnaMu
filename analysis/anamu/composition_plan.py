"""Plan compositionnel typé depuis Intent + traits retenus (r32, chantier 41).

Transformer un ``Intent`` (:mod:`anamu.composition_intent`) et les traits
retenus par la recherche du chantier 41 (:mod:`anamu.trait_index`, résultat
``search``) en un plan exécutable par les opérateurs du noyau : sections,
trajectoire harmonique et cadences, cellules/motifs et transformations,
rythme/métrique déclaré, texture et rôles instrumentaux déclarés,
contraintes, préférences et verrouillages.

Aucune règle musicale n'est dupliquée ici :

- en majeur/mineur, les étiquettes sont réalisées et relues par
  ``harmony.chords.realize``, la progression et ses cadences par
  ``harmony.progression.analyze``, les prédominantes par
  ``harmony.functions.predominant_candidates``, une chaîne de dominantes
  appliquées par ``rootmotion.compose.compose_dominant_chain``, et
  l'harmonisation d'un document verrouillé par
  ``application.harmonization.harmonization_document_proposals`` ;
- en mode modal (dorien, phrygien, lydien, mixolydien, locrien), les degrés
  et qualités viennent de ``tonal.degrees``, la réalisation de
  ``tonal.function.realize_roman``, la lecture de ``tonal.journey`` et le
  verdict de cadence de ``domains.harmony.cadences.classify_cadence``.

Le planificateur ne fait que *choisir des paramètres* (forme issue de
l'Intent, cadence finale demandée, nombre de mesures déclaré, rythme
harmonique déclaré) et les soumettre aux évaluateurs ci-dessus. Un
paramètre LLM éventuel n'est accepté que s'il appartient à la liste blanche
``PARAMETER_SPECS`` (aucune note) ; tout paramètre hors liste, hors bornes
ou touchant un champ verrouillé est rejeté avec motif et consigné.

Chaque décision du plan cite sa source : un trait retenu (``trait_id``,
``piece_id``, empreintes), un champ de l'Intent, un verrouillage, un
  paramètre accepté ou un défaut explicite du planificateur. Un plan
incompatible avec un verrou ou une contrainte stricte reconnue est
``status="conflicted"`` et ``executable=False`` : il est sérialisable pour
relecture, jamais applicable silencieusement.

Consommation du vocabulaire r47 (chantier 47, ``anamu.composition_vocabulary``)
: par défaut (r48, ``vocabulary=None``), le registre versionné du dépôt est
chargé ; chaque emplacement n'est libellé ``vocabulary`` que si une
combinatoire prouvée gouverne son choix : adjacence prédominant→dominant
et continuation dominante pré-terminale (``schema_predominant_dominante``,
concepts ``harmony.predominant_path`` / ``harmony.dominant_continuation``),
ou queue de cadence aux articulations (``cadence_schema_arrivee``,
``harmony.cadential_arrival_shape`` / ``form.cadential_trajectory``), la
forme finale restant soumise comme avant à l'évaluateur de cadence du
domaine. L'alternance intérieure résiduelle est ``generic_unproven`` même
vocabulaire chargé ; ``chord_label_fill`` ∈ {``vocabulary_prouve``,
``mixte_<n>_generic_unproven``, ``generic_unproven``}. Chaque section cite
ses unités choisies (``concept_id`` + ``evidence_ref`` vérifiables au
garde-fou ``r47_plan_guard``). Le cycle générique historique
(``_fill_labels``) ne sert plus que de repli explicite nommé
(``generic_fallback_explicit`` journalisé : paramètre explicite forcé ou
registre par défaut illisible motivé) : tout emplacement qu'il remplit est
libellé ``generic_unproven`` dans la section, le journal de décisions et le
rapport de trajectoire — jamais présenté comme choix prouvé, jamais de plan
générique silencieux. Un vocabulaire explicite illisible/invalide ou une
unité inconnue/hypothèse demandée explicitement est refusée nommément
(``PlanRejected``, inchangé r47). Les motifs issus de ``trait_index``
restent ``declare_only`` (la génération ne les réalise pas comme matériau) :
aucun statut ``realise`` n'est émis par le planificateur, et un motif sans
unité prouvée correspondante au vocabulaire est ``refuse_nom`` ou libellé
hypothèse, jamais promu.

Contraintes strictes reconnues mécaniquement (documentées, jamais étendues
en silence) : cadence exigée/interdite nommée dans ``Intent.constraints``
et accord interdit sous les formes ``accord X interdit``,
``interdire/exclure/sans l'accord X``, ``pas de X``. Tout autre texte libre
de contrainte est conservé verbatim comme préférence non interprétée.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Sequence

PLAN_SCHEMA_VERSION = "anamu.composition-plan/1"

# Formes de l'Intent -> séquence de sections déclarées (clé, rôle, clôture).
# La clôture des sections non finales est un paramètre déclaré du plan ;
# seule la clôture finale est soumise à l'évaluateur de cadence, et toute
# section est relue par le même évaluateur.
FORM_SECTIONS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "aba": (("A", "exposition", "open"), ("B", "developpement", "middle"), ("A", "reprise", "final")),
    "binary": (("A", "exposition", "open"), ("B", "developpement", "final")),
    "free": (("A", "sequence_libre", "final"),),
    "fugue": (("exposition", "sujet", "open"), ("episode", "divertissement", "middle"), ("reexposition", "retour", "final")),
    "minuet": (("menuet", "exposition", "open"), ("trio", "developpement", "middle"), ("menuet", "reprise", "final")),
    "rondo": (("refrain", "refrain", "open"), ("episode-1", "episode", "middle"), ("refrain", "refrain", "open"), ("episode-2", "episode", "middle"), ("refrain", "refrain", "final")),
    "sonata": (("exposition", "exposition", "open"), ("developpement", "developpement", "middle"), ("reexposition", "reprise", "final")),
    "strophic": (("couplet-1", "couplet", "middle"), ("couplet-2", "couplet", "middle"), ("couplet-3", "couplet", "final")),
    "ternary": (("A", "exposition", "open"), ("B", "developpement", "middle"), ("A", "reprise", "final")),
    "theme_and_variations": (("theme", "theme", "middle"), ("variation-1", "variation", "middle"), ("variation-2", "variation", "middle"), ("variation-3", "variation", "final")),
    "through_composed": (("section-1", "sequence", "open"), ("section-2", "sequence", "middle"), ("section-3", "sequence", "middle"), ("section-4", "sequence", "final")),
}

# Paramètres de plan (jamais des notes) acceptés d'un candidat LLM ou d'un
# appelant structuré : clé -> (type, bornes ou vocabulaire, défaut).
PARAMETER_SPECS: dict[str, dict[str, Any]] = {
    "bars_per_section": {"type": "int", "min": 2, "max": 32, "default": 8},
    "bars_per_chord": {"type": "int", "min": 1, "max": 8, "default": 2},
    "predominant_seventh": {"type": "bool", "default": False},
    "dominant_chain_depth": {"type": "int", "min": 0, "max": 3, "default": 1},
    "texture_density": {"type": "enum", "values": ("sparse", "moderate", "dense"), "default": "moderate"},
    "meter_numerator": {"type": "int", "min": 2, "max": 12, "default": 4},
    "meter_denominator": {"type": "enum", "values": (2, 3, 4, 6, 8, 12), "default": 4},
    "tempo_bpm": {"type": "number", "min": 20, "max": 240, "default": None},
    "figuration_by_section": {"type": "figuration", "default": None},
}

FIGURATION_PARAMETER = "figuration_by_section"
FIGURATION_PARAMETER_ALIAS = "figuration"
#: Patrons de figuration/texture (jamais de notes) : mélodique (une ligne)
#: et piano (plusieurs lignes du même instrument). ``none`` = squelette
#: homorythmique historique, conservé par défaut quand le paramètre absent.
FIGURATION_PATTERNS_MELODIC = ("none", "arpege", "passage")
FIGURATION_PATTERNS_PIANO = ("none", "plaque", "arpege", "pulsation")
FIGURATION_PATTERN_ALIASES = {
    "squelette": "none", "homorythmique": "none", "homorythmic": "none",
    "arpeggio": "arpege", "arpège": "arpege", "arpegio": "arpege",
    "passage": "passage", "passing": "passage", "voisinage": "passage",
    "neighbor": "passage", "broderie": "passage",
    "plaque": "plaque", "plaqué": "plaque", "blocked": "plaque", "chord": "plaque",
    "pulsation": "pulsation", "pulse": "pulsation",
}
FIGURATION_PIANO_PARTS = frozenset({"piano", "organ", "guitar", "harp"})


def canonical_figuration_pattern(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    key = value.strip().lower()
    if key in FIGURATION_PATTERNS_MELODIC or key in FIGURATION_PATTERNS_PIANO:
        return key
    return FIGURATION_PATTERN_ALIASES.get(key)

_MODAL_MODES = frozenset({"dorian", "phrygian", "lydian", "mixolydian", "locrian"})
_MAJOR_ALIASES = frozenset({"major", "ionian", "majeur"})
_MINOR_ALIASES = frozenset({"minor", "aeolian", "natural_minor", "mineur"})

_FORBIDDEN_PATTERNS = (
    re.compile(r"\baccord\s+([IViv][^\s,;.\"]*)\s+(?:interdit|exclu)"),
    re.compile(r"\b(?:interdire?|exclure|sans)\s+(?:l['’]accord\s+|les\s+accords?\s+|le\s+chiffrage\s+)?([IViv][^\s,;.\"]*)"),
    re.compile(r"\bpas\s+de\s+([IViv][^\s,;.\"]*)"),
)
_STRICT_CADENCE_RE = re.compile(r"\b(exig\w*|requis\w*|obligatoire|interdit\w*)\b[^.\n]{0,40}?\b(authentique|plagal\w*)\b"
                                r"|\b(authentique|plagal\w*)\b[^.\n]{0,40}?\b(exig\w*|requis\w*|obligatoire|interdit\w*)\b")


class PlanRejected(ValueError):
    """Entrée structurellement invalide : rien n'est planifié."""


def _figuration_parameter_problem(value: Any) -> Optional[str]:
    """Contrôle structurel du paramètre de figuration (aucune note admise)."""
    if not isinstance(value, Mapping) or not value:
        return "figuration_by_section : objet non vide {section_id: {partie: patron}} attendu"
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"figuration_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry:
            return (f"figuration_by_section.{section_key} : objet non vide "
                    "{instrument_key: patron} attendu (aucune note)")
        for part_key, pat in entry.items():
            if not isinstance(part_key, str) or not part_key.strip():
                return f"figuration_by_section.{section_key} : clé de partie illisible {part_key!r}"
            pattern = pat.get("pattern") if isinstance(pat, Mapping) else pat
            if canonical_figuration_pattern(pattern) is None:
                allowed = sorted(set(FIGURATION_PATTERNS_MELODIC) | set(FIGURATION_PATTERNS_PIANO))
                return (f"figuration_by_section.{section_key}.{part_key} : patron "
                        f"{pattern!r} hors vocabulaire de patrons {allowed} "
                        "ou sans unité prouvée associée ; refus nommé, jamais promu")
            if isinstance(pat, Mapping):
                for extra in sorted(set(pat) - {"pattern", "vocabulary_unit"}):
                    return (f"figuration_by_section.{section_key}.{part_key} : champ "
                            f"{extra!r} hors contrat (patron + éventuelle unité déclarée "
                            "seulement ; aucune note)")
                unit = pat.get("vocabulary_unit")
                if unit is not None and (not isinstance(unit, str) or not unit.strip()):
                    return (f"figuration_by_section.{section_key}.{part_key} : "
                            "vocabulary_unit illisible")
    return None


def validate_plan_parameters(candidate: Any, intent: Any) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Valide les paramètres de plan contre la liste blanche.

    Retourne (acceptés, rejetés, conflits). Un paramètre touchant un champ
    verrouillé produit à la fois un rejet et un conflit nommé.
    """
    accepted: dict[str, Any] = {}
    rejected: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    if candidate is None:
        candidate = {}
    if isinstance(candidate, Mapping) and FIGURATION_PARAMETER_ALIAS in candidate \
            and FIGURATION_PARAMETER not in candidate:
        candidate = {**dict(candidate), FIGURATION_PARAMETER: candidate[FIGURATION_PARAMETER_ALIAS]}
        candidate.pop(FIGURATION_PARAMETER_ALIAS, None)
    if not isinstance(candidate, Mapping):
        rejected.append({"parameter": "<racine>", "reason": f"objet attendu, reçu {type(candidate).__name__}"})
        return accepted, rejected, conflicts
    lockings: Mapping[str, Any] = intent.lockings or {}
    locked_duration = lockings.get("duration") if isinstance(lockings, Mapping) else None
    locked_bars = locked_duration.get("bars") if isinstance(locked_duration, Mapping) else None
    for key in sorted(str(k) for k in candidate):
        value = candidate[key]
        def reject(reason: str, *, conflict_kind: str | None = None) -> None:
            rejected.append({"parameter": key, "value": repr(value)[:120], "reason": reason})
            if conflict_kind:
                conflicts.append({"kind": conflict_kind, "parameter": key, "value": repr(value)[:120],
                                  "detail": reason, "sources": [{"source_kind": "locked_field", "field": "duration"}]})
        if key not in PARAMETER_SPECS:
            reject("paramètre hors liste blanche du plan (aucune note, aucun champ libre accepté)")
            continue
        spec = PARAMETER_SPECS[key]
        if key == "bars_per_section" and locked_bars is not None:
            reject("bars_per_section modifierait le nombre de mesures verrouillé (duration.bars)",
                   conflict_kind="locked_override_attempt")
            continue
        kind = spec["type"]
        if kind == "figuration":
            problem = _figuration_parameter_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "bool" and not isinstance(value, bool):
            reject("booléen attendu")
        elif kind == "int" and (not isinstance(value, int) or isinstance(value, bool)
                                or not spec["min"] <= value <= spec["max"]):
            reject(f"entier dans [{spec['min']}, {spec['max']}] attendu")
        elif kind == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)
                                  or not spec["min"] <= float(value) <= spec["max"]):
            reject(f"nombre dans [{spec['min']}, {spec['max']}] attendu")
        elif kind == "enum" and value not in spec["values"]:
            reject(f"valeur dans {list(spec['values'])} attendue")
        else:
            accepted[key] = value
    return accepted, rejected, conflicts


@dataclass(frozen=True)
class CompositionPlan:
    status: str  # "proposed" | "conflicted"
    intent_dict: dict[str, Any]
    intent_sha256: str
    key_block: dict[str, Any]
    sources: dict[str, Any]
    sections: tuple[dict[str, Any], ...]
    harmonic_trajectory: dict[str, Any]
    motifs: tuple[dict[str, Any], ...]
    rhythm: dict[str, Any]
    texture: dict[str, Any]
    constraints_block: dict[str, Any]
    preferences: tuple[dict[str, Any], ...]
    decisions: tuple[dict[str, Any], ...]
    conflicts: tuple[dict[str, Any], ...]
    parameters: dict[str, Any]
    alerts: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()

    @property
    def executable(self) -> bool:
        return self.status == "proposed" and not self.conflicts

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": PLAN_SCHEMA_VERSION,
            "status": self.status,
            "executable": self.executable,
            "intent": self.intent_dict,
            "intent_canonical_sha256": self.intent_sha256,
            "key": self.key_block,
            "plan_parameters": self.parameters,
            "sources": self.sources,
            "sections": list(self.sections),
            "harmonic_trajectory": self.harmonic_trajectory,
            "motifs_and_transformations": list(self.motifs),
            "rhythm": self.rhythm,
            "texture_and_roles": self.texture,
            "constraints": self.constraints_block,
            "preferences": list(self.preferences),
            "decisions": list(self.decisions),
            "conflicts": list(self.conflicts),
            "alerts": list(self.alerts),
            "limits": list(self.limits),
        }

    def canonical_sha256(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CompositionPlan":
        if not isinstance(data, Mapping) or data.get("schema_version") != PLAN_SCHEMA_VERSION:
            raise PlanRejected(f"schéma {data.get('schema_version') if isinstance(data, Mapping) else type(data).__name__!r} != {PLAN_SCHEMA_VERSION!r}")
        for key in ("status", "intent", "key", "sections", "decisions", "conflicts"):
            if key not in data:
                raise PlanRejected(f"plan incomplet : champ {key!r} manquant")
        plan = cls(
            status=str(data["status"]),
            intent_dict=dict(data["intent"]),
            intent_sha256=str(data.get("intent_canonical_sha256") or ""),
            key_block=dict(data.get("key") or {}),
            sources=dict(data.get("sources") or {}),
            sections=tuple(data.get("sections") or ()),
            harmonic_trajectory=dict(data.get("harmonic_trajectory") or {}),
            motifs=tuple(data.get("motifs_and_transformations") or ()),
            rhythm=dict(data.get("rhythm") or {}),
            texture=dict(data.get("texture_and_roles") or {}),
            constraints_block=dict(data.get("constraints") or {}),
            preferences=tuple(data.get("preferences") or ()),
            decisions=tuple(data.get("decisions") or ()),
            conflicts=tuple(data.get("conflicts") or ()),
            parameters=dict(data.get("plan_parameters") or {}),
            alerts=tuple(data.get("alerts") or ()),
            limits=tuple(data.get("limits") or ()),
        )
        missing = verify_traceability(plan)
        if missing:
            raise PlanRejected("décisions sans source traçable : " + "; ".join(missing[:5]))
        return plan


def verify_traceability(plan: CompositionPlan) -> list[str]:
    """Chaque décision référence un trait source, un champ Intent, un verrou,
    un paramètre accepté ou un défaut déclaré du planificateur."""
    trait_refs = {(t.get("piece_id"), t.get("trait_id")) for t in plan.sources.get("traits") or []}
    intent_fields = set(plan.intent_dict) | {"duration.bars", "tonality.tonic", "tonality.mode"}
    problems: list[str] = []
    accepted_params = set((plan.parameters.get("accepted") or {}).keys())
    for decision in plan.decisions:
        sources = decision.get("sources") or []
        if not sources:
            problems.append(f"décision {decision.get('id')!r} sans source")
            continue
        for src in sources:
            kind = src.get("source_kind")
            if kind == "trait":
                if (src.get("piece_id"), src.get("trait_id")) not in trait_refs:
                    problems.append(f"décision {decision.get('id')!r} : trait source absent des sources du plan ({src.get('trait_id')!r})")
            elif kind in ("intent_field", "locked_field"):
                if src.get("field") not in intent_fields and src.get("field") not in (plan.intent_dict.get("lockings") or {}):
                    problems.append(f"décision {decision.get('id')!r} : champ Intent inconnu {src.get('field')!r}")
            elif kind == "llm_parameter":
                if src.get("parameter") not in accepted_params:
                    problems.append(f"décision {decision.get('id')!r} : paramètre non accepté cité {src.get('parameter')!r}")
            elif kind == "vocabulary":
                if not src.get("unit_id") or not src.get("concept_id") or not src.get("evidence_ref"):
                    problems.append(f"décision {decision.get('id')!r} : citation vocabulaire incomplète {src!r}")
            elif kind != "plan_default":
                problems.append(f"décision {decision.get('id')!r} : type de source inconnu {kind!r}")
    return problems


def _intent_source(field_name: str) -> dict[str, Any]:
    return {"source_kind": "intent_field", "field": field_name}


def _locked_source(field_name: str) -> dict[str, Any]:
    return {"source_kind": "locked_field", "field": field_name}


def _trait_source(piece_id: Any, trait_id: Any) -> dict[str, Any]:
    return {"source_kind": "trait", "piece_id": piece_id, "trait_id": trait_id}


def _retained_traits(search_result: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    traits: list[dict[str, Any]] = []
    alerts: list[dict[str, Any]] = []
    if not isinstance(search_result, Mapping):
        return traits, alerts
    alerts = [dict(a) for a in search_result.get("alerts") or [] if isinstance(a, Mapping)]
    seen: set[tuple[Any, Any]] = set()
    for suggestion in search_result.get("suggestions") or []:
        if not isinstance(suggestion, Mapping):
            continue
        for cited in suggestion.get("cited_traits") or []:
            if not isinstance(cited, Mapping) or not cited.get("trait_id"):
                continue
            key = (suggestion.get("piece_id"), cited.get("trait_id"))
            if key in seen:
                continue
            seen.add(key)
            prov = cited.get("provenance") if isinstance(cited.get("provenance"), Mapping) else {}
            traits.append({
                "piece_id": suggestion.get("piece_id"),
                "trait_id": cited.get("trait_id"),
                "kind": cited.get("kind"),
                "detector": cited.get("detector"),
                "concept_ids": list(cited.get("concept_ids") or []),
                "scope_kind": cited.get("scope_kind"),
                "functions_derived": list(cited.get("functions_derived") or []),
                "abstraction": cited.get("abstraction") if isinstance(cited.get("abstraction"), Mapping) else {},
                "matched_requested": [m.get("requested") for m in suggestion.get("matched_requests") or []
                                       if isinstance(m, Mapping) and m.get("trait_id") == cited.get("trait_id")],
                "provenance": {
                    "piece_id": suggestion.get("piece_id"),
                    "report_input_fingerprint": prov.get("report_input_fingerprint") or suggestion.get("report_fingerprint"),
                    "report_file_sha256": prov.get("report_file_sha256") or suggestion.get("report_file_sha256"),
                    "midi_sha256": prov.get("midi_sha256") or suggestion.get("midi_sha256"),
                    "evidence_observation_ids": list(prov.get("evidence_observation_ids") or []),
                },
                "limits": list(cited.get("limits") or []),
            })
    traits.sort(key=lambda t: (str(t["piece_id"]), str(t["trait_id"])))
    return traits, alerts


def _strict_cadence_and_forbidden(intent: Any) -> tuple[dict[str, str], list[str]]:
    strict: dict[str, str] = {}
    for text in intent.constraints:
        low = text.lower()
        m = _STRICT_CADENCE_RE.search(low)
        if not m:
            continue
        groups = [g for g in m.groups() if g]
        cadence_word = next((g for g in groups if g.startswith(("authentique", "plagal"))), "")
        kind = "authentic" if cadence_word.startswith("authentique") else "plagal"
        actuator = next((g for g in groups if g != cadence_word), "")
        if "interdit" in actuator:
            strict.setdefault(f"forbidden_{kind}", text)
        else:
            strict.setdefault(kind, text)
    forbidden: list[str] = []
    for text in intent.constraints:
        for pattern in _FORBIDDEN_PATTERNS:
            for match in pattern.finditer(text):
                label = match.group(1).strip(" ,;.")
                if label and label.lower() not in ("l", "les", "pas"):
                    forbidden.append(label)
    return strict, sorted(set(forbidden))


def _harmony_key(intent: Any) -> tuple[dict[str, Any], Any, str]:
    from anamu.harmony.pitch import Key
    tonic = str(intent.tonality.get("tonic") or "C")
    mode = str(intent.tonality.get("mode") or "major").lower()
    if mode in _MAJOR_ALIASES:
        stack, canonical, suffix = "harmony.major_minor", "major", ""
    elif mode in _MINOR_ALIASES:
        stack, canonical, suffix = "harmony.major_minor", "minor", "m"
    elif mode in _MODAL_MODES:
        return ({"tonic": tonic, "mode": mode, "evaluation_stack": "tonal.modal",
                 "evaluators": ["anamu.tonal.degrees", "anamu.tonal.function.realize_roman",
                                "anamu.tonal.journey.read_chord_all", "anamu.domains.harmony.cadences.classify_cadence"]}, None, "tonal.modal")
    else:  # pragma: no cover - Intent déjà validé
        raise PlanRejected(f"mode non planifiable : {mode!r}")
    key = Key.parse(f"{tonic}{suffix}")
    return ({"tonic": key.to_dict()["tonic"], "mode": canonical, "evaluation_stack": stack,
             "evaluators": ["anamu.harmony.chords.realize", "anamu.harmony.progression.analyze",
                            "anamu.harmony.functions.predominant_candidates",
                            "anamu.rootmotion.compose.compose_dominant_chain"]}, key, "harmony.major_minor")


def _degree_labels_modal(tonic: str, mode: str) -> dict[int, str]:
    from anamu.harmony.pitch import parse_tonic
    from anamu.tonal.degrees import degree_alteration, diatonic_quality, mode_by_name, roman_for_degree
    resolved = mode_by_name(mode)
    pc = parse_tonic(tonic)
    labels: dict[int, str] = {}
    for degree in range(1, 8):
        root_pc = (pc + resolved.intervals[degree - 1]) % 12
        quality = diatonic_quality(pc, mode, root_pc, 3)
        label = roman_for_degree(degree, degree_alteration(mode, degree), quality in ("min", "dim"))
        if quality == "dim":
            label += "°"
        elif quality == "aug":
            label += "+"
        labels[degree] = label
    return labels


def _fill_labels(labels_by_role: dict[str, str], count: int, closing: str, cadence_kind: str) -> list[str]:
    """Repli générique historique — n'est plus la source par défaut (r47).

    Conservé uniquement comme repli explicite nommé ``generic_fallback_explicit``
    (r48 : paramètre explicite forcé ou registre par défaut illisible).
    """
    prefix_cycle = [labels_by_role["tonic"], labels_by_role["submediant"], labels_by_role["tonic"], labels_by_role["predominant"]]
    if closing == "final" and cadence_kind == "plagal":
        closing_pair = [labels_by_role["plagal_predominant"], labels_by_role["tonic"]]
    elif closing == "final":
        closing_pair = [labels_by_role["dominant"], labels_by_role["tonic"]]
        if count >= 3:
            closing_pair = [labels_by_role["predominant"], labels_by_role["dominant"], labels_by_role["tonic"]]
    elif closing == "open":
        closing_pair = [labels_by_role["dominant"]]
    else:
        closing_pair = [labels_by_role["predominant"]]
    room = max(0, count - len(closing_pair))
    fill = [prefix_cycle[i % len(prefix_cycle)] for i in range(room)]
    return (fill + closing_pair)[:count] if count >= len(closing_pair) else closing_pair[-count:]


# Unités prouvées du vocabulaire r47 consommées par le planificateur.
# Aucune règle musicale nouvelle : le schéma prédominant → dominante porte
# les emplacements intérieurs, le schéma de cadence porte les articulations
# (fermeture de section / clôture finale) ; l'évaluateur du domaine reste
# seul juge de la cadence effectivement lue.
_VOCAB_SCHEMA_UNIT = "schema_predominant_dominante"
_VOCAB_SCHEMA_CONCEPTS = ("harmony.predominant_path", "harmony.dominant_continuation")
_VOCAB_CADENCE_UNIT = "cadence_schema_arrivee"
_VOCAB_CADENCE_CONCEPTS = ("harmony.cadential_arrival_shape", "form.cadential_trajectory")
_VOCAB_SECTION_UNIT = "section_forme_retours_contrastes"
_VOCAB_SECTION_CONCEPT = "form.independent_returns"
_VOCAB_MOTIF_UNITS = (
    "motif_cellule_adjacente", "motif_reprise_exacte",
    "motif_transformation_ordonnee", "motif_reseau_transformations",
    "ligne_tons_etrangers",
)
_MOTIF_ABSTRACTION_TO_UNIT = {
    "motif_transformable": ("motif_transformation_ordonnee", "motif.direct_pitch_transposition"),
    "plan": ("motif_cellule_adjacente", "motif.adjacent_cell_sequence"),
    "texture": ("texture_couches_synchrones", "orchestration.synchronized_layer_relation"),
}


def _vocabulary_citations(vocabulary: Any, unit_id: str,
                            concept_ids: Sequence[str]) -> list[dict[str, Any]]:
    """Citations vérifiables (unit/concept/evidence_ref) ou [] si indisponibles."""
    if vocabulary is None:
        return []
    out: list[dict[str, Any]] = []
    for concept_id in concept_ids:
        try:
            out.append(vocabulary.citation_for(unit_id, concept_id))
        except Exception:
            continue
    return out


def _vocabulary_source(citation: Mapping[str, Any]) -> dict[str, Any]:
    return {"source_kind": "vocabulary", "unit_id": citation["unit_id"],
            "concept_id": citation["concept_id"], "evidence_ref": dict(citation["evidence_ref"])}


def _vocabulary_head_tail_len(count: int, closing: str, cadence_kind: str) -> tuple[int, int]:
    """(head_len, tail_len) d'une section — frontière unique tête/queue.

    La queue est l'articulation gouvernée par ``cadence_schema_arrivee`` ;
    la tête est la zone ``schema_predominant_dominante`` où seuls
    l'adjacence prédominant→dominant et la continuation dominante
    pré-terminale sont gouvernées (r48).
    """
    if closing == "final" and cadence_kind == "plagal":
        tail_len = 2
    elif closing == "final":
        tail_len = 3 if count >= 3 else 2
    elif closing == "open":
        tail_len = 1
    else:
        tail_len = 1
    tail_len = min(tail_len, count)
    return count - tail_len, tail_len


def _fill_labels_from_vocabulary(roles: dict[str, str], count: int, closing: str,
                                 cadence_kind: str, vocabulary: Any) -> tuple[list[str], list[dict[str, Any]], list[str], list[int]]:
    """Choisit les étiquettes d'une section depuis des unités prouvées r47.

    Retourne (étiquettes, citations des unités consommatrices, concepts
    couverts, indices génériques). Seuls sont gouvernés par une
    combinatoire prouvée (r48, provenance honnête) : l'adjacence
    prédominant→dominant, la continuation dominante pré-terminale
    (``schema_predominant_dominante``) et la queue de cadence aux
    articulations (``cadence_schema_arrivee``). L'alternance intérieure
    résiduelle, les queues sans citation de cadence et les têtes sans
    schéma citable sont retournées dans les indices génériques pour
    libellage ``generic_unproven`` par l'appelant — jamais de choix
    silencieux ni de repli repeint en prouvé.
    """
    schema_citations = _vocabulary_citations(vocabulary, _VOCAB_SCHEMA_UNIT, _VOCAB_SCHEMA_CONCEPTS)
    cadence_citations = _vocabulary_citations(vocabulary, _VOCAB_CADENCE_UNIT, _VOCAB_CADENCE_CONCEPTS)
    citations: list[dict[str, Any]] = []
    concepts: list[str] = []
    for cit in schema_citations + cadence_citations:
        if cit not in citations:
            citations.append(cit); concepts.append(cit["concept_id"])
    if count <= 0:
        return [], citations, concepts, []
    # Queue d'articulation (schéma de cadence prouvé), selon la clôture.
    if closing == "final" and cadence_kind == "plagal":
        tail = [roles["plagal_predominant"], roles["tonic"]]
    elif closing == "final":
        tail = ([roles["predominant"], roles["dominant"], roles["tonic"]]
                if count >= 3 else [roles["dominant"], roles["tonic"]])
    elif closing == "open":
        tail = [roles["dominant"]]
    else:
        tail = [roles["predominant"]]
    tail = tail[-count:] if count < len(tail) else tail
    head_len, tail_len = _vocabulary_head_tail_len(count, closing, cadence_kind)
    head_room = head_len
    governed: set[int] = set()
    generic: list[int] = []
    if not schema_citations:
        # Schéma prédominant → dominante indisponible : tête générique libellée.
        head = [roles["tonic"], roles["submediant"], roles["tonic"], roles["predominant"]]
        body = [head[i % len(head)] for i in range(head_room)]
        generic.extend(range(head_room))
    else:
        # Corps alternant (choix mécanique résiduel) ; seuls l'adjacence
        # prédominant→dominant et la continuation dominante (position
        # immédiatement avant la queue, quand elle est prédominante) sont
        # gouvernés. Tout le reste de la tête est générique (r48).
        body: list[str] = []
        for i in range(head_room):
            slot_from_tail = head_room - i
            if slot_from_tail == 1 and head_room >= 2:
                body.append(roles["dominant"])          # continuation dominante
            elif i % 2 == 0:
                body.append(roles["tonic"])
            else:
                body.append(roles["predominant"])       # alternance résiduelle
        for i in range(head_room):
            slot_from_tail = head_room - i
            if slot_from_tail == 1 and head_room >= 2:
                governed.add(i)  # continuation dominante pré-terminale
            if body[i] == roles["predominant"] and i + 1 < head_room and body[i + 1] == roles["dominant"]:
                governed.add(i); governed.add(i + 1)  # adjacence prédominant→dominant
            # Adjacence prédominant→dominant franchissant la frontière
            # tête→queue (prédominant en fin de tête, queue dominée par la
            # dominante de cadence) : gouvernée par le schéma prédominant.
            if i == head_room - 1 and body[i] == roles["predominant"] and tail and tail[0] == roles["dominant"]:
                governed.add(i)
        generic.extend(i for i in range(head_room) if i not in governed)
    # Queue gouvernée seulement si le schéma de cadence est citable ;
    # queue de clôture finale dont le prédominant d'ouverture est aussi
    # l'adjacence prédominant→dominant est gouvernée par le schéma.
    queue_start = count - tail_len
    if cadence_citations:
        governed.update(range(queue_start, count))
    else:
        generic.extend(range(queue_start, count))
        if closing == "final" and schema_citations and tail and cadence_kind != "plagal":
            # Ouverture de queue prédominant→dominant (tail[0]→tail[1]).
            if len(tail) >= 2 and tail[0] == roles["predominant"] and tail[1] == roles["dominant"]:
                governed.add(queue_start); governed.add(queue_start + 1)
                generic = [g for g in generic if g not in governed]
    generic = sorted(set(generic) - governed)
    return body + tail, citations, concepts, generic




_VOCABULARY_CACHE: Optional[dict[str, Any]] = None
_VOCABULARY_PATH = None
_DEFAULT_VOCABULARY_CACHE: Optional[Any] = None


def _chord_label_fill(generic_slots: Sequence[int], chord_count: int) -> str:
    """État de remplissage honnête (r48) : trois états seulement.

    - ``generic_unproven`` : tous les emplacements génériques ;
    - ``vocabulary_prouve`` : aucun emplacement générique ;
    - ``mixte_<n>_generic_unproven`` : mixte, n = nombre d'emplacements
      génériques nommés dans ``generic_unproven_slots``.
    """
    n_generic = len(generic_slots)
    if chord_count > 0 and n_generic >= chord_count:
        return "generic_unproven"
    if n_generic == 0:
        return "vocabulary_prouve"
    return f"mixte_{n_generic}_generic_unproven"


def _vocab_fill_detail(generic_slots: Sequence[int], chord_count: int,
                       vocab_loaded: bool) -> str:
    fill = _chord_label_fill(generic_slots, chord_count)
    if fill == "generic_unproven":
        return (("repli explicite nomme generic_fallback_explicit (r48) : cycle "
                 "_fill_labels integralement libelle generic_unproven, aucun choix "
                 "presente comme prouve")
                if not vocab_loaded else
                ("aucun emplacement gouverne par une combinatoire prouvee : cycle/"
                 "alternance residuale integralement libelle generic_unproven"))
    if fill == "vocabulary_prouve":
        return ("tous les emplacements gouvernes par une combinatoire prouvee "
                "(adjacence predominant->dominant, continuation dominante ou queue "
                "de cadence aux articulations) ; relus par les evaluateurs communs")
    return (f"remplissage {fill} (r48) : seuls l'adjacence predominant->dominant, la "
            "continuation dominante pre-terminale et la queue de cadence aux "
            "articulations sont libelles vocabulary ; l'alternance interieure "
            "residuelle est generic_unproven")


def _load_default_vocabulary_cached(load_vocabulary: Any) -> Any:
    """Registre versionné par défaut (r48), mis en cache module.

    ``load_vocabulary`` lève ``VocabularyRejected`` si le registre est
    illisible ; l'appelant décide alors du repli explicite nommé.
    """
    global _DEFAULT_VOCABULARY_CACHE
    if _DEFAULT_VOCABULARY_CACHE is None:
        _DEFAULT_VOCABULARY_CACHE = load_vocabulary()
    return _DEFAULT_VOCABULARY_CACHE


def _load_composition_vocabulary() -> Optional[dict[str, Any]]:
    """Registre versionné r47 (lecture seule, mise en cache module)."""
    global _VOCABULARY_CACHE, _VOCABULARY_PATH
    if _VOCABULARY_CACHE is not None:
        return _VOCABULARY_CACHE
    try:
        from pathlib import Path as _P
        path = _P(__file__).resolve().parents[1] / "knowledge" / "composition_vocabulary.json"
        _VOCABULARY_PATH = str(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, Mapping):
            return None
        _VOCABULARY_CACHE = dict(data)
        return _VOCABULARY_CACHE
    except Exception:
        return None


def _vocabulary_units_for_section(section_key: str, role: str, closing: str, *,
                                  is_reuse: bool, is_modulation_section: bool) -> list[dict[str, Any]]:
    """Unités prouvées r47 citées par section (concept_id + evidence_ref).

    Sélection par rôle/clôture uniquement parmi ``units_prouvees`` via
    :func:`select_vocabulary_units` (refus nommé sinon) ; jamais une
    hypothèse promue. Le remplissage intérieur des étiquettes est libellé
    par emplacement (r48) : gouverné = ``vocabulary``, résiduel =
    ``generic_unproven``, jamais présenté comme trajectoire composée prouvée.
    """
    vocabulary = _load_composition_vocabulary()
    if vocabulary is None:
        return []
    unit_ids = ["section_forme_retours_contrastes", "accord_fonction_en_contexte",
                "schema_predominant_dominante", "phrase_hierarchie_harmonique"]
    if closing in ("open", "final", "middle"):
        unit_ids.append("cadence_schema_arrivee")
    if is_modulation_section or role == "developpement":
        unit_ids.append("region_tonale_installation_pivot")
    if role == "developpement":
        unit_ids.append("motif_transformation_ordonnee")
    if is_reuse or role == "reprise":
        unit_ids.append("motif_reprise_exacte")
    try:
        selected = select_vocabulary_units(unit_ids, vocabulary)
    except PlanRejected:
        return []
    out: list[dict[str, Any]] = []
    for unit in selected:
        citations: list[dict[str, Any]] = []
        seen: set[tuple[Any, Any]] = set()
        for entry in unit.get("transformations_attestees") or []:
            if isinstance(entry, Mapping) and entry.get("concept_id") and entry.get("evidence_ref"):
                _ref = entry["evidence_ref"] if isinstance(entry["evidence_ref"], Mapping) else {}
                key = (str(entry["concept_id"]), str(_ref.get("path")), _ref.get("line"))
                if key not in seen:
                    seen.add(key)
                    citations.append({"concept_id": str(entry["concept_id"]),
                                      "evidence_ref": dict(entry["evidence_ref"])})
        for preuve in unit.get("preuves") or []:
            if isinstance(preuve, Mapping) and preuve.get("concept_id"):
                ref = {"path": preuve.get("path"), "line": preuve.get("line"),
                       "concept_id": preuve.get("concept_id"),
                       "detector": preuve.get("detector"),
                       "detector_version": preuve.get("detector_version")}
                key = (str(preuve["concept_id"]), str(preuve.get("path")), preuve.get("line"))
                if key not in seen:
                    seen.add(key)
                    citations.append({"concept_id": str(preuve["concept_id"]), "evidence_ref": ref})
        out.append({"unit_id": str(unit.get("id")), "niveau": unit.get("niveau"),
                    "status": unit.get("status") or "prouve", "citations": citations})
    return out


def _unit_citations(unit: Mapping[str, Any]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()
    for entry in unit.get("transformations_attestees") or []:
        if isinstance(entry, Mapping) and entry.get("concept_id") and entry.get("evidence_ref"):
            ref = entry["evidence_ref"] if isinstance(entry["evidence_ref"], Mapping) else {}
            key = (str(entry["concept_id"]), str(ref.get("path")), ref.get("line"))
            if key not in seen:
                seen.add(key)
                citations.append({"concept_id": str(entry["concept_id"]),
                                  "evidence_ref": dict(entry["evidence_ref"])})
    for preuve in unit.get("preuves") or []:
        if isinstance(preuve, Mapping) and preuve.get("concept_id"):
            ref = {"path": preuve.get("path"), "line": preuve.get("line"),
                   "concept_id": preuve.get("concept_id"),
                   "detector": preuve.get("detector"),
                   "detector_version": preuve.get("detector_version")}
            key = (str(preuve["concept_id"]), str(preuve.get("path")), preuve.get("line"))
            if key not in seen:
                seen.add(key)
                citations.append({"concept_id": str(preuve["concept_id"]), "evidence_ref": ref})
    return citations


def _resolve_figuration_pattern(part_key: str, entry: Any,
                                vocabulary: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    """Résout un patron déclaré en unité(s) prouvée(s) du vocabulaire r47.

    Tout échec (patron inconnu, catégorie inapplicable, unité déclarée
    hypothèse/inconnue/sans preuve, vocabulaire indisponible) est une
    erreur nommée portée par le bloc : jamais un patron promu sans preuve.
    """
    raw_pattern = entry.get("pattern") if isinstance(entry, Mapping) else entry
    claimed_unit = entry.get("vocabulary_unit") if isinstance(entry, Mapping) else None
    pattern = canonical_figuration_pattern(raw_pattern)
    category = "piano" if str(part_key).strip().lower() in FIGURATION_PIANO_PARTS else "melodique"
    allowed = FIGURATION_PATTERNS_PIANO if category == "piano" else FIGURATION_PATTERNS_MELODIC
    base: dict[str, Any] = {"pattern": pattern, "declared_pattern": raw_pattern,
                            "category": category, "claimed_vocabulary_unit": claimed_unit,
                            "status": "prouve", "unit_ids": [], "citations": []}
    if pattern is None:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {raw_pattern!r} inconnu ou sans unité prouvée associée"}
    if pattern not in allowed:
        return {**base, "status": "refuse_categorie",
                "error": f"patron {pattern!r} inapplicable à la partie {part_key!r} "
                         f"(catégorie {category} : {list(allowed)} admis)"}
    if vocabulary is None:
        return {**base, "status": "refuse_sans_preuve",
                "error": "vocabulaire de composition r47 indisponible : patron non résolu, "
                         "jamais présenté comme prouvé"}
    patterns_map = vocabulary.get("figuration_patterns") or {}
    spec = patterns_map.get(pattern) if isinstance(patterns_map, Mapping) else None
    unit_ids = list((spec or {}).get("unites") or []) if isinstance(spec, Mapping) else []
    if not unit_ids:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {pattern!r} sans mapping vers une unité prouvée "
                         "dans composition_vocabulary.json"}
    if claimed_unit is not None and str(claimed_unit) not in unit_ids:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"unité déclarée {claimed_unit!r} hors mapping prouvé du patron "
                         f"{pattern!r} ({unit_ids}) : hypothèse ou preuve absente, refus nommé"}
    try:
        selected = select_vocabulary_units([str(u) for u in unit_ids], vocabulary)
    except PlanRejected as exc:
        return {**base, "status": "refuse_sans_preuve", "error": str(exc)}
    citations: list[dict[str, Any]] = []
    for unit in selected:
        citations.extend(_unit_citations(unit))
    if not citations:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {pattern!r} : unité(s) {unit_ids} sans citation concept_id+preuve"}
    return {**base, "unit_ids": [str(u) for u in unit_ids], "citations": citations}


def _figuration_block_for_section(section_id: str, section_key: str,
                                  accepted: Mapping[str, Any],
                                  instrumentation: Sequence[str]) -> dict[str, Any]:
    """Bloc figuration résolu d'une section (défaut homorythmique si absent)."""
    vocabulary = _load_composition_vocabulary()
    raw = accepted.get(FIGURATION_PARAMETER) or {}
    entry: Mapping[str, Any] = {}
    matched_by: Optional[str] = None
    if isinstance(raw, Mapping):
        if section_id in raw:
            entry, matched_by = raw[section_id], "section_id"
        elif section_key in raw:
            entry, matched_by = raw[section_key], "section_key"
    declared = [str(i) for i in instrumentation]
    patterns: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    if entry:
        for part_key in sorted(str(k) for k in entry):
            resolved = _resolve_figuration_pattern(part_key, entry[part_key], vocabulary)
            patterns[part_key] = resolved
            if part_key not in declared:
                errors.append({"kind": "figuration_part_not_declared",
                               "detail": f"section {section_id} : partie {part_key!r} du "
                                         "paramètre de figuration absente de l'instrumentation "
                                         f"déclarée {declared}",
                               "part_key": part_key})
            if resolved.get("status") != "prouve":
                errors.append({"kind": "figuration_pattern_refused",
                               "detail": f"section {section_id} partie {part_key!r} : "
                                         f"{resolved.get('error')}",
                               "part_key": part_key, "pattern": resolved.get("declared_pattern")})
    else:
        for instrument in declared:
            patterns[instrument] = _resolve_figuration_pattern(instrument, "none", vocabulary)
    return {"status": "declared" if entry else "homorythmique_defaut",
            "matched_by": matched_by,
            "patterns_by_part": patterns,
            "errors": errors,
            "vocabulary_schema": (vocabulary or {}).get("schema_version")}


def build_composition_plan(intent: Any, search_result: Any = None, llm_parameters: Any = None, *,
                           default_bars_per_section: int = 8, vocabulary: Any = None,
                           vocabulary_unit_ids: Optional[Sequence[str]] = None,
                           generic_fallback_explicit: bool = False) -> CompositionPlan:
    """Construit le plan typé. ``intent`` : ``Intent`` validé ou ``Mapping`` (validé ici).

    ``search_result`` : sortie de ``trait_index.search`` (traits retenus,
    alertes) ou ``None`` (provenance limitée à l'Intent, signalé).
    ``llm_parameters`` : candidat de paramètres de plan, filtré par la liste
    blanche ; aucun paramètre accepté ne produit de note.
    ``vocabulary`` : registre r47 (``anamu.composition_vocabulary`` — objet
    ``CompositionVocabulary``, mapping brut ou chemin) consommé pour choisir
    les unités par section avec citation concept+preuve ; ``None`` (défaut
    r48) charge le registre versionné du dépôt par défaut.
    ``generic_fallback_explicit`` : repli générique explicite nommé
    (compatibilité/contre-cas) — force ``_fill_labels`` journalisé
    ``generic_fallback_explicit`` ; jamais le défaut.
    ``vocabulary_unit_ids`` : sélection explicite supplémentaire, validée
    strictement (unité hypothèse/inconnue/sans preuve = ``PlanRejected``).
    """
    from anamu.composition_intent import Intent, validate_intent
    if isinstance(intent, Mapping):
        intent = validate_intent(dict(intent))
    if not isinstance(intent, Intent):
        raise PlanRejected(f"Intent attendu, reçu {type(intent).__name__}")
    if not (2 <= int(default_bars_per_section) <= 32):
        raise PlanRejected("default_bars_per_section hors [2, 32]")

    accepted, rejected_params, param_conflicts = validate_plan_parameters(llm_parameters, intent)
    params: dict[str, Any] = {k: spec["default"] for k, spec in PARAMETER_SPECS.items()}
    params.update(accepted)
    if "bars_per_section" not in accepted:
        params["bars_per_section"] = int(default_bars_per_section)

    def param_source(name: str) -> dict[str, Any]:
        kind = "llm_parameter" if name in accepted else "plan_default"
        return {"source_kind": kind, "parameter": name}

    key_block, harmony_key, stack = _harmony_key(intent)
    lockings: dict[str, Any] = dict(intent.lockings or {})
    retained_traits, alerts = _retained_traits(search_result)
    decisions: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = [dict(c) for c in param_conflicts]
    limits: list[str] = []

    # --- vocabulaire r47 : défaut branché (r48), repli explicite nommé ------ #
    # vocabulary=None charge le registre versionné par défaut (cache module).
    # Un registre explicite illisible/invalide lève PlanRejected (refus nommé
    # r47 inchangé, jamais un repli silencieux). Le registre par défaut
    # illisible ou le forçage explicite generic_fallback_explicit basculent
    # en repli générique intégralement libellé, journalisé ci-dessous.
    vocab_obj = None
    vocab_block: dict[str, Any] = {"status": "not_loaded", "schema_version": None,
                                   "source": None, "extra_units": [], "extra_citations": [],
                                   "fallback": None, "fallback_reason": None}
    explicit_citations: list[dict[str, Any]] = []
    _generic_fallback_reason: Optional[str] = None
    _vocab_load_error: Optional[str] = None
    if generic_fallback_explicit:
        _generic_fallback_reason = ("generic_fallback_explicit=True force par l'appelant "
                                    "(compatibilite/contre-cas r48)")
    else:
        from anamu.composition_vocabulary import (CompositionVocabulary, VocabularyRejected,
                                                  load_vocabulary)
        _explicit_vocab = vocabulary is not None or bool(vocabulary_unit_ids)
        try:
            if isinstance(vocabulary, CompositionVocabulary):
                vocab_obj = vocabulary
            elif vocabulary is not None:
                vocab_obj = load_vocabulary(vocabulary)
            else:
                vocab_obj = _load_default_vocabulary_cached(load_vocabulary)
        except VocabularyRejected as exc:
            if _explicit_vocab:
                raise PlanRejected(str(exc)) from exc
            _vocab_load_error = str(exc)
            _generic_fallback_reason = f"defaut r48 : registre versionne illisible ({exc})"
        if vocab_obj is not None and vocabulary_unit_ids:
            try:
                selected_units = vocab_obj.select_units(list(vocabulary_unit_ids))
            except VocabularyRejected as exc:
                raise PlanRejected(str(exc)) from exc
            for unit in selected_units:
                for concept_id in unit.get("concept_ids") or []:
                    explicit_citations.append(vocab_obj.citation_for(str(unit.get("id")), str(concept_id)))
        if vocab_obj is not None:
            vocab_block = {"status": "loaded", "schema_version": vocab_obj.version,
                           "source": vocab_obj.source_path,
                           "extra_units": [str(u.get("id")) for u in vocab_obj.select_units(list(vocabulary_unit_ids or []))] if vocabulary_unit_ids else [],
                           "extra_citations": explicit_citations,
                           "fallback": None, "fallback_reason": None}
        elif _generic_fallback_reason:
            vocab_block = {"status": "not_loaded", "schema_version": None,
                           "source": None, "extra_units": [], "extra_citations": [],
                           "fallback": "generic_fallback_explicit",
                           "fallback_reason": _generic_fallback_reason}
    if generic_fallback_explicit:
        vocab_obj = None
        vocab_block = {"status": "not_loaded", "schema_version": None,
                       "source": None, "extra_units": [], "extra_citations": [],
                       "fallback": "generic_fallback_explicit",
                       "fallback_reason": _generic_fallback_reason}

    def add_decision(kind: str, summary: str, sources: list[dict[str, Any]], status: str = "declared", **extra: Any) -> dict[str, Any]:
        decision = {"id": f"{len(decisions) + 1:03d}-{kind}", "kind": kind, "summary": summary,
                    "status": status, "sources": sources,
                    "vocabulary_version": vocab_obj.version if vocab_obj is not None else None}
        decision.update(extra)
        decisions.append(decision)
        return decision

    if vocab_block.get("fallback") == "generic_fallback_explicit":
        add_decision("generic_fallback_explicit",
                     f"repli generique explicite nomme (r48) : {_generic_fallback_reason} ; "
                     "tout le plan est libelle generic_unproven, aucun choix presente comme prouve",
                     [{"source_kind": "plan_default", "parameter": "generic_fallback_explicit",
                       "value": "generic_unproven"}],
                     "declared", fallback_reason=_generic_fallback_reason,
                     load_error=_vocab_load_error,
                     vocabulary_status=vocab_block.get("status"))

    # --- cadence finale : verrou > contrainte stricte > trait désiré > défaut #
    lockings_traits = [str(t) for t in (lockings.get("desired_motifs_traits") or [])] if isinstance(lockings, Mapping) else []
    def cadence_from(values: Sequence[str]) -> Optional[str]:
        if any(v == "cadence_plagale" for v in values):
            return "plagal"
        if any(v == "cadence_authentique" for v in values):
            return "authentic"
        return None

    locked_cadence = cadence_from(lockings_traits) if "desired_motifs_traits" in lockings else None
    strict_cadences, forbidden_labels = _strict_cadence_and_forbidden(intent)
    strict_required = strict_cadences.get("authentic") or strict_cadences.get("plagal")
    strict_kind = ("authentic" if "authentic" in strict_cadences else "plagal" if "plagal" in strict_cadences else None)
    if "authentic" in strict_cadences and "plagal" in strict_cadences:
        conflicts.append({"kind": "strict_cadence_conflict",
                          "detail": "cadences authentique et plagale toutes deux exigées strictement",
                          "sources": [_intent_source("constraints")]})
    if locked_cadence and strict_kind and locked_cadence != strict_kind:
        conflicts.append({"kind": "locked_vs_strict_cadence",
                          "detail": f"verrouillage cadence={locked_cadence} contredit la contrainte stricte {strict_kind}",
                          "sources": [_locked_source("desired_motifs_traits"), _intent_source("constraints")]})
    if strict_kind and not locked_cadence and ("forbidden_authentic" in strict_cadences or "forbidden_plagal" in strict_cadences):
        conflicts.append({"kind": "strict_cadence_conflict",
                          "detail": "cadence exigée et interdite simultanément",
                          "sources": [_intent_source("constraints")]})
    desired_cadence = cadence_from(list(intent.desired_motifs_traits))
    if locked_cadence:
        final_cadence, cadence_sources, cadence_origin = locked_cadence, [_locked_source("desired_motifs_traits")], "verrou Intent"
    elif strict_kind:
        final_cadence, cadence_sources, cadence_origin = strict_kind, [_intent_source("constraints")], "contrainte stricte Intent"
    elif desired_cadence:
        final_cadence, cadence_sources, cadence_origin = desired_cadence, [_intent_source("desired_motifs_traits")], "trait désiré Intent"
    else:
        final_cadence, cadence_sources, cadence_origin = "authentic", [{"source_kind": "plan_default", "parameter": "final_cadence", "value": "authentic"}], "défaut déclaré du planificateur"
    add_decision("cadence_finale", f"cadence finale visée : {final_cadence} ({cadence_origin})",
                 cadence_sources, "declared", cadence_kind=final_cadence)
    if vocab_obj is not None:
        cadence_vocab = _vocabulary_citations(vocab_obj, _VOCAB_CADENCE_UNIT, _VOCAB_CADENCE_CONCEPTS)
        if cadence_vocab:
            decision = decisions[-1]
            decision["vocabulary_citations"] = cadence_vocab
            decision["sources"] = list(decision["sources"]) + [_vocabulary_source(c) for c in cadence_vocab]
    for label in forbidden_labels:
        kind = "authentic" if final_cadence == "authentic" else "plagal"
        if label.upper().startswith("V") and final_cadence == "authentic":
            conflicts.append({"kind": "strict_forbidden_chord",
                              "detail": f"accord {label} interdit par contrainte stricte mais requis par la cadence authentique visée",
                              "sources": [_intent_source("constraints")]})
        elif label.upper().startswith("IV") and final_cadence == "plagal":
            conflicts.append({"kind": "strict_forbidden_chord",
                              "detail": f"accord {label} interdit par contrainte stricte mais requis par la cadence plagale visée",
                              "sources": [_intent_source("constraints")]})
        _ = kind

    # --- sections, mesures, rythme harmonique -------------------------------- #
    form_template = FORM_SECTIONS.get(intent.form)
    if form_template is None:  # pragma: no cover - Intent déjà validé
        raise PlanRejected(f"forme Intent sans gabarit de sections : {intent.form!r}")
    duration_lock = lockings.get("duration") if isinstance(lockings.get("duration"), Mapping) else {}
    total_bars: Optional[int] = None
    total_source: dict[str, Any] = param_source("bars_per_section")
    if isinstance(duration_lock, Mapping) and isinstance(duration_lock.get("bars"), int):
        total_bars = int(duration_lock["bars"]); total_source = _locked_source("duration")
    elif isinstance(intent.duration.get("bars"), int):
        total_bars = int(intent.duration["bars"]); total_source = _intent_source("duration")
    if total_bars is None:
        total_bars = int(params["bars_per_section"]) * len(form_template)
    base, remainder = divmod(total_bars, len(form_template))
    section_bars = [base + (1 if i < remainder else 0) for i in range(len(form_template))]
    bars_per_chord = int(params["bars_per_chord"])
    add_decision("forme_et_sections",
                 f"forme {intent.form} : {len(form_template)} sections, {total_bars} mesures déclarées au total",
                 [_intent_source("form"), total_source], "declared",
                 sections=[key for key, _, _ in form_template], total_bars=total_bars)

    # --- étiquettes harmoniques par rôle (vocabulaire des opérateurs) ------- #
    if stack == "harmony.major_minor":
        from anamu.harmony.functions import predominant_candidates
        candidates = predominant_candidates(harmony_key, seventh=bool(params["predominant_seventh"]))
        folk_tonic = "I" if harmony_key.mode == "major" else "i"
        roles = {
            "tonic": folk_tonic,
            "predominant": candidates[0],
            "plagal_predominant": ("IV" if harmony_key.mode == "major" else "iv"),
            "dominant": "V",
            "submediant": ("vi" if harmony_key.mode == "major" else "VI"),
        }
    else:
        modal_labels = _degree_labels_modal(str(intent.tonality.get("tonic") or "C"),
                                            str(intent.tonality.get("mode") or "major"))
        roles = {"tonic": modal_labels[1], "predominant": modal_labels[4],
                 "plagal_predominant": modal_labels[4], "dominant": modal_labels[5],
                 "submediant": modal_labels[6]}
        limits.append("mode modal : l'harmonisation documentaire SATB (harmony.major_minor uniquement) "
                      "n'est pas applicable ; la trajectoire est relue par tonal.journey et domains.harmony.cadences.")

    # --- modulation : chaîne appliquée par l'opérateur, ou refus motivé ------ #
    modulation_requested = ("modulation" in intent.desired_motifs_traits
                            or any("modulat" in str(t.get("kind") or "") or "modulat" in str(t.get("detector") or "")
                                   or any("modulat" in str(fn) for fn in t.get("functions_derived") or [])
                                   for t in retained_traits))
    modulation_locked = "modulation" in lockings_traits
    chain_labels: list[str] = []
    chain_detail: dict[str, Any] = {}
    modulation_section_index = len(form_template) - 2 if len(form_template) >= 2 else 0
    if modulation_requested and int(params["dominant_chain_depth"]) > 0:
        if stack != "harmony.major_minor":
            msg = "modulation demandée en mode modal : compose_dominant_chain exige une clé harmony majeure/mineure ; aucune chaîne inventée"
            if modulation_locked:
                conflicts.append({"kind": "locked_modulation_unsupported_modal", "detail": msg,
                                  "sources": [_locked_source("desired_motifs_traits")]})
            add_decision("modulation", msg, [_intent_source("desired_motifs_traits")], "unsupported")
        else:
            try:
                from anamu.rootmotion.compose import compose_dominant_chain
                proposal = compose_dominant_chain(harmony_key, 2, int(params["dominant_chain_depth"]))
                detail = proposal.to_dict()
                chain_labels = [d.get("harmony_evaluation_label") for d in detail.get("proposed_dominants") or []]
                chain_detail = {"proposed_labels_source": detail.get("proposed_labels"),
                                "harmony_labels": chain_labels,
                                "declared_target_harmony_label": detail.get("declared_target_harmony_label"),
                                "reevaluation_confirmed": bool(detail.get("reevaluation_confirmed")),
                                "notice": detail.get("notice")}
                chain_labels = [str(x) for x in chain_labels if x] + [str(detail.get("declared_target_harmony_label"))] if detail.get("declared_target_harmony_label") else chain_labels
                if not detail.get("reevaluation_confirmed"):
                    conflicts.append({"kind": "dominant_chain_not_confirmed", "detail": "chaîne réévaluée non confirmée ; non insérée",
                                      "sources": [_intent_source("desired_motifs_traits"), param_source("dominant_chain_depth")]})
                    chain_labels = []
                else:
                    trait_refs = [t for t in retained_traits if any("modulat" in str(f) for f in t.get("functions_derived") or [])]
                    sources = [_intent_source("desired_motifs_traits"), param_source("dominant_chain_depth")]
                    sources += [_trait_source(t["piece_id"], t["trait_id"]) for t in trait_refs[:3]]
                    add_decision("modulation",
                                 f"chaîne de dominantes appliquées vers {detail.get('declared_target_harmony_label')} insérée en section {modulation_section_index}",
                                 sources, "evaluated", chain=chain_detail)
            except Exception as exc:  # DominantChainError et assimilés : refus nommé, pas d'invention
                msg = f"modulation : {type(exc).__name__}: {exc} ; aucune chaîne insérée"
                if modulation_locked:
                    conflicts.append({"kind": "locked_modulation_failed", "detail": msg,
                                      "sources": [_locked_source("desired_motifs_traits")]})
                add_decision("modulation", msg, [_intent_source("desired_motifs_traits")], "unsupported")

    # --- trajectoire complète, relue par les évaluateurs --------------------- #
    sections: list[dict[str, Any]] = []
    flat_labels: list[str] = []
    first_by_key: dict[str, tuple[list[str], dict[str, Any]]] = {}
    for index, ((section_key, role, closing), bars) in enumerate(zip(form_template, section_bars)):
        chord_count = max(2, bars // bars_per_chord) if bars >= 2 else 0
        is_final = closing == "final"
        _vocab_units = _vocabulary_units_for_section(
            section_key, role, closing,
            is_reuse=section_key in first_by_key and not is_final,
            is_modulation_section=(index == modulation_section_index and bool(chain_labels)))
        _vocab_block = {
            "vocabulary_units": _vocab_units,
            "vocabulary_status": "prouve_r47" if _vocab_units else "generic_unproven_vocabulary_unavailable",
            "chord_label_fill": "generic_unproven",
            "fill_detail": ("cycle _fill_labels libelle generic_unproven : remplissage "
                            "interieur non presente comme trajectoire composee prouvee ; "
                            "clotures et schemas cites relus par les evaluateurs communs"),
        }
        _figuration_block = _figuration_block_for_section(
            f"S{index + 1}", section_key, accepted, list(intent.instrumentation))
        for _ferr in _figuration_block.get("errors") or []:
            conflicts.append({"kind": _ferr.get("kind") or "figuration_pattern_refused",
                              "detail": _ferr.get("detail"),
                              "sources": [param_source(FIGURATION_PARAMETER)]})
        if section_key in first_by_key and not is_final:
            labels, reused = list(first_by_key[section_key][0]), first_by_key[section_key][1]
            prior = sections[next(i for i, s in enumerate(sections) if s.get("key") == section_key)]
            section_record: dict[str, Any] = {"section_id": f"S{index + 1}", "key": section_key, "role": role,
                                              "bars": bars, "reuse_of_section_key": section_key,
                                              "chord_labels": labels, "realization": reused,
                                              "label_origins": list(prior.get("label_origins") or []),
                                              "vocabulary_units": list(prior.get("vocabulary_units") or []),
                                              "generic_unproven_slots": list(prior.get("generic_unproven_slots") or []),
                                              "vocabulary_unit_details": _vocab_block["vocabulary_units"],
                                              "vocabulary_status": _vocab_block["vocabulary_status"],
                                               "chord_label_fill": _chord_label_fill(
                                                   list(prior.get("generic_unproven_slots") or []),
                                                   len(labels)),
                                               "fill_detail": _vocab_fill_detail(
                                                   list(prior.get("generic_unproven_slots") or []),
                                                   len(labels), vocab_obj is not None),
                                              "figuration": _figuration_block}
            sections.append(section_record); flat_labels.extend(labels)
            reprise_sources = [_intent_source("form")]
            reprise_extra: dict[str, Any] = {}
            if vocab_obj is not None:
                section_citations = _vocabulary_citations(vocab_obj, _VOCAB_SECTION_UNIT, [_VOCAB_SECTION_CONCEPT])
                if section_citations:
                    reprise_sources += [_vocabulary_source(c) for c in section_citations]
                    reprise_extra["vocabulary_citations"] = section_citations
            add_decision("reprise_section", f"section {section_key} : trajectoire reprise de sa première occurrence (forme {intent.form})",
                         reprise_sources, "declared", section_id=f"S{index + 1}", **reprise_extra)
            continue
        if chord_count < 2:
            conflicts.append({"kind": "insufficient_section_bars",
                              "detail": f"section {section_key} : {bars} mesure(s) pour bars_per_chord={bars_per_chord}, cadence illisible",
                              "sources": [_intent_source("form"), param_source("bars_per_chord")]})
            chord_count = 2
        if vocab_obj is not None:
            labels, vocab_citations, _covered, generic_from_fill = _fill_labels_from_vocabulary(
                roles, chord_count, closing, final_cadence, vocab_obj)
            schema_cits = [c for c in vocab_citations if c["unit_id"] == _VOCAB_SCHEMA_UNIT]
            cadence_cits = [c for c in vocab_citations if c["unit_id"] == _VOCAB_CADENCE_UNIT]
            head_len, tail_len = _vocabulary_head_tail_len(chord_count, closing, final_cadence)
            governed_queue = bool(cadence_cits)
            generic_set = set(generic_from_fill)
            label_origins: list[dict[str, Any]] = []
            for pos in range(chord_count):
                if pos in generic_set:
                    label_origins.append({"origin": "generic_unproven"})
                elif pos < head_len:
                    # Tête gouvernée : adjacence prédominant→dominant ou
                    # continuation dominante (schema_predominant_dominante).
                    if not schema_cits:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                        continue
                    # Concept selon le rôle gouverné : dominante pré-terminale
                    # = continuation, prédominant d'adjacence = chemin prédominant.
                    if labels[pos] == roles.get("dominant"):
                        wanted = "harmony.dominant_continuation"
                    else:
                        wanted = "harmony.predominant_path"
                    cit = next((c for c in schema_cits if c["concept_id"] == wanted), schema_cits[0])
                    label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                          "concept_id": cit["concept_id"],
                                          "evidence_ref": cit["evidence_ref"]})
                elif governed_queue:
                    # Queue d'articulation gouvernée par le schéma de cadence.
                    if not cadence_cits:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                        continue
                    cit = cadence_cits[0]
                    label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                          "concept_id": cit["concept_id"],
                                          "evidence_ref": cit["evidence_ref"]})
                elif pos >= head_len and schema_cits and closing == "final" and final_cadence != "plagal":
                    # Queue finale sans citation de cadence mais dont
                    # l'ouverture est l'adjacence prédominant→dominant.
                    rel = pos - head_len
                    if rel in (0, 1) and len(labels) > pos:
                        wanted = ("harmony.predominant_path" if labels[pos] == roles.get("predominant")
                                  else "harmony.dominant_continuation")
                        cit = next((c for c in schema_cits if c["concept_id"] == wanted), schema_cits[0])
                        label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                              "concept_id": cit["concept_id"],
                                              "evidence_ref": cit["evidence_ref"]})
                    else:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                else:
                    label_origins.append({"origin": "generic_unproven"})
                    generic_set.add(pos)
            generic_slots = sorted(generic_set)
            vocabulary_units = sorted({c["unit_id"] for c in vocab_citations})
        else:
            labels = _fill_labels(roles, chord_count, closing, final_cadence)
            vocab_citations = []
            generic_slots = list(range(len(labels)))
            label_origins = [{"origin": "generic_unproven"} for _ in labels]
            vocabulary_units = []
        if index == modulation_section_index and chain_labels:
            keep = max(1, chord_count - len(chain_labels) - 1)
            tail = labels[-(1 if closing != "final" else 2):]
            labels = (labels[:keep] + chain_labels + tail)[:chord_count]
            while len(labels) < chord_count:
                labels.insert(-len(tail) if tail else None, roles["tonic"])
        evaluation = _evaluate_section(labels, harmony_key, stack, intent)
        section_block: dict[str, Any] = {"section_id": f"S{index + 1}", "key": section_key, "role": role,
                                         "bars": bars, "closing": closing, "chord_labels": labels,
                                         "evaluation": evaluation,
                                         "label_origins": label_origins,
                                         "vocabulary_units": vocabulary_units,
                                         "vocabulary_citations": vocab_citations,
                                         "generic_unproven_slots": sorted(generic_slots),
                                         "vocabulary_unit_details": _vocab_block["vocabulary_units"],
                                         "vocabulary_status": _vocab_block["vocabulary_status"],
                                          "chord_label_fill": _chord_label_fill(generic_slots, len(labels)),
                                          "fill_detail": _vocab_fill_detail(generic_slots, len(labels), vocab_obj is not None),
                                         "figuration": _figuration_block}
        sections.append(section_block)
        if vocab_citations:
            section_sources = [_intent_source("tonality")] + [_vocabulary_source(c) for c in vocab_citations]
            add_decision("section_vocabulaire",
                         f"section {section_key} ({section_block['section_id']}) : unités prouvées "
                         f"{vocabulary_units} ({len(vocab_citations)} citations concept+preuve)"
                         + (f" ; {len(generic_slots)} emplacement(s) generic_unproven explicite(s)" if generic_slots else ""),
                         section_sources, "declared", section_id=section_block["section_id"],
                         vocabulary_units=vocabulary_units, vocabulary_citations=vocab_citations,
                         generic_unproven_slots=sorted(generic_slots))
        elif generic_slots:
            add_decision("section_generic_unproven",
                         f"section {section_key} ({section_block['section_id']}) : "
                         f"{len(generic_slots)} emplacement(s) issu(s) du cycle générique, "
                         f"libellés generic_unproven (aucun vocabulaire prouvé chargé ou couvrant ce rôle)",
                         [{"source_kind": "plan_default", "parameter": "generic_fallback", "value": "generic_unproven"},
                          _intent_source("tonality")], "declared",
                         section_id=section_block["section_id"],
                         generic_unproven_slots=sorted(generic_slots))
        first_by_key[section_key] = (labels, evaluation["realization"])
        flat_labels.extend(labels)
        if labels and forbidden_labels:
            hit = [lab for lab in labels if lab in forbidden_labels]
            if hit:
                conflicts.append({"kind": "strict_forbidden_chord",
                                  "detail": f"section {section_key} : accord(s) interdit(s) présent(s) {hit}",
                                  "sources": [_intent_source("constraints")]})
        if is_final:
            confirmed = evaluation["cadence_at_final"]
            expected = final_cadence
            agrees = (expected == "authentic" and confirmed in ("authentic", "perfect_authentic", "imperfect_authentic")) or \
                     (expected == "plagal" and confirmed == "plagal") or \
                     (expected == "half" and confirmed in ("half", "phrygian_half"))
            if not agrees:
                conflicts.append({"kind": "cadence_not_confirmed",
                                  "detail": f"section finale {section_key} : cadence visée {expected}, évaluateur={confirmed!r}",
                                  "sources": cadence_sources})
            else:
                add_decision("cadence_finale_evaluee",
                             f"section finale {section_key} : cadence {confirmed} confirmée par l'évaluateur commun ({evaluation['evaluator']})",
                             cadence_sources + [_intent_source("tonality")], "evaluated",
                             cadence_kind=confirmed, expected_cadence=expected)
    whole_evaluation = _evaluate_section(flat_labels, harmony_key, stack, intent) if flat_labels else {}
    _flat_generic_count = sum(len(s.get("generic_unproven_slots") or []) for s in sections)
    add_decision("trajectoire_harmonique",
                 f"{len(flat_labels)} emplacements d'accords sur {total_bars} mesures "
                 f"(rythme harmonique déclaré : 1 accord / {bars_per_chord} mesure(s))"
                 + (f" ; {_flat_generic_count} emplacement(s) generic_unproven explicite(s)"
                    if _flat_generic_count else " ; aucun emplacement generic_unproven"),
                 [_intent_source("tonality"), _intent_source("duration"), param_source("bars_per_chord")],
                 "evaluated", evaluator=whole_evaluation.get("evaluator"),
                 generic_unproven_slots_total=_flat_generic_count)
    for _sec in sections:
        _details = _sec.get("vocabulary_unit_details") or []
        _unit_ids = [(u.get("unit_id") if isinstance(u, Mapping) else u)
                     for u in (_details or _sec.get("vocabulary_units") or [])]
        add_decision("vocabulary_units_section",
                     f"section {_sec.get('section_id')} ({_sec.get('key')}) : "
                     f"{len(_unit_ids)} unite(s) prouvee(s) r47 citee(s) concept_id+evidence_ref ; "
                     f"remplissage interieur libelle generic_unproven",
                     [_intent_source("form"), {"source_kind": "plan_default", "parameter": "vocabulary_r47"}],
                     "declared", section_id=_sec.get("section_id"),
                     unit_ids=_unit_ids,
                     chord_label_fill=_sec.get("chord_label_fill"))
    for _sec in sections:
        _fig = _sec.get("figuration") or {}
        _pats = _fig.get("patterns_by_part") or {}
        _declared = _fig.get("status") == "declared"
        add_decision("figuration_section",
                     f"section {_sec.get('section_id')} ({_sec.get('key')}) : figuration "
                     f"{_fig.get('status') or 'homorythmique_defaut'} "
                     f"patrons={{ {', '.join(f'{k}={v.get('pattern')}' for k, v in sorted(_pats.items()))} }} ; "
                     "chaque patron cite son unité prouvée (concept_id+evidence_ref), "
                     "un patron sans preuve est refusé nommément",
                     [param_source(FIGURATION_PARAMETER)] if _declared
                     else [{"source_kind": "plan_default", "parameter": FIGURATION_PARAMETER}],
                     "declared", section_id=_sec.get("section_id"),
                     figuration_status=_fig.get("status"),
                     patterns={k: v.get("pattern") for k, v in sorted(_pats.items())},
                     unit_ids={k: v.get("unit_ids") for k, v in sorted(_pats.items())})
    limits.append("figuration par section (r46 roles/figuration) : paramètre additif "
                  "figuration_by_section validé par la liste blanche (jamais de notes), "
                  "résolu en unités prouvées du vocabulaire versionné ; absent = "
                  "squelette homorythmique historique inchangé ; patron sans preuve "
                  "ou unité hypothèse refusé nommément au plan.")
    limits.append("vocabulaire r47 consomme par section (analysis/knowledge/"
                  "composition_vocabulary.json) : chaque section cite ses unites "
                  "prouvees avec concept_id+evidence_ref ; provenances honnetes par "
                  "emplacement (r48) : seuls adjacence predominant->dominant, "
                  "continuation dominante et queue de cadence sont libelles "
                  "vocabulary, l'alternance interieure residuelle et le repli "
                  "_fill_labels sont generic_unproven nommes, jamais silencieux.")

    # --- motifs : abstractions des traits retenus, jamais des passages ------- #
    motifs: list[dict[str, Any]] = []
    matched_requested: set[str] = set()
    for position, trait in enumerate(retained_traits):
        for req in trait.get("matched_requested") or []:
            matched_requested.add(str(req))
        abstraction = trait.get("abstraction") or {}
        atype = str(abstraction.get("type") or "texture")
        section_id = f"S{(position % len(form_template)) + 1}"
        cell = {"cell_id": f"cell-{position + 1:02d}", "type": atype,
                "description": abstraction.get("description"),
                "transform_hint": abstraction.get("transform_hint"),
                "source_passage_copied": bool(abstraction.get("source_passage_copied", False)),
                "section_id": section_id,
                "sources": [_trait_source(trait["piece_id"], trait["trait_id"])]}
        # Statut de réalisation réel (r47) : le planificateur ne réalise aucun
        # motif comme matériau — tout motif de trait_index reste declare_only.
        # `realise` n'est jamais émis ici ; un motif sans correspondance
        # prouvée au vocabulaire est refuse_nom ou libellé hypothèse.
        motif_status = "declare_only"
        motif_unit: Optional[str] = None
        motif_citation: Optional[dict[str, Any]] = None
        motif_refusal: Optional[str] = None
        if vocab_obj is not None:
            mapped = _MOTIF_ABSTRACTION_TO_UNIT.get(atype)
            trait_concepts = [str(c) for c in trait.get("concept_ids") or []]
            matched_citations = vocab_obj.units_for_concepts(trait_concepts)
            matched_citations = [c for c in matched_citations if c["unit_id"] in _VOCAB_MOTIF_UNITS]
            if matched_citations:
                motif_citation = matched_citations[0]
                motif_unit = motif_citation["unit_id"]
            else:
                hyp_concepts = [c for c in trait_concepts
                                if vocab_obj.classify_concept(c) in ("hypothese_a_verifier", "non_promu", "hors_perimetre")]
                if hyp_concepts:
                    motif_status = "hypothese_a_verifier"
                    motif_refusal = (f"motif {cell['cell_id']} : concepts du trait "
                                     f"{sorted(set(hyp_concepts))} sans unité prouvée au vocabulaire "
                                     f"(hypothèse/non promu/hors périmètre) — libellé hypothèse, non réalisé")
                elif trait_concepts:
                    motif_status = "refuse_nom"
                    motif_refusal = (f"motif {cell['cell_id']} : aucun concept du trait "
                                     f"({trait.get('trait_id')}) ne correspond à une unité "
                                     f"motif/texture prouvée du vocabulaire — refusé nommément")
                elif mapped is not None:
                    # Trait sans concept déclaré : correspondance par type
                    # d'abstraction vers l'unité prouvée du même rôle.
                    try:
                        motif_citation = vocab_obj.citation_for(mapped[0], mapped[1])
                        motif_unit = mapped[0]
                    except Exception:
                        motif_status = "refuse_nom"
                        motif_refusal = (f"motif {cell['cell_id']} : unité mappée {mapped[0]!r} "
                                         f"non citable au vocabulaire — refusé nommément")
                else:
                    motif_status = "refuse_nom"
                    motif_refusal = (f"motif {cell['cell_id']} : aucun concept ni type prouvé "
                                     f"au vocabulaire — refusé nommément")
        cell["realization_status"] = motif_status
        if motif_unit:
            cell["vocabulary_unit_id"] = motif_unit
        if motif_citation is not None:
            cell["vocabulary_citation"] = motif_citation
        if motif_refusal:
            cell["motif_refusal"] = motif_refusal
        motifs.append(cell)
        motif_extra: dict[str, Any] = {"cell_id": cell["cell_id"], "realization_status": motif_status}
        motif_sources = [_trait_source(trait["piece_id"], trait["trait_id"])]
        if motif_citation is not None:
            motif_sources.append(_vocabulary_source(motif_citation))
            motif_extra["vocabulary_citation"] = motif_citation
        if motif_refusal:
            motif_extra["motif_refusal"] = motif_refusal
        if atype == "motif_transformable":
            add_decision("motif_transformable",
                         f"cellule {cell['cell_id']} ({section_id}) : {abstraction.get('transform_hint')} "
                         f"— statut {motif_status} (jamais réalisé comme matériau par le plan)",
                         motif_sources, "declared", **motif_extra)
        elif atype == "plan":
            add_decision("organisation_conforme_trait",
                         f"trait {trait['trait_id']} : organisation reprise comme abstraction en {section_id} — statut {motif_status}",
                         motif_sources, "declared", **motif_extra)
        else:
            add_decision("texture_trait",
                         f"trait {trait['trait_id']} : indication de texture en {section_id} (abstraction seule) — statut {motif_status}",
                         motif_sources, "declared", **motif_extra)
    for wanted in intent.desired_motifs_traits:
        if wanted in matched_requested:
            continue
        trait_hits = [t for t in retained_traits if wanted in (t.get("matched_requested") or [])]
        if trait_hits:
            continue
        if wanted == "modulation" and chain_labels:
            continue
        if wanted in ("cadence_authentique", "cadence_plagale"):
            # déjà portée par la décision de cadence finale évaluée ci-dessus
            continue
        status_text = "aucun trait source concordant retenu pour cette demande"
        add_decision("trait_desire_sans_source", f"{wanted} : {status_text}",
                     [_intent_source("desired_motifs_traits")], "unresolved", requested=wanted)
        if wanted in lockings_traits:
            conflicts.append({"kind": "locked_trait_without_source",
                              "detail": f"trait verrouillé {wanted} sans source retenue ni réalisation déclarée dans ce plan",
                              "sources": [_locked_source("desired_motifs_traits")]})
    if search_result is None:
        limits.append("aucune recherche de traits fournie : provenance limitée à l'Intent ; "
                      "aucune source externe n'est inventée.")

    # --- rythme / métrique déclarés ------------------------------------------ #
    tempo = params.get("tempo_bpm")
    duration_estimate: dict[str, Any] = {"status": "unknown_no_tempo"}
    if tempo is not None:
        beats_per_bar = float(params["meter_numerator"]) * (4.0 / float(params["meter_denominator"]))
        seconds = total_bars * beats_per_bar * 60.0 / float(tempo)
        duration_estimate = {"status": "estimated_from_declared_parameters", "tempo_bpm": float(tempo),
                             "estimated_seconds": round(seconds, 3)}
        target = intent.duration.get("target_seconds")
        tolerance = intent.duration.get("tolerance_seconds")
        if isinstance(target, (int, float)) and tolerance is not None:
            if abs(seconds - float(target)) > float(tolerance) + 1e-9:
                conflicts.append({"kind": "duration_incompatible_with_tempo_parameter",
                                  "detail": f"estimation {seconds:.1f}s hors cible {target} ± {tolerance}s avec tempo_bpm={tempo}",
                                  "sources": [_intent_source("duration"), param_source("tempo_bpm")]})
    rhythm = {"meter": {"numerator": int(params["meter_numerator"]), "denominator": int(params["meter_denominator"]),
                        "source": "llm_parameter" if "meter_numerator" in accepted or "meter_denominator" in accepted else "plan_default"},
              "harmonic_rhythm_bars_per_chord": bars_per_chord,
              "total_bars": total_bars,
              "tempo_bpm": tempo,
              "duration_estimate": duration_estimate}
    add_decision("rythme_metrique",
                 f"mesure déclarée {params['meter_numerator']}/{params['meter_denominator']}, "
                 f"1 accord / {bars_per_chord} mesure(s)" + (f", tempo déclaré {tempo}" if tempo else ", tempo inconnu (durée non convertie)"),
                 [param_source("meter_numerator"), param_source("meter_denominator"),
                  param_source("bars_per_chord"), _intent_source("duration")], "declared")

    # --- texture et rôles instrumentaux déclarés ------------------------------ #
    instruments = list(intent.instrumentation)
    role_rows: list[dict[str, Any]] = []
    for position, instrument in enumerate(instruments):
        if instrument == "voice_soprano":
            role = "melodie_principale"
        elif instrument == "voice_bass":
            role = "basse"
        elif position == 0 and len(instruments) > 1:
            role = "melodie_principale"
        elif position == len(instruments) - 1 and len(instruments) > 1:
            role = "basse"
        else:
            role = "harmonie"
        role_rows.append({"instrument": instrument, "declared_role": role})
    texture = {"density": params["texture_density"], "roles": role_rows,
               "trait_texture_cells": [m["cell_id"] for m in motifs if m["type"] == "texture"],
               "figuration_by_section": {
                   _s.get("section_id"): {"status": (_s.get("figuration") or {}).get("status"),
                                          "patterns_by_part": {
                                              _k: {"pattern": _v.get("pattern"),
                                                   "unit_ids": _v.get("unit_ids"),
                                                   "status": _v.get("status"),
                                                   "citations": _v.get("citations")}
                                              for _k, _v in sorted(
                                                  ((_s.get("figuration") or {}).get("patterns_by_part") or {}).items())}}
                   for _s in sections}}
    add_decision("texture_roles",
                 f"rôles déclarés pour {len(role_rows)} instrument(s) de l'Intent, densité {params['texture_density']}",
                 [_intent_source("instrumentation"), param_source("texture_density")], "declared")

    # --- contraintes / préférences conservées, jamais perdues ----------------- #
    strict_rows = [{"field": k, "value": v, "source_kind": "locked_field"}
                   for k, v in sorted(lockings.items())]
    constraints_block = {
        "strict_locked_fields": strict_rows,
        "strict_recognized": [{"text": t, "cadence_kind": strict_kind} for t in intent.constraints
                              if _STRICT_CADENCE_RE.search(t.lower())],
        "forbidden_chord_labels": forbidden_labels,
        "free_text_constraints": [{"text": t, "interpretation": "texte libre conservé, non interprété mécaniquement"}
                                  for t in intent.constraints],
    }
    preferences = ([{"kind": "desired_trait", "value": t, "sources": [_intent_source("desired_motifs_traits")]}
                    for t in intent.desired_motifs_traits]
                   + [{"kind": "style_frame", "value": intent.style_frame, "sources": [_intent_source("style_frame")]}]
                   + [{"kind": "acceptance_criterion", "value": c, "sources": [_intent_source("acceptance_criteria")]}
                      for c in intent.acceptance_criteria])

    sources_block = {
        "intent_canonical_sha256": intent.canonical_sha256(),
        "index_fingerprint": search_result.get("index_fingerprint") if isinstance(search_result, Mapping) else None,
        "traits": retained_traits,
        "trait_search_status": (search_result or {}).get("status") if isinstance(search_result, Mapping) else "not_provided",
        "vocabulary": vocab_block,
    }
    parameters_block = {
        "accepted": accepted,
        "rejected": rejected_params,
        "effective": params,
        "whitelist": sorted(PARAMETER_SPECS),
    }
    if not retained_traits and search_result is not None:
        limits.append("recherche fournie sans trait cité retenu : aucune abstraction source ; "
                      "les demandes de traits restent des préférences Intent non sourceées.")
    limits.extend([
        "plan de paramètres seulement : aucune note n'est produite ici ; la réalisation relève "
        "des opérateurs (harmonization_document_proposals, instrumentation) sous verrous explicites.",
        "mesure et tempo par défaut déclarés du planificateur quand l'Intent ne les porte pas : "
        "hypothèses explicites, pas des faits de la demande.",
        "les abstractions de traits (plan/motif_transformable/texture) ne copient aucun passage source.",
        "vocabulaire r47 : " + ("registre chargé (défaut r48 ou explicite), unités citées par "
                                  "section avec concept_id+evidence_ref ; seuls les emplacements "
                                  "gouvernés sont libellés vocabulary, l'alternance intérieure "
                                  "résiduelle est generic_unproven nommée."
                                  if vocab_obj is not None else
                                  "repli générique explicite nommé (generic_fallback_explicit "
                                  "journalisé) : tous les emplacements sont libellés "
                                  "generic_unproven, jamais silencieux.")
        + " motifs de trait_index : statut declare_only (jamais realise par le plan).",
    ])
    conflicts = list({json.dumps(c, sort_keys=True, ensure_ascii=False): c for c in conflicts}.values())
    status = "conflicted" if conflicts else "proposed"
    plan = CompositionPlan(
        status=status, intent_dict=intent.to_dict(), intent_sha256=intent.canonical_sha256(),
        key_block=key_block, sources=sources_block, sections=tuple(sections),
        harmonic_trajectory={"evaluation_stack": stack, "roles": roles,
                             "evaluator": whole_evaluation.get("evaluator"),
                             "whole_progression_evaluation": whole_evaluation,
                             "flat_chord_labels": flat_labels,
                             "dominant_chain": chain_detail or None,
                             "vocabulary": {**vocab_block, "fill_policy": "generic_unproven_libelle_par_section"},
                             "generic_unproven_slots_total": _flat_generic_count},
        motifs=tuple(motifs), rhythm=rhythm, texture=texture,
        constraints_block=constraints_block, preferences=tuple(preferences),
        decisions=tuple(decisions), conflicts=tuple(conflicts),
        parameters=parameters_block, alerts=tuple(alerts), limits=tuple(limits),
    )
    problems = verify_traceability(plan)
    if problems:  # construction interne défectueuse : conflit, jamais un plan présenté propre
        plan = CompositionPlan(**{**plan.__dict__, "status": "conflicted",
                                  "conflicts": plan.conflicts + ({"kind": "traceability_defect", "detail": "; ".join(problems)},)})
    return plan


def _evaluate_section(labels: list[str], harmony_key: Any, stack: str, intent: Any) -> dict[str, Any]:
    """Relit une suite d'étiquettes par l'évaluateur commun du domaine choisi."""
    if stack == "harmony.major_minor":
        from anamu.harmony.chords import parse_roman, realize
        from anamu.harmony.progression import analyze
        try:
            romans = [parse_roman(label, harmony_key) for label in labels]
            realization = []
            for label, roman in zip(labels, romans):
                chord = realize(roman, harmony_key)
                realization.append({"label": label, "root_pc": chord.root_pc if hasattr(chord, "root_pc") else None,
                                    "pcs": list(chord.pcs), "bass_pc": chord.bass_pc})
            analysis = analyze(harmony_key, romans).to_dict()
        except Exception as exc:
            return {"evaluator": "anamu.harmony.progression.analyze", "error": f"{type(exc).__name__}: {exc}",
                    "chord_labels": labels, "cadence_at_final": None, "realization": []}
        cadence_at_final = None
        for cadence in analysis.get("cadences") or []:
            if cadence.get("at") == len(labels) - 1:
                cadence_at_final = cadence.get("kind")
        return {"evaluator": "anamu.harmony.progression.analyze (+ harmony.chords.realize)",
                "chord_labels": labels, "cadences": analysis.get("cadences") or [],
                "motions": analysis.get("motions") or [], "sequence": analysis.get("sequence"),
                "cadence_at_final": cadence_at_final, "realization": realization, "key": analysis.get("key")}
    # mode modal : degrés/qualités et lectures tonal.*, cadence par domains.*
    from anamu.domains.harmony.cadences import classify_cadence
    from anamu.domains.harmony.chords import ChordQuality, TonalChord
    from anamu.domains.harmony.tonal import Degree, Key as DomainKey, Mode as DomainMode
    from anamu.harmony.pitch import parse_tonic
    from anamu.tonal.degrees import mode_by_name
    from anamu.tonal.function import realize_roman
    from anamu.tonal.journey import read_chord_all
    tonic = str(intent.tonality.get("tonic") or "C")
    mode = str(intent.tonality.get("mode") or "major")
    pc = parse_tonic(tonic)
    quality_map = {"maj": ChordQuality.MAJOR, "min": ChordQuality.MINOR, "dim": ChordQuality.DIMINISHED,
                   "aug": ChordQuality.AUGMENTED, "dom7": ChordQuality.DOMINANT_SEVENTH}
    try:
        readings = []
        tonal_chords = []
        for label in labels:
            chord = realize_roman(label, tonic, mode)
            options = read_chord_all(chord, pc, mode)
            first = options[0] if options else None
            readings.append({"label": label, "symbol": chord.symbol, "root_pc": chord.root_pc,
                             "degree": first.degree if first else None,
                             "quality": first.quality if first else None,
                             "function": first.function.value if first and hasattr(first.function, "value") else str(first.function) if first else None,
                             "status": first.status if first else "no_reading"})
            tonal_chords.append((label, first))
        cadence_kind = None
        cadence_detail = None
        if len(tonal_chords) >= 2 and tonal_chords[-1][1] is not None and tonal_chords[-2][1] is not None:
            def to_domain(reading: Any) -> TonalChord:
                return TonalChord(Degree(int(reading.degree), int(reading.alteration or 0)),
                                  quality_map.get(str(reading.quality), ChordQuality.MAJOR))
            domain_mode = DomainMode.MINOR if mode_by_name(mode).minor_leaning else DomainMode.MAJOR
            verdict = classify_cadence(to_domain(tonal_chords[-2][1]), to_domain(tonal_chords[-1][1]),
                                       DomainKey(pc, domain_mode))
            cadence_detail = verdict.to_dict() if hasattr(verdict, "to_dict") else {"kind": str(getattr(verdict, "kind", None))}
            cadence_kind = cadence_detail.get("kind")
        return {"evaluator": "anamu.tonal.function.realize_roman + tonal.journey.read_chord_all + domains.harmony.cadences.classify_cadence",
                "chord_labels": labels, "readings": readings, "cadence_detail": cadence_detail,
                "cadence_at_final": cadence_kind,
                "realization": [{"label": r["label"], "symbol": r["symbol"], "root_pc": r["root_pc"],
                                 "degree": r["degree"], "quality": r["quality"]} for r in readings]}
    except Exception as exc:
        return {"evaluator": "anamu.tonal.journey.read_chord_all", "error": f"{type(exc).__name__}: {exc}",
                "chord_labels": labels, "cadence_at_final": None, "realization": []}


def evaluate_plan_harmonization(plan: CompositionPlan, document: Any,
                                locked_event_ids: Sequence[str], *, limit: int = 4) -> dict[str, Any]:
    """Soumet les étiquettes du plan à l'opérateur documentaire d'harmonisation.

    Réemploi direct de ``harmonization_document_proposals`` : aucun document
    n'est muté, les événements verrouillés restent à l'identique, et un
    échec musical est rapporté (``infeasible``/``exhausted``), jamais masqué.
    En mode modal, l'opérateur harmony (majeur/mineur) ne s'applique pas :
    refus nommé, pas de conversion silencieuse.
    """
    if plan.key_block.get("evaluation_stack") != "harmony.major_minor":
        return {"status": "not_applicable_modal", "proposals": 0,
                "detail": "harmonization_document_proposals exige une clé harmony majeure/mineure ; "
                          "le plan modal est relue par tonal.journey uniquement.",
                "conflicts": list(plan.conflicts)}
    from anamu.application.harmonization import harmonization_document_proposals
    labels = list(plan.harmonic_trajectory.get("flat_chord_labels") or [])
    ids = list(locked_event_ids)
    if len(labels) < len(ids):
        return {"status": "insufficient_plan_chords", "proposals": 0, "plan_chords": len(labels),
                "locked_events": len(ids),
                "detail": "moins d'étiquettes planifiées que d'événements verrouillés : aucun alignement inventé"}
    key_text = f"{plan.key_block.get('tonic')}{'m' if plan.key_block.get('mode') == 'minor' else ''}"
    outcome = harmonization_document_proposals(document, ids, labels[:len(ids)], key=key_text, limit=limit)
    slim_proposals = []
    for proposal in outcome.proposals[:2]:
        slim_proposals.append({"ok": proposal.ok, "produced_event_ids": list(proposal.produced_event_ids)[:12],
                               "conflicts": [c for c in proposal.conflicts if c.get("kind") != "voice_leading_warning"][:5],
                               "warnings": [c for c in proposal.conflicts if c.get("kind") == "voice_leading_warning"][:5]})
    return {"status": outcome.status, "feasible": outcome.feasible, "key": outcome.key.to_dict(),
            "chords": [r.label() for r in outcome.romans], "locked_event_ids": list(ids),
            "proposal_count": len(outcome.proposals), "proposals": slim_proposals,
            "conflicts": [c.to_dict() for c in outcome.conflicts],
            "evaluation_operator": "anamu.application.harmonization.harmonization_document_proposals",
            "limits": list(outcome.limits)}


VOCABULARY_SCHEMA_VERSION = "anamu.composition-vocabulary/2"


def select_vocabulary_units(unit_ids: Sequence[str], vocabulary: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Sélection prouvée du vocabulaire r47 : refuse nomination explicite.

    Seules les ``units_prouvees`` du registre ``composition_vocabulary.json``
    sont sélectionnables ; une unité hypothèse, inconnue ou sans preuve lève
    ``PlanRejected``. Délègue à ``anamu.composition_vocabulary`` (aucune
    théorie dupliquée) ; signature conservée pour compatibilité r47 amont.
    """
    from anamu.composition_vocabulary import CompositionVocabulary, VocabularyRejected
    if not isinstance(vocabulary, Mapping):
        raise PlanRejected(f"vocabulaire r47 invalide : mapping attendu, reçu {type(vocabulary).__name__}")
    try:
        vocab = CompositionVocabulary.from_dict(vocabulary)
        return [dict(u) for u in vocab.select_units(list(unit_ids))]
    except VocabularyRejected as exc:
        raise PlanRejected(str(exc)) from exc


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(prog="anamu-composition-plan",
                                     description="Plan compositionnel typé (Intent + traits retenus).")
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--search", type=Path, help="JSON de sortie trait_index.search")
    parser.add_argument("--parameters", type=Path, help="JSON de paramètres de plan candidats")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    intent_data = json.loads(args.intent.read_text(encoding="utf-8"))
    search_result = json.loads(args.search.read_text(encoding="utf-8")) if args.search else None
    parameters = json.loads(args.parameters.read_text(encoding="utf-8")) if args.parameters else None
    plan = build_composition_plan(intent_data, search_result, parameters)
    text = json.dumps(plan.to_dict(), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if plan.executable else 2


if __name__ == "__main__":
    raise SystemExit(main())
