"""Notes-guides, triton caractéristique et résolutions — H13.

Les **notes-guides** d'un accord à septième sont sa tierce et sa septième.
Pour une septième de dominante, elles forment un triton ; c'est ce couple qui
porte la tension et dont la résolution définit la destination. Le même tritone
soutient la substitution tritonique (V7 et subV7 partagent les mêmes guides).

Le module est pur : il travaille sur des classes de hauteur et les qualités
déjà présentes dans `anamu.harmony.chords`. Aucune décision de graphie ni de
contexte tonal n'est tranchée ici ; les ambiguïtés sont exposées.

Lecture inverse — `read_guide_tones` : depuis un ensemble de classes observé
sans fondamentale déclarée, toutes les lectures tierce/septième compatibles
sont exposées (la coquille d'une septième de dominante donne les lectures V7
et subV7 aux rôles permutés). Un guide seul ou l'absence de paire complète
rend un statut insuffisant explicite ; aucune racine n'est jamais inventée.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.harmony.chords import AUG_SIXTHS, INTERVALS, SEVENTHS, Quality, is_seventh
from anamu.harmony.pitch import pc

__all__ = [
    "GuideTones",
    "GuideStatus",
    "GuideCandidate",
    "GuideReading",
    "ResolutionMotion",
    "GuideResolution",
    "guide_tones",
    "read_guide_tones",
    "has_guide_tritone",
    "tritone_pcs",
    "resolve_guides",
    "guide_targets",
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


class GuideStatus(str, Enum):
    """Issue d'une lecture inverse sans fondamentale déclarée."""

    SINGLE = "single"
    """Un seul candidat : racine et couple retrouvés sans ambiguïté."""

    AMBIGUOUS = "ambiguous"
    """Plusieurs lectures compatibles : la racine reste indéterminée."""

    INSUFFICIENT = "insufficient"
    """Aucune paire tierce/septième complète : racine `None`, aucune lecture retenue."""


@dataclass(frozen=True, slots=True)
class GuideCandidate:
    """Lecture candidate inférée pour un ensemble observé.

    `root_pc` est inférée de la paire ; `root_observed` dit si elle était
    présente dans l'ensemble. `quality` est candidate quand elle est inférée,
    déclarée quand elle est lue sous `expected_quality`.
    """

    root_pc: int
    quality: Quality
    third_pc: int
    seventh_pc: int
    root_observed: bool
    quality_declared: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "root_pc", pc(self.root_pc))
        object.__setattr__(self, "third_pc", pc(self.third_pc))
        object.__setattr__(self, "seventh_pc", pc(self.seventh_pc))

    @property
    def guides(self) -> GuideTones:
        return GuideTones(
            root_pc=self.root_pc,
            quality=self.quality,
            third_pc=self.third_pc,
            seventh_pc=self.seventh_pc,
        )

    @property
    def pcs(self) -> frozenset[int]:
        return self.guides.pcs

    @property
    def interval(self) -> int:
        return self.guides.interval

    @property
    def is_tritone(self) -> bool:
        return self.guides.is_tritone

    def to_dict(self) -> dict[str, object]:
        return {
            "root_pc": self.root_pc,
            "quality": self.quality.value,
            "third_pc": self.third_pc,
            "seventh_pc": self.seventh_pc,
            "interval": self.interval,
            "is_tritone": self.is_tritone,
            "root_observed": self.root_observed,
            "quality_declared": self.quality_declared,
        }


@dataclass(frozen=True, slots=True)
class GuideReading:
    """Résultat de la lecture inverse des notes-guides.

    `root_pc` n'est renseigné que pour une lecture unique (`GuideStatus.SINGLE`) ;
    dès que plusieurs candidats coexistent ou qu'aucun ne peut être retenu,
    il vaut `None` — la racine est indéterminée, jamais arbitraire.
    `observed_guide_pcs` expose les guides effectivement observés quand un
    seul guide est présent (lecture insuffisante).
    """

    observed_pcs: tuple[int, ...]
    status: GuideStatus
    candidates: tuple[GuideCandidate, ...] = ()
    expected_quality: Quality | None = None
    observed_guide_pcs: tuple[int, ...] = ()

    @property
    def root_pc(self) -> int | None:
        if self.status is GuideStatus.SINGLE and self.candidates:
            return self.candidates[0].root_pc
        return None

    @property
    def ambiguous(self) -> bool:
        return self.status is GuideStatus.AMBIGUOUS

    @property
    def insufficient(self) -> bool:
        return self.status is GuideStatus.INSUFFICIENT

    def to_dict(self) -> dict[str, object]:
        return {
            "observed_pcs": list(self.observed_pcs),
            "status": self.status.value,
            "root_pc": self.root_pc,
            "expected_quality": (
                self.expected_quality.value if self.expected_quality is not None else None
            ),
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "observed_guide_pcs": list(self.observed_guide_pcs),
        }


def _observed_partial_guides(
    observed: frozenset[int], qualities: tuple[Quality, ...]
) -> tuple[int, ...]:
    """Guides seuls observés (sans paire complète), pour le cas insuffisant."""
    partial: set[int] = set()
    for quality in qualities:
        offsets = GUIDE_OFFSETS.get(quality)
        if offsets is None:
            continue
        third_off, seventh_off = offsets
        for candidate_pc in observed:
            for root in (pc(candidate_pc - third_off), pc(candidate_pc - seventh_off)):
                guides = guide_tones(root, quality)
                if guides is None:
                    continue
                if guides.third_pc in observed and guides.seventh_pc not in observed:
                    partial.add(guides.third_pc)
                if guides.seventh_pc in observed and guides.third_pc not in observed:
                    partial.add(guides.seventh_pc)
    return tuple(sorted(partial))


def read_guide_tones(
    pitch_classes: Iterable[int],
    *,
    expected_quality: Quality | None = None,
) -> GuideReading:
    """Lire les notes-guides depuis des classes observées, sans fondamentale déclarée.

    `pitch_classes` est l'ensemble observé (sans ordre supposé) ; `expected_quality`
    désigne une qualité candidate déclarée — seules les qualités à septième de
    `chords.SEVENTHS` sont lues, les autres rendent le statut insuffisant.

    Toutes les lectures compatibles sont retournées sous forme de
    `GuideCandidate` (rôles tierce/septième, racine inférée, racine observée ou
    non). Si au moins une lecture a sa racine **observée** dans l'ensemble,
    seules ces lectures à racine présente sont retenues : la racine observée
    est une preuve, la racine absente une inférence — pour la coquille
    {tierce, septième}, aucune racine n'est présente et les deux lectures
    V7/subV7 (rôles permutés) restent candidates, racine indéterminée (`None`).
    Sans qualité déclarée, toutes les qualités à septième sont lues : la
    coquille d'un triton peut alors aussi porter des lectures `dim7`, exposées
    telles quelles. Aucune paire complète — ensemble vide, un seul guide, ou
    qualité sans septième — donne le statut `INSUFFICIENT` explicite
    (`observed_guide_pcs` expose alors le guide seul observé, s'il existe).
    """
    observed = frozenset(pc(p) for p in pitch_classes)
    observed_tuple = tuple(sorted(observed))

    if expected_quality is not None and expected_quality not in SEVENTHS:
        return GuideReading(
            observed_pcs=observed_tuple,
            status=GuideStatus.INSUFFICIENT,
            expected_quality=expected_quality,
        )

    qualities: tuple[Quality, ...] = (
        (expected_quality,) if expected_quality is not None else SEVENTHS
    )
    declared = expected_quality is not None

    # Paire complète : candidats dont les deux guides sont dans l'ensemble.
    candidates: list[GuideCandidate] = []
    for quality in qualities:
        offsets = GUIDE_OFFSETS.get(quality)
        if offsets is None:
            continue
        third_off, seventh_off = offsets
        for a in observed:
            for b in observed:
                if a == b:
                    continue
                # a = tierce, b = septième : root = a - third_off = b - seventh_off
                if pc(a - third_off) == pc(b - seventh_off):
                    root = pc(a - third_off)
                    guides = guide_tones(root, quality)
                    if guides is None:
                        continue
                    if guides.third_pc != a or guides.seventh_pc != b:
                        continue
                    candidates.append(
                        GuideCandidate(
                            root_pc=root,
                            quality=quality,
                            third_pc=a,
                            seventh_pc=b,
                            root_observed=root in observed,
                            quality_declared=declared,
                        )
                    )

    if not candidates:
        return GuideReading(
            observed_pcs=observed_tuple,
            status=GuideStatus.INSUFFICIENT,
            expected_quality=expected_quality,
            observed_guide_pcs=_observed_partial_guides(observed, qualities),
        )

    # Déduplication (rôles inconnus si l'un des deux guides est répété)
    unique: dict[tuple[int, Quality, int, int, bool], GuideCandidate] = {}
    for candidate in candidates:
        key = (
            candidate.root_pc,
            candidate.quality,
            candidate.third_pc,
            candidate.seventh_pc,
            candidate.quality_declared,
        )
        unique.setdefault(key, candidate)
    ordered_all = tuple(
        unique[k]
        for k in sorted(
            unique, key=lambda k: (k[0], k[1].value, k[2], k[3])
        )
    )

    # Préférence pour la racine observée : elle est une preuve, l'inférence
    # ne tranche pas. Sans racine observée, coquille V7/subV7 reste ambiguë.
    with_root = tuple(c for c in ordered_all if c.root_observed)
    ordered = with_root if with_root else ordered_all

    status = GuideStatus.SINGLE if len(ordered) == 1 else GuideStatus.AMBIGUOUS
    return GuideReading(
        observed_pcs=observed_tuple,
        status=status,
        candidates=ordered,
        expected_quality=expected_quality,
    )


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
