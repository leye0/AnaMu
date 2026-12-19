"""Emprunts modaux et échange majeur/mineur (sujet hérité H09).

Élargit les fenêtres d'emprunt déjà attestées (``iv`` et ``bVI`` en contexte
candidat de do majeur) à **tous les degrés empruntés**, et distingue
**inflexion / appliquée / emprunt / modulation** sans jamais forcer une
classification.

Deux niveaux, tous deux purs (aucune I/O) :

- le **catalogue d'échange** (``exchange_catalog``) liste, pour un centre
  déclaré (tonique + mode), les accords diatoniques d'un mode voisin sur la
  même tonique mais absents des variantes du centre : échange majeur/mineur
  (ionien ↔ éolien) et emprunts modaux (dorien, phrygien, mixolydien, lydien) ;
- la **classification d'un événement** (``classify_chord``) propose des
  lectures **concurrentes** — diatonique, inflexion, appliquée, emprunt,
  modulation, indéterminé — chacune avec son état d'observation
  (``supported`` / ``candidate`` / ``inconclusive``). Quand les preuves
  manquent, ``undetermined`` est préféré à un chiffrage forcé.

Règles de non-surinterprétation, dérivées du parcours historique
(``tonal-mode-relations``) :

- un accord expliqué par une **variante du centre** (mineur naturel,
  harmonique ou mélodique) n'est pas un emprunt — ex. ``G7`` en do mineur
  reste diatonique du mineur harmonique ;
- une dominante appliquée n'installe **pas** à elle seule un nouveau centre ;
- une médiante chromatique ou une lecture concurrente n'est **pas** une
  modulation sans appui cadentiel.

Limite déclarée : la confrontation aux partitions notées (« avec partition »)
n'est pas exécutée ici — le chantier travaille sur données symboliques ; la
validation sur lecteur MIDI/MusicXML reste à faire quand le moteur historique
sera importé.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .chords import QUALITY_INTERVALS, Chord, parse_chord
from .degrees import (
    degree_alteration,
    degrees_for_pc,
    diatonic_quality,
    mode_by_name,
    scale_pcs,
)
from .function import RomanChord

__all__ = [
    "EXCHANGE_SOURCES",
    "PARALLEL_MODES",
    "BorrowedDegree",
    "BorrowingReport",
    "ChordPhenomena",
    "ExchangeCatalog",
    "Phenomenon",
    "PhenomenonReading",
    "analyze_borrowings",
    "classify_chord",
    "exchange_catalog",
    "home_variant_modes",
    "is_home_explained",
]

#: Modes sources de l'échange sur la même tonique (emprunts modaux compris).
EXCHANGE_SOURCES: tuple[str, ...] = (
    "aeolian",
    "ionian",
    "dorian",
    "phrygian",
    "mixolydian",
    "lydian",
)

#: Paires de l'échange majeur/mineur strict.
PARALLEL_MODES: dict[str, str] = {
    "ionian": "aeolian",
    "aeolian": "ionian",
    "major": "aeolian",
    "natural_minor": "ionian",
}

#: Variantes du mineur (noms canoniques du registre) : degrés variables (H08),
#: jamais comptées comme emprunt.
_MINOR_FAMILY: tuple[str, ...] = ("aeolian", "harmonic_minor", "melodic_minor")
_MAJOR_FAMILY: tuple[str, ...] = ("ionian",)

_MAJOR_DEGREE_OFFSETS = (0, 2, 4, 5, 7, 9, 11)

NO_DATA = "no_data"
INCONCLUSIVE = "inconclusive"
SUPPORTED = "supported"
CANDIDATE = "candidate"
UNKNOWN = "unknown"


def home_variant_modes(home_mode: str) -> tuple[str, ...]:
    """Variantes qui expliquent un accord sans emprunt pour un centre donné.

    Un centre majeur (ionien) n'a qu'une variante ; un centre mineur couvre ses
    degrés variables (naturel, harmonique, mélodique) ; un mode modal reste seul.
    """
    resolved = mode_by_name(home_mode)
    if resolved.name in _MINOR_FAMILY:
        return _MINOR_FAMILY
    if resolved.name in _MAJOR_FAMILY:
        return _MAJOR_FAMILY
    return (resolved.name,)


def _as_chord(item: Chord | str) -> Chord:
    return item if isinstance(item, Chord) else parse_chord(item)


def is_home_explained(
    chord: Chord | str | None,
    tonic_pc: int,
    home_mode: str,
    *,
    root_pc: int | None = None,
    quality: str | None = None,
) -> bool:
    """Vrai si une variante du centre explique l'accord (racine + qualité exactes)."""
    if chord is not None:
        target = _as_chord(chord)
        root_pc = target.root_pc if root_pc is None else root_pc
        quality = target.quality if quality is None else quality
        size = target.size if target.size in (3, 4) else 4
    else:
        if root_pc is None or quality is None:
            raise ValueError("root_pc et quality sont requis sans accord")
        size = len(QUALITY_INTERVALS[quality])
    assert root_pc is not None and quality is not None
    for name in home_variant_modes(home_mode):
        variant = mode_by_name(name)
        if root_pc % 12 not in scale_pcs(tonic_pc, variant):
            continue
        if diatonic_quality(tonic_pc, variant, root_pc % 12, size=size) == quality:
            return True
    return False


@dataclass(frozen=True, slots=True)
class BorrowedDegree:
    """Degré emprunté : accord diatonique d'un mode voisin, absent du centre."""

    degree: int
    alteration: int
    quality: str
    source_modes: tuple[str, ...]
    family: str  # "major_minor" | "modal"
    label: str

    @property
    def size(self) -> int:
        return len(QUALITY_INTERVALS[self.quality])

    @property
    def root_offset(self) -> int:
        """Distance en demi-tons depuis la tonique (graphie du mode source)."""
        return (self.alteration + _MAJOR_DEGREE_OFFSETS[self.degree - 1]) % 12

    def as_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "degree": self.degree,
            "alteration": self.alteration,
            "quality": self.quality,
            "source_modes": list(self.source_modes),
            "family": self.family,
        }


@dataclass(frozen=True, slots=True)
class ExchangeCatalog:
    """Catalogue des degrés empruntés d'un centre (tonique + mode)."""

    tonic_pc: int
    home_mode: str
    entries: tuple[BorrowedDegree, ...]

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(entry.label for entry in self.entries)

    def for_family(self, family: str) -> tuple[BorrowedDegree, ...]:
        return tuple(e for e in self.entries if e.family == family)

    def find(self, root_pc: int, quality: str) -> tuple[BorrowedDegree, ...]:
        """Entrées dont la fondamentale et la qualité cadrent avec l'accord."""
        wanted = root_pc % 12
        return tuple(
            entry
            for entry in self.entries
            if (self.tonic_pc + entry.root_offset) % 12 == wanted and entry.quality == quality
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "home": f"{self.tonic_pc}/{self.home_mode}",
            "entries": [e.as_dict() for e in self.entries],
        }


def exchange_catalog(tonic_pc: int, home_mode: str) -> ExchangeCatalog:
    """Catalogue des degrés empruntés : diatoniques d'un mode voisin, pas du centre.

    L'échange majeur/mineur (``family = major_minor``) couvre ionien ↔ éolien ;
    les autres sources (dorien, phrygien, mixolydien, lydien) sont des emprunts
    modaux (``family = modal``). Un accord déjà expliqué par une variante du
    centre (mineur harmonique, mélodique, ...) est **exclu** : il n'est pas un
    emprunt. Une entrée par identité (degré, altération, qualité) : les
    triades et les septièmes empruntées sont listées séparément.
    """
    resolved = mode_by_name(home_mode)
    home_label = resolved.name
    parallel = PARALLEL_MODES.get(home_label)
    variants = home_variant_modes(home_label)

    merged: dict[tuple[int, int, str], dict[str, object]] = {}
    for source_name in EXCHANGE_SOURCES:
        source = mode_by_name(source_name)
        if source.name in variants:
            continue
        for degree in 1, 2, 3, 4, 5, 6, 7:
            root_pc = (tonic_pc + source.intervals[degree - 1]) % 12
            for size in (3, 4):
                quality = diatonic_quality(tonic_pc, source, root_pc, size=size)
                if quality is None:
                    continue
                if is_home_explained(
                    None, tonic_pc, home_label, root_pc=root_pc, quality=quality
                ):
                    continue
                alteration = degree_alteration(source, degree)
                key = (degree, alteration, quality)
                slot = merged.setdefault(
                    key,
                    {
                        "degree": degree,
                        "alteration": alteration,
                        "quality": quality,
                        "sources": [],
                    },
                )
                sources: list[str] = slot["sources"]  # type: ignore[assignment]
                if source.name not in sources:
                    sources.append(source.name)

    entries: list[BorrowedDegree] = []
    for key in sorted(merged):
        slot = merged[key]
        degree: int = slot["degree"]  # type: ignore[assignment]
        alteration: int = slot["alteration"]  # type: ignore[assignment]
        quality: str = slot["quality"]  # type: ignore[assignment]
        sources_t = tuple(sorted(slot["sources"]))  # type: ignore[arg-type]
        family = "major_minor" if parallel is not None and parallel in sources_t else "modal"
        entries.append(
            BorrowedDegree(
                degree=degree,
                alteration=alteration,
                quality=quality,
                source_modes=sources_t,
                family=family,
                label=RomanChord(degree=degree, alteration=alteration, quality=quality).label(),
            )
        )
    return ExchangeCatalog(tonic_pc=tonic_pc, home_mode=home_label, entries=tuple(entries))

# ---------------------------------------------------------------------------
# Classification d'un événement : inflexion, appliquée, emprunt, modulation
# ---------------------------------------------------------------------------


class Phenomenon(str, Enum):
    """Phénomène harmonique distingué par H09 (lectures concurrentes possibles)."""

    DIATONIC = "diatonic"
    INFLEXION = "inflexion"
    APPLIED = "applied"
    BORROWING = "borrowing"
    MODULATION = "modulation"
    UNDETERMINED = "undetermined"

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


_PHENOMENON_PRIORITY = (
    (Phenomenon.DIATONIC, SUPPORTED),
    (Phenomenon.MODULATION, SUPPORTED),
    (Phenomenon.BORROWING, SUPPORTED),
    (Phenomenon.APPLIED, SUPPORTED),
    (Phenomenon.INFLEXION, SUPPORTED),
    (Phenomenon.BORROWING, CANDIDATE),
    (Phenomenon.APPLIED, CANDIDATE),
    (Phenomenon.INFLEXION, CANDIDATE),
    (Phenomenon.MODULATION, CANDIDATE),
    (Phenomenon.UNDETERMINED, INCONCLUSIVE),
)


@dataclass(frozen=True, slots=True)
class PhenomenonReading:
    """Lecture d'un phénomène, avec preuves et état d'observation."""

    phenomenon: str
    status: str
    evidence: tuple[str, ...]
    label: str = "—"
    source_modes: tuple[str, ...] = ()
    target_pc: int | None = None
    target_degree: int | None = None
    note: str = ""

    def as_dict(self) -> dict[str, object]:
        return {
            "phenomenon": self.phenomenon,
            "status": self.status,
            "label": self.label,
            "source_modes": list(self.source_modes),
            "target_pc": self.target_pc,
            "target_degree": self.target_degree,
            "note": self.note,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class ChordPhenomena:
    """Toutes les lectures d'un accord pour un centre : jamais une seule imposée."""

    index: int
    chord: Chord
    readings: tuple[PhenomenonReading, ...]

    @property
    def primary(self) -> PhenomenonReading | None:
        """Lecture prioritaire selon l'ordre strict (diatonique > ... > indéterminé)."""
        for phenomenon, status in _PHENOMENON_PRIORITY:
            for reading in self.readings:
                if reading.phenomenon == phenomenon and reading.status == status:
                    return reading
        return self.readings[0] if self.readings else None

    def of(self, phenomenon: str | Phenomenon) -> tuple[PhenomenonReading, ...]:
        wanted = phenomenon.value if isinstance(phenomenon, Phenomenon) else phenomenon
        return tuple(r for r in self.readings if r.phenomenon == wanted)

    @property
    def symbol(self) -> str:
        return self.chord.symbol or str(self.chord.root)

    def as_dict(self) -> dict[str, object]:
        primary = self.primary
        return {
            "index": self.index,
            "chord": self.symbol,
            "primary": None if primary is None else primary.as_dict(),
            "readings": [r.as_dict() for r in self.readings],
        }


def _diatonic_label(chord: Chord, tonic_pc: int, mode_name: str) -> tuple[str, str] | None:
    """(libellé chiffré, mode explicatif) de l'accord pour une variante du centre."""
    variant = mode_by_name(mode_name)
    size = chord.size if chord.size in (3, 4) else 4
    quality = diatonic_quality(tonic_pc, variant, chord.root_pc, size=size)
    if quality != chord.quality:
        return None
    degrees = degrees_for_pc(tonic_pc, variant, chord.root_pc)
    if not degrees:
        return None
    alteration = degree_alteration(variant, degrees[0])
    label = RomanChord(degree=degrees[0], alteration=alteration, quality=chord.quality).label()
    return label, variant.name


def _home_diatonic_variant(chord: Chord, tonic_pc: int, home_mode: str) -> tuple[str, str] | None:
    for name in home_variant_modes(home_mode):
        found = _diatonic_label(chord, tonic_pc, name)
        if found is not None:
            return found
    return None


def _pc_delta(a: Chord, b: Chord) -> tuple[int, int]:
    """(taille commune, nombre de hauteur remplacée) entre deux accords."""
    left, right = a.pitch_classes, b.pitch_classes
    common = len(left & right)
    return max(len(left), len(right)), max(len(left), len(right)) - common


def _inflexion_target(chord: Chord, tonic_pc: int, home_mode: str) -> tuple[str, str] | None:
    """Accord diatonique du centre sur la même fondamentale, si altération d'une hauteur."""
    variant = mode_by_name(home_mode)
    size = chord.size if chord.size in (3, 4) else 4
    quality = diatonic_quality(tonic_pc, variant, chord.root_pc, size=size)
    if quality is None or quality == chord.quality:
        return None
    reference = Chord(root=chord.root, quality=quality)
    _, replaced = _pc_delta(chord, reference)
    if replaced != 1:
        return None
    degrees = degrees_for_pc(tonic_pc, variant, chord.root_pc)
    if not degrees:
        return None
    alteration = degree_alteration(variant, degrees[0])
    label = RomanChord(degree=degrees[0], alteration=alteration, quality=quality).label()
    return label, quality


def classify_chord(
    chord: Chord | str,
    tonic_pc: int,
    home_mode: str,
    *,
    index: int = 0,
    previous: Chord | str | None = None,
    following: Chord | str | None = None,
    home_supported: bool = True,
    catalog: ExchangeCatalog | None = None,
    foreign_region: tuple[tuple[int, str], str] | None = None,
) -> ChordPhenomena:
    """Lectures concurrentes d'un accord pour un centre : diatonique, inflexion,
    appliquée, emprunt, modulation, indéterminé.

    Aucune lecture n'est fabriquée :

    - **diatonique** : une variante du centre (mineur naturel/harmonique/mélodique
      compris) explique racine et qualité ;
    - **emprunt** : l'accord figure au catalogue d'échange du centre ; ``supported``
      si le centre est soutenu et qu'un voisin immédiat revient au centre ;
    - **appliquée** : fondamentale à 7 demi-tons d'un degré du centre (V/x) ou
      sensible de ce degré (vii°/x) ; ``supported`` seulement si l'arrivée sur la
      cible est observée sur l'accord suivant — une appliquée n'installe jamais
      à elle seule un nouveau centre ;
    - **inflexion** : fondamentale diatonique, qualité altérée d'une seule hauteur
      par rapport à l'accord diatonique du même degré ;
    - **modulation** : seulement si une région étrangère est passée par l'appelant
      (``foreign_region``) et que l'accord y est diatonique ;
    - **indéterminé** : sinon, sans lecture forcée.
    """
    target = _as_chord(chord)
    prev = _as_chord(previous) if previous is not None else None
    nxt = _as_chord(following) if following is not None else None
    if catalog is None:
        catalog = exchange_catalog(tonic_pc, home_mode)

    readings: list[PhenomenonReading] = []

    home = _home_diatonic_variant(target, tonic_pc, home_mode)
    home_neighbor = (prev is not None and is_home_explained(prev, tonic_pc, home_mode)) or (
        nxt is not None and is_home_explained(nxt, tonic_pc, home_mode)
    )

    if home is not None:
        label, variant = home
        evidence = [f"diatonique de {variant} pour le centre déclaré"]
        if variant != mode_by_name(home_mode).name:
            evidence.append(f"variante du centre ({variant}) — pas un emprunt")
        readings.append(
            PhenomenonReading(
                phenomenon=Phenomenon.DIATONIC,
                status=SUPPORTED,
                evidence=tuple(evidence),
                label=label,
                source_modes=(variant,),
            )
        )
    else:
        matches = catalog.find(target.root_pc, target.quality)
        if matches:
            entry = matches[0]
            evidence = [
                f"diatonique de {', '.join(entry.source_modes)}",
                "absent des variantes du centre",
            ]
            if home_supported:
                evidence.append("centre soutenu par le contexte")
            if home_neighbor:
                evidence.append("voisin immédiat de retour au centre")
            status = SUPPORTED if home_supported and home_neighbor else CANDIDATE
            if not home_supported:
                evidence.append("centre non soutenu — lecture concurrente seulement")
            readings.append(
                PhenomenonReading(
                    phenomenon=Phenomenon.BORROWING,
                    status=status,
                    evidence=tuple(evidence),
                    label=entry.label,
                    source_modes=entry.source_modes,
                    note=f"emprunt {entry.family}",
                )
            )

        # Appliquée : V/x (fondamentale = cible + 7) ou vii°/x (sensible de la cible).
        targets: list[tuple[int, int, str]] = []
        if target.quality in ("dom7", "maj"):
            targets.append(((target.root_pc - 7) % 12, 0, "V"))
        if target.quality in ("dim", "dim7"):
            targets.append(((target.root_pc + 1) % 12, 0, "vii"))
        home_variant = mode_by_name(home_mode)
        for target_pc, _, kind in targets:
            degrees = degrees_for_pc(tonic_pc, home_variant, target_pc)
            if not degrees:
                continue
            degree = degrees[0]
            alteration = degree_alteration(home_variant, degree)
            arrival = nxt is not None and nxt.root_pc == target_pc
            evidence = [
                f"fondamentale à {'7 demi-tons de' if kind == 'V' else 'un demi-ton sous'} "
                f"la cible",
                f"cible = degré {roman_for_degree_label(degree, alteration)} du centre",
            ]
            if arrival:
                evidence.append("arrivée observée sur la cible")
            else:
                evidence.append("arrivée non observée sur l'accord suivant")
            readings.append(
                PhenomenonReading(
                    phenomenon=Phenomenon.APPLIED,
                    status=SUPPORTED if arrival else CANDIDATE,
                    evidence=tuple(evidence),
                    label=(
                        f"{'V' if kind == 'V' else 'vii°'}/"
                        f"{roman_for_degree_label(degree, alteration, minor=True)}"
                    ),
                    target_pc=target_pc,
                    target_degree=degree,
                    note="dominante appliquée — n'installe pas de nouveau centre",
                )
            )

        # Inflexion : fondamentale diatonique, une seule hauteur altérée.
        inflexion = _inflexion_target(target, tonic_pc, home_mode)
        if inflexion is not None:
            ref_label, ref_quality = inflexion
            local = (
                prev is not None
                and nxt is not None
                and is_home_explained(prev, tonic_pc, home_mode)
                and is_home_explained(nxt, tonic_pc, home_mode)
            )
            evidence = [
                "fondamentale diatonique du centre",
                f"une seule hauteur altérée par rapport à {ref_label} ({ref_quality})",
            ]
            if local:
                evidence.append("encadrée par deux accords du centre")
            readings.append(
                PhenomenonReading(
                    phenomenon=Phenomenon.INFLEXION,
                    status=SUPPORTED if local else CANDIDATE,
                    evidence=tuple(evidence),
                    label=ref_label,
                    note="inflexion chromatique locale",
                )
            )

    # Modulation : seulement si une région étrangère est observée par l'appelant.
    if foreign_region is not None:
        (region_tonic, region_mode), region_status = foreign_region
        if (region_tonic, region_mode) != (tonic_pc, mode_by_name(home_mode).name):
            region_label = _home_diatonic_variant(target, region_tonic, region_mode)
            if region_label is not None or is_home_explained(target, region_tonic, region_mode):
                label = region_label[0] if region_label is not None else "—"
                readings.append(
                    PhenomenonReading(
                        phenomenon=Phenomenon.MODULATION,
                        status=SUPPORTED if region_status == SUPPORTED else CANDIDATE,
                        evidence=(
                            f"région étrangère observée ({region_tonic}/{region_mode})",
                            f"diatonique de cette région ({label})",
                        ),
                        label=label,
                        note="région confirmée — pas un simple emprunt",
                    )
                )

    if not readings:
        readings.append(
            PhenomenonReading(
                phenomenon=Phenomenon.UNDETERMINED,
                status=INCONCLUSIVE,
                evidence=(
                    "ni diatonique, ni emprunté, ni appliqué, ni inflexion d'une hauteur",
                ),
                note="aucune lecture forcée",
            )
        )

    return ChordPhenomena(index=index, chord=target, readings=tuple(readings))


def roman_for_degree_label(degree: int, alteration: int = 0, minor: bool = False) -> str:
    return RomanChord(degree=degree, alteration=alteration, quality="min" if minor else "maj").label()
