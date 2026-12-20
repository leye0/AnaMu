"""Comparaison de variantes d'harmonisation sur un même passage verrouillé.

Les variantes comparées sont les propositions produites par
`harmonization_document_proposals` (documents isolés, soprano verrouillée).
Chaque variante est réévaluée par les mécanismes communs déjà exposés,
sans théorie nouvelle et sans classement :

- `anamu.harmony.voices.check_voice_leading` : les **violations** sont un
  résultat musical dur, les **avertissements** une convention d'usage ;
- `anamu.harmony.progression.analyze` : les mouvements et cadences sont la
  lecture fonctionnelle (résultat musical), leurs notes d'usage une
  convention ;
- la couverture d'accord et le verrouillage de soprano sont revérifiés
  contre `anamu.harmony.chords.realize` et les hauteurs du document ;
- l'intention harmonique explicite, si elle est fournie, passe par le port
  unique `harmony.evaluate_harmonic_intent` (`anamu.integration.ports`),
  qui adapte `anamu_analysis.harmonic_intent.evaluate_harmonic_intent`.
  Aucune observation de détecteur n'est inventée : sans observations
  fournies, le port répond bloqué et cet état est conservé tel quel.

Les écarts de hauteurs produites, d'étendue ou de doublures qui ne sont
départagés ni par une violation ni par un avertissement sont rapportés
comme **préférence** descriptive : l'ordre de génération de
`voicings_for` (réalisations les plus compactes d'abord) est un ordre,
pas un verdict. Aucun score scalaire ni gagnant n'est désigné.

La comparaison n'a de sens que sur le même passage : identités, hauteurs,
dates et horloge verrouillées, et tonalité déclarée doivent coïncider.
Sinon le rapport est `incomparable`, les évaluations par variante restent
conservées et aucune différence musicale n'est fabriquée entre passages
différents. Les contre-cas (violations, conflits d'intention évitée,
témoins substitutifs seulement, entrées bloquées, documents incohérents)
sont repris dans `counter_cases`, jamais promus en réussite ni effacés.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from anamu.application.errors import ContractError
from anamu.application.harmonization import HarmonizationDocumentProposal
from anamu.application.model import Revision, _thaw_json
from anamu.harmony.chords import realize
from anamu.harmony.progression import analyze as analyze_progression
from anamu.harmony.voices import Voicing, check_voice_leading
from anamu.integration.ports import (
    HARMONIC_INTENT_OPERATION_ID,
    OperationContext,
    default_registry,
)

RESULTAT_MUSICAL = "resultat_musical"
CONVENTION = "convention"
PREFERENCE = "preference"
LIMITE = "limite"

EVALUATORS = (
    "anamu.harmony.voices.check_voice_leading",
    "anamu.harmony.progression.analyze",
    "anamu.harmony.chords.realize (couverture d'accord)",
    "anamu.integration.ports:harmony.evaluate_harmonic_intent "
    "-> anamu_analysis.harmonic_intent.evaluate_harmonic_intent",
)

_VOICE_NAMES = ("soprano", "alto", "tenor", "bass")


class VariantComparisonContractError(ContractError):
    """Contrat de comparaison violé ; rien n'est comparé ni fabriqué."""

    code = "variant_comparison_contract_invalid"


@dataclass(frozen=True)
class VariantAssessment:
    """Évaluation d'une variante par les mécanismes communs."""

    variant_index: int
    document_id: str
    key: dict[str, Any]
    chords: tuple[str, ...]
    voicings: tuple[dict[str, Any], ...]
    findings: tuple[dict[str, Any], ...] = ()
    preferences: tuple[dict[str, Any], ...] = ()
    counter_cases: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()
    harmonic_intent: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "variant_index": self.variant_index,
            "document_id": self.document_id,
            "key": copy.deepcopy(self.key),
            "chords": list(self.chords),
            "voicings": copy.deepcopy(list(self.voicings)),
            "findings": copy.deepcopy(list(self.findings)),
            "preferences": copy.deepcopy(list(self.preferences)),
            "counter_cases": copy.deepcopy(list(self.counter_cases)),
            "limits": list(self.limits),
            "harmonic_intent": copy.deepcopy(self.harmonic_intent),
        }


@dataclass(frozen=True)
class VariantComparisonReport:
    """Comparaison de variantes sur un même passage verrouillé."""

    status: str
    passage: dict[str, Any]
    assessments: tuple[VariantAssessment, ...]
    differences: tuple[dict[str, Any], ...] = ()
    counter_cases: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()
    evaluators: tuple[str, ...] = EVALUATORS

    @property
    def comparable(self) -> bool:
        return self.status == "compared"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "comparable": self.comparable,
            "passage": copy.deepcopy(self.passage),
            "evaluators": list(self.evaluators),
            "assessments": [item.to_dict() for item in self.assessments],
            "differences": copy.deepcopy(list(self.differences)),
            "counter_cases": copy.deepcopy(list(self.counter_cases)),
            "limits": list(self.limits),
        }


def _finding(category: str, kind: str, detail: str, **extra: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"category": category, "kind": kind, "detail": detail}
    row.update(extra)
    return row


def _document_events(document: Any) -> list[Mapping[str, Any]]:
    raw = document.payload.get("events") or ()
    return [event for event in raw if isinstance(event, Mapping)]


def _extract_document(
    proposal: HarmonizationDocumentProposal,
) -> tuple[list[Voicing | None], list[dict[str, Any]], list[str]]:
    """Voicings relus dans le document et passage verrouillé lu.

    Retourne (voicings par pas ou None, lignes du passage verrouillé,
    problèmes de cohérence observables). Rien n'est fabriqué : un pas
    incomplet donne None et un problème nommé.
    """
    harm = proposal.harmonization
    events = _document_events(proposal.document)
    by_id: dict[str, list[Mapping[str, Any]]] = {}
    for event in events:
        if event.get("id"):
            by_id.setdefault(str(event["id"]), []).append(event)
    produced_by_step: dict[tuple[int, str], list[Mapping[str, Any]]] = {}
    for event_id in proposal.produced_event_ids:
        rows = by_id.get(str(event_id), [])
        if len(rows) != 1:
            continue
        event = rows[0]
        try:
            step = int(event.get("chord_index"))
        except (TypeError, ValueError):
            continue
        produced_by_step.setdefault((step, str(event.get("voice") or "")), []).append(event)

    problems: list[str] = []
    voicings: list[Voicing | None] = []
    passage: list[dict[str, Any]] = []
    for step_index, event_id in enumerate(proposal.locked_event_ids):
        rows = by_id.get(str(event_id), [])
        locked_pitch: Any = None
        passage.append(
            {
                "step_index": step_index,
                "event_id": str(event_id),
                "present": len(rows) == 1,
                "pitch": None,
                "start": None,
                "duration": None,
                "clock_id": None,
            }
        )
        if len(rows) != 1:
            problems.append(
                f"pas {step_index}: événement verrouillé {event_id!r} présent {len(rows)} fois"
            )
            voicings.append(None)
            continue
        locked = rows[0]
        locked_pitch = locked.get("pitch")
        passage[step_index].update(
            {
                "pitch": locked_pitch if isinstance(locked_pitch, int) else None,
                "start": _thaw_json(locked.get("start")),
                "duration": _thaw_json(locked.get("duration")),
                "clock_id": locked.get("clock_id"),
            }
        )
        pitches: dict[str, int] = {}
        if isinstance(locked_pitch, int) and not isinstance(locked_pitch, bool):
            pitches["soprano"] = int(locked_pitch)
        for voice in ("alto", "tenor", "bass"):
            candidates = produced_by_step.get((step_index, voice), [])
            if len(candidates) != 1:
                problems.append(
                    f"pas {step_index}: voix produite {voice} présente {len(candidates)} fois"
                )
                continue
            pitch = candidates[0].get("pitch")
            if isinstance(pitch, int) and not isinstance(pitch, bool):
                pitches[voice] = int(pitch)
            else:
                problems.append(f"pas {step_index}: hauteur produite {voice} illisible: {pitch!r}")
        if len(pitches) == 4:
            voicings.append(
                Voicing(pitches["soprano"], pitches["alto"], pitches["tenor"], pitches["bass"])
            )
        else:
            voicings.append(None)
    if len(proposal.locked_event_ids) != len(harm.voicings):
        problems.append(
            f"{len(proposal.locked_event_ids)} événements verrouillés pour "
            f"{len(harm.voicings)} voicings joints"
        )
    return voicings, passage, problems


def _harmonic_intent_category(status: str) -> str:
    if status in ("supported", "avoidance_conflict"):
        return RESULTAT_MUSICAL
    if status in ("substitution_only", "avoidance_unresolved"):
        return CONVENTION
    return LIMITE


def _run_harmonic_intent(
    proposal: HarmonizationDocumentProposal,
    variant_index: int,
    spec: Mapping[str, Any],
    observations_by_variant: Mapping[int, Any] | None,
    profile: str,
    end_tick: int | None,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Exécute le port commun pour une variante. Retourne résumé, findings,
    contre-cas et limites, sans jamais promouvoir un statut inconnu."""
    params: dict[str, Any] = {
        "harmonic_intent_spec": dict(spec),
        "profile": profile,
    }
    if observations_by_variant is not None and variant_index in observations_by_variant:
        params["harmonic_observations"] = observations_by_variant[variant_index]
    if end_tick is not None:
        params["end_tick"] = end_tick
    revision = Revision(
        revision_id=f"variant-comparison-{variant_index}",
        project_id="variant-comparison",
        document=proposal.document,
    )
    result = default_registry().run(
        HARMONIC_INTENT_OPERATION_ID,
        OperationContext(revision=revision, params=params),
    )
    findings: list[dict[str, Any]] = []
    counter_cases: list[dict[str, Any]] = []
    limits: list[str] = [f"harmonic_intent: {item}" for item in result.limits]
    evaluations: list[dict[str, Any]] = []
    for evaluation in result.evaluations:
        measures = dict(evaluation.measures)
        intent_status = str(measures.get("harmonic_intent_status") or evaluation.status.value)
        row = {
            "constraint_id": evaluation.constraint_id,
            "level": evaluation.level,
            "status": evaluation.status.value,
            "harmonic_intent_status": intent_status,
            "expect": measures.get("expect"),
            "match": _thaw_json(measures.get("match")),
            "matching_witnesses": _thaw_json(list(measures.get("matching_witnesses") or ())),
            "substitution_only_witnesses": _thaw_json(
                list(measures.get("substitution_only_witnesses") or ())
            ),
            "other_readings": _thaw_json(list(measures.get("other_readings") or ())),
            "summary": evaluation.summary,
        }
        evaluations.append(row)
        category = _harmonic_intent_category(intent_status)
        findings.append(
            _finding(
                category,
                "harmonic_intent",
                evaluation.summary,
                constraint_id=evaluation.constraint_id,
                harmonic_intent_status=intent_status,
                evaluator_status=evaluation.status.value,
            )
        )
        if intent_status == "avoidance_conflict":
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "harmonic_intent_avoidance_conflict",
                    "constraint_id": evaluation.constraint_id,
                    "detail": evaluation.summary,
                    "matching_witnesses": row["matching_witnesses"],
                }
            )
        elif intent_status == "substitution_only":
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "harmonic_intent_substitution_only",
                    "constraint_id": evaluation.constraint_id,
                    "detail": (
                        "seul un témoin substitutif (structural_substitution) correspond : "
                        "pas une lecture littérale observée"
                    ),
                    "substitution_only_witnesses": row["substitution_only_witnesses"],
                }
            )
        elif category == LIMITE:
            limits.append(
                f"harmonic_intent {evaluation.constraint_id}: {intent_status} "
                "(absence ou blocage, jamais une réfutation)"
            )
    if result.status.value == "blocked" or result.missing_inputs:
        detail = (
            f"port {HARMONIC_INTENT_OPERATION_ID} bloqué, missing_inputs="
            f"{list(result.missing_inputs)}, errors={list(result.errors)}"
        )
        findings.append(_finding(LIMITE, "harmonic_intent_blocked", detail))
        counter_cases.append(
            {
                "variant_index": variant_index,
                "kind": "harmonic_intent_blocked",
                "detail": detail,
                "missing_inputs": list(result.missing_inputs),
                "errors": list(result.errors),
            }
        )
    summary = {
        "operation_id": HARMONIC_INTENT_OPERATION_ID,
        "evaluator": "anamu_analysis.harmonic_intent.evaluate_harmonic_intent",
        "run_id": result.run_id,
        "status": result.status.value,
        "termination": result.termination.value,
        "missing_inputs": list(result.missing_inputs),
        "errors": list(result.errors),
        "limits": list(result.limits),
        "evaluations": evaluations,
    }
    return summary, findings, counter_cases, limits


def _assess_variant(
    proposal: HarmonizationDocumentProposal,
    variant_index: int,
    *,
    harmonic_intent_spec: Mapping[str, Any] | None,
    harmonic_observations_by_variant: Mapping[int, Any] | None,
    harmonic_profile: str,
    harmonic_end_tick: int | None,
) -> tuple[VariantAssessment, list[dict[str, Any]]]:
    harm = proposal.harmonization
    key = harm.key
    romans = harm.romans
    findings: list[dict[str, Any]] = []
    counter_cases: list[dict[str, Any]] = []
    limits: list[str] = list(proposal.limits)
    preferences: list[dict[str, Any]] = []

    document_voicings, _passage, problems = _extract_document(proposal)
    for problem in problems:
        findings.append(_finding(RESULTAT_MUSICAL, "document_inconsistent", problem))
        counter_cases.append(
            {"variant_index": variant_index, "kind": "document_inconsistent", "detail": problem}
        )

    voicings: list[Voicing] = list(harm.voicings)
    for step_index, (roman, voicing) in enumerate(zip(romans, voicings)):
        chord = realize(roman, key)
        locked_pitch = voicing.soprano
        if step_index < len(document_voicings) and document_voicings[step_index] is not None:
            locked_pitch = document_voicings[step_index].soprano  # type: ignore[union-attr]
            if document_voicings[step_index] != voicing:
                detail = (
                    f"pas {step_index}: voicing relu du document "
                    f"{document_voicings[step_index].to_dict()} != voicing joint {voicing.to_dict()}"
                )
                findings.append(_finding(RESULTAT_MUSICAL, "document_voicing_mismatch", detail, step_index=step_index))
                counter_cases.append(
                    {
                        "variant_index": variant_index,
                        "kind": "document_voicing_mismatch",
                        "detail": detail,
                        "step_index": step_index,
                    }
                )
        if voicing.soprano == locked_pitch:
            findings.append(
                _finding(
                    RESULTAT_MUSICAL,
                    "soprano_locked_ok",
                    f"pas {step_index}: soprano {voicing.soprano} = hauteur verrouillée lue",
                    step_index=step_index,
                    event_id=(
                        str(proposal.locked_event_ids[step_index])
                        if step_index < len(proposal.locked_event_ids)
                        else None
                    ),
                )
            )
        else:
            detail = (
                f"pas {step_index}: soprano {voicing.soprano} != hauteur verrouillée {locked_pitch}"
            )
            findings.append(_finding(RESULTAT_MUSICAL, "soprano_locked_violation", detail, step_index=step_index))
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "soprano_locked_violation",
                    "detail": detail,
                    "step_index": step_index,
                }
            )
        if set(chord.pcs) <= set(voicing.pcs):
            findings.append(
                _finding(
                    RESULTAT_MUSICAL,
                    "chord_coverage_ok",
                    f"pas {step_index}: classes {list(chord.pcs)} couvertes par {roman.label()}",
                    step_index=step_index,
                    roman=roman.label(),
                )
            )
        else:
            missing = sorted(set(chord.pcs) - set(voicing.pcs))
            detail = f"pas {step_index}: classes {missing} de {roman.label()} absentes du voicing"
            findings.append(_finding(RESULTAT_MUSICAL, "chord_coverage_missing", detail, step_index=step_index, roman=roman.label()))
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "chord_coverage_missing",
                    "detail": detail,
                    "step_index": step_index,
                }
            )
        doubled = sorted({pc for pc in voicing.pcs if voicing.pcs.count(pc) > 1})
        preferences.append(
            {
                "category": PREFERENCE,
                "step_index": step_index,
                "roman": roman.label(),
                "voicing": voicing.to_dict(),
                "span_midi": max(voicing.parts) - min(voicing.parts),
                "gaps": {
                    "soprano_alto": voicing.soprano - voicing.alto,
                    "alto_tenor": voicing.alto - voicing.tenor,
                    "tenor_bass": voicing.tenor - voicing.bass,
                },
                "doubled_pcs": doubled,
                "note": (
                    "profil descriptif (préférence) : hauteur, étendue et doublures "
                    "produites, sans classement"
                ),
            }
        )

    for index in range(len(voicings) - 1):
        check = check_voice_leading(voicings[index], voicings[index + 1], key, romans[index], romans[index + 1])
        step_index = index + 1
        if index < len(harm.checks) and harm.checks[index].to_dict() != check.to_dict():
            detail = (
                f"paire {index}->{step_index}: le contrôle frais "
                f"{check.to_dict()} diffère du contrôle joint {harm.checks[index].to_dict()}"
            )
            findings.append(_finding(RESULTAT_MUSICAL, "voice_leading_recheck_mismatch", detail, step_index=step_index))
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "voice_leading_recheck_mismatch",
                    "detail": detail,
                    "step_index": step_index,
                }
            )
        if check.ok and not check.warnings:
            findings.append(
                _finding(
                    RESULTAT_MUSICAL,
                    "voice_leading_pair_ok",
                    f"paire {index}->{step_index}: conduite sans violation ni avertissement (check_voice_leading)",
                    step_index=step_index,
                )
            )
        elif check.ok:
            findings.append(
                _finding(
                    RESULTAT_MUSICAL,
                    "voice_leading_pair_ok",
                    f"paire {index}->{step_index}: aucune violation dure (check_voice_leading)",
                    step_index=step_index,
                )
            )
        for violation in check.violations:
            findings.append(
                _finding(
                    RESULTAT_MUSICAL,
                    "voice_leading_violation",
                    f"paire {index}->{step_index}: {violation}",
                    step_index=step_index,
                )
            )
            counter_cases.append(
                {
                    "variant_index": variant_index,
                    "kind": "voice_leading_violation",
                    "detail": violation,
                    "step_index": step_index,
                    "pair": [index, step_index],
                }
            )
        for warning in check.warnings:
            findings.append(
                _finding(
                    CONVENTION,
                    "voice_leading_warning",
                    f"paire {index}->{step_index}: {warning}",
                    step_index=step_index,
                )
            )

    analysis = analyze_progression(key, romans)
    if analysis.to_dict() != harm.analysis.to_dict():
        detail = "l'analyse de progression fraîche diffère de celle jointe à la variante"
        findings.append(_finding(RESULTAT_MUSICAL, "progression_recheck_mismatch", detail))
        counter_cases.append(
            {"variant_index": variant_index, "kind": "progression_recheck_mismatch", "detail": detail}
        )
    for motion in analysis.motions:
        findings.append(
            _finding(
                RESULTAT_MUSICAL,
                "progression_motion",
                f"{motion.label}: {motion.kind.value}"
                + (f" (préparée: {motion.prepared})" if motion.index else ""),
                step_index=motion.index,
                motion_kind=motion.kind.value,
                prepared=motion.prepared,
                label=motion.label,
            )
        )
        for note in motion.notes:
            findings.append(
                _finding(
                    CONVENTION,
                    "progression_note",
                    f"{motion.label}: {note}",
                    step_index=motion.index,
                )
            )
    for cadence in analysis.cadences:
        findings.append(
            _finding(
                RESULTAT_MUSICAL,
                "cadence_detected",
                f"{cadence.label} ({cadence.kind.value}) au pas {cadence.at}",
                step_index=cadence.at,
                cadence_kind=cadence.kind.value,
                label=cadence.label,
            )
        )
        for note in cadence.notes:
            findings.append(
                _finding(CONVENTION, "cadence_note", f"{cadence.label}: {note}", step_index=cadence.at)
            )
    findings.append(
        _finding(
            RESULTAT_MUSICAL,
            "progression_sequence",
            f"lecture terminale: {analysis.sequence.value}"
            + (f" ({analysis.sequence_label})" if analysis.sequence_label else ""),
            sequence=analysis.sequence.value,
            sequence_label=analysis.sequence_label,
        )
    )
    for note in analysis.notes:
        findings.append(_finding(CONVENTION, "progression_note", note))

    if not proposal.ok:
        counter_cases.append(
            {
                "variant_index": variant_index,
                "kind": "proposal_not_ok",
                "detail": "la proposition jointe déclare des conflits hors avertissements",
                "conflicts": copy.deepcopy(list(proposal.conflicts)),
                "constraints_satisfied_count": len(proposal.constraints),
            }
        )

    harmonic_summary: dict[str, Any] | None = None
    if harmonic_intent_spec is not None:
        harmonic_summary, intent_findings, intent_counter, intent_limits = _run_harmonic_intent(
            proposal,
            variant_index,
            harmonic_intent_spec,
            harmonic_observations_by_variant,
            harmonic_profile,
            harmonic_end_tick,
        )
        findings.extend(intent_findings)
        counter_cases.extend(intent_counter)
        limits.extend(intent_limits)
    else:
        limits.append(
            "intention harmonique non fournie : harmony.evaluate_harmonic_intent "
            "non exécuté pour cette comparaison (aucune observation inventée)"
        )

    assessment = VariantAssessment(
        variant_index=variant_index,
        document_id=proposal.document.document_id,
        key=key.to_dict(),
        chords=tuple(roman.label() for roman in romans),
        voicings=tuple(voicing.to_dict() for voicing in voicings),
        findings=tuple(findings),
        preferences=tuple(preferences),
        counter_cases=tuple(counter_cases),
        limits=tuple(dict.fromkeys(limits)),
        harmonic_intent=harmonic_summary,
    )
    return assessment, _passage


def _step_warnings_violations(
    assessments: Sequence[VariantAssessment], step_index: int
) -> tuple[list[str], list[str]]:
    warnings: list[str] = []
    violations: list[str] = []
    for assessment in assessments:
        for finding in assessment.findings:
            if finding.get("kind") not in ("voice_leading_violation", "voice_leading_warning"):
                continue
            if finding.get("step_index") not in (step_index, step_index + 1):
                continue
            if finding.get("kind") == "voice_leading_violation":
                violations.append(f"v{assessment.variant_index}: {finding['detail']}")
            elif finding.get("kind") == "voice_leading_warning":
                warnings.append(f"v{assessment.variant_index}: {finding['detail']}")
    return violations, warnings


def compare_harmonization_variants(
    proposals: Sequence[HarmonizationDocumentProposal],
    *,
    harmonic_intent_spec: Mapping[str, Any] | None = None,
    harmonic_observations_by_variant: Mapping[int, Any] | None = None,
    harmonic_profile: str = "unknown",
    harmonic_end_tick: int | None = None,
) -> VariantComparisonReport:
    """Compare des variantes d'harmonisation sur le même passage verrouillé.

    `proposals` sont les documents isolés de `harmonization_document_proposals`.
    Le passage comparable est défini par les événements verrouillés relus
    dans chaque document (identité, hauteur, dates, horloge) et la tonalité
    déclarée. Les chiffrages peuvent différer : l'écart de lecture
    fonctionnelle est alors un résultat musical rapporté, pas une
    incompatibilité.

    `harmonic_intent_spec` est la spec explicite du port
    `harmony.evaluate_harmonic_intent` (même intention pour toutes les
    variantes). `harmonic_observations_by_variant` fournit, par index de
    variante, les observations du moteur historique `{observations,
    execution}` ; sans elles, le port retombe sur `payload.harmonic_observations`
    du document variante puis répond bloqué, état conservé. `harmonic_profile`
    et `harmonic_end_tick` sont transmis tels quels au port.
    """
    items = tuple(proposals)
    if not items:
        raise VariantComparisonContractError("au moins une variante à évaluer est requise")
    if harmonic_intent_spec is not None and not isinstance(harmonic_intent_spec, Mapping):
        raise VariantComparisonContractError("harmonic_intent_spec doit être un mapping ou None")
    if harmonic_observations_by_variant is not None:
        if not isinstance(harmonic_observations_by_variant, Mapping):
            raise VariantComparisonContractError(
                "harmonic_observations_by_variant doit être un mapping index -> observations"
            )
        for key in harmonic_observations_by_variant:
            if not isinstance(key, int) or isinstance(key, bool) or not 0 <= key < len(items):
                raise VariantComparisonContractError(
                    f"index de variante hors limites dans harmonic_observations_by_variant: {key!r}"
                )

    assessments: list[VariantAssessment] = []
    passages: list[list[dict[str, Any]]] = []
    for index, proposal in enumerate(items):
        assessment, passage = _assess_variant(
            proposal,
            index,
            harmonic_intent_spec=harmonic_intent_spec,
            harmonic_observations_by_variant=harmonic_observations_by_variant,
            harmonic_profile=harmonic_profile,
            harmonic_end_tick=harmonic_end_tick,
        )
        assessments.append(assessment)
        passages.append(passage)

    reasons: list[str] = []
    reference_passage = passages[0]
    reference_key = assessments[0].key
    for index, (assessment, passage) in enumerate(zip(assessments, passages)):
        if index == 0:
            continue
        if assessment.key != reference_key:
            reasons.append(
                f"variante {index}: tonalité {assessment.key} != variante 0 {reference_key}"
            )
        if passage != reference_passage:
            reasons.append(
                f"variante {index}: passage verrouillé différent de la variante 0 "
                "(identité, hauteur, dates ou horloge relues dans le document)"
            )
        if len(assessment.voicings) != len(assessments[0].voicings):
            reasons.append(
                f"variante {index}: {len(assessment.voicings)} voicings joints pour "
                f"{len(assessments[0].voicings)} à la variante 0"
            )
    if any(not row.get("present") for row in reference_passage):
        reasons.append("variante 0: passage verrouillé incomplet dans le document")
    if len(items) < 2:
        reasons.append("une seule variante fournie : rien à comparer entre variantes")

    status = "incomparable" if reasons else "compared"
    passage_summary: dict[str, Any] = {
        "locked_steps": copy.deepcopy(reference_passage),
        "key": copy.deepcopy(reference_key),
        "variant_count": len(items),
        "incomparable_reasons": list(reasons),
    }

    differences: list[dict[str, Any]] = []
    if status == "compared":
        chord_rows = [list(item.chords) for item in assessments]
        if len({tuple(row) for row in chord_rows}) > 1:
            differences.append(
                {
                    "category": RESULTAT_MUSICAL,
                    "kind": "chord_sequence_difference",
                    "field": "chords",
                    "values_by_variant": chord_rows,
                    "explanation": (
                        "même mélodie verrouillée et même tonalité, mais chiffrages "
                        "différents : la lecture fonctionnelle diffère par l'intention "
                        "harmonique réalisée, pas seulement par la conduite des voix"
                    ),
                }
            )
        sequence_rows = [
            next(
                (f.get("sequence") for f in item.findings if f.get("kind") == "progression_sequence"),
                None,
            )
            for item in assessments
        ]
        if len(set(sequence_rows)) > 1:
            differences.append(
                {
                    "category": RESULTAT_MUSICAL,
                    "kind": "progression_sequence_difference",
                    "field": "progression_sequence",
                    "values_by_variant": sequence_rows,
                    "explanation": (
                        "la lecture terminale pré-dominante–V–tonique (progression.analyze) "
                        "diffère entre variantes"
                    ),
                }
            )
        motion_rows = [
            [
                f"{f.get('label')}:{f.get('motion_kind')}"
                for f in item.findings
                if f.get("kind") == "progression_motion"
            ]
            for item in assessments
        ]
        if len({tuple(row) for row in motion_rows}) > 1:
            differences.append(
                {
                    "category": RESULTAT_MUSICAL,
                    "kind": "progression_motion_difference",
                    "field": "progression_motions",
                    "values_by_variant": motion_rows,
                    "explanation": "les mouvements fonctionnels (progression.analyze) diffèrent entre variantes",
                }
            )
        cadence_rows = [
            [
                f"{f.get('label')}:{f.get('cadence_kind')}@{f.get('step_index')}"
                for f in item.findings
                if f.get("kind") == "cadence_detected"
            ]
            for item in assessments
        ]
        if len({tuple(row) for row in cadence_rows}) > 1:
            differences.append(
                {
                    "category": RESULTAT_MUSICAL,
                    "kind": "cadence_difference",
                    "field": "cadences",
                    "values_by_variant": cadence_rows,
                    "explanation": "les cadences détectées (progression.analyze) diffèrent entre variantes",
                }
            )

        step_count = min(len(item.voicings) for item in assessments)
        for step_index in range(step_count):
            for voice in _VOICE_NAMES:
                values = [item.voicings[step_index][voice] for item in assessments]
                if len(set(values)) <= 1:
                    continue
                violations, warnings = _step_warnings_violations(assessments, step_index)
                if violations:
                    category = RESULTAT_MUSICAL
                    explanation = (
                        "différence de hauteur au pas "
                        f"{step_index} ({voice}) coïncidant avec un écart de contrôle dur "
                        f"(check_voice_leading) : {violations}"
                    )
                elif warnings:
                    category = CONVENTION
                    explanation = (
                        "différence de hauteur au pas "
                        f"{step_index} ({voice}) départagée seulement par un avertissement "
                        f"d'usage (check_voice_leading) : {warnings}"
                    )
                else:
                    category = PREFERENCE
                    explanation = (
                        "différence de hauteur au pas "
                        f"{step_index} ({voice}) sans violation ni avertissement "
                        "différentiel (check_voice_leading) : réalisation différente, "
                        "préférence descriptive sans verdict"
                    )
                differences.append(
                    {
                        "category": category,
                        "kind": "voice_pitch_difference",
                        "step_index": step_index,
                        "field": voice,
                        "values_by_variant": values,
                        "spans_by_variant": [
                            item.voicings[step_index]["soprano"] - item.voicings[step_index]["bass"]
                            for item in assessments
                        ],
                        "explanation": explanation,
                    }
                )

        intent_rows: list[dict[str, Any]] = []
        has_intent = all(item.harmonic_intent is not None for item in assessments)
        if has_intent:
            constraint_ids: list[str] = []
            for item in assessments:
                for row in (item.harmonic_intent or {}).get("evaluations") or ():
                    if row.get("constraint_id") not in constraint_ids:
                        constraint_ids.append(str(row.get("constraint_id")))
            for constraint_id in constraint_ids:
                by_variant: dict[str, Any] = {}
                for item in assessments:
                    match = next(
                        (
                            row
                            for row in (item.harmonic_intent or {}).get("evaluations") or ()
                            if str(row.get("constraint_id")) == constraint_id
                        ),
                        None,
                    )
                    by_variant[str(item.variant_index)] = (
                        match.get("harmonic_intent_status") if match else None
                    )
                if len(set(by_variant.values())) <= 1:
                    continue
                statuses = set(by_variant.values())
                if statuses & {"supported", "avoidance_conflict"}:
                    category = RESULTAT_MUSICAL
                elif statuses & {"substitution_only", "avoidance_unresolved"}:
                    category = CONVENTION
                else:
                    category = LIMITE
                intent_rows.append(
                    {
                        "category": category,
                        "kind": "harmonic_intent_difference",
                        "field": constraint_id,
                        "values_by_variant": by_variant,
                        "explanation": (
                            "statuts d'intention harmonique explicite différents "
                            "(harmony.evaluate_harmonic_intent) sur la même contrainte"
                        ),
                    }
                )
            differences.extend(intent_rows)

    limits: list[str] = [
        "aucun classement, aucun score scalaire, aucun gagnant : les écarts de "
        "préférence sont descriptifs (hauteurs produites, étendue, doublures)",
        "registres SATB et espacement de voicings_for ; pas de registre "
        "instrumental (C05), pas de rythme ni de dissonance non harmonique : "
        "une apparence de qualité ne prouve ni jouabilité ni style",
        "comparaison limitée au passage verrouillé déclaré et à la tonalité "
        "déclarée ; elle ne certifie ni fonction, ni clé, ni style, ni valeur esthétique",
    ]
    if harmonic_intent_spec is not None:
        limits.append(
            "intention harmonique : observations fournies par variante ou lues dans "
            "payload.harmonic_observations ; absence/blocage conservés comme limite, "
            "jamais promus en réfutation"
        )
    else:
        limits.append(
            "intention harmonique non fournie : le port harmony.evaluate_harmonic_intent "
            "n'a pas été exécuté dans cette comparaison"
        )
    if status == "compared" and not differences:
        limits.append(
            "aucune différence observée entre les variantes sur ce passage "
            "(voicings, progression et intention identiques)"
        )
    if status == "incomparable":
        limits.append(
            "statut incomparable : évaluations par variante conservées, aucune "
            "différence musicale fabriquée entre passages ou tonalités différents"
        )

    counter_cases: list[dict[str, Any]] = []
    for assessment in assessments:
        counter_cases.extend(copy.deepcopy(list(assessment.counter_cases)))

    return VariantComparisonReport(
        status=status,
        passage=passage_summary,
        assessments=tuple(assessments),
        differences=tuple(differences),
        counter_cases=tuple(counter_cases),
        limits=tuple(limits),
    )


__all__ = [
    "CONVENTION",
    "EVALUATORS",
    "LIMITE",
    "PREFERENCE",
    "RESULTAT_MUSICAL",
    "VariantAssessment",
    "VariantComparisonContractError",
    "VariantComparisonReport",
    "compare_harmonization_variants",
]
