"""Parcours d'exemple intégré des chaînes et mouvements de fondamentales.

Démonstration exécutable unique du chantier 15, sans nouvelle logique de
détection : ce module compose les opérateurs déjà livrés —

- ``rootmotion.core`` : classification des pas et ruptures explicites,
  chaînes maximales de quintes descendantes entre sonorités regroupées ;
- ``rootmotion.parallel`` : déplacements parallèles de même gabarit,
  indépendamment des quintes ;
- ``rootmotion.arrivals`` : arrivées de dominante annotées arête par arête
  sur les chaînes détectées (arrivée compatible seulement pour source dom7
  lue en position fondamentale avec fondamentale cible observée à +5
  modulo 12 ; zéro explicite sinon, chaînes conservées) ;
- ``rootmotion.symbolic`` : évaluation des chaînes de dominantes sur
  chiffrages romains ;
- ``rootmotion.compose`` : proposition de dominantes appliquées vers une
  cible déclarée, racines relues et chaîne réévaluée par ``symbolic``.

Les trois configurations sonores reprennent, en **copies construites
déclarées non-corpus**, les configurations contrastées attestées dans
``analysis/examples/harmonic-root-motion-chains.md`` (HR-212) : ré–sol–do
avec arrivée compatible, la–ré–sol sans arrivée, sol–la♭–si♭ parallèle
sans arrivée. Les touches sont construites pour reproduire les gabarits
et intervalles du tableau source (m7 / 7 / majeur sans quinte, +5 modulo
12 d'un bout à l'autre pour les deux premières ; 7 / 7 / 7 déplacés de +1
puis +2 demi-tons pour la troisième) ; aucune confrontation MIDI n'est
revendiquée, aucun lecteur MIDI ni corpus n'est mobilisé.

Le parcours inclut en outre une rupture par renversement (G7 en 6/5 au
milieu d'une marche +5+5) et une arête unique +5, tous deux sans chaîne
produite, la chaîne symbolique V7/V–V7–I évaluée en do majeur, et la
proposition de profondeur 2 vers V (V7/V/V puis V7/V) réévaluée, avec son
compte de dominantes et sa cible déclarée.

Aucune sortie ne certifie de fonction tonale, de cadence, de modulation,
de voix ni de qualité perceptive : chaque mention portée par les modules
consommés est reprise telle quelle, et l'absence d'arrivée compatible ne
certifie ni l'absence de fonction ni l'absence de tonalité
(``harmony.progression.cadence_at`` reste l'autorité cadentielle).

Usage : ``python -m anamu.rootmotion`` (ou ``--json`` pour sérialiser).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass

from anamu.harmony.chords import parse_roman as parse_harmony_roman
from anamu.harmony.pitch import Key as HarmonyKey
from anamu.sonority.models import Sonority
from anamu.sonority.sequence import SequenceAnalysis, analyze_sequence
from anamu.tonicization.pitch import Key as TonicizationKey
from anamu.tonicization.pitch import parse_pitch

from .arrivals import (
    ARRIVAL_NOTICE,
    DominantArrivalAnalysis,
    annotate_dominant_arrivals,
)
from .compose import (
    COMPOSE_NOTICE,
    DominantChainProposal,
    propose_dominant_chain,
)
from .core import (
    FUNCTION_MODULATION_NOTICE,
    RootMotionAnalysis,
    classify_root_motion,
)
from .parallel import PARALLEL_NOTICE
from .symbolic import (
    NOTICE as SYMBOLIC_NOTICE,
)
from .symbolic import (
    ExtendedDominantPath,
    analyze_extended_dominant_paths,
)

__all__ = [
    "CASE_NOTICE",
    "CONSTRUCTED_CASES",
    "ConstructedCase",
    "RootMotionWalkthrough",
    "build_walkthrough",
    "main",
    "render",
    "render_json",
    "walkthrough",
]

#: Mention globale du parcours : cas construits, aucune certification.
CASE_NOTICE = (
    "cas construits déclarés non-corpus (copies des configurations "
    "attestées dans analysis/examples/harmonic-root-motion-chains.md) ; "
    "aucune confrontation MIDI revendiquée ; la régularité des "
    "fondamentales, une arrivée compatible arête par arête, une cible "
    "racinaire observée ou une proposition réévaluée ne certifient ni "
    "fonction tonale, ni cadence, ni modulation, ni voix, ni qualité "
    "perceptive ; l'absence d'arrivée compatible ne certifie ni "
    "l'absence de fonction ni l'absence de tonalité "
    "(harmony.progression.cadence_at reste l'autorité cadentielle)"
)

#: Origine déclarée des trois configurations sonores.
SOURCE_REFERENCE = "analysis/examples/harmonic-root-motion-chains.md (HR-212)"

#: Clé du cas symbolique et de la proposition : do majeur.
_C_MAJOR = HarmonyKey(0, "major")
_C_MAJOR_TONICIZATION = TonicizationKey(parse_pitch("C"), "major")


@dataclass(frozen=True, slots=True)
class ConstructedCase:
    """Un cas construit non-corpus : touches MIDI déclarées, modules existants.

    Les touches sont construites pour reproduire la configuration source ;
    elles ne proviennent d'aucun fichier MIDI ni corpus. `expected`
    décrit, en langage déclaré, la chaîne et les arrivées attendues du
    contrat source, sans les déduire à nouveau ici.
    """

    case_id: str
    title: str
    source_configuration: str
    expected: str
    sonorities: tuple[tuple[int, ...], ...]  # touches MIDI par sonorité

    @property
    def sequence(self) -> SequenceAnalysis:
        return analyze_sequence(
            [Sonority.from_keys(keys) for keys in self.sonorities]
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "case_id": self.case_id,
            "title": self.title,
            "kind": "constructed_non_corpus",
            "source_configuration": self.source_configuration,
            "source_reference": SOURCE_REFERENCE,
            "expected": self.expected,
            "sonorities": [list(keys) for keys in self.sonorities],
            "midi_corpus_confrontation": False,
        }


#: Les trois configurations attestées, reprises en copies construites :
#:
#: 1. ré–sol–do — Dm7 complète, G7 complète, C majeur sans quinte
#:    (coquille fondamentale+tierce), fondamentales +5/+5 modulo 12,
#:    arrivée compatible G7→C sur la seconde arête ;
#: 2. la–ré–sol — A mineur, Dm7 complète, G7 sans quinte (coquille),
#:    fondamentales +5/+5 modulo 12, aucune arrivée compatible ;
#: 3. sol–la♭–si♭ — trois dom7 complètes déplacées littéralement de +1
#:    puis +2 demi-tons, chaîne parallèle, aucune arrivée (cibles
#:    observées différentes des attendues).
CONSTRUCTED_CASES: tuple[ConstructedCase, ...] = (
    ConstructedCase(
        case_id="re_sol_do_arrivee",
        title="ré–sol–do avec arrivée (quintes +5/+5, arrivée compatible G7→C)",
        source_configuration="m7, 7, majeur sans quinte ; +5, +5 modulo 12 ; arrivées 0, 1",
        expected=(
            "chaîne de quintes ré–sol–do ; arrivée compatible explicite sur "
            "la seule arête G7→C (1), zéro explicite sur Dm7→G7 (0)"
        ),
        sonorities=(
            (62, 65, 69, 72),  # ré mineur 7 complète : D F A C
            (55, 59, 62, 65),  # sol 7 complète : G B D F
            (60, 64),          # do majeur sans quinte : C E (coquille)
        ),
    ),
    ConstructedCase(
        case_id="la_re_sol_sans_arrivee",
        title="la–ré–sol sans arrivée (quintes +5/+5, zéro arrivée)",
        source_configuration="mineur, m7, 7 sans quinte ; +5, +5 modulo 12 ; arrivées 0, 0",
        expected=(
            "chaîne de quintes la–ré–sol conservée ; zéro arrivée explicite "
            "sur les deux arêtes (source mineure/m7 non dom7 établie)"
        ),
        sonorities=(
            (57, 60, 64),       # la mineur : A C E
            (62, 65, 69, 72),   # ré mineur 7 complète : D F A C
            (55, 59, 65),       # sol 7 sans quinte : G B F (coquille)
        ),
    ),
    ConstructedCase(
        case_id="sol_lab_sib_parallele",
        title="sol–la♭–si♭ parallèle sans arrivée (déplacements +1 puis +2)",
        source_configuration="7, 7, 7 ; +1, +2 demi-tons des lignes ; arrivées 0, 0",
        expected=(
            "chaîne parallèle de même gabarit, décalages littéraux +1 puis "
            "+2 ; zéro arrivée explicite sur les deux arêtes (cible "
            "observée différente de la cible attendue à +5)"
        ),
        sonorities=(
            (55, 59, 62, 65),  # sol 7 complète : G B D F
            (56, 60, 63, 66),  # la♭ 7 complète : Ab C Eb Gb (+1)
            (58, 62, 65, 68),  # si♭ 7 complète : Bb D F Ab (+2 sur la♭)
        ),
    ),
)

#: Contre-cas : renversement au milieu d'une marche +5+5 — la lecture
#: intermédiaire G7 en 6/5 (basse si) est une rupture explicite
#: (`target_inverted` puis `source_inverted`) : aucun intervalle de
#: chaîne n'est fabriqué, aucune chaîne n'est produite, malgré les
#: fondamentales ré–sol–do et les arrivées qui seraient compatibles en
#: position fondamentale.
RUPTURE_CASE = ConstructedCase(
    case_id="rupture_renversement",
    title="rupture par renversement (G7 en 6/5 entre ré mineur 7 et do majeur)",
    source_configuration=(
        "contre-cas construit : mêmes fondamentales ré–sol–do que le premier "
        "cas, mais sol 7 renversé (basse si, figure 6/5)"
    ),
    expected=(
        "rupture explicite sur les deux pas adjacents (target_inverted, "
        "source_inverted), aucun intervalle de chaîne, aucune chaîne produite"
    ),
    sonorities=(
        (62, 65, 69, 72),  # ré mineur 7 complète
        (59, 62, 65, 67),  # sol 7 en 6/5 : B D F G (basse si)
        (60, 64, 67),      # do majeur complète : C E G
    ),
)

#: Contre-cas : une seule arête +5 modulo 12 n'est pas une chaîne.
SINGLE_EDGE_CASE = ConstructedCase(
    case_id="arete_unique",
    title="arête unique +5 (une seule arête, aucune chaîne)",
    source_configuration=(
        "contre-cas construit : un seul déplacement ré→sol à +5 modulo 12"
    ),
    expected=(
        "arête +5 éligible et annotée (zéro arrivée explicite, source non "
        "dom7 établie), mais aucune chaîne de quintes ni parallèle produite"
    ),
    sonorities=(
        (62, 65, 69, 72),  # ré mineur 7 complète
        (55, 59, 62, 65),  # sol 7 complète
    ),
)

#: Suite symbolique évaluée en do majeur : V7/V–V7–I.
SYMBOLIC_LABELS: tuple[str, ...] = ("V7/V", "V7", "I")

#: Cible déclarée et profondeur de la proposition réévaluée.
PROPOSAL_TARGET_DEGREE = 5  # V
PROPOSAL_DEPTH = 2


@dataclass(frozen=True, slots=True)
class CaseOutcome:
    """Résultat d'un cas construit : pas classifiés, chaînes et arrivées."""

    case: ConstructedCase
    root_motion: RootMotionAnalysis
    arrivals: DominantArrivalAnalysis

    @property
    def descending_fifth_chains(self):
        return self.arrivals.descending_fifth_chains

    @property
    def parallel_chains(self):
        return self.arrivals.parallel_chains

    def to_dict(self) -> dict[str, object]:
        return {
            **self.case.to_dict(),
            "root_motion_steps": [s.to_dict() for s in self.root_motion.steps],
            "descending_fifth_chains": [
                c.to_dict() for c in self.descending_fifth_chains
            ],
            "parallel_chains": [c.to_dict() for c in self.parallel_chains],
            "arrivals": self.arrivals.to_dict(),
        }


def _run_case(case: ConstructedCase) -> CaseOutcome:
    """Exécute core + arrivals sur un cas construit (aucune détection nouvelle)."""
    sequence = case.sequence
    return CaseOutcome(
        case=case,
        root_motion=classify_root_motion(sequence),
        arrivals=annotate_dominant_arrivals(sequence),
    )


@dataclass(frozen=True, slots=True)
class RootMotionWalkthrough:
    """Parcours intégré complet : cas, rupture, arête unique, symbolique, proposition."""

    cases: tuple[CaseOutcome, ...]
    rupture_case: CaseOutcome
    single_edge_case: CaseOutcome
    symbolic_paths: tuple[ExtendedDominantPath, ...]
    symbolic_labels: tuple[str, ...]
    proposal: DominantChainProposal
    notice: str = CASE_NOTICE

    def to_dict(self) -> dict[str, object]:
        return {
            "notice": self.notice,
            "corpus": None,
            "midi_corpus_confrontation": False,
            "source_reference": SOURCE_REFERENCE,
            "cases": [c.to_dict() for c in self.cases],
            "rupture_case": self.rupture_case.to_dict(),
            "single_edge_case": self.single_edge_case.to_dict(),
            "symbolic": {
                "key": _C_MAJOR.to_dict(),
                "labels": list(self.symbolic_labels),
                "paths": [p.to_dict() for p in self.symbolic_paths],
                "notice": SYMBOLIC_NOTICE,
            },
            "proposal": {
                "depth_requested": self.proposal.depth_requested,
                "dominant_count": self.proposal.dominant_count,
                "target_pc": self.proposal.target_pc,
                "declared_target": self.proposal.to_dict()["declared_target"],
                "reevaluation_confirmed": self.proposal.reevaluation_confirmed,
                "reevaluation_checks": self.proposal.to_dict()[
                    "reevaluation_checks"
                ],
                "detail": self.proposal.to_dict(),
            },
            "notices": {
                "core": FUNCTION_MODULATION_NOTICE,
                "parallel": PARALLEL_NOTICE,
                "arrivals": ARRIVAL_NOTICE,
                "symbolic": SYMBOLIC_NOTICE,
                "compose": COMPOSE_NOTICE,
            },
            "certifies": {
                "tonal_function": False,
                "cadence": False,
                "modulation": False,
                "voices": False,
                "perceptive_quality": False,
            },
        }


def build_walkthrough() -> RootMotionWalkthrough:
    """Exécute le parcours intégré complet (déterministe, sans I/O)."""
    cases = tuple(_run_case(case) for case in CONSTRUCTED_CASES)
    rupture_case = _run_case(RUPTURE_CASE)
    single_edge_case = _run_case(SINGLE_EDGE_CASE)

    symbolic_sequence = tuple(
        parse_harmony_roman(label, _C_MAJOR) for label in SYMBOLIC_LABELS
    )
    symbolic_paths = analyze_extended_dominant_paths(
        symbolic_sequence, _C_MAJOR
    )

    proposal = propose_dominant_chain(
        _C_MAJOR_TONICIZATION, PROPOSAL_TARGET_DEGREE, PROPOSAL_DEPTH
    )

    return RootMotionWalkthrough(
        cases=cases,
        rupture_case=rupture_case,
        single_edge_case=single_edge_case,
        symbolic_paths=symbolic_paths,
        symbolic_labels=SYMBOLIC_LABELS,
        proposal=proposal,
    )


#: Alias dans le style des autres parcours d'exemple.
walkthrough = build_walkthrough


def _outcome_lines(outcome: CaseOutcome) -> list[str]:
    lines: list[str] = []
    case = outcome.case
    lines.append(f"### {case.case_id} — {case.title}")
    lines.append(f"  cas construit non-corpus ; source : {case.source_configuration}")
    lines.append(f"  attendu (déclaré) : {case.expected}")
    for step in outcome.root_motion.steps:
        if step.rupture:
            lines.append(
                f"  pas {step.from_index}->{step.to_index} ({step.from_root} "
                f"{step.from_quality.value} -> {step.to_root} "
                f"{step.to_quality.value}) : rupture "
                f"({', '.join(step.rupture_reasons)}), aucun intervalle de chaîne"
            )
        else:
            lines.append(
                f"  pas {step.from_index}->{step.to_index} ({step.from_root} "
                f"{step.from_quality.value} -> {step.to_root} "
                f"{step.to_quality.value}) : +{step.interval_pc} modulo 12"
            )
    if outcome.descending_fifth_chains:
        for chain in outcome.descending_fifth_chains:
            lines.append(
                f"  chaîne de quintes {list(chain.roots)} "
                f"({', '.join(q.value for q in chain.qualities)}), "
                f"arrivées compatibles par arête "
                f"{list(chain.per_edge_compatible_arrival_counts)} "
                f"(total {chain.compatible_arrival_count})"
            )
    else:
        lines.append("  chaîne de quintes : aucune")
    if outcome.parallel_chains:
        for chain in outcome.parallel_chains:
            lines.append(
                f"  chaîne parallèle {list(chain.chain.roots)}, "
                f"décalages littéraux {list(chain.chain.shifts)}, "
                f"arrivées compatibles par arête "
                f"{list(chain.per_edge_compatible_arrival_counts)} "
                f"(total {chain.compatible_arrival_count})"
            )
    else:
        lines.append("  chaîne parallèle : aucune")
    for edge in outcome.arrivals.edges:
        lines.append(
            f"  arête {edge.from_index}->{edge.to_index} : "
            f"{edge.status.value}, arrivees compatibles="
            f"{edge.compatible_arrival_count} (cible attendue "
            f"{edge.expected_target_root_pc}, cible observee "
            f"{edge.observed_target_root_pc})"
        )
    return lines


def render(report: RootMotionWalkthrough | None = None) -> str:
    """Rendu textuel du parcours (pour CLI et revue humaine)."""
    report = report if report is not None else build_walkthrough()
    lines: list[str] = [
        "# Chaînes de dominantes et mouvements de fondamentales — parcours intégré",
        "",
        "Cas construits non-corpus (copies déclarées des configurations "
        "HR-212) ; aucune confrontation MIDI revendiquée, aucun corpus "
        "modifié.",
        "",
        "## Configurations attestées (copies construites non-corpus)",
        "",
    ]
    for outcome in report.cases:
        lines.extend(_outcome_lines(outcome))
        lines.append("")

    lines.append("## Contre-cas : rupture et arête unique")
    lines.append("")
    lines.extend(_outcome_lines(report.rupture_case))
    lines.append("")
    lines.extend(_outcome_lines(report.single_edge_case))
    lines.append("")

    lines.append("## Évaluation symbolique : V7/V–V7–I (do majeur)")
    lines.append("")
    for path in report.symbolic_paths:
        lines.append(
            f"  chemin {'-'.join(path.to_dict()['chords'])} : "
            f"dominant_count={path.dominant_count}, is_chain={path.is_chain}, "
            f"target_pc={path.target_pc}, target_observed={path.target_observed}"
        )
        if path.terminal_edge is not None:
            lines.append(
                f"  cible racinaire observée : "
                f"{path.terminal_edge.observed_target.label()} "
                f"(pc {path.terminal_edge.target_pc}), "
                f"statut {path.terminal_edge.status}, "
                f"verdict cadentiel = {path.terminal_edge.cadential_verdict}"
            )
    lines.append(f"  mention : {SYMBOLIC_NOTICE}")
    lines.append("")

    proposal = report.proposal
    lines.append(
        "## Proposition réévaluée : profondeur 2 vers V (cible déclarée)"
    )
    lines.append("")
    lines.append(
        f"  dominantes proposées : {' puis '.join(proposal.labels)} "
        f"(dominant_count={proposal.dominant_count}, "
        f"profondeur demandée={proposal.depth_requested})"
    )
    lines.append(
        f"  racines relues : {list(proposal.root_pcs)} ; "
        f"cible déclarée V (pc {proposal.declared_target_root_pc}), "
        f"cible visée depuis la dernière dominante target_pc="
        f"{proposal.target_pc} ; cible déclarée incluse dans le compte : "
        f"non, présentée comme résolue : non"
    )
    lines.append(
        f"  réévaluation confirmée : {proposal.reevaluation_confirmed} "
        f"(échecs : {list(proposal.reevaluation_failures) or 'aucun'})"
    )
    if proposal.reevaluation_path is not None:
        path = proposal.reevaluation_path
        lines.append(
            f"  chemin réévalué {'-'.join(path.to_dict()['chords'])} : "
            f"dominant_count={path.dominant_count}, target_pc={path.target_pc}, "
            f"target_observed={path.target_observed}"
        )
    lines.append(f"  mention : {COMPOSE_NOTICE}")
    lines.append("")

    lines.append("## Limites")
    lines.append("")
    lines.append(f"  core : {FUNCTION_MODULATION_NOTICE}")
    lines.append(f"  parallèle : {PARALLEL_NOTICE}")
    lines.append(f"  arrivées : {ARRIVAL_NOTICE}")
    lines.append(f"  parcours : {CASE_NOTICE}")
    return "\n".join(lines)


def render_json(report: RootMotionWalkthrough | None = None) -> str:
    """Sérialisation JSON du parcours."""
    report = report if report is not None else build_walkthrough()
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    report = build_walkthrough()
    if "--json" in args:
        print(render_json(report))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
