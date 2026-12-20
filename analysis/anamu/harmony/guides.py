"""Notes-guides, triton caractéristique et résolutions — H13.

Les **notes-guides** d'un accord à septième sont sa tierce et sa septième.
Pour une septième de dominante, elles forment un triton ; c'est ce couple qui
porte la tension et dont la résolution définit la destination. Le même tritone
soutient la substitution tritonique (V7 et subV7 partagent les mêmes guides).

Le module est pur : il travaille sur des classes de hauteur et les qualités
déjà présentes dans `anamu.harmony.chords`. Aucune décision de graphie ni de
contexte tonal n'est tranchée ici ; les ambiguïtés sont exposées.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from anamu.harmony.chords import AUG_SIXTHS, INTERVALS, Quality, is_seventh
from anamu.harmony.pitch import pc

__all__ = [
    "GuideTones",
    "ResolutionMotion",
    "GuideResolution",
    "TritoneSubstitution",
    "guide_tones",
    "has_guide_tritone",
    "tritone_pcs",
    "resolve_guides",
    "guide_targets",
    "tritone_substitute",
]

#: intervalles guide (tierce, septième) dans les accords à septième
GUIDE_OFFSETS: dict[Quality, tuple[int, int]] = {
    Quality.DOM7: (4, 10),
    Quality.MAJ7: (4, 11),
    Quality.MIN7: (3, 10),
    Quality.HALFDIM7: (3, 10),
    Quality.DIM7: (3, 9),
}


class ResolutionMotion(str, Enum):
    """Conduite du couple de guides vers sa cible."""

    INWARD = "inward"
    """Les deux voix convergent (triton -> intervalle plus petit)."""
    OUTWARD = "outward"
    """Les deux voix divergent (sixte augmentée -> octave)."""
    PARALLEL = "parallel"
    """Même direction, intervalle préservé (chaînes de dominantes)."""
    OBLIQUE = "oblique"
    """Une voix est fixe, l'autre se déplace."""
    STATIC = "static"
    """Aucun mouvement (note commune, résolution évitée)."""


@dataclass(frozen=True, slots=True)
class GuideTones:
    """Couple tierce / septième d'un accord, en classes de hauteur.

    `root_pc` est la fondamentale déclarée (elle peut être absente de la
    sonorité observée ; le couple reste définissable).
    """

    root_pc: int
    quality: Quality
    third_pc: int
    seventh_pc: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "root_pc", pc(self.root_pc))
        object.__setattr__(self, "third_pc", pc(self.third_pc))
        object.__setattr__(self, "seventh_pc", pc(self.seventh_pc))

    @property
    def pcs(self) -> frozenset[int]:
        return frozenset({self.third_pc, self.seventh_pc})

    @property
    def interval(self) -> int:
        """Intervalle de la tierce vers la septième, en demi-tons (0..11)."""
        return pc(self.seventh_pc - self.third_pc)

    @property
    def is_tritone(self) -> bool:
        return self.interval == 6

    @property
    def label(self) -> str:
        return f"guides({self.third_pc},{self.seventh_pc})"

    def to_dict(self) -> dict[str, object]:
        return {
            "root_pc": self.root_pc,
            "quality": self.quality.value,
            "third_pc": self.third_pc,
            "seventh_pc": self.seventh_pc,
            "interval": self.interval,
            "is_tritone": self.is_tritone,
        }


def guide_tones(root_pc: int, quality: Quality) -> GuideTones | None:
    """Notes-guides d'un accord ; `None` si la qualité n'a pas de septième.

    Les triades n'ont pas de couple de guides au sens de H13. Les sixtes
    augmentées sont exclues : malgré leur équivalence énharmonique avec une
    septième de dominante, elles relèvent de `anamu.harmony.aug6` et ne
    doivent pas être confondues avec elle.
    """
    offsets = GUIDE_OFFSETS.get(quality)
    if offsets is None or not is_seventh(quality):
        return None
    third, seventh = offsets
    return GuideTones(
        root_pc=root_pc,
        quality=quality,
        third_pc=pc(root_pc + third),
        seventh_pc=pc(root_pc + seventh),
    )


def has_guide_tritone(root_pc: int, quality: Quality) -> bool:
    """Vrai si les guides de l'accord forment un triton.

    C'est le cas de la septième de dominante et de la septième diminuée,
    deux sonorités symétriques dont le triton est interchangeable.
    """
    guides = guide_tones(root_pc, quality)
    return guides is not None and guides.is_tritone


def tritone_pcs(root_pc: int, quality: Quality) -> frozenset[int] | None:
    """Le triton des guides, ou `None` s'il n'y a pas de triton de guides."""
    guides = guide_tones(root_pc, quality)
    if guides is None or not guides.is_tritone:
        return None
    return guides.pcs


@dataclass(frozen=True, slots=True)
class GuideResolution:
    """Résolution des deux guides vers une cible (fondamentale + qualité)."""

    source: GuideTones
    target_root_pc: int
    target_quality: Quality
    third_to: int
    seventh_to: int
    motion: ResolutionMotion
    notes: tuple[str, ...] = ()

    @property
    def third_path(self) -> tuple[int, int]:
        return (self.source.third_pc, self.third_to)

    @property
    def seventh_path(self) -> tuple[int, int]:
        return (self.source.seventh_pc, self.seventh_to)

    @property
    def paths(self) -> tuple[tuple[int, int], tuple[int, int]]:
        return (self.third_path, self.seventh_path)

    @property
    def opens_inward(self) -> bool:
        return self.motion is ResolutionMotion.INWARD

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source.to_dict(),
            "target_root_pc": self.target_root_pc,
            "target_quality": self.target_quality.value,
            "third_path": list(self.third_path),
            "seventh_path": list(self.seventh_path),
            "motion": self.motion.value,
            "notes": list(self.notes),
        }


def _classify_motion(
    source_third: int,
    source_seventh: int,
    target_third: int,
    target_seventh: int,
) -> ResolutionMotion:
    """Conduite selon l'évolution de l'intervalle entre les deux voix."""
    interval_from = pc(source_seventh - source_third)
    interval_to = pc(target_seventh - target_third)
    if source_third == target_third and source_seventh == target_seventh:
        return ResolutionMotion.STATIC
    if source_third == target_third or source_seventh == target_seventh:
        return ResolutionMotion.OBLIQUE
    if interval_from == interval_to:
        return ResolutionMotion.PARALLEL
    # le triton (6) se réduit vers 3 ou 4 (inward) ou s'ouvre vers 8/9 (outward)
    down = pc(interval_from - interval_to)
    up = pc(interval_to - interval_from)
    if down <= up:
        return ResolutionMotion.INWARD
    return ResolutionMotion.OUTWARD


def resolve_guides(
    source: GuideTones,
    target_root_pc: int,
    target_quality: Quality,
) -> GuideResolution:
    """Résolution canonique des guides vers une cible tonale.

    Conduite de la cadence authentique : la tierce monte d'un demi-ton vers
    la fondamentale de la cible, la septième descend d'un demi-ton vers la
    tierce de la cible. Le triton se résout donc vers l'intérieur. La
    direction divergente des sixtes augmentées n'est **pas** modélisée ici ;
    elle est distinguée dans `anamu.harmony.aug6` pour ne jamais être
    confondue avec cette résolution.
    """
    intervals = INTERVALS.get(target_quality)
    if target_quality in AUG_SIXTHS or intervals is None or len(intervals) < 2:
        raise ValueError(f"qualité cible sans guides résolubles: {target_quality!r}")
    target_root = pc(target_root_pc)
    target_third = pc(target_root + intervals[1])

    # arrivées canoniques : tierce source -> fondamentale cible,
    # septième source -> tierce cible.
    third_to = target_root
    seventh_to = target_third

    motion = _classify_motion(source.third_pc, source.seventh_pc, third_to, seventh_to)

    notes_list: list[str] = []
    if source.is_tritone and motion is ResolutionMotion.INWARD:
        notes_list.append(
            "triton résolu vers l'intérieur (tierce -> fondamentale, septième -> tierce)"
        )
    elif source.is_tritone:
        notes_list.append("triton présent mais conduite non convergente")
    if not is_seventh(target_quality):
        notes_list.append("cible sans septième : arrivées sur fondamentale et tierce")

    return GuideResolution(
        source=source,
        target_root_pc=target_root,
        target_quality=target_quality,
        third_to=third_to,
        seventh_to=seventh_to,
        motion=motion,
        notes=tuple(notes_list),
    )


def guide_targets(
    source: GuideTones, *, tonic_pc: int, mode: str = "major"
) -> tuple[GuideResolution, ...]:
    """Destinations usuelles du couple de guides dans un centre tonal.

    Trois chemins sont proposés, sans en promouvoir un seul : résolution vers
    la tonique, vers le degré 6 (déceptive) et vers la médiante. La résolution
    vers la dominante relève des sixtes augmentées et n'est pas listée ici.
    """
    tonic = pc(tonic_pc)
    if mode == "major":
        mediant = pc(tonic + 4)
        sixth = pc(tonic + 9)
        mediant_quality = Quality.MIN
        tonic_quality = Quality.MAJ
        sixth_quality = Quality.MIN
    else:
        mediant = pc(tonic + 3)
        sixth = pc(tonic + 8)
        mediant_quality = Quality.MAJ
        tonic_quality = Quality.MIN
        sixth_quality = Quality.MAJ

    candidates = (
        (tonic, tonic_quality),
        (sixth, sixth_quality),
        (mediant, mediant_quality),
    )
    return tuple(resolve_guides(source, root, quality) for root, quality in candidates)


@dataclass(frozen=True, slots=True)
class TritoneSubstitution:
    """Substitution tritonique d'une dominante à septième (V7 ↔ subV7).

    Le substitut est la dominante à septième dont la fondamentale est à un
    triton de celle de l'accord source. Tierce et septième sont permutées :
    la tierce de la source devient la septième du substitut et réciproquement,
    de sorte que le couple de guides (les classes de hauteur) est exactement
    partagé. La fondamentale et la quinte sont au contraire différentes.
    Aucune graphie n'est tranchée ici (tâche spelling séparée) : seules les
    classes de hauteur, la permutation et le mouvement de basse sont énoncés.
    """

    source_root_pc: int
    source_quality: Quality
    substitute_root_pc: int
    substitute_quality: Quality
    source_guides: GuideTones
    substitute_guides: GuideTones
    #: (tierce source, septième du substitut) — même classe de hauteur
    third_becomes_seventh_pc: int
    #: (septième source, tierce du substitut) — même classe de hauteur
    seventh_becomes_third_pc: int
    #: fondamentale de la tonique cible usuelle de la source
    #: (quinte sous la source, demi-ton sous le substitut)
    target_root_pc: int
    #: descente chromatique de la basse du substitut vers la cible (-1)
    bass_step_to_target: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_root_pc", pc(self.source_root_pc))
        object.__setattr__(self, "substitute_root_pc", pc(self.substitute_root_pc))
        object.__setattr__(self, "target_root_pc", pc(self.target_root_pc))

    @property
    def shared_guide_pcs(self) -> frozenset[int]:
        """Classes de hauteur des guides, identiques des deux côtés."""
        return self.source_guides.pcs

    @property
    def shared_root_pc(self) -> int:
        return self.source_root_pc

    @property
    def changed_root_pc(self) -> int:
        return self.substitute_root_pc

    @property
    def source_fifth_pc(self) -> int:
        return pc(self.source_root_pc + 7)

    @property
    def substitute_fifth_pc(self) -> int:
        return pc(self.substitute_root_pc + 7)

    @property
    def changed_pcs(self) -> frozenset[int]:
        """Classes qui changent : fondamentale et quinte des deux accords."""
        return frozenset(
            {
                self.source_root_pc,
                self.substitute_root_pc,
                self.source_fifth_pc,
                self.substitute_fifth_pc,
            }
        )

    @property
    def permutation(self) -> tuple[tuple[int, int], tuple[int, int]]:
        """((tierce source -> septième substitut), (septième -> tierce))."""
        return (
            (self.source_guides.third_pc, self.substitute_guides.seventh_pc),
            (self.source_guides.seventh_pc, self.substitute_guides.third_pc),
        )

    @property
    def bass_descends_semitone_to_target(self) -> bool:
        return (
            pc(self.substitute_root_pc + self.bass_step_to_target) == self.target_root_pc
            and self.bass_step_to_target == -1
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "source_root_pc": self.source_root_pc,
            "source_quality": self.source_quality.value,
            "substitute_root_pc": self.substitute_root_pc,
            "substitute_quality": self.substitute_quality.value,
            "source_guides": self.source_guides.to_dict(),
            "substitute_guides": self.substitute_guides.to_dict(),
            "shared_guide_pcs": sorted(self.shared_guide_pcs),
            "permutation": [list(pair) for pair in self.permutation],
            "changed_pcs": sorted(self.changed_pcs),
            "source_fifth_pc": self.source_fifth_pc,
            "substitute_fifth_pc": self.substitute_fifth_pc,
            "target_root_pc": self.target_root_pc,
            "bass_step_to_target": self.bass_step_to_target,
            "bass_descends_semitone_to_target": self.bass_descends_semitone_to_target,
        }


def tritone_substitute(
    root_pc: int, quality: Quality
) -> TritoneSubstitution | None:
    """Substitut tritonique d'une dominante à septième, ou `None`.

    Seules les qualités DOM7 à triton de guides produisent un substitut
    explicite. Les MAJ7, MIN7, HALFDIM7, DIM7 (guides sans triton de
    dominante — le triton de la diminuée relève d'un autre mécanisme),
    les triades et les sixtes augmentées ne produisent aucun substitut.

    Le substitut est un DOM7 dont la fondamentale est à un triton (+6) de
    celle de la source ; appliquer deux fois l'opération redonne la source.
    La cible usuelle d'une source V7 est une quinte sous sa fondamentale
    (G7 -> C), soit un demi-ton sous la fondamentale du substitut
    (Db -> C) : la basse du substitut descend donc d'un demi-ton vers cette
    cible (bass_step_to_target = -1).
    """
    if quality is not Quality.DOM7:
        return None
    source_guides = guide_tones(root_pc, Quality.DOM7)
    if source_guides is None or not source_guides.is_tritone:
        return None
    source_root = pc(root_pc)
    substitute_root = pc(source_root + 6)
    substitute_guides = guide_tones(substitute_root, Quality.DOM7)
    assert substitute_guides is not None  # DOM7 a toujours ses guides
    # permutation : tierce source = septième du substitut, et réciproquement
    # (vérifié par construction : (root+6)+10 == root+4 mod 12, etc.)
    assert substitute_guides.seventh_pc == source_guides.third_pc
    assert substitute_guides.third_pc == source_guides.seventh_pc
    assert substitute_guides.pcs == source_guides.pcs
    target_root = pc(source_root - 7)
    return TritoneSubstitution(
        source_root_pc=source_root,
        source_quality=Quality.DOM7,
        substitute_root_pc=substitute_root,
        substitute_quality=Quality.DOM7,
        source_guides=source_guides,
        substitute_guides=substitute_guides,
        third_becomes_seventh_pc=source_guides.third_pc,
        seventh_becomes_third_pc=source_guides.seventh_pc,
        target_root_pc=target_root,
        bass_step_to_target=-1,
    )
