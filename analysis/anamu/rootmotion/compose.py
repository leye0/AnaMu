"""Proposition bornée de chaînes de dominantes — chantier 15, sens composition.

Pour une clé et un degré cible déclarés et une profondeur demandée, ce
module **propose** la suite de dominantes appliquées en réutilisant
`tonicization.secondary.applied_chain` tel quel — aucune nouvelle
construction de dominante appliquée — puis **réévalue** la proposition par
l'évaluateur symbolique du même chantier
(`rootmotion.symbolic.analyze_extended_dominant_paths`, contrat
``c15-symbolic-dominant-chain``) avant tout libellé de confirmation.

Les nœuds musicaux sont les `SecondaryDominant` rendus par
`applied_chain` (ordre de résolution : éloigné → cible, ex. en do majeur
vers V à profondeur 2 : ``V7/V/V`` puis ``V7/V``). Leurs racines sont
relues par `harmony.chords.realize` et vérifiées égales, classe pour
classe, aux racines des nœuds sources.

Limite déclarée du vocabulaire harmonique, jamais aplatie en silence :
`harmony.chords.RomanChord.secondary` est mono-niveau et ne peut pas
porter une cible emboîtée (``V7/V/V``). Pour la seule réévaluation, chaque
nœud source est donc exprimé dans ce vocabulaire par la racine de sa
cible immédiate (en do : ``V7/V/V`` → ``V7/II``, dominante de la racine
ré qui est celle de ``V/V`` ; le libellé source reste la référence et
l'écart est déclaré nœud par nœud). Si cette racine de cible immédiate
n'est celle d'aucun degré nu de la clé harmonique, la traduction
vocale est impossible sans fabriquer une cible : erreur
explicite, jamais de chaîne tronquée présentée comme complète. Le pont
`tonicization.bridge_harmony` n'est pas utilisé pour ce passage : il
laisse la cible emboîtée vide et change alors la racine lue.

La profondeur est celle demandée par l'appelant. Le chord cible final
n'est inclus ni dans les dominantes proposées ni dans leur comptage, et
n'est jamais présenté comme déjà résolu : il est rendu séparément comme
**cible déclarée**. Une cible résolue éventuellement fournie
séparément par l'appelant est évaluée uniquement à sa racine (observée
après la dernière dominante si elle suit le pas +5), distinguée de la
cible déclarée, toujours hors comptage des dominantes ; aucun verdict
cadentiel n'est porté. Conduite des voix, voicings et réalisation
d'exécution restent hors périmètre (`harmony.voices` /
`harmony.harmonize` existants).
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.harmony.chords import (
    ROMAN_NUMERALS,
    Quality as HarmonyQuality,
    RomanChord,
    default_quality,
    parse_roman as parse_harmony_roman,
    realize,
)
from anamu.harmony.functions import describes_dominant
from anamu.harmony.pitch import LETTERS as HARMONY_LETTERS
from anamu.harmony.pitch import Key as HarmonyKey
from anamu.harmony.pitch import pc

from anamu.tonicization.pitch import Key as TonicizationKey
from anamu.tonicization.pitch import Pitch
from anamu.tonicization.roman import RomanError, parse_roman as parse_tonicization_roman
from anamu.tonicization.secondary import SecondaryDominant, applied_chain

from .symbolic import ExtendedDominantPath, analyze_extended_dominant_paths, roman_root_pc

__all__ = [
    "COMPOSE_NOTICE",
    "DominantChainError",
    "DominantChainProposal",
    "ProposedDominant",
    "ResolvedTargetAssessment",
    "compose_dominant_chain",
    "propose_dominant_chain",
]

#: Mention portée par chaque proposition réévaluée.
COMPOSE_NOTICE = (
    "proposition bornée : nœuds issus de tonicization.secondary.applied_chain, "
    "racines relues par harmony.chords.realize et chaîne réévaluée par "
    "rootmotion.symbolic ; la cible déclarée n'est incluse ni dans les dominantes "
    "ni présentée comme résolue, aucun verdict cadentiel, conduite des voix hors périmètre"
)

#: Source unique des nœuds proposés (jamais une construction locale).
SOURCE = "tonicization.secondary.applied_chain"

EVALUATOR = "rootmotion.symbolic.analyze_extended_dominant_paths (c15-symbolic-dominant-chain)"


class DominantChainError(ValueError):
    """Profondeur invalide, cible illisible ou réévaluation impossible sans perte."""


@dataclass(frozen=True, slots=True)
class ProposedDominant:
    """Un nœud `applied_chain`, avec son orthographe de réévaluation harmonique."""

    node: SecondaryDominant
    harmony_chord: RomanChord
    immediate_target_degree: int
    translation_note: str | None = None

    @property
    def source_label(self) -> str:
        return self.node.label()

    @property
    def source_root_pc(self) -> int:
        return self.node.root().pc

    @property
    def harmony_label(self) -> str:
        return self.harmony_chord.label()

    @property
    def harmony_root_pc(self) -> int:
        return realize(self.harmony_chord, _harmony_key_of(node_key=self.node.key)).root

    def to_dict(self) -> dict[str, object]:
        return {
            "source": SOURCE,
            "source_label": self.source_label,
            "source_root": self.node.root().name,
            "source_root_pc": self.source_root_pc,
            "immediate_target_label": self.node.immediate_target.label(),
            "immediate_target_root": self.node.target_root().name,
            "immediate_target_root_pc": self.node.target_root().pc,
            "immediate_target_harmony_degree": self.immediate_target_degree,
            "harmony_evaluation_label": self.harmony_label,
            "harmony_root_pc": self.harmony_root_pc,
            "harmony_spelling_differs_from_source": self.harmony_label != self.source_label,
            "translation_note": self.translation_note,
            "depth": self.node.depth,
            "quality": self.node.quality,
            "evidence": self.node.evidence().value,
            "claimed": self.node.claimed,
            "source_node": self.node.as_dict(),
        }


def _harmony_key_of(*, node_key: TonicizationKey) -> HarmonyKey:
    return HarmonyKey(
        tonic=node_key.tonic_pc,
        mode=node_key.mode,  # type: ignore[arg-type]
        tonic_letter=HARMONY_LETTERS.index(node_key.tonic.letter),
    )


@dataclass(frozen=True, slots=True)
class ResolvedTargetAssessment:
    """Cible résolue fournie séparément par l'appelant, évaluée à sa racine seule."""

    harmony_chord: RomanChord
    root_pc: int
    matches_declared_target: bool
    included_in_dominant_count: bool = False
    cadential_verdict: str | None = None

    @property
    def status(self) -> str:
        if self.matches_declared_target:
            return "observed_root_target"
        return "supplied_root_differs_from_declared_target"

    def to_dict(self) -> dict[str, object]:
        return {
            "supplied": True,
            "label": self.harmony_chord.label(),
            "root_pc": self.root_pc,
            "matches_declared_target": self.matches_declared_target,
            "status": self.status,
            "included_in_dominant_count": self.included_in_dominant_count,
            "cadential_verdict": self.cadential_verdict,
        }


@dataclass(frozen=True, slots=True)
class DominantChainProposal:
    """Proposition de dominantes appliquées et sa réévaluation symbolique."""

    tonicization_key: TonicizationKey
    harmony_key: HarmonyKey
    target_degree: int
    declared_target_label: str
    declared_target_harmony_label: str
    declared_target_root_pc: int
    depth_requested: int
    dominants: tuple[ProposedDominant, ...]
    reevaluation_path: ExtendedDominantPath | None
    reevaluation_confirmed: bool
    reevaluation_failures: tuple[str, ...] = ()
    resolved_target: ResolvedTargetAssessment | None = None
    notice: str = COMPOSE_NOTICE

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(d.source_label for d in self.dominants)

    @property
    def root_pcs(self) -> tuple[int, ...]:
        return tuple(d.harmony_root_pc for d in self.dominants)

    @property
    def dominant_count(self) -> int:
        """Dominantes proposées seules : la cible déclarée n'y est jamais comptée."""
        return len(self.dominants)

    @property
    def target_pc(self) -> int:
        """Racine visée depuis la dernière dominante (réévaluée), pas une résolution."""
        return pc(self.root_pcs[-1] + 5) if self.root_pcs else self.declared_target_root_pc

    @property
    def resolved_target_matches_declared(self) -> bool | None:
        if self.resolved_target is None:
            return None
        return self.resolved_target.matches_declared_target

    def _reevaluation_checks(self) -> dict[str, bool]:
        path = self.reevaluation_path
        roots = self.root_pcs
        return {
            "path_found": path is not None,
            "dominant_count_matches_depth": (
                path is not None and path.dominant_count == self.depth_requested
            ),
            "roots_match_source_nodes": path is not None and path.root_pcs == roots,
            "roots_plus_five_modulo_12": all(
                pc(roots[i + 1] - roots[i]) == 5 for i in range(len(roots) - 1)
            ),
            "target_pc_matches_declared_target": (
                path is not None and path.target_pc == self.declared_target_root_pc
            ),
            "all_nodes_describe_dominant": all(
                describes_dominant(d.harmony_chord) for d in self.dominants
            ),
        }

    def to_dict(self) -> dict[str, object]:
        if self.resolved_target is None:
            resolved: dict[str, object] = {
                "supplied": False,
                "status": "not_supplied_declared_target_not_resolved",
                "included_in_dominant_count": False,
                "cadential_verdict": None,
            }
        else:
            resolved = self.resolved_target.to_dict()
        return {
            "mode": "proposition",
            "source": SOURCE,
            "evaluator": EVALUATOR,
            "key": self.tonicization_key.name,
            "harmony_key": self.harmony_key.to_dict(),
            "depth_requested": self.depth_requested,
            "dominant_count": self.dominant_count,
            "proposed_labels": list(self.labels),
            "proposed_dominants": [d.to_dict() for d in self.dominants],
            "root_pcs": list(self.root_pcs),
            "declared_target": {
                "degree": self.target_degree,
                "label": self.declared_target_label,
                "harmony_label": self.declared_target_harmony_label,
                "root_pc": self.declared_target_root_pc,
                "included_in_dominants": False,
                "included_in_dominant_count": False,
                "presented_as_resolved": False,
                "status": "declared_not_included",
            },
            "resolved_target": resolved,
            "reevaluation": (
                self.reevaluation_path.to_dict() if self.reevaluation_path is not None else None
            ),
            "reevaluation_checks": self._reevaluation_checks(),
            "reevaluation_confirmed": self.reevaluation_confirmed,
            "reevaluation_failures": list(self.reevaluation_failures),
            "target_pc": self.target_pc,
            "cadential_verdict": None,
            "notice": self.notice,
        }


def _coerce_keys(key: object) -> tuple[TonicizationKey, HarmonyKey]:
    if isinstance(key, TonicizationKey):
        return key, _harmony_key_of(node_key=key)
    if isinstance(key, HarmonyKey):
        letter = HARMONY_LETTERS[key.tonic_letter_index]
        diff = (key.tonic - {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]) % 12
        if diff > 6:
            diff -= 12
        if abs(diff) > 2:
            raise DominantChainError(f"tonique harmonique illisible: {key.to_dict()!r}")
        return TonicizationKey(Pitch(letter, diff), key.mode), key
    raise DominantChainError(
        "clé illisible: attendu anamu.tonicization.Key ou anamu.harmony.pitch.Key, "
        f"reçu {type(key).__name__}"
    )


def _parse_target_degree(target: object) -> int:
    if isinstance(target, bool):
        raise DominantChainError(f"cible illisible: {target!r}")
    if isinstance(target, int):
        degree = target
    elif isinstance(target, str):
        text = target.strip()
        if not text:
            raise DominantChainError(f"cible illisible: {target!r}")
        try:
            roman = parse_tonicization_roman(text)
        except RomanError as exc:
            raise DominantChainError(f"cible illisible: {target!r} ({exc})") from exc
        if roman.target is not None or roman.alter != 0 or roman.figure not in (None, ""):
            raise DominantChainError(
                f"cible illisible comme degré nu: {target!r} "
                "(altération, figure ou cible emboîtée non admises)"
            )
        if roman.quality not in ("maj", "min", "dim"):
            raise DominantChainError(f"cible illisible comme degré nu: {target!r}")
        degree = roman.degree
    else:
        raise DominantChainError(
            f"cible illisible: {target!r} (attendu degré entier 2-6 ou libellé nu, ex. 'V')"
        )
    if degree not in (2, 3, 4, 5, 6):
        raise DominantChainError(
            f"cible illisible comme cible appliquée: degré {degree} hors 2-6 "
            "(applied_chain/build_applied ne tonicisent que 2-6)"
        )
    return degree


def _parse_depth(depth: object) -> int:
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise DominantChainError(f"profondeur invalide: {depth!r} (attendu entier >= 1)")
    if depth < 1:
        raise DominantChainError(f"profondeur invalide: {depth} (attendu entier >= 1)")
    return depth


def _harmony_spelling(
    node: SecondaryDominant, harmony_key: HarmonyKey
) -> tuple[RomanChord, int, str | None]:
    """Orthographe harmonique de réévaluation d'un nœud source, racine vérifiée."""
    immediate_root_pc = node.target_root().pc
    degree = next(
        (d for d in range(1, 8) if harmony_key.degree_pc(d) == immediate_root_pc),
        None,
    )
    if degree is None:
        raise DominantChainError(
            f"réévaluation impossible sans perte pour « {node.label()} » : la racine de "
            f"sa cible immédiate ({node.target_root().name}, pc {immediate_root_pc}) n'est "
            "le degré nu d'aucun degré de la clé harmonique, et "
            "harmony.secondary mono-niveau ne porte aucune altération ; "
            "chaîne non présentée tronquée"
        )
    if node.diminished:
        roman_degree, quality = 7, HarmonyQuality.DIM7 if node.seventh else HarmonyQuality.DIM
    else:
        roman_degree = 5
        quality = HarmonyQuality.DOM7 if node.seventh else HarmonyQuality.MAJ
    chord = RomanChord(
        degree=roman_degree,
        alter=0,
        quality=quality,
        inversion=node.inversion or 0,
        secondary=ROMAN_NUMERALS[degree - 1],
    )
    harmony_root = realize(chord, harmony_key).root
    if harmony_root != node.root().pc:
        raise DominantChainError(
            f"réévaluation impossible sans perte pour « {node.label()} » : l'orthographe "
            f"harmonique « {chord.label()} » lit la racine pc {harmony_root}, "
            f"le nœud source porte pc {node.root().pc}"
        )
    note: str | None = None
    if chord.label() != node.label():
        note = (
            f"harmony.secondary est mono-niveau : « {node.label()} » est exprimé pour la "
            f"réévaluation comme dominante du degré {degree} "
            f"(« {chord.label()} »), racine de sa cible immédiate "
            f"« {node.immediate_target.label()} » ; le libellé source reste la référence"
        )
    return chord, degree, note


def _coerce_resolved_target(
    resolved: object, harmony_key: HarmonyKey
) -> RomanChord | None:
    if resolved is None:
        return None
    if isinstance(resolved, RomanChord):
        return resolved
    if isinstance(resolved, str):
        try:
            return parse_harmony_roman(resolved, harmony_key)
        except ValueError as exc:
            raise DominantChainError(
                f"cible résolue illisible: {resolved!r} ({exc})"
            ) from exc
    raise DominantChainError(
        f"cible résolue illisible: {resolved!r} "
        "(attendu None, libellé harmonique ou anamu.harmony.chords.RomanChord)"
    )


def propose_dominant_chain(
    key: TonicizationKey | HarmonyKey,
    target: int | str,
    depth: int,
    *,
    seventh: bool = True,
    resolved_target: RomanChord | str | None = None,
) -> DominantChainProposal:
    """Propose `depth` dominantes appliquées vers `target`, puis les réévalue.

    Les nœuds viennent uniquement de `tonicization.secondary.applied_chain`.
    `target` est un degré entier 2–6 ou un libellé nu (``"V"``, ``"ii"``…) ;
    `depth` est la profondeur demandée (>= 1). Toute profondeur invalide,
    cible illisible, clé illisible ou perte de racine dans le vocabulaire
    harmonique lève `DominantChainError` sans rapport tronqué.

    La cible déclarée n'est jamais incluse dans `dominant_count` ni
    présentée comme résolue. Si `resolved_target` est fourni séparément,
    sa racine est comparée à celle de la cible déclarée, hors comptage
    et sans verdict cadentiel.
    """
    depth_value = _parse_depth(depth)
    target_degree = _parse_target_degree(target)
    tonicization_key, harmony_key = _coerce_keys(key)

    nodes = applied_chain(
        tonicization_key, target_degree, depth=depth_value, seventh=seventh
    )
    if len(nodes) != depth_value:
        raise DominantChainError(
            f"profondeur invalide: {depth!r} demandée, {len(nodes)} nœud(s) source rendu(s)"
        )

    declared_target_root_pc = tonicization_key.degree_pitch(target_degree).pc
    source_root_pcs = tuple(node.root().pc for node in nodes)
    if any(pc(b - a) != 5 for a, b in zip(source_root_pcs, source_root_pcs[1:])):
        raise DominantChainError(
            "chaîne source incohérente: pas +5 modulo 12 rompu entre nœuds applied_chain"
        )
    if pc(source_root_pcs[-1] + 5) != declared_target_root_pc:
        raise DominantChainError(
            "chaîne source incohérente: la dernière dominante ne vise pas la cible déclarée"
        )

    dominants: list[ProposedDominant] = []
    for node in nodes:
        chord, degree, note = _harmony_spelling(node, harmony_key)
        dominants.append(
            ProposedDominant(
                node=node,
                harmony_chord=chord,
                immediate_target_degree=degree,
                translation_note=note,
            )
        )
    proposed = tuple(dominants)

    declared_harmony = RomanChord(
        degree=target_degree, alter=0, quality=default_quality(harmony_key, target_degree)
    )
    if roman_root_pc(declared_harmony, harmony_key) != declared_target_root_pc:
        raise DominantChainError(
            "cible déclarée illisible dans le vocabulaire harmonique: racine "
            f"{declared_harmony.label()!r} != pc {declared_target_root_pc} du degré source"
        )
    declared_target_label = nodes[-1].local_target.label()

    harmony_sequence = tuple(d.harmony_chord for d in proposed)
    paths = analyze_extended_dominant_paths(harmony_sequence, harmony_key)
    path = next(
        (
            p
            for p in paths
            if p.start_index == 0 and p.dominant_count == depth_value
        ),
        None,
    )
    if path is None and paths:
        path = max(paths, key=lambda p: p.dominant_count)

    failures: list[str] = []
    if path is None:
        failures.append("aucun chemin dominant réévalué")
    else:
        if path.dominant_count != depth_value:
            failures.append(
                f"dominant_count réévalué {path.dominant_count} != profondeur demandée {depth_value}"
            )
        if path.root_pcs != source_root_pcs:
            failures.append(
                f"racines réévaluées {list(path.root_pcs)} != racines sources {list(source_root_pcs)}"
            )
        if any(pc(b - a) != 5 for a, b in zip(path.root_pcs, path.root_pcs[1:])):
            failures.append("pas +5 modulo 12 rompu dans les racines réévaluées")
        if path.target_pc != declared_target_root_pc:
            failures.append(
                f"target_pc réévalué {path.target_pc} != racine de la cible déclarée "
                f"{declared_target_root_pc}"
            )
    if not all(describes_dominant(c) for c in harmony_sequence):
        failures.append("un nœud harmonique ne décrit pas une dominante")
    # Aucun libellé de confirmation avant ces quatre contrôles.
    confirmed = not failures

    resolved_chord = _coerce_resolved_target(resolved_target, harmony_key)
    resolved: ResolvedTargetAssessment | None = None
    if resolved_chord is not None:
        resolved_root = roman_root_pc(resolved_chord, harmony_key)
        resolved = ResolvedTargetAssessment(
            harmony_chord=resolved_chord,
            root_pc=resolved_root,
            matches_declared_target=resolved_root == declared_target_root_pc,
        )

    return DominantChainProposal(
        tonicization_key=tonicization_key,
        harmony_key=harmony_key,
        target_degree=target_degree,
        declared_target_label=declared_target_label,
        declared_target_harmony_label=declared_harmony.label(),
        declared_target_root_pc=declared_target_root_pc,
        depth_requested=depth_value,
        dominants=proposed,
        reevaluation_path=path,
        reevaluation_confirmed=confirmed,
        reevaluation_failures=tuple(failures),
        resolved_target=resolved,
    )


compose_dominant_chain = propose_dominant_chain
