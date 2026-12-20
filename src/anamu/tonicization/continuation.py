"""Continuations après tonicisation : appui, retour, clôture — H05.

Le cœur du sujet : **un appui n'est pas une clôture**. Après chaque arrivée
confirmée sur une cible locale, on observe seulement ce qui est observable
dans la suite chiffrée :

- ``retour_reference`` : un accord enraciné sur la tonique de référence
  est observé après l'arrivée (retour, à ne pas confondre avec la
  tonicisation elle-même) ;
- ``appuis_repetes`` : deux arrivées sur la même cible, sans retour ;
- ``installation_candidat`` : trois arrivées ou plus sur la même cible —
  **jamais** « modulation » : l'installation reste une candidature ;
- ``cloture_candidat_finale`` : une arrivée unique qui clôt la suite (lecture
  de surface, jamais une clôture établie) ;
- ``appui_isole`` : un appui, rien de plus.

La clôture est ``cloture_non_etablie`` par défaut et ne devient
``cloture_candidat_finale`` que sur l'unique critère déclaré ci-dessus. Le
rapport sérialisable expose les décomptes bruts (arrivées, retour, arrêt sur
la cible) pour que la lecture reste examinable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .episodes import EpisodeStatus, TonicizationEpisode, detect_episodes
from .pitch import Key, parse_pitch
from .roman import Roman, parse_roman
from .secondary import root_pitch

__all__ = [
    "Continuation",
    "ContinuationReading",
    "TonicizationReport",
    "analyze_tonicizations",
]


class Continuation(str, Enum):
    """Lecture de continuation d'un épisode (conventions déclarées)."""

    SANS_ARRIVEE = "sans_arrivee"
    RETOUR_REFERENCE = "retour_reference"
    APPUI_ISOLE = "appui_isole"
    APPUIS_REPETES = "appuis_repetes"
    INSTALLATION_CANDIDATE = "installation_candidat"
    CLOTURE_CANDIDAT_FINALE = "cloture_candidat_finale"

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


def _as_roman(entry: Roman | str) -> Roman:
    return entry if isinstance(entry, Roman) else parse_roman(entry)


@dataclass(frozen=True, slots=True)
class ContinuationReading:
    """Lecture de continuation d'un seul épisode."""

    episode: TonicizationEpisode
    kind: Continuation
    arrivals_on_target: int  # arrivées observées sur la cible (épisode compris)
    return_observed: bool
    ends_on_target: bool
    closure_status: str  # "cloture_candidat_finale" | "cloture_non_etablie"

    @property
    def closure_established(self) -> bool:
        """Jamais True hors du candidat de surface déclaré."""
        return self.kind is Continuation.CLOTURE_CANDIDAT_FINALE

    @property
    def is_appui(self) -> bool:
        """Toute arrivée confirmée est un appui — pas une clôture par ce fait."""
        return self.episode.arrival_index is not None

    def as_dict(self) -> dict[str, object]:
        return {
            "episode": self.episode.as_dict(),
            "kind": self.kind.value,
            "arrivals_on_target": self.arrivals_on_target,
            "return_observed": self.return_observed,
            "ends_on_target": self.ends_on_target,
            "closure_status": self.closure_status,
            "is_appui": self.is_appui,
        }


def _later_arrivals_same_target(
    key: Key, episodes: tuple[TonicizationEpisode, ...], base: TonicizationEpisode
) -> int:
    """Compte les arrivées confirmées ultérieures sur la même fondamentale cible."""
    if base.arrival_index is None:
        return 0
    target_pc = base.applied.target_root().pc
    count = 1
    for other in episodes:
        if other is base or other.arrival_index is None:
            continue
        if other.arrival_index <= base.arrival_index:
            continue
        if other.applied.target_root().pc == target_pc:
            count += 1
    return count


def _return_observed(key: Key, romans: list[Roman], arrival_index: int) -> bool:
    """Un accord enraciné sur la tonique de référence est observé après l'arrivée."""
    tonic_pc = key.tonic_pc
    for j in range(arrival_index + 1, len(romans)):
        if root_pitch(key, romans[j]).pc == tonic_pc:
            return True
    return False


def analyze_tonicizations(
    key: Key, sequence: list[Roman | str]
) -> "TonicizationReport":
    """Analyse complète : épisodes + continuations + rapport sérialisable."""
    romans = [_as_roman(e) for e in sequence]
    episodes = detect_episodes(key, sequence)
    readings: list[ContinuationReading] = []
    for ep in episodes:
        if ep.arrival_index is None:
            readings.append(
                ContinuationReading(
                    episode=ep,
                    kind=Continuation.SANS_ARRIVEE,
                    arrivals_on_target=0,
                    return_observed=False,
                    ends_on_target=False,
                    closure_status="cloture_non_etablie",
                )
            )
            continue
        arrivals = _later_arrivals_same_target(key, episodes, ep)
        ret = _return_observed(key, romans, ep.arrival_index)
        ends = ep.arrival_index == len(romans) - 1
        # Priorité déclarée : retour > répétition (2 / 3+) > finale > isolé.
        if ret:
            kind = Continuation.RETOUR_REFERENCE
        elif arrivals >= 3:
            kind = Continuation.INSTALLATION_CANDIDATE
        elif arrivals >= 2:
            kind = Continuation.APPUIS_REPETES
        elif ends:
            kind = Continuation.CLOTURE_CANDIDAT_FINALE
        else:
            kind = Continuation.APPUI_ISOLE
        closure = (
            "cloture_candidat_finale"
            if kind is Continuation.CLOTURE_CANDIDAT_FINALE
            else "cloture_non_etablie"
        )
        readings.append(
            ContinuationReading(
                episode=ep,
                kind=kind,
                arrivals_on_target=arrivals,
                return_observed=ret,
                ends_on_target=ends,
                closure_status=closure,
            )
        )
    return TonicizationReport(key=key, sequence=tuple(romans), readings=tuple(readings))


@dataclass(frozen=True, slots=True)
class TonicizationReport:
    """Rapport d'une suite : lectures + décomptes bruts examinables."""

    key: Key
    sequence: tuple[Roman, ...]
    readings: tuple[ContinuationReading, ...] = field(default_factory=tuple)

    @property
    def episodes(self) -> tuple[TonicizationEpisode, ...]:
        return tuple(r.episode for r in self.readings)

    def kinds(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for r in self.readings:
            counts[r.kind.value] = counts.get(r.kind.value, 0) + 1
        return counts

    @property
    def appuis(self) -> int:
        """Nombre d'arrivées observées (appuis) — distinct des clôtures."""
        return sum(1 for r in self.readings if r.is_appui)

    @property
    def closures_established(self) -> int:
        """Clôtures établies : toujours 0 — aucune observation n'en établit une.

        Seul un ``cloture_candidat_finale`` est exposé, distinctement signalé.
        """
        return 0

    @property
    def closure_candidates_finale(self) -> int:
        return sum(1 for r in self.readings if r.kind is Continuation.CLOTURE_CANDIDAT_FINALE)

    def summary(self) -> dict[str, object]:
        return {
            "key": self.key.name,
            "chords": len(self.sequence),
            "episodes": len(self.readings),
            "appuis": self.appuis,
            "kinds": self.kinds(),
            "closure_candidates_finale": self.closure_candidates_finale,
            "closures_established": self.closures_established,
            "note": "un appui n'est pas une clôture ; aucune modulation n'est certifiée",
        }

    def lines(self) -> tuple[str, ...]:
        out: list[str] = []
        for r in self.readings:
            ep = r.episode
            out.append(
                f"[{ep.index}] {ep.applied.label()} -> {ep.target_label} : {r.kind.value} "
                f"(arrivées={r.arrivals_on_target}, retour={r.return_observed}, "
                f"clôture={r.closure_status})"
            )
        return tuple(out)

    def as_dict(self) -> dict[str, object]:
        return {
            "summary": self.summary(),
            "readings": [r.as_dict() for r in self.readings],
        }