"""Lecture unifiee d'une sonorite — chantier 01 (H01).

Unifie les renversements, les basses independantes et les notes etrangeres
dans un seul objet `Lecture` :

- fondamentale + qualite (candidats exposes, ambiguite declaree) ;
- renversement derive de la basse **enregistree** ;
- incompletude (coquille, sans fondamentale, quinte absente) ;
- **notes etrangeres** : notes observees non couvertes par le gabarit,
  candidates explicites — jamais absorbees silencieusement ;
- **basse independante** : basse hors noyau, signalee sans fabriquer de figure.

`lire_arpege` agrege des attaques non simultanees (arpège, texture
eparpillee) en sonorites virtuelles selon un ecart maximal, puis lit chaque
sonorite avec le meme noyau.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .fundamental import Fundamental, fundamental_candidates
from .incomplete import Completeness, completeness_from_fundamental
from .inversion import Inversion, inversion_state
from .models import Attack, Sonority
from .qualities import SPECS, Quality


@dataclass(frozen=True, slots=True)
class Lecture:
    """Lecture complete d'une sonorite pour un candidat donne."""

    sonority: Sonority
    fundamental: Fundamental
    inversion: Inversion
    completeness: Completeness
    foreign_bass: bool
    foreign_notes: tuple[int, ...]
    non_chord_tones: tuple[int, ...]

    @property
    def root(self) -> int:
        return self.fundamental.root

    @property
    def quality(self) -> Quality:
        return self.fundamental.quality

    @property
    def bass_pc(self) -> int:
        return self.inversion.bass_pc

    @property
    def figure(self) -> str:
        return self.inversion.figure

    @property
    def rootless(self) -> bool:
        return self.fundamental.is_rootless

    @property
    def incomplete(self) -> bool:
        return self.fundamental.is_incomplete

    def to_dict(self) -> dict[str, object]:
        return {
            "sonority": self.sonority.to_dict(),
            "fundamental": self.fundamental.to_dict(),
            "inversion": self.inversion.to_dict(),
            "completeness": self.completeness.to_dict(),
            "foreign_bass": self.foreign_bass,
            "foreign_notes": list(self.foreign_notes),
            "non_chord_tones": list(self.non_chord_tones),
        }


def _non_chord_tones(sonority: Sonority, fundamental: Fundamental) -> tuple[int, ...]:
    """Touches observees dont la classe n'est pas dans le gabarit de la lecture.

    Ce sont des **candidates** a la note etrangere : le module ne tranche pas
    entre note d'accord eteinte, extension stylistiquement admise, ou note
    etrangere reelle.
    """
    allowed = {(fundamental.root + i) % 12 for i in SPECS[fundamental.quality].all_intervals}
    return tuple(sorted({key for key in sonority.keys if key % 12 not in allowed}))


def lire(
    source: Sonority | object,
    *,
    root: int | None = None,
    quality: Quality | None = None,
    bass_pc: int | None = None,
) -> Lecture:
    """Lecture unifiee d'une sonorite (meilleur candidat, ou candidat impose)."""
    if isinstance(source, Sonority):
        sonority = source
    else:
        sonority = Sonority.from_keys(int(v) for v in source)  # type: ignore[union-attr]

    bass = sonority.bass_pc if bass_pc is None else bass_pc

    if root is not None and quality is not None:
        fundamental = next(
            (
                f
                for f in fundamental_candidates(sonority, bass_pc=bass, limit=64)
                if f.root == root % 12 and f.quality is quality
            ),
            None,
        )
        if fundamental is None:
            # lecture imposee hors candidats : construire le constat directement
            from .incomplete import analyze_completeness

            completeness = analyze_completeness(sonority, root, quality)
            fundamental = Fundamental(
                root=root % 12,
                quality=quality,
                score=0.0,
                root_present=completeness.root_present,
                missing_core=completeness.missing_core,
                missing_shell=completeness.missing_shell,
                extras=completeness.extras,
                shell_complete=not completeness.missing_shell,
                core_complete=not completeness.missing_core,
                observed=sonority.pitch_classes,
            )
    else:
        candidates = fundamental_candidates(sonority, bass_pc=bass, limit=1)
        fundamental = candidates[0]

    inversion = inversion_state(fundamental.root, fundamental.quality, bass)
    completeness = completeness_from_fundamental(fundamental)
    return Lecture(
        sonority=sonority,
        fundamental=fundamental,
        inversion=inversion,
        completeness=completeness,
        foreign_bass=inversion.independent_bass,
        foreign_notes=_non_chord_tones(sonority, fundamental),
        non_chord_tones=_non_chord_tones(sonority, fundamental),
    )


def lire_avec_alternatives(
    source: Sonority | object,
    *,
    bass_pc: int | None = None,
    limit: int = 6,
) -> tuple[Lecture, ...]:
    """Meilleure lecture + alternatives (candidats, y compris ex aequo)."""
    if isinstance(source, Sonority):
        sonority = source
    else:
        sonority = Sonority.from_keys(int(v) for v in source)  # type: ignore[union-attr]
    bass = sonority.bass_pc if bass_pc is None else bass_pc
    fundamentals = fundamental_candidates(sonority, bass_pc=bass, limit=limit)
    lectures = []
    for fundamental in fundamentals:
        inversion = inversion_state(fundamental.root, fundamental.quality, bass)
        completeness = completeness_from_fundamental(fundamental)
        lectures.append(
            Lecture(
                sonority=sonority,
                fundamental=fundamental,
                inversion=inversion,
                completeness=completeness,
                foreign_bass=inversion.independent_bass,
                foreign_notes=_non_chord_tones(sonority, fundamental),
                non_chord_tones=_non_chord_tones(sonority, fundamental),
            )
        )
    return tuple(lectures)


# --------------------------------------------------------------------------- #
# Arpèges : agregation d'attaques non simultanees
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ArpeggioGroup:
    """Groupe d'attaques agregrees en sonorite virtuelle."""

    sonority: Sonority
    attacks: tuple[Attack, ...]
    gap_before: int

    def to_dict(self) -> dict[str, object]:
        return {
            "sonority": self.sonority.to_dict(),
            "attack_count": len(self.attacks),
            "onset": self.sonority.onset,
            "span": self.sonority.span,
            "gap_before": self.gap_before,
        }


def group_arpeggio(attacks: Sequence[Attack], *, max_gap: int = 0) -> tuple[ArpeggioGroup, ...]:
    """Groupe des attaques en sonorites virtuelles.

    Deux attaques consecutives (par debut croissant) partagent un groupe si
    l'ecart entre la fin de la precedente et le debut de la suivante est
    `<= max_gap`. `max_gap=0` n'agrege que les attaques qui se recouvrent ou
    se touchent ; un ecart positif autorise la lecture d'un arpège.
    """
    if max_gap < 0:
        raise ValueError(f"max_gap doit etre >= 0: {max_gap}")
    if not attacks:
        return ()
    ordered = sorted(attacks, key=lambda a: (a.onset, a.key))
    groups: list[list[Attack]] = [[ordered[0]]]
    gaps: list[int] = [0]
    for attack in ordered[1:]:
        previous = groups[-1][-1]
        # l'ecart est mesure par rapport a la fin maximale du groupe
        group_end = max(a.offset for a in groups[-1])
        gap = attack.onset - group_end
        if gap <= max_gap:
            groups[-1].append(attack)
        else:
            groups.append([attack])
            gaps.append(gap)
    return tuple(
        ArpeggioGroup(
            sonority=Sonority.from_attacks(group),
            attacks=tuple(group),
            gap_before=gap,
        )
        for group, gap in zip(groups, gaps)
    )


def lire_arpege(
    attacks: Sequence[Attack],
    *,
    max_gap: int = 0,
    limit: int = 1,
) -> tuple[tuple[Lecture, ...], ...]:
    """Lit chaque groupe d'arpège avec le meme noyau de lecture.

    Retourne pour chaque groupe un tuple de lectures (une seule par defaut,
    `limit` permet de garder les alternatives).
    """
    groups = group_arpeggio(attacks, max_gap=max_gap)
    return tuple(lire_avec_alternatives(group.sonority, limit=limit) for group in groups)
