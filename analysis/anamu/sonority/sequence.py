"""Analyse de sequences de sonorites — chantier 01 (H01).

Unifie a l'echelle d'une **progression** les renversements, basses
independantes et notes etrangeres : chaque sonorite est lue par le meme noyau
(`lire`), puis les **mouvements** entre lectures sont exposes.

Cas vises :

- enchainement de renversements (basse descendante/ascendante, figures
  successives) ;
- basse a pedale ou basse independante repetee ;
- transition complet -> incomplet (coquille, sans fondamentale) ;
- notes etrangeres recurrentes vs. isolees ;
- changements de **disposition** (chantier 19) : etat quatre voix,
  doublures par role et membres par role de chaque pas, compares au pas
  precedent dans des champs distincts des changements de figure et de
  completude, y compris le cas d'un meme multiset de touches enregistrees
  exact (memes touches, members/doublures differents selon la lecture)
  avec une repartition differente, et — champ distinct — le meme multiset
  de classes de hauteur redistribue entre octaves.

Limite explicite (module et resultat) : aucune redistribution de couches
(piste/canal) ne peut etre deduite d'une `Sonority`, qui ne porte que des
touches enregistrees ; la reallocation exacte de couches reste du ressort
de `anamu_analysis.jazz_voicings`, inchange. Un meme multiset signale
comme repartition differente ne conclut donc jamais a une redistribution
de couches.

Aucun mouvement n'est qualifie de « bonne conduite » : le module decrit,
il ne juge pas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .four_voice import ExtraKey, FourVoiceLayout, RoleDoubling, four_voice_layout
from .models import Sonority
from .qualities import Quality
from .reading import Lecture, lire, lire_avec_alternatives

#: Limite chantier 19 : une `Sonority` ne porte pas les couches (piste/canal).
LAYER_REDISTRIBUTION_LIMIT = (
    "Aucune redistribution de couches (piste/canal) ne peut etre deduite "
    "d'une Sonority ; la reallocation exacte reste du ressort de "
    "anamu_analysis.jazz_voicings (inchange)."
)


def _members_by_role(layout: FourVoiceLayout) -> tuple[tuple[str, str], ...]:
    return tuple((voice.role, voice.member) for voice in layout.voices)


def _voices_signature(layout: FourVoiceLayout) -> tuple[tuple[str, int, str, int | None], ...]:
    return tuple(
        (voice.role, voice.key, voice.member, voice.interval) for voice in layout.voices
    )


@dataclass(frozen=True, slots=True)
class Step:
    """Lecture d'une sonorite dans une sequence + contexte du pas precedent.

    La disposition (chantier 19) est derivee de la `Lecture` deja portee
    par le pas via `four_voice_layout` : etat quatre voix, doublures par
    role, membres par role, roles manquants et touches excedentes. Les
    changements de disposition sont observables separement des changements
    de figure et de completude. Si `layout` n'est pas fourni, il est calcule
    depuis `lecture` a la demande.
    """

    index: int
    lecture: Lecture
    bass_interval: int | None
    root_interval: int | None
    figure_change: bool
    completeness_change: bool
    shared_pcs: tuple[int, ...]
    foreign_bass: bool
    non_chord_tones: tuple[int, ...]
    layout: FourVoiceLayout | None = None
    layout_state_change: bool = False
    doublings_change: bool = False
    members_change: bool = False
    same_registered_keys_as_previous: bool = False
    same_keys_different_layout: bool = False
    same_pitch_class_multiset_as_previous: bool = False
    same_pitch_class_multiset_different_layout: bool = False

    @property
    def _resolved_layout(self) -> FourVoiceLayout:
        return self.layout if self.layout is not None else four_voice_layout(self.lecture)

    @property
    def layout_state(self) -> str:
        return self._resolved_layout.state

    @property
    def members_by_role(self) -> dict[str, str]:
        return dict(_members_by_role(self._resolved_layout))

    @property
    def doublings_by_role(self) -> tuple[RoleDoubling, ...]:
        return self._resolved_layout.doublings

    @property
    def missing_roles(self) -> tuple[str, ...]:
        return self._resolved_layout.missing_roles

    @property
    def extra_keys(self) -> tuple[ExtraKey, ...]:
        return self._resolved_layout.extra_keys

    @property
    def root(self) -> int:
        return self.lecture.root

    @property
    def quality(self) -> Quality:
        return self.lecture.quality

    @property
    def figure(self) -> str:
        return self.lecture.figure

    @property
    def bass_pc(self) -> int:
        return self.lecture.bass_pc

    def to_dict(self) -> dict[str, object]:
        layout = self._resolved_layout
        return {
            "index": self.index,
            "root": self.root,
            "quality": self.quality.value,
            "figure": self.figure,
            "bass_pc": self.bass_pc,
            "bass_interval": self.bass_interval,
            "root_interval": self.root_interval,
            "figure_change": self.figure_change,
            "completeness_change": self.completeness_change,
            "layout_state_change": self.layout_state_change,
            "doublings_change": self.doublings_change,
            "members_change": self.members_change,
            "same_registered_keys_as_previous": self.same_registered_keys_as_previous,
            "same_keys_different_layout": self.same_keys_different_layout,
            "same_pitch_class_multiset_as_previous": self.same_pitch_class_multiset_as_previous,
            "same_pitch_class_multiset_different_layout": (
                self.same_pitch_class_multiset_different_layout
            ),
            "layout_state": layout.state,
            "members_by_role": dict(_members_by_role(layout)),
            "doublings_by_role": [d.to_dict() for d in layout.doublings],
            "missing_roles": list(layout.missing_roles),
            "extra_keys": [k.to_dict() for k in layout.extra_keys],
            "four_voice": layout.to_dict(),
            "shared_pcs": list(self.shared_pcs),
            "foreign_bass": self.foreign_bass,
            "non_chord_tones": list(self.non_chord_tones),
        }


@dataclass(frozen=True, slots=True)
class SequenceAnalysis:
    """Analyse d'une progression de sonorites."""

    steps: tuple[Step, ...]
    bass_motion: tuple[int, ...]
    root_motion: tuple[int, ...]
    figure_pattern: tuple[str, ...]
    completeness_pattern: tuple[str, ...]
    pedal_bass: bool
    has_independent_bass: bool
    has_rootless: bool
    recurrent_non_chord: tuple[int, ...]

    @property
    def length(self) -> int:
        return len(self.steps)

    @property
    def inversion_steps(self) -> int:
        return sum(1 for s in self.steps if s.figure not in ("",) and not s.foreign_bass)

    @property
    def incomplete_steps(self) -> int:
        return sum(1 for s in self.steps if s.lecture.incomplete)

    @property
    def layout_state_pattern(self) -> tuple[str, ...]:
        return tuple(s.layout_state for s in self.steps)

    @property
    def has_same_keys_different_layout(self) -> bool:
        return any(s.same_keys_different_layout for s in self.steps)

    @property
    def has_same_pitch_class_multiset_different_layout(self) -> bool:
        return any(s.same_pitch_class_multiset_different_layout for s in self.steps)

    def to_dict(self) -> dict[str, object]:
        return {
            "length": self.length,
            "steps": [s.to_dict() for s in self.steps],
            "bass_motion": list(self.bass_motion),
            "root_motion": list(self.root_motion),
            "figure_pattern": list(self.figure_pattern),
            "completeness_pattern": list(self.completeness_pattern),
            "layout_state_pattern": list(self.layout_state_pattern),
            "has_same_keys_different_layout": self.has_same_keys_different_layout,
            "has_same_pitch_class_multiset_different_layout": (
                self.has_same_pitch_class_multiset_different_layout
            ),
            "layer_redistribution_limit": LAYER_REDISTRIBUTION_LIMIT,
            "pedal_bass": self.pedal_bass,
            "has_independent_bass": self.has_independent_bass,
            "has_rootless": self.has_rootless,
            "recurrent_non_chord": list(self.recurrent_non_chord),
            "inversion_steps": self.inversion_steps,
            "incomplete_steps": self.incomplete_steps,
        }

    def summary(self) -> str:
        lines = [
            f"progression de {self.length} sonorites",
            f"  figures: {', '.join(self.figure_pattern)}",
            f"  basse: {self.bass_motion}",
            f"  fondamentales: {self.root_motion}",
            f"  completude: {', '.join(self.completeness_pattern)}",
        ]
        if self.pedal_bass:
            lines.append("  basse a pedale detectee")
        if self.has_independent_bass:
            lines.append("  basse independante dans la progression")
        if self.has_rootless:
            lines.append("  accord sans fondamentale dans la progression")
        if self.recurrent_non_chord:
            lines.append(f"  notes etrangeres recurrentes: {list(self.recurrent_non_chord)}")
        if (
            self.has_same_keys_different_layout
            or self.has_same_pitch_class_multiset_different_layout
        ):
            lines.append(
                "  meme multiset (touches exactes ou classes de hauteur), "
                "repartition/membres differents signales (sans conclure a une "
                "redistribution de couches)"
            )
        return "\n".join(lines)


def analyze_sequence(
    sonorities: Sequence[Sonority | Sequence[int]],
    *,
    bass_pcs: Sequence[int | None] | None = None,
) -> SequenceAnalysis:
    """Lit une progression de sonorites et expose les mouvements.

    Chaque element est une `Sonority` ou un iterable de touches MIDI.
    `bass_pcs` force la basse de lecture (sinon basse enregistree).

    La disposition de chaque pas est calculee par `four_voice_layout`
    a partir de la `Lecture` deja produite pour ce pas. Aucune
    redistribution de couches (piste/canal) n'est deduite : voir
    `LAYER_REDISTRIBUTION_LIMIT`, repris dans le resultat serialise.
    """
    items: list[Sonority] = []
    for entry in sonorities:
        if isinstance(entry, Sonority):
            items.append(entry)
        else:
            items.append(Sonority.from_keys(int(k) for k in entry))  # type: ignore[union-attr]
    if not items:
        raise ValueError("progression vide")
    if bass_pcs is not None and len(bass_pcs) != len(items):
        raise ValueError("bass_pcs doit avoir la meme longueur que la progression")

    lectures: list[Lecture] = []
    for i, sonority in enumerate(items):
        bass = None if bass_pcs is None else bass_pcs[i]
        lectures.append(lire(sonority, bass_pc=bass))
    layouts: list[FourVoiceLayout] = [four_voice_layout(lecture) for lecture in lectures]

    steps: list[Step] = []
    for i, lecture in enumerate(lectures):
        layout = layouts[i]
        if i == 0:
            steps.append(
                Step(
                    index=0,
                    lecture=lecture,
                    bass_interval=None,
                    root_interval=None,
                    figure_change=False,
                    completeness_change=False,
                    shared_pcs=lecture.sonority.pitch_classes,
                    foreign_bass=lecture.foreign_bass,
                    non_chord_tones=lecture.non_chord_tones,
                    layout=layout,
                )
            )
            continue
        previous = lectures[i - 1]
        previous_layout = layouts[i - 1]
        bass_interval = (lecture.bass_pc - previous.bass_pc) % 12
        if bass_interval > 6:
            bass_interval -= 12
        root_interval = (lecture.root - previous.root) % 12
        if root_interval > 6:
            root_interval -= 12
        shared = tuple(
            sorted(set(lecture.sonority.pitch_classes) & set(previous.sonority.pitch_classes))
        )
        layout_state_change = layout.state != previous_layout.state
        doublings_change = layout.doublings != previous_layout.doublings
        members_change = _members_by_role(layout) != _members_by_role(previous_layout)
        same_registered_keys = tuple(sorted(lecture.sonority.keys)) == tuple(
            sorted(previous.sonority.keys)
        )
        # Meme multiset de touches : toute difference de repartition releve
        # alors des membres/doublures (lecture imposee differente), jamais
        # d'une redistribution de couches, indeducible d'une Sonority.
        same_keys_different_layout = bool(
            same_registered_keys
            and (
                layout_state_change
                or doublings_change
                or members_change
                or _voices_signature(layout) != _voices_signature(previous_layout)
            )
        )
        # Variante distincte : meme multiset de classes de hauteur (avec
        # multiplicite) mais touches par role redistribuees entre octaves.
        same_pc_multiset = tuple(sorted(k % 12 for k in lecture.sonority.keys)) == tuple(
            sorted(k % 12 for k in previous.sonority.keys)
        )
        same_pc_multiset_different_layout = bool(
            same_pc_multiset
            and (
                layout_state_change
                or doublings_change
                or members_change
                or _voices_signature(layout) != _voices_signature(previous_layout)
            )
        )
        steps.append(
            Step(
                index=i,
                lecture=lecture,
                bass_interval=bass_interval,
                root_interval=root_interval,
                figure_change=lecture.figure != previous.figure,
                completeness_change=lecture.completeness.kind != previous.completeness.kind,
                shared_pcs=shared,
                foreign_bass=lecture.foreign_bass,
                non_chord_tones=lecture.non_chord_tones,
                layout=layout,
                layout_state_change=layout_state_change,
                doublings_change=doublings_change,
                members_change=members_change,
                same_registered_keys_as_previous=same_registered_keys,
                same_keys_different_layout=same_keys_different_layout,
                same_pitch_class_multiset_as_previous=same_pc_multiset,
                same_pitch_class_multiset_different_layout=same_pc_multiset_different_layout,
            )
        )

    bass_motion = tuple(s.bass_interval for s in steps if s.bass_interval is not None)
    root_motion = tuple(s.root_interval for s in steps if s.root_interval is not None)
    figure_pattern = tuple(s.figure or "fondamentale" for s in steps)
    completeness_pattern = tuple(s.lecture.completeness.kind for s in steps)

    pedal = len(items) >= 2 and all(items[i].bass_pc == items[0].bass_pc for i in range(len(items)))
    has_independent = any(s.foreign_bass for s in steps)
    has_rootless = any(s.lecture.rootless for s in steps)

    # notes etrangeres recurrentes : presentes dans au moins la moitie des pas
    non_chord_counts: dict[int, int] = {}
    for s in steps:
        for key in s.non_chord_tones:
            non_chord_counts[key] = non_chord_counts.get(key, 0) + 1
    threshold = max(2, (len(steps) + 1) // 2)
    recurrent = tuple(sorted(k for k, c in non_chord_counts.items() if c >= threshold))

    return SequenceAnalysis(
        steps=tuple(steps),
        bass_motion=bass_motion,
        root_motion=root_motion,
        figure_pattern=figure_pattern,
        completeness_pattern=completeness_pattern,
        pedal_bass=pedal,
        has_independent_bass=has_independent,
        has_rootless=has_rootless,
        recurrent_non_chord=recurrent,
    )


def inversion_chain(sonorities: Sequence[Sonority | Sequence[int]]) -> tuple[str, ...]:
    """Figures successives d'une progression (raccourci d'analyse)."""
    return analyze_sequence(sonorities).figure_pattern


def bass_line(sonorities: Sequence[Sonority | Sequence[int]]) -> tuple[int, ...]:
    """Classes de hauteur de basse successives."""
    items = [
        s if isinstance(s, Sonority) else Sonority.from_keys(int(k) for k in s)
        for s in sonorities
    ]
    return tuple(s.bass_pc for s in items)
