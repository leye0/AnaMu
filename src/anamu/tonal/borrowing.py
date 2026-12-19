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