"""Collections exactes 6/4 et inventaire littéral — H07.a.

Une **figure triadique exacte 6/4** est une tranche verticale dont les
classes de hauteur actives forment exactement une triade (trois classes
distinctes, pas d'étrangère) et dont la basse enregistrée porte la **quinte**
de cette triade. Les doublures sont permises ; toute classe étrangère ou
toute basse hors quinte refuse la figure exacte et l'explique — jamais de
triade fabriquée.

Deux jugements sont désormais **séparés** (inventaire H07 sur témoins réels) :

- la **collection sonnante exacte** (classes actives + quinte au grave) fonde
  la figure : c'est ce jugement qui vaut sur les hauteurs MIDI nues, dont la
  graphie est une convention, jamais un fait de source ;
- la **compatibilité de quarte/sixte écrite** (intervalles orthographiés
  quatrième/sixte au-dessus de la basse vers fondamentale/tierce) n'est
  revendiquée que pour une graphie de source portée par la ``Slice``
  (``spelling_status="source"``). Une graphie ``convention`` ne peut ni
  créer ni refuser une figure au titre d'un fait de source : sans graphie
  de source, la compatibilité écrite reste ``None`` (« non établie »),
  sans refus.

Historiquement, ``exact_six_four`` exigeait la quarte et la sixte **écrites**
et refusait sans elles — y compris pour les graphies convention des témoins
MIDI, où ce refus écrit ne disait rien du sonnant. Le constructeur par
défaut conserve ce comportement exact pour préserver le parcours existant
(``python -m anamu.sixfour`` inchangé) ; les témoins MIDI sont jugés sur la
collection sonnante via ``exact_six_four(..., judge="sounding")``, et les
partitions MusicXML via ``judge="written"`` avec graphie de source.

Les lectures concurrentes (triade diminuée ou augmentée : plusieurs
fondamentales) sont conservées, jamais tranchées en silence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Literal, Sequence

from .pitch import Pitch, PitchError, parse_pitch, simple_number, written_interval

__all__ = [
    "BassGroup",
    "FigureVerdict",
    "SixFourFigure",
    "Slice",
    "TriadFacts",
    "TriadQuality",
    "exact_six_four",
    "inventory_constant_bass",
    "parse_slice",
    "triad_readings",
]

#: Statut de graphie d'une tranche : ``source`` (partition) ou ``convention``
#: (hauteur MIDI nue). Seule une graphie de source peut fonder la
#: compatibilité écrite de quarte/sixte.
SpellingStatus = Literal["source", "convention"]

#: Jugement d'une figure exacte : ``sounding`` = collection sonnante seule ;
#: ``written`` = collection sonnante + quarte/sixte écrite exigées.
FigureJudge = Literal["sounding", "written"]


class TriadQuality(Enum):
    MAJOR = "majeure"
    MINOR = "mineure"
    AUGMENTED = "augmentée"
    DIMINISHED = "diminuée"


_TRIAD_INTERVALS: dict[TriadQuality, tuple[int, int]] = {
    TriadQuality.MAJOR: (4, 7),
    TriadQuality.MINOR: (3, 7),
    TriadQuality.AUGMENTED: (4, 8),
    TriadQuality.DIMINISHED: (3, 6),
}


@dataclass(frozen=True, slots=True)
class TriadFacts:
    """Une lecture de triade : fondamentale, qualité, membres."""

    root_pc: int
    quality: TriadQuality

    @property
    def third_pc(self) -> int:
        return (self.root_pc + _TRIAD_INTERVALS[self.quality][0]) % 12

    @property
    def fifth_pc(self) -> int:
        return (self.root_pc + _TRIAD_INTERVALS[self.quality][1]) % 12

    @property
    def member_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc, self.third_pc, self.fifth_pc))

    @property
    def label(self) -> str:
        return f"{self.root_pc}:{self.quality.value}"

    def as_dict(self) -> dict[str, int | str]:
        return {
            "root_pc": self.root_pc,
            "quality": self.quality.value,
            "third_pc": self.third_pc,
            "fifth_pc": self.fifth_pc,
        }


def triad_readings(pcs: Iterable[int]) -> tuple[TriadFacts, ...]:
    """Toutes les lectures de triade pour un ensemble de classes exactement triadique.

    Retourne ``()`` si les classes ne forment pas une triade à trois notes.
    Diminuée et augmentée : plusieurs fondamentales sont conservées.
    """
    distinct = frozenset(int(pc) % 12 for pc in pcs)
    if len(distinct) != 3:
        return ()
    readings: list[TriadFacts] = []
    for root in sorted(distinct):
        third = (root + 4) % 12
        fifth = (root + 7) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.MAJOR))
            continue
        third = (root + 3) % 12
        fifth = (root + 7) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.MINOR))
            continue
        third = (root + 4) % 12
        fifth = (root + 8) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.AUGMENTED))
            continue
        third = (root + 3) % 12
        fifth = (root + 6) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.DIMINISHED))
    return tuple(readings)


@dataclass(frozen=True, slots=True)
class Slice:
    """Tranche verticale : graphies actives à un instant, basse observée.

    ``spelling_status`` dit la provenance des graphies : ``source`` pour une
    partition (graphie factuelle), ``convention`` pour une hauteur MIDI nue
    (graphie dérivée par convention, jamais un fait de source). Le défaut
    ``source`` préserve le comportement historique du parcours existant,
    dont les tranches sont construites depuis des graphies explicites.
    """

    pitches: tuple[Pitch, ...]
    bass: Pitch | None = None
    onset: object | None = None
    label: str = ""
    spelling_status: SpellingStatus = "source"

    def __post_init__(self) -> None:
        if not self.pitches:
            raise PitchError("tranche vide")
        if self.spelling_status not in ("source", "convention"):
            raise PitchError(f"statut de graphie inconnu: {self.spelling_status!r}")
        object.__setattr__(self, "pitches", tuple(self.pitches))

    @property
    def bass_pitch(self) -> Pitch:
        if self.bass is not None:
            return self.bass
        return min(self.pitches, key=lambda p: (p.midi, p.letter, p.alter))

    @property
    def pcs(self) -> frozenset[int]:
        return frozenset(p.pc for p in self.pitches)

    @property
    def doublings(self) -> dict[int, int]:
        counts: dict[int, int] = {}
        for p in self.pitches:
            counts[p.pc] = counts.get(p.pc, 0) + 1
        return counts


def parse_slice(
    *names: str,
    bass: str | None = None,
    label: str = "",
    spelling_status: SpellingStatus = "source",
) -> Slice:
    """Construit une tranche depuis des graphies : ``parse_slice("G3", "C4", "E4")``.

    Le statut par défaut ``source`` préserve le parcours historique ; les
    hauteurs MIDI nues relèvent de ``spelling_status="convention"``.
    """
    pitches = tuple(parse_pitch(n) for n in names)
    return Slice(
        pitches,
        parse_pitch(bass) if bass else None,
        label=label,
        spelling_status=spelling_status,
    )


@dataclass(frozen=True, slots=True)
class FigureVerdict:
    """Verdict littéral d'une tranche face à la figure exacte 6/4.

    ``sounding_exact`` : la collection sonnante est une triade exacte avec
    la quinte au grave. ``written_compatible`` : la quarte/sixte écrite
    est compatible — ``True``/``False`` seulement sous graphie de source,
    ``None`` (« non établie ») sinon : une graphie convention ne peut ni
    créer ni refuser une figure au titre d'un fait de source. ``judge``
    dit quel jugement a fondé ``is_exact`` (``sounding`` par défaut pour
    les témoins MIDI ; ``written`` historique pour le parcours existant).
    """

    is_exact: bool
    reasons: tuple[str, ...] = ()
    extras: frozenset[int] = frozenset()
    readings: tuple[TriadFacts, ...] = ()
    figure: "SixFourFigure | None" = None
    sounding_exact: bool = False
    written_compatible: bool | None = None
    judge: FigureJudge = "written"

    def as_dict(self) -> dict:
        return {
            "is_exact": self.is_exact,
            "sounding_exact": self.sounding_exact,
            "written_compatible": self.written_compatible,
            "judge": self.judge,
            "reasons": list(self.reasons),
            "extras": sorted(self.extras),
            "readings": [r.as_dict() for r in self.readings],
            "figure": self.figure.as_dict() if self.figure else None,
        }


@dataclass(frozen=True, slots=True)
class SixFourFigure:
    """Figure triadique exacte 6/4 : basse = quinte, membres complets."""

    slice: Slice
    triad: TriadFacts
    bass: Pitch
    root_pitches: tuple[Pitch, ...]
    third_pitches: tuple[Pitch, ...]
    written_fourth: object | None
    written_sixth: object | None
    doublings: dict[int, int] = field(default_factory=dict)
    #: Compatibilité écrite de quarte/sixte, établie seulement sous graphie
    #: de source ; ``None`` = non établie (graphie convention ou jugement
    #: sonnant). Jamais revendiquée pour une graphie convention.
    written_compatible: bool | None = None
    #: Statut de graphie de la tranche d'origine.
    spelling_status: SpellingStatus = "source"

    @property
    def label(self) -> str:
        return f"{self.triad.label}/5 (basse {self.bass.full_name})"

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "bass": self.bass.full_name,
            "triad": self.triad.as_dict(),
            "root_pitches": [p.full_name for p in self.root_pitches],
            "third_pitches": [p.full_name for p in self.third_pitches],
            "written_fourth": str(self.written_fourth) if self.written_fourth else None,
            "written_sixth": str(self.written_sixth) if self.written_sixth else None,
            "written_compatible": self.written_compatible,
            "spelling_status": self.spelling_status,
            "sounding_classes_above_bass": sorted(
                (pc - self.bass.pc) % 12 for pc in self.triad.member_pcs
            ),
            "doublings": dict(sorted(self.doublings.items())),
        }


def exact_six_four(slice: Slice, judge: FigureJudge = "written") -> FigureVerdict:
    """Évalue une tranche : figure triadique exacte 6/4 ou motif de refus.

    Aucune triade n'est fabriquée : classe étrangère, basse hors quinte,
    triade incomplète ou illisible produisent un verdict négatif motivé.

    ``judge="sounding"`` (témoins MIDI) fonde la figure sur la seule
    collection sonnante — classes actives exactement triadiques et quinte
    au grave — sans exiger de graphie : la compatibilité écrite reste
    ``None``. ``judge="written"`` (défaut historique, parcours existant
    inchangé) exige en outre la quarte et la sixte écrites au-dessus de la
    basse ; sous graphie ``convention`` cette exigence ne peut pas refuser
    au titre d'un fait de source — la compatibilité écrite vaut alors
    ``None`` et le refus écrit n'est pas appliqué. Sous graphie ``source``,
    la compatibilité écrite est établie (``True``/``False``) dans les deux
    jugements, sans jamais fonder ni défaire la collection sonnante.
    """
    pitches = slice.pitches
    pcs = frozenset(p.pc for p in pitches)
    extras = frozenset()
    reasons: list[str] = []
    readings = triad_readings(pcs)
    if not readings:
        distinct = sorted(pcs)
        if len(distinct) < 3:
            reasons.append(f"triade incomplète: {len(distinct)} classe(s) active(s)")
        elif len(distinct) > 3:
            triad_like = [r for r in triad_readings(distinct[:3])]
            reasons.append(
                "classes actives non triadiques exactes"
                + (f" (premières trois non triadiques: {triad_like})" if not triad_like else "")
            )
            extras = frozenset(distinct)
        else:
            reasons.append(f"aucune triade exacte pour {distinct}")
        return FigureVerdict(False, tuple(reasons), extras, readings, judge=judge)

    bass = slice.bass_pitch
    matching = tuple(r for r in readings if r.fifth_pc == bass.pc)
    if not matching:
        return FigureVerdict(
            False,
            (
                f"basse {bass.full_name} (classe {bass.pc}) hors quinte de "
                f"{[r.label for r in readings]}",
            ),
            extras,
            readings,
            judge=judge,
        )

    # Collection sonnante exacte établie : triade complète, quinte au grave.
    sounding_exact = True
    members_by_pc: dict[int, list[Pitch]] = {}
    for p in pitches:
        members_by_pc.setdefault(p.pc, []).append(p)
    # Compatibilité écrite : établie seulement sous graphie de source.
    written_by_triad: dict[TriadFacts, tuple[bool, list[str], Pitch | None, Pitch | None]] = {}
    for triad in matching:
        root_pitches = tuple(members_by_pc.get(triad.root_pc, ()))
        third_pitches = tuple(members_by_pc.get(triad.third_pc, ()))
        fourths = []
        sixths = []
        for rp in root_pitches:
            wi = written_interval(bass, rp)
            if simple_number(wi.number) == 4 and wi.direction == 1:
                fourths.append(rp)
        for tp in third_pitches:
            wi = written_interval(bass, tp)
            if simple_number(wi.number) == 6 and wi.direction == 1:
                sixths.append(tp)
        treasons: list[str] = []
        if not fourths:
            treasons.append(
                f"aucune quarte écrite au-dessus de {bass.full_name} vers la fondamentale"
            )
        if not sixths:
            treasons.append(
                f"aucune sixte écrite au-dessus de {bass.full_name} vers la tierce"
            )
        written_by_triad[triad] = (
            not treasons,
            treasons,
            fourths[0] if fourths else None,
            sixths[0] if sixths else None,
        )

    if slice.spelling_status != "source":
        # Graphie convention : la compatibilité écrite n'est jamais établie,
        # et son absence ne refuse pas la collection sonnante.
        written_compatible: bool | None = None
        first = matching[0]
        _, _, fourth, sixth = written_by_triad[first]
        figure = SixFourFigure(
            slice=slice,
            triad=first,
            bass=bass,
            root_pitches=tuple(members_by_pc.get(first.root_pc, ())),
            third_pitches=tuple(members_by_pc.get(first.third_pc, ())),
            written_fourth=fourth,
            written_sixth=sixth,
            doublings=dict(slice.doublings),
            written_compatible=None,
            spelling_status=slice.spelling_status,
        )
        return FigureVerdict(
            sounding_exact,
            ("figure triadique exacte 6/4 (collection sonnante)",),
            extras,
            matching,
            figure,
            sounding_exact=sounding_exact,
            written_compatible=written_compatible,
            judge=judge,
        )

    figure_readings: list[SixFourFigure] = []
    for triad in matching:
        compatible, treasons, fourth, sixth = written_by_triad[triad]
        if judge == "written" and not compatible:
            reasons.extend(treasons)
            continue
        figure_readings.append(
            SixFourFigure(
                slice=slice,
                triad=triad,
                bass=bass,
                root_pitches=tuple(members_by_pc.get(triad.root_pc, ())),
                third_pitches=tuple(members_by_pc.get(triad.third_pc, ())),
                written_fourth=fourth,
                written_sixth=sixth,
                doublings=dict(slice.doublings),
                written_compatible=compatible,
                spelling_status=slice.spelling_status,
            )
        )
    if not figure_readings:
        return FigureVerdict(
            False,
            tuple(reasons),
            extras,
            matching,
            sounding_exact=sounding_exact,
            written_compatible=False,
            judge=judge,
        )
    return FigureVerdict(
        True,
        ("figure triadique exacte 6/4",),
        extras,
        matching,
        figure_readings[0],
        sounding_exact=sounding_exact,
        written_compatible=figure_readings[0].written_compatible,
        judge=judge,
    )


@dataclass(frozen=True, slots=True)
class BassGroup:
    """Regroupement littéral à grave enregistré constant."""

    bass: Pitch
    slices: tuple[Slice, ...]
    figures: tuple[SixFourFigure, ...]
    refusals: tuple[FigureVerdict, ...]

    @property
    def count(self) -> int:
        return len(self.figures)

    def as_dict(self) -> dict:
        return {
            "bass": self.bass.full_name,
            "slices": len(self.slices),
            "figures": [f.as_dict() for f in self.figures],
            "refusals": [v.as_dict() for v in self.refusals if not v.is_exact],
        }


def inventory_constant_bass(
    slices: Sequence[Slice], judge: FigureJudge = "written"
) -> tuple[BassGroup, ...]:
    """Inventaire littéral : tranches regroupées par basse enregistrée constante.

    Seules les tranches **exactes** alimentent l'inventaire de figures ; les
    refus sont conservés par groupe sans être effacés. ``judge`` est transmis
    à ``exact_six_four`` (défaut historique ``written`` ; ``sounding`` pour
    les témoins MIDI à graphie convention).
    """
    by_bass: dict[int, list[Slice]] = {}
    basses: dict[int, Pitch] = {}
    for sl in slices:
        b = sl.bass_pitch
        by_bass.setdefault(b.midi, []).append(sl)
        basses[b.midi] = b
    groups: list[BassGroup] = []
    for midi in sorted(by_bass):
        figures: list[SixFourFigure] = []
        refusals: list[FigureVerdict] = []
        for sl in by_bass[midi]:
            verdict = exact_six_four(sl, judge=judge)
            if verdict.is_exact and verdict.figure is not None:
                figures.append(verdict.figure)
            else:
                refusals.append(verdict)
        groups.append(
            BassGroup(
                bass=basses[midi],
                slices=tuple(by_bass[midi]),
                figures=tuple(figures),
                refusals=tuple(refusals),
            )
        )
    return tuple(groups)
