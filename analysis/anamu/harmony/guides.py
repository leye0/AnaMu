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
    "TritoneSubstitution",
    "EnumeratedGuideResolution",
    "guide_tones",
    "read_guide_tones",
    "has_guide_tritone",
    "tritone_pcs",
    "resolve_guides",
    "enumerate_guide_resolutions",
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


# --------------------------------------------------------------------------- #
# Résolutions concurrentes : énumération des assignations compatibles
# --------------------------------------------------------------------------- #


def _signed_distance(from_pc: int, to_pc: int) -> int:
    """Plus courte distance circulaire signee en classes de hauteur (-6..+6)."""
    delta = pc(to_pc - from_pc)
    return delta - 12 if delta > 6 else delta


def _target_chord_tones(
    target_root_pc: int, target_quality: Quality
) -> tuple[int, ...]:
    """Tons de la cible, du plus saillant au plus ordinaire.

    L'ordre sert au classement des candidates : fondamentale, tierce,
    septième éventuelle, puis quinte. Une cible sans septième (triade) ou une
    cible incomplète (qualité à septième dont le septième ton est absent de
    la sonorité réalisée) ne fournit donc que les tons effectivement présents
    si l'appelant les restreint via `target_tones` ; à défaut, la qualité
    déclarée fournit ses tons complets.
    """
    intervals = INTERVALS.get(target_quality)
    if target_quality in AUG_SIXTHS or intervals is None or len(intervals) < 2:
        raise ValueError(f"qualité cible sans guides résolubles: {target_quality!r}")
    root = pc(target_root_pc)
    by_degree = [pc(root + step) for step in intervals]
    # fondamentale (0), tierce (1), septième (3) si présent, quinte (2)
    order = [0, 1]
    if len(by_degree) > 3:
        order.append(3)
    order.append(2)
    return tuple(dict.fromkeys(by_degree[i] for i in order))


@dataclass(frozen=True, slots=True)
class EnumeratedGuideResolution:
    """Une assignation candidate tierce/septième -> tons de la cible.

    `resolution` porte la conduite classée (`third_to`, `seventh_to`,
    `motion`) ; `rank` ordonne les candidates (0 = la plus saillante) ;
    `is_canonical` marque l'assignation historiquement imposée par
    `resolve_guides` (tierce -> fondamentale, septième -> tierce) quand
    elle est présente parmi les candidates. `distinct_target_tones`
    distingue les assignations où les deux guides arrivent sur le même ton
    (doublure) de celles où ils occupent deux tons distincts ; les deux
    formes sont exposées, jamais fusionnées silencieusement.
    """

    resolution: GuideResolution
    rank: int
    is_canonical: bool
    distinct_target_tones: bool

    @property
    def third_to(self) -> int:
        return self.resolution.third_to

    @property
    def seventh_to(self) -> int:
        return self.resolution.seventh_to

    @property
    def motion(self) -> ResolutionMotion:
        return self.resolution.motion

    @property
    def total_motion(self) -> int:
        """Somme des distances circulaires signées des deux voix."""
        return _signed_distance(self.resolution.source.third_pc, self.third_to) + _signed_distance(
            self.resolution.source.seventh_pc, self.seventh_to
        )

    @property
    def absolute_motion(self) -> int:
        """Somme des distances circulaires absolues des deux voix."""
        return abs(_signed_distance(self.resolution.source.third_pc, self.third_to)) + abs(
            _signed_distance(self.resolution.source.seventh_pc, self.seventh_to)
        )

    def to_dict(self) -> dict[str, object]:
        data = self.resolution.to_dict()
        data.update(
            {
                "rank": self.rank,
                "is_canonical": self.is_canonical,
                "distinct_target_tones": self.distinct_target_tones,
                "total_motion": self.total_motion,
                "absolute_motion": self.absolute_motion,
            }
        )
        return data


def enumerate_guide_resolutions(
    source: GuideTones,
    target_root_pc: int,
    target_quality: Quality,
    *,
    target_tones: tuple[int, ...] | None = None,
    max_distance: int = 6,
) -> tuple[EnumeratedGuideResolution, ...]:
    """Énumère les assignations compatibles des deux guides vers une cible.

    Pour chaque guide source (tierce, septième) et chaque ton de la cible,
    une assignation `(tierce -> x, septième -> y)` est candidate dès que les
    deux voix restent dans `max_distance` demi-tons (distance circulaire
    signée) du ton d'arrivée. Toutes les candidates sont rendues, classées,
    sans suppression silencieuse : l'ambiguïté est exposée, pas tranchée.

    Ordre de classement (stable et reproductible) :

    1. somme des distances absolues croissante (conduite la plus
       paresseuse) ;
    2. assignation canonique (tierce -> fondamentale, septième -> tierce,
       celle que `resolve_guides` impose) à distance égale d'abord ;
    3. puis mouvement total décroissant en valeur absolue (les deux voix
       dans le même sens, façon chaîne, avant le croisement) ;
    4. puis salience des tons d'arrivée (fondamentale, tierce, septième,
       quinte) ;
    5. enfin `(third_to, seventh_to)` lexicographique.

    `target_tones` restreint la cible aux tons réalisés : passer les tons
    d'une cible incomplète (par exemple une dominante sans septième
    réalisée, ou sans fondamentale) pour énumérer seulement les arrivées
    sur ce qui sonne. Sans restriction, la qualité déclarée fournit ses
    tons complets — y compris pour une cible sans septième de qualité
    (triade), où la tierce et la fondamentale restent les arrivées
    saillantes.

    `resolve_guides` et `guide_targets` conservent leur comportement
    historique : cette énumération ne les remplace pas, elle expose le
    spectre qu'ils écrasent en une seule conduite.
    """
    if target_quality in AUG_SIXTHS or target_quality not in INTERVALS:
        raise ValueError(f"qualité cible sans guides résolubles: {target_quality!r}")
    target_root = pc(target_root_pc)
    if target_tones is None:
        tones = _target_chord_tones(target_root, target_quality)
    else:
        tones = tuple(dict.fromkeys(pc(t) for t in target_tones))
        if not tones:
            raise ValueError("cible sans ton réalisé : aucune assignation")

    intervals = INTERVALS[target_quality]
    canonical_third = target_root
    canonical_seventh = pc(target_root + intervals[1])
    has_canonical = canonical_third in tones and canonical_seventh in tones

    salience = {tone: idx for idx, tone in enumerate(tones)}

    scored: list[tuple[tuple[object, ...], int, int]] = []
    for third_to in tones:
        d_third = _signed_distance(source.third_pc, third_to)
        if abs(d_third) > max_distance:
            continue
        for seventh_to in tones:
            d_seventh = _signed_distance(source.seventh_pc, seventh_to)
            if abs(d_seventh) > max_distance:
                continue
            is_canonical = (
                has_canonical
                and third_to == canonical_third
                and seventh_to == canonical_seventh
            )
            absolute = abs(d_third) + abs(d_seventh)
            total = d_third + d_seventh
            key: tuple[object, ...] = (
                absolute,
                0 if is_canonical else 1,
                -abs(total),
                salience[third_to],
                salience[seventh_to],
                third_to,
                seventh_to,
            )
            scored.append((key, third_to, seventh_to))

    scored.sort(key=lambda item: item[0])

    results: list[EnumeratedGuideResolution] = []
    for rank, (_key, third_to, seventh_to) in enumerate(scored):
        motion = _classify_motion(
            source.third_pc, source.seventh_pc, third_to, seventh_to
        )
        is_canonical = (
            has_canonical
            and third_to == canonical_third
            and seventh_to == canonical_seventh
        )
        notes: tuple[str, ...] = ()
        if is_canonical:
            notes = ("assignation canonique (tierce -> fondamentale, septième -> tierce)",)
        resolution = GuideResolution(
            source=source,
            target_root_pc=target_root,
            target_quality=target_quality,
            third_to=third_to,
            seventh_to=seventh_to,
            motion=motion,
            notes=notes,
        )
        results.append(
            EnumeratedGuideResolution(
                resolution=resolution,
                rank=rank,
                is_canonical=is_canonical,
                distinct_target_tones=third_to != seventh_to,
            )
        )
    return tuple(results)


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
