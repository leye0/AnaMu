"""Épisodes de tonicisation dans une suite chiffrée — H05.

L'entrée est une **suite complète** (une pièce entière, lue de gauche à
droite) de chiffres romains relatifs à la référence, plus la tonalité de
référence. Chaque dominante appliquée détectée ouvre un épisode dont on suit
le sort :

- ``confirmed_arrival`` : l'accord suivant porte la fondamentale de la cible ;
- ``chained`` : l'arrivée est elle-même une dominante appliquée (chaîne) ;
- ``evaded`` : l'arrivée manque (mouvement déceptif) — la cible n'est pas
  atteinte, l'épisode le dit ;
- ``interrupted`` : la suite se termine avant toute arrivée.

La preuve chromatique du lot L2 est reprise : un candidat entièrement
diatonique (triade de passage) est exposé via ``include_ambiguous`` mais
**jamais revendiqué** — le contre-cas I–IV lu « V–I de IV ». Seules les
qualités ``maj`` / ``dom7`` / ``dim`` / ``dim7`` sont des candidats ; cible
inférée par la racine (dominante de x = quinte de x, vii° de x = sensible de x)
pour les degrés 2–6 uniquement, sans fabrication.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .pitch import Key, degree_pitch
from .roman import Roman, label_for_degree, parse_roman
from .secondary import (
    Evidence,
    SecondaryDominant,
    _target_is_minor,
    build_applied,
    root_pitch,
)

__all__ = [
    "Candidate",
    "EpisodeStatus",
    "TonicizationEpisode",
    "detect_episodes",
    "find_candidates",
]

#: Qualités acceptées comme dominante appliquée (jamais min/min7/maj7 : ce
#: ne sont pas des dominantes de la pratique common-practice).
_APPLIED_QUALITIES = frozenset({"maj", "dom7", "dim", "dim7"})


class EpisodeStatus(str, Enum):
    """Sort d'un épisode de tonicisation observé dans la suite."""

    CONFIRMED_ARRIVAL = "confirmed_arrival"
    CHAINED = "chained"
    EVADED = "evaded"
    INTERRUPTED = "interrupted"

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


def _as_roman(entry: Roman | str) -> Roman:
    return entry if isinstance(entry, Roman) else parse_roman(entry)


def _target_roman(key: Key, degree: int) -> Roman:
    numeral = label_for_degree(degree, 0, minor=_target_is_minor(key, degree))
    return parse_roman(numeral)


def _infer_target_degree(key: Key, roman: Roman) -> int | None:
    """Cible déduite de la racine : dominante de x (quinte) ou vii° de x (sensible)."""
    root = root_pitch(key, roman)
    for degree in (2, 3, 4, 5, 6):
        target_root = degree_pitch(key, degree)
        if roman.quality in ("maj", "dom7"):
            if root.pc == (target_root.pc + 7) % 12:
                return degree
        else:  # dim / dim7 : racine = sensible du cible
            if root.pc == (target_root.pc - 1) % 12:
                return degree
    return None


def _build_applied(
    key: Key, target_degree: int, *, seventh: bool, diminished: bool, inversion, depth: int
) -> SecondaryDominant:
    return build_applied(
        key,
        target_degree,
        seventh=seventh,
        diminished=diminished,
        inversion=inversion,
        depth=depth,
    )


@dataclass(frozen=True, slots=True)
class Candidate:
    """Dominante candidate à un index de la suite."""

    index: int
    applied: SecondaryDominant
    explicit: bool  # cible déclarée par le libellé (V7/x) vs inférée par la racine
    evidence: Evidence

    @property
    def claimed(self) -> bool:
        return self.evidence is Evidence.CHROMATIC_APPLIED

    def as_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "label": self.applied.label(),
            "target": self.applied.local_target.label(),
            "explicit": self.explicit,
            "evidence": self.evidence.value,
            "claimed": self.claimed,
        }


@dataclass(frozen=True, slots=True)
class TonicizationEpisode:
    """Épisode suivi : candidat + sort observé dans la suite."""

    candidate: Candidate
    status: EpisodeStatus
    arrival_index: int | None = None
    arrival_label: str | None = None
    evaded_to: str | None = None

    @property
    def index(self) -> int:
        return self.candidate.index

    @property
    def applied(self) -> SecondaryDominant:
        return self.candidate.applied

    @property
    def claimed(self) -> bool:
        return self.candidate.claimed

    @property
    def target_label(self) -> str:
        return self.applied.local_target.label()

    def as_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "applied": self.applied.label(),
            "target": self.target_label,
            "status": self.status.value,
            "claimed": self.claimed,
            "evidence": self.candidate.evidence.value,
            "arrival_index": self.arrival_index,
            "arrival_label": self.arrival_label,
            "evaded_to": self.evaded_to,
        }


def find_candidates(
    key: Key, sequence: list[Roman | str], *, include_ambiguous: bool = False
) -> tuple[Candidate, ...]:
    """Dominantes appliquées présentes dans la suite, avec leur preuve."""
    romans = [_as_roman(e) for e in sequence]
    out: list[Candidate] = []
    for index, roman in enumerate(romans):
        seventh = roman.quality in ("dom7", "dim7")
        diminished = roman.quality in ("dim", "dim7")
        if roman.is_secondary:
            if roman.quality not in _APPLIED_QUALITIES:
                continue
            target_degree = roman.local_target.degree
            depth = roman.chain_depth  # « V7/ii » → 1 ; « V7/V/V » → 2
            applied = _build_applied(
                key,
                target_degree,
                seventh=seventh,
                diminished=diminished,
                inversion=roman.inversion,
                depth=depth,
            )
            explicit = True
        else:
            if roman.quality not in _APPLIED_QUALITIES:
                continue
            target_degree = _infer_target_degree(key, roman)
            if target_degree is None:
                continue
            applied = _build_applied(
                key,
                target_degree,
                seventh=seventh,
                diminished=diminished,
                inversion=roman.inversion,
                depth=1,
            )
            explicit = False
        evidence = applied.evidence()
        if evidence is not Evidence.CHROMATIC_APPLIED and not include_ambiguous:
            continue
        out.append(
            Candidate(index=index, applied=applied, explicit=explicit, evidence=evidence)
        )
    return tuple(out)


def detect_episodes(
    key: Key, sequence: list[Roman | str], *, include_ambiguous: bool = False
) -> tuple[TonicizationEpisode, ...]:
    """Suit le sort de chaque candidat de la suite (revendiqué par défaut)."""
    romans = [_as_roman(e) for e in sequence]
    candidates = find_candidates(key, sequence, include_ambiguous=include_ambiguous)
    episodes: list[TonicizationEpisode] = []
    for cand in candidates:
        i = cand.index
        if i + 1 >= len(romans):
            episodes.append(TonicizationEpisode(candidate=cand, status=EpisodeStatus.INTERRUPTED))
            continue
        nxt = romans[i + 1]
        target_pc = cand.applied.target_root().pc
        next_root_pc = root_pitch(key, nxt).pc
        if next_root_pc == target_pc:
            next_is_applied = nxt.quality in _APPLIED_QUALITIES and (
                nxt.is_secondary or _infer_target_degree(key, nxt) is not None
            )
            status = EpisodeStatus.CHAINED if next_is_applied else EpisodeStatus.CONFIRMED_ARRIVAL
            episodes.append(
                TonicizationEpisode(
                    candidate=cand,
                    status=status,
                    arrival_index=i + 1,
                    arrival_label=nxt.label(),
                )
            )
        else:
            episodes.append(
                TonicizationEpisode(
                    candidate=cand,
                    status=EpisodeStatus.EVADED,
                    evaded_to=nxt.label(),
                )
            )
    return tuple(episodes)