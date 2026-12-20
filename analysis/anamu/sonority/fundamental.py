"""Determination des fondamentales — chantier 01 (H01).

Etant donne le contenu en classes de hauteur d'une sonorite, propose les
**candidats fondamentale + qualite** avec leurs preuves et leurs manques.
Aucun candidat n'est promu silencieusement : l'ambiguite est exposee.

Cas explicitement vises par la suite prioritaire du sujet H01 :

- accords complets dans toutes les positions ;
- **accords sans fondamentale** (la fondamentale est declaree absente, pas
  fabriquee) ;
- **coquilles** (fondamentale + tierce [+ septieme], quinte absente) ;
- symetries (diminuée, augmentée) : plusieurs fondamentales equiprobables.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Sonority, pc
from .qualities import ALL_QUALITIES, Quality, SPECS, chord_pcs, spec


@dataclass(frozen=True, slots=True)
class Fundamental:
    """Un candidat fondamentale pour une sonorite observee.

    `root` est une classe de hauteur (0..11). Les intervalles sont relatifs
    a cette fondamentale : `missing` = membres du noyau absents de la
    sonorite, `extras` = notes observees non couvertes par le gabarit.
    """

    root: int
    quality: Quality
    score: float
    root_present: bool
    missing_core: tuple[int, ...]
    missing_shell: tuple[int, ...]
    extras: tuple[int, ...]
    shell_complete: bool
    core_complete: bool
    observed: tuple[int, ...]

    @property
    def is_rootless(self) -> bool:
        """Vrai si la fondamentale n'est pas dans la sonorite (accord sans fondamentale)."""
        return not self.root_present

    @property
    def is_incomplete(self) -> bool:
        return bool(self.missing_core)

    @property
    def is_shell(self) -> bool:
        """Coquille : coquille complete, quinte (ou membre du noyau) absente."""
        return self.shell_complete and not self.core_complete

    @property
    def exact(self) -> bool:
        """Sonorite exactement egale au noyau complet de la qualite."""
        return self.core_complete and not self.extras

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "score": round(self.score, 4),
            "root_present": self.root_present,
            "missing_core": list(self.missing_core),
            "missing_shell": list(self.missing_shell),
            "extras": list(self.extras),
            "shell_complete": self.shell_complete,
            "core_complete": self.core_complete,
            "rootless": self.is_rootless,
            "incomplete": self.is_incomplete,
            "shell": self.is_shell,
            "exact": self.exact,
        }


def _relative(observed: frozenset[int], root: int) -> frozenset[int]:
    return frozenset((pitch - root) % 12 for pitch in observed)


def _score(
    rel: frozenset[int],
    quality: Quality,
    *,
    root_present: bool,
    bass_is_root: bool,
) -> tuple[float, tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    """Score d'un candidat + (missing_core, missing_shell, extras)."""
    gab = SPECS[quality]
    core = set(gab.core)
    shell = set(gab.shell)
    allowed = set(gab.all_intervals)

    missing_core = tuple(sorted(core - rel))
    missing_shell = tuple(sorted(shell - rel))
    extras = tuple(sorted(rel - allowed))

    covered = len(rel & core)
    # couverture du noyau ; la quinte omise est tolerante (style voicing),
    # une note de coquille autre que la fondamentale est penalisable,
    # la fondamentale absente est un style (accord sans fondamentale) et
    # n'est pas traitee comme une erreur.
    score = float(covered) / max(len(core), 1)
    for interval in missing_core:
        if interval == 0 and not root_present:
            score -= 0.08
        elif interval in (6, 7, 8):
            score -= 0.12
        else:
            score -= 0.2
    for interval in missing_shell:
        if interval == 0 and not root_present:
            score -= 0.08
        else:
            score -= 0.35
    score -= 0.5 * len(extras)
    if root_present:
        score += 0.2
    if bass_is_root:
        score += 0.1
    # preferer les lectures les plus explicites (septieme > triade) a score egal,
    # via un leger bonus de richesse du noyau.
    score += 0.03 * len(core)
    return score, missing_core, missing_shell, extras


def fundamental_candidates(
    source: Sonority | object,
    *,
    bass_pc: int | None = None,
    limit: int = 8,
) -> tuple[Fundamental, ...]:
    """Candidats fondamentale + qualite, tries par score decroissant.

    `source` est une `Sonority` ou un iterable de classes de hauteur / touches
    MIDI (les deux sont acceptes : une touche MIDI est reduite a sa classe).
    `bass_pc` fixe la basse observee ; sinon la basse de la sonorite est prise.
    Les candidats egalement scores sont **tous** conserves jusqu'a `limit` :
    l'ambiguite n'est jamais tranchee ici.
    """
    if isinstance(source, Sonority):
        sonority = source
        observed = frozenset(sonority.pitch_classes)
        bass = sonority.bass_pc if bass_pc is None else pc(bass_pc)
    else:
        values = tuple(int(v) for v in source)  # type: ignore[union-attr]
        if not values:
            raise ValueError("sonorite vide")
        sonority = Sonority.from_keys(values)
        observed = frozenset(sonority.pitch_classes)
        bass = sonority.bass_pc if bass_pc is None else pc(bass_pc)

    if not observed:
        raise ValueError("sonorite vide")

    candidates: list[tuple[float, int, int, Fundamental]] = []
    for root in range(12):
        root_present = root in observed
        rel = _relative(observed, root)
        for quality in ALL_QUALITIES:
            score, missing_core, missing_shell, extras = _score(
                rel,
                quality,
                root_present=root_present,
                bass_is_root=(bass == root),
            )
            gab = SPECS[quality]
            core = set(gab.core)
            shell = set(gab.shell)
            candidates.append(
                (
                    score,
                    -len(core),
                    root,
                    Fundamental(
                        root=root,
                        quality=quality,
                        score=score,
                        root_present=root_present,
                        missing_core=missing_core,
                        missing_shell=missing_shell,
                        extras=extras,
                        shell_complete=shell <= rel,
                        core_complete=core <= rel,
                        observed=tuple(sorted(observed)),
                    ),
                )
            )

    if not candidates:
        raise ValueError("aucun candidat fondamentale")

    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    best = candidates[0][0]
    tied = [item for item in candidates if abs(item[0] - best) < 1e-9]
    # conserver d'abord les ex aequo, puis les suivants (contexte)
    ordered = tied + [item for item in candidates if abs(item[0] - best) >= 1e-9]
    return tuple(item[3] for item in ordered[: max(1, limit)])


def best_fundamental(source: Sonority | object, *, bass_pc: int | None = None) -> Fundamental:
    """Meilleur candidat (le premier de `fundamental_candidates`)."""
    return fundamental_candidates(source, bass_pc=bass_pc, limit=1)[0]


def ambiguity(source: Sonority | object, *, bass_pc: int | None = None) -> tuple[Fundamental, ...]:
    """Tous les candidats ex aequo au meilleur score (lecture ambigue si > 1)."""
    all_cands = fundamental_candidates(source, bass_pc=bass_pc, limit=64)
    best = all_cands[0].score
    return tuple(c for c in all_cands if abs(c.score - best) < 1e-9)


def rootless_candidates(
    source: Sonority | object,
    *,
    bass_pc: int | None = None,
    limit: int = 8,
) -> tuple[Fundamental, ...]:
    """Candidats dont la fondamentale est absente (accords sans fondamentale).

    Verifie explicitement le cas « accords sans fondamentale » de la suite
    prioritaire H01 : la fondamentale est **declaree absente**, jamais
    fabriquee dans la sonorite.
    """
    candidates = fundamental_candidates(source, bass_pc=bass_pc, limit=64)
    rootless = tuple(c for c in candidates if c.is_rootless)
    return rootless[: max(1, limit)] if rootless else ()


def shell_candidates(
    source: Sonority | object,
    *,
    bass_pc: int | None = None,
    limit: int = 8,
) -> tuple[Fundamental, ...]:
    """Candidats en coquille : coquille presente, noyau incomplet (quinte absente...)."""
    candidates = fundamental_candidates(source, bass_pc=bass_pc, limit=64)
    shells = tuple(c for c in candidates if c.is_shell)
    return shells[: max(1, limit)] if shells else ()


def symmetric_readings(source: Sonority | object) -> tuple[Fundamental, ...]:
    """Lectures ou le noyau de la qualite **egale** exactement l'ensemble observe.

    C'est le critere structural d'ambiguite : une septieme diminuee a quatre
    fondamentales possibles, une triade augmentee en a trois. La preference
    de basse n'intervient pas ici — la symetrie est exposee telle quelle.
    """
    if isinstance(source, Sonority):
        observed = frozenset(source.pitch_classes)
    else:
        observed = frozenset(pc(int(v)) for v in source)  # type: ignore[union-attr]
    if not observed:
        raise ValueError("sonorite vide")
    readings: list[Fundamental] = []
    for root in range(12):
        for quality in ALL_QUALITIES:
            if chord_pcs(root, quality) == observed:
                readings.append(
                    Fundamental(
                        root=root,
                        quality=quality,
                        score=1.0,
                        root_present=root in observed,
                        missing_core=(),
                        missing_shell=(),
                        extras=(),
                        shell_complete=True,
                        core_complete=True,
                        observed=tuple(sorted(observed)),
                    )
                )
    return tuple(readings)
