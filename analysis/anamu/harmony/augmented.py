"""Triades augmentées : lectures, destinations, graphie et conduite — H11 (D01).

La triade augmentée ``{r, r+4, r+8}`` partage l'octave en trois tierces
majeures : aucune fondamentale n'est préférée par la collection seule. Ce
module expose, pour chaque lecture :

- quatre **destinations** — deux triades parsimonieuses (quinte abaissée ->
  majeure sur la fondamentale, quinte haussée -> mineure sur la sixte) et
  deux cibles de V augmenté par fondamentale (majeure et mineure sur
  ``r+5``) — contrat repris de ``harmonic_geometry.py`` (historique) ;
- la **résolution directe** (successeur triadique immédiat, offset 1)
  distinguée de l'arrivée **différée** (après une autre collection,
  offset 2) : une destination plus loin n'est jamais une résolution
  directe ;
- la **graphie écrite** (quinte haussée #5 contre sixte abaissée b6) sous
  forme d'hypothèses multiples, et sa **confrontation** au mouvement de
  voix de chaque destination (concordant / discordant / indéterminé) ;
- le **contraste** des destinations entre les lectures : cibles partagées
  par plusieurs lectures et arrivées observées par lecture.

L'ambiguïté est exposée — hypothèses de graphie multiples, lectures sans
arrivée, concordances indéterminées — et jamais tranchée en silence.
Sens analyse : ``analyze_sequence`` / ``analyze_window``. Sens composition :
``destination_options`` (résolutions directes proposées par lecture).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from itertools import permutations

from anamu.harmony.pitch import LETTER_PC, LETTERS, pc


class TargetMode(str, Enum):
    MAJOR = "major"
    MINOR = "minor"


class DestinationKind(str, Enum):
    AUGMENTED_FIFTH_DOWN = "augmented_fifth_down"
    AUGMENTED_FIFTH_UP = "augmented_fifth_up"
    AUGMENTED_DOMINANT_TARGET = "augmented_dominant_target"


class ArrivalBasis(str, Enum):
    DIRECT = "direct_collection"
    LATER = "later_collection_only"


class Concordance(str, Enum):
    CONCORDANT = "concordant"
    DISCORDANT = "discordant"
    UNDETERMINED = "undetermined"


# --------------------------------------------------------------------------- #
# Primitives : collection, lectures, lectures triadiques observees
# --------------------------------------------------------------------------- #


def augmented_collection(root: int) -> tuple[int, ...]:
    """Collection exacte d'une triade augmentee sur ``root`` (tri)."""
    r = pc(root)
    return tuple(sorted({r, (r + 4) % 12, (r + 8) % 12}))


def reading_roots(pcs: Iterable[int]) -> tuple[int, ...]:
    """Fondamentales compatibles avec l'ensemble observe.

    Trois racines pour une triade augmentee complete, vide si l'ensemble
    n'est pas exactement ``{r, r+4, r+8}`` — l'ambiguite est exposee telle
    quelle, sans promotion de racine.
    """
    observed = frozenset(pc(p) for p in pcs)
    if not observed:
        return ()
    return tuple(r for r in range(12) if observed == frozenset({r, (r + 4) % 12, (r + 8) % 12}))


def triad_readings(pcs: Iterable[int]) -> tuple[tuple[int, TargetMode], ...]:
    """Lectures majeures/mineures exactes d'une collection a trois classes."""
    observed = frozenset(pc(p) for p in pcs)
    if len(observed) != 3:
        return ()
    out: list[tuple[int, TargetMode]] = []
    for r in range(12):
        if observed == frozenset({r, (r + 4) % 12, (r + 7) % 12}):
            out.append((r, TargetMode.MAJOR))
        elif observed == frozenset({r, (r + 3) % 12, (r + 7) % 12}):
            out.append((r, TargetMode.MINOR))
    return tuple(out)


# --------------------------------------------------------------------------- #
# Mouvement de voix (classes de hauteur)
# --------------------------------------------------------------------------- #


def _signed_semitones(source: int, target: int) -> int:
    """Distance signee la plus courte sur le cercle chromatique (-6..6)."""
    diff = (pc(target) - pc(source)) % 12
    return diff - 12 if diff > 6 else diff


@dataclass(frozen=True, slots=True)
class ClassMove:
    """Mouvement d'une classe de hauteur source vers une classe cible."""

    source: int
    target: int
    semitones: int

    @property
    def direction(self) -> str:
        return "up" if self.semitones > 0 else "down" if self.semitones < 0 else "stay"

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "target": self.target,
            "semitones": self.semitones,
            "direction": self.direction,
        }


@dataclass(frozen=True, slots=True)
class MotionReport:
    """Conduite par classes : tons communs et mouvements appariés."""

    common: tuple[int, ...]
    moves: tuple[ClassMove, ...]

    @property
    def parsimonious(self) -> bool:
        """Tout mouvement est au plus un demi-ton (mouvement parsimonieux)."""
        return all(abs(m.semitones) <= 1 for m in self.moves)

    @property
    def max_semitones(self) -> int:
        return max((abs(m.semitones) for m in self.moves), default=0)

    def to_dict(self) -> dict[str, object]:
        return {
            "common": list(self.common),
            "moves": [m.to_dict() for m in self.moves],
            "parsimonious": self.parsimonious,
            "max_semitones": self.max_semitones,
        }


def class_motion(source: Iterable[int], target: Iterable[int]) -> MotionReport:
    """Appariement deterministic source -> cible a distance totale minimale.

    Les classes communes se conservent ; les classes restantes sont appariees
    par permutation (ensembles de taille tres petite), tie-break lexicographique.
    Si les tailles different, l'appariement est fait par ordre trie (borne).
    """
    src = frozenset(pc(p) for p in source)
    tgt = frozenset(pc(p) for p in target)
    common = tuple(sorted(src & tgt))
    rem_s = sorted(src - tgt)
    rem_t = sorted(tgt - src)
    if not rem_s or not rem_t or len(rem_s) != len(rem_t):
        moves = tuple(
            ClassMove(s, t, _signed_semitones(s, t)) for s, t in zip(rem_s, rem_t, strict=False)
        )
        return MotionReport(common=common, moves=moves)
    best_key: tuple[object, ...] | None = None
    best: tuple[ClassMove, ...] | None = None
    for perm in permutations(rem_t):
        moves = tuple(
            sorted(
                (
                    ClassMove(s, t, _signed_semitones(s, t))
                    for s, t in zip(rem_s, perm, strict=True)
                ),
                key=lambda m: m.source,
            )
        )
        key: tuple[object, ...] = (
            sum(abs(m.semitones) for m in moves),
            tuple((m.source, m.target) for m in moves),
        )
        if best_key is None or key < best_key:
            best_key = key
            best = moves
    assert best is not None
    return MotionReport(common=common, moves=best)


# --------------------------------------------------------------------------- #
# Destinations : deux triades parsimonieuses + deux cibles de V augmente
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Destination:
    """Candidat de destination d'une lecture de triade augmentee."""

    kind: DestinationKind
    source_root: int
    target_root: int
    target_mode: TargetMode
    target_pcs: tuple[int, ...]
    motion: MotionReport
    altered: ClassMove

    @property
    def altered_semitones(self) -> int:
        """Mouvement de la quinte augmentee ecrite (r+8) : -1, 0 ou +1."""
        return self.altered.semitones

    @property
    def common(self) -> tuple[int, ...]:
        return self.motion.common

    @property
    def removed(self) -> tuple[int, ...]:
        source = set(augmented_collection(self.source_root))
        return tuple(sorted(source - set(self.target_pcs)))

    @property
    def added(self) -> tuple[int, ...]:
        source = set(augmented_collection(self.source_root))
        return tuple(sorted(set(self.target_pcs) - source))

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind.value,
            "source_root": self.source_root,
            "target_root": self.target_root,
            "target_mode": self.target_mode.value,
            "target_pcs": list(self.target_pcs),
            "common": list(self.common),
            "removed": list(self.removed),
            "added": list(self.added),
            "altered": self.altered.to_dict(),
            "motion": self.motion.to_dict(),
        }


def _target_pcs(root: int, mode: TargetMode) -> frozenset[int]:
    r = pc(root)
    third = 4 if mode is TargetMode.MAJOR else 3
    return frozenset({r, (r + third) % 12, (r + 7) % 12})


def destination_options(root: int) -> tuple[Destination, ...]:
    """Les quatre destinations d'une lecture de fondamentale.

    Contrat repris de ``harmonic_geometry.py`` (historique) : deux triades
    parsimonieuses (`augmented_fifth_down` majeure sur la fondamentale,
    `augmented_fifth_up` mineure sur ``r+9``) et deux cibles de V augmente
    par fondamentale (`augmented_dominant_target` majeure et mineure sur
    ``r+5``).
    """
    r = pc(root)
    source = frozenset(augmented_collection(r))
    specs: tuple[tuple[DestinationKind, int, TargetMode], ...] = (
        (DestinationKind.AUGMENTED_FIFTH_DOWN, r, TargetMode.MAJOR),
        (DestinationKind.AUGMENTED_FIFTH_UP, (r + 9) % 12, TargetMode.MINOR),
        (DestinationKind.AUGMENTED_DOMINANT_TARGET, (r + 5) % 12, TargetMode.MAJOR),
        (DestinationKind.AUGMENTED_DOMINANT_TARGET, (r + 5) % 12, TargetMode.MINOR),
    )
    out: list[Destination] = []
    for kind, target_root, mode in specs:
        target = _target_pcs(target_root, mode)
        motion = class_motion(source, target)
        altered_pc = (r + 8) % 12
        move = next((m for m in motion.moves if m.source == altered_pc), None)
        altered = move if move is not None else ClassMove(altered_pc, altered_pc, 0)
        out.append(
            Destination(
                kind=kind,
                source_root=r,
                target_root=target_root,
                target_mode=mode,
                target_pcs=tuple(sorted(target)),
                motion=motion,
                altered=altered,
            )
        )
    return tuple(out)


# --------------------------------------------------------------------------- #
# Graphie ecrite : hypotheses de spelling et confrontation
# --------------------------------------------------------------------------- #


def _wrap(raw: int) -> int:
    value = raw % 12
    if value > 6:
        value -= 12
    return value


def parse_note(text: str) -> tuple[str, int]:
    """`'G#'` -> `('G', 8)` ; `'B##'`, `'Ab'`, `'Cb'` admis."""
    raw = text.strip().replace("♯", "#").replace("♭", "b")
    if not raw:
        raise ValueError("note vide")
    letter = raw[0].upper()
    if letter not in LETTERS:
        raise ValueError(f"lettre invalide: {text!r}")
    alter = 0
    for symbol in raw[1:]:
        if symbol == "#":
            alter += 1
        elif symbol == "b":
            alter -= 1
        elif symbol == "x":
            alter += 2
        else:
            raise ValueError(f"alteration invalide: {text!r}")
    return letter, pc(LETTER_PC[letter] + alter)


@dataclass(frozen=True, slots=True)
class SpellingHypothesis:
    """Lecture d'une graphie ecrite (empilement de tierces ou sixte baissee)."""

    root_note: str
    root_pc: int
    letter_root: str
    pattern: str  # "tertian_thirds" | "lowered_sixth"
    altered_note: str
    alteration: int
    tendency: str  # "up" | "down"
    endorsed_root_pc: int

    def to_dict(self) -> dict[str, object]:
        return {
            "root_note": self.root_note,
            "root_pc": self.root_pc,
            "letter_root": self.letter_root,
            "pattern": self.pattern,
            "altered_note": self.altered_note,
            "alteration": self.alteration,
            "tendency": self.tendency,
            "endorsed_root_pc": self.endorsed_root_pc,
        }


@dataclass(frozen=True, slots=True)
class SpellingAssessment:
    """Graphies possibles d'une triade augmentee observee."""

    notes: tuple[str, ...]
    collection: tuple[int, ...]
    hypotheses: tuple[SpellingHypothesis, ...]

    @property
    def endorsed_roots(self) -> tuple[int, ...]:
        return tuple(sorted({h.endorsed_root_pc for h in self.hypotheses}))

    def to_dict(self) -> dict[str, object]:
        return {
            "notes": list(self.notes),
            "collection": list(self.collection),
            "hypotheses": [h.to_dict() for h in self.hypotheses],
            "endorsed_roots": list(self.endorsed_roots),
        }


def assess_spelling(notes: Sequence[str]) -> SpellingAssessment:
    """Hypothèses de graphie pour une triade augmentée écrite.

    Deux patrons positionnels (notes en ordre croissant, la plus grave
    porte la racine) : **empilement de tierces** (ex. `C-E-G#`, la quinte
    est haussée -> tendance vers le haut) ou **sixte abaissée** (ex.
    `C-E-Ab`, la sixte est bémolisée -> tendance vers le bas). La même
    collection écrite autrement endosse une autre racine et une autre
    tendance (`Ab-C-E` -> racine la♭, tendance vers le haut) : les deux
    graphies sont exposées telles quelles, jamais arbitrées. Un empilement
    hors ordre écrit n'ado aucune hypothèse (liste vide), sans fabriquer
    de lecture.
    """
    if len(notes) != 3:
        raise ValueError(f"triade attendue, {len(notes)} notes fournies")
    parsed = [parse_note(n) for n in notes]
    collection = tuple(sorted(p for _, p in parsed))
    roots = reading_roots(collection)
    if not roots:
        raise ValueError(f"collection non augmentee: {collection}")
    letters = [LETTERS.index(letter) for letter, _ in parsed]
    hypotheses: list[SpellingHypothesis] = []
    # patron positionnel : la note ecrite la plus grave porte la racine,
    # puis tierce (L+2), puis quinte haussée (L+4) ou sixte (L+5).
    root_l = letters[0]
    if letters[1] == (root_l + 2) % 7:
        if letters[2] == (root_l + 4) % 7:
            expected = (parsed[0][1] + 7) % 12
            alter = _wrap(parsed[2][1] - expected)
            if alter != 0:
                hypotheses.append(
                    SpellingHypothesis(
                        root_note=notes[0],
                        root_pc=parsed[0][1],
                        letter_root=parsed[0][0],
                        pattern="tertian_thirds",
                        altered_note=notes[2],
                        alteration=alter,
                        tendency="up" if alter > 0 else "down",
                        endorsed_root_pc=parsed[0][1],
                    )
                )
        elif letters[2] == (root_l + 5) % 7:
            expected = (parsed[0][1] + 9) % 12
            alter = _wrap(parsed[2][1] - expected)
            if alter != 0:
                hypotheses.append(
                    SpellingHypothesis(
                        root_note=notes[0],
                        root_pc=parsed[0][1],
                        letter_root=parsed[0][0],
                        pattern="lowered_sixth",
                        altered_note=notes[2],
                        alteration=alter,
                        tendency="down" if alter < 0 else "up",
                        endorsed_root_pc=parsed[0][1],
                    )
                )
    return SpellingAssessment(
        notes=tuple(notes),
        collection=collection,
        hypotheses=tuple(hypotheses),
    )


def confront_destination(destination: Destination, hypothesis: SpellingHypothesis) -> Concordance:
    """Confronte la tendance de la graphie au mouvement de la quinte ecrite.

    Quinte haussée (`up`) concorde avec un mouvement vers le haut et
    contredit un mouvement vers le bas ; un ton commun (respellé) reste
    indéterminé. L'endossement de la racine par la graphie est signalé
    séparément, jamais fusionné avec la concordance de mouvement.
    """
    tendency = hypothesis.tendency
    altered = destination.altered_semitones
    if altered == 0:
        return Concordance.UNDETERMINED
    direction = "up" if altered > 0 else "down"
    if direction == tendency:
        return Concordance.CONCORDANT
    return Concordance.DISCORDANT


# --------------------------------------------------------------------------- #
# Analyse de sequence : resolutions directes et arrivees differes
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Arrival:
    """Destination observee dans la suite (immediate ou differsee)."""

    destination: Destination
    basis: ArrivalBasis
    offset: int
    observed: tuple[int, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "destination": self.destination.to_dict(),
            "basis": self.basis.value,
            "offset": self.offset,
            "observed": list(self.observed),
        }


@dataclass(frozen=True, slots=True)
class ReadingAnalysis:
    """Une lecture de fondamentale et ses arrivees observees."""

    root: int
    destinations: tuple[Destination, ...]
    direct: tuple[Arrival, ...]
    later: tuple[Arrival, ...]

    @property
    def observed(self) -> bool:
        return bool(self.direct or self.later)

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "destinations": [d.to_dict() for d in self.destinations],
            "direct_arrivals": [a.to_dict() for a in self.direct],
            "later_arrivals": [a.to_dict() for a in self.later],
            "observed": self.observed,
        }


@dataclass(frozen=True, slots=True)
class SharedDestination:
    """Cible proposee par plusieurs lectures (coincidence structurelle)."""

    target_root: int
    target_mode: TargetMode
    source_roots: tuple[int, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "target_root": self.target_root,
            "target_mode": self.target_mode.value,
            "source_roots": list(self.source_roots),
        }


@dataclass(frozen=True, slots=True)
class AugmentedWindow:
    """Fenetre : un groupe de collections augmentees successives."""

    index: int
    collection: tuple[int, ...]
    readings: tuple[ReadingAnalysis, ...]
    shared_destinations: tuple[SharedDestination, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "collection": list(self.collection),
            "readings": [r.to_dict() for r in self.readings],
            "shared_destinations": [s.to_dict() for s in self.shared_destinations],
        }


def _group(collections: Sequence[Iterable[int]]) -> list[tuple[int, ...]]:
    groups: list[tuple[int, ...]] = []
    for item in collections:
        normalized = tuple(sorted({pc(p) for p in item}))
        if not normalized:
            continue
        if not groups or groups[-1] != normalized:
            groups.append(normalized)
        # collections identiques consecutives = une seule observation
    return groups


def shared_destinations(roots: Sequence[int]) -> tuple[SharedDestination, ...]:
    """Cibles portees par deux lectures ou plus (coincidences pivot)."""
    owners: dict[tuple[int, TargetMode], list[int]] = {}
    for root in roots:
        for dest in destination_options(root):
            key = (dest.target_root, dest.target_mode)
            owners.setdefault(key, []).append(root)
    out = [
        SharedDestination(
            target_root=target_root,
            target_mode=mode,
            source_roots=tuple(sorted(set(roots_for))),
        )
        for (target_root, mode), roots_for in sorted(
            owners.items(), key=lambda kv: (kv[0][0], kv[0][1].value)
        )
        if len(set(roots_for)) >= 2
    ]
    return tuple(out)


def _arrivals(
    roots: Sequence[int],
    following: tuple[int, ...] | None,
    later: tuple[int, ...] | None,
) -> dict[int, tuple[tuple[Arrival, ...], tuple[Arrival, ...]]]:
    obs_following = triad_readings(following) if following else ()
    obs_later = triad_readings(later) if later else ()
    result: dict[int, tuple[tuple[Arrival, ...], tuple[Arrival, ...]]] = {}
    for root in roots:
        direct: list[Arrival] = []
        delayed: list[Arrival] = []
        for dest in destination_options(root):
            key = (dest.target_root, dest.target_mode)
            if following and key in obs_following:
                direct.append(
                    Arrival(
                        destination=dest,
                        basis=ArrivalBasis.DIRECT,
                        offset=1,
                        observed=following,
                    )
                )
            if later and key in obs_later:
                delayed.append(
                    Arrival(
                        destination=dest,
                        basis=ArrivalBasis.LATER,
                        offset=2,
                        observed=later,
                    )
                )
        result[root] = (tuple(direct), tuple(delayed))
    return result


def analyze_sequence(collections: Sequence[Iterable[int]]) -> tuple[AugmentedWindow, ...]:
    """Fenêtres augmentées d'une suite de collections actives.

    Regroupe les collections identiques successives, puis pour chaque
    groupe augmenté : arrivée directe sur le successeur immédiat (offset 1,
    uniquement s'il lit comme triade majeure/mineure) et arrivée différée
    sur le suivant (offset 2). Une suite de deux collections identiques
    n'est pas une résolution ; une destination après une autre collection
    n'est jamais une résolution directe.
    """
    groups = _group(collections)
    windows: list[AugmentedWindow] = []
    for i, group in enumerate(groups):
        roots = reading_roots(group)
        if not roots:
            continue
        following = groups[i + 1] if i + 1 < len(groups) else None
        later = groups[i + 2] if i + 2 < len(groups) else None
        arrivals = _arrivals(roots, following, later)
        readings = tuple(
            ReadingAnalysis(
                root=root,
                destinations=destination_options(root),
                direct=arrivals[root][0],
                later=arrivals[root][1],
            )
            for root in roots
        )
        windows.append(
            AugmentedWindow(
                index=i,
                collection=group,
                readings=readings,
                shared_destinations=shared_destinations(roots),
            )
        )
    return tuple(windows)


# --------------------------------------------------------------------------- #
# Rapport integre (sens analyse + confrontation graphie/voix)
# --------------------------------------------------------------------------- #


def analyze_window(
    collections: Sequence[Iterable[int]],
    *,
    spelling: Sequence[str] | None = None,
) -> dict[str, object]:
    """Rapport sérialisable : lectures, arrivées, contraste, graphie.

    Quand ``spelling`` est fourni, chaque destination reçoit une
    confrontation par hypothèse de graphie : concordance du mouvement de la
    quinte écrite et endossement de la racine, affichés séparément.
    """
    windows = analyze_sequence(collections)
    assessment = assess_spelling(spelling) if spelling is not None else None
    window_dicts: list[dict[str, object]] = []
    for window in windows:
        reading_dicts: list[dict[str, object]] = []
        for reading in window.readings:
            entry = reading.to_dict()
            if assessment is not None:
                endorsed = reading.root in assessment.endorsed_roots
                confrontations = []
                for dest in reading.destinations:
                    per_hyp = [
                        {
                            "hypothesis": hyp.to_dict(),
                            "reading_endorsed": hyp.endorsed_root_pc == reading.root,
                            "mouvement_concordance": confront_destination(dest, hyp).value,
                        }
                        for hyp in assessment.hypotheses
                    ]
                    confrontations.append(
                        {
                            "kind": dest.kind.value,
                            "target_root": dest.target_root,
                            "target_mode": dest.target_mode.value,
                            "altered_semitones": dest.altered_semitones,
                            "hypotheses": per_hyp,
                        }
                    )
                entry["spelling_endorsed"] = endorsed
                entry["spelling_confrontation"] = confrontations
            reading_dicts.append(entry)
        window_dicts.append(
            {
                "index": window.index,
                "collection": list(window.collection),
                "readings": reading_dicts,
                "shared_destinations": [s.to_dict() for s in window.shared_destinations],
            }
        )
    return {
        "windows": window_dicts,
        "spelling": assessment.to_dict() if assessment is not None else None,
        "window_count": len(window_dicts),
    }


# --------------------------------------------------------------------------- #
# Exemple executable : fenetre MUTH-251 (witness historique H11)
# --------------------------------------------------------------------------- #

#: MUTH-251 : {C,E,G#} sans successeur triadique immediat, B°7, puis C majeur
#: (destination de la lecture C differee — le cas historique H11).
MUTH251_WINDOW: tuple[tuple[int, ...], ...] = (
    (0, 4, 8),
    (11, 2, 5, 8),
    (0, 4, 7),
)

#: Suite ou la destination directe est observée (contre-fenêtre synthétique).
DIRECT_WINDOW: tuple[tuple[int, ...], ...] = (
    (0, 4, 8),
    (0, 4, 7),
)


def example_report() -> dict[str, object]:
    """Rapport de démonstration : fenêtre MUTH-251 + résolution directe."""
    return {
        "muth251_delayed": analyze_window(MUTH251_WINDOW, spelling=("C", "E", "G#")),
        "direct_arrival": analyze_window(DIRECT_WINDOW),
        "readings": [
            {
                "root": root,
                "destinations": [d.to_dict() for d in destination_options(root)],
            }
            for root in reading_roots((0, 4, 8))
        ],
    }


def main() -> None:
    print(json.dumps(example_report(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
