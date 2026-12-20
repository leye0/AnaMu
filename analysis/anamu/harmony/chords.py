"""Vocabulaire accordial et chiffrage romain — C03 (D01).

Deux representations distinctes et convertibles :

- `Chord` : absolu (classe de hauteur de la fondamentale, qualite, basse) ;
- `RomanChord` : relatif a une tonalite (degre, alteration, qualite,
  renversement, dominante secondaire). C'est l'objet que l'analyse
  fonctionnelle consomme.

Le reconnaisseur `recognize` part d'un ensemble de classes de hauteur (un
accord sonne) et rend la lecture la mieux etayee par le vocabulaire ; il
declare l'ambiguite au lieu de trancher silencieusement.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from anamu.harmony.pitch import Key, accidental, pc


class Quality(str, Enum):
    MAJ = "maj"
    MIN = "min"
    DIM = "dim"
    AUG = "aug"
    DOM7 = "dom7"
    MAJ7 = "maj7"
    MIN7 = "min7"
    DIM7 = "dim7"
    HALFDIM7 = "halfdim7"
    #: dominantes alterees emblematiques du jazz (quatre tons, couvrables
    #: en quatre voix) : la quinte est omise au profit de la b9 / de la #9 ;
    #: en 7sus4 la tierce majeure est remplacee par la quarte suspendue.
    DOM7B9 = "dom7b9"
    DOM7SHARP9 = "dom7#9"
    DOM7SUS4 = "dom7sus4"
    #: sixtes augmentees : fondamentale = 6e degre (b6 en majeur, 6 en mineur),
    #: intervalle de 6te aug. (0, 10) resolu en octave sur le 5e degre
    ITA6 = "ita6"
    GER6 = "ger6"
    FRA6 = "fra6"


#: intervalles depuis la fondamentale, en demi-tons
INTERVALS: dict[Quality, tuple[int, ...]] = {
    Quality.MAJ: (0, 4, 7),
    Quality.MIN: (0, 3, 7),
    Quality.DIM: (0, 3, 6),
    Quality.AUG: (0, 4, 8),
    Quality.DOM7: (0, 4, 7, 10),
    Quality.MAJ7: (0, 4, 7, 11),
    Quality.MIN7: (0, 3, 7, 10),
    Quality.DIM7: (0, 3, 6, 9),
    Quality.HALFDIM7: (0, 3, 6, 10),
    # 1, 3, b7 puis b9 (13) / #9 (15) : la 9 alteree tient lieu de quinte
    Quality.DOM7B9: (0, 4, 10, 13),
    Quality.DOM7SHARP9: (0, 4, 10, 15),
    # 7sus4 : 1, 4 suspendue, 5, b7 (pas de tierce)
    Quality.DOM7SUS4: (0, 5, 7, 10),
    # b6/1/#4 puis ajouts : It = {0, 4, 10}, Ger = + b3 {0, 4, 7, 10}
    # (enharmonique d'une septieme de dominante), Fra = + 2 {0, 4, 6, 10}
    Quality.ITA6: (0, 4, 10),
    Quality.GER6: (0, 4, 7, 10),
    Quality.FRA6: (0, 4, 6, 10),
}

TRIADS: tuple[Quality, ...] = (Quality.MAJ, Quality.MIN, Quality.DIM, Quality.AUG)
SEVENTHS: tuple[Quality, ...] = (
    Quality.DOM7,
    Quality.MAJ7,
    Quality.MIN7,
    Quality.DIM7,
    Quality.HALFDIM7,
    Quality.DOM7B9,
    Quality.DOM7SHARP9,
    Quality.DOM7SUS4,
)
#: variantes de dominante a alteration emblematique (jazz) : b9, #9, sus4.
#: Leur lecture fonctionnelle est DOMINANT (cf. `harmony.functions`).
ALTERED_DOMINANTS: tuple[Quality, ...] = (
    Quality.DOM7B9,
    Quality.DOM7SHARP9,
    Quality.DOM7SUS4,
)

#: suffixe de chiffrage des dominantes alterees (apres la figure de basse)
ALTERED_DOMINANT_SUFFIXES: dict[Quality, str] = {
    Quality.DOM7B9: "b9",
    Quality.DOM7SHARP9: "#9",
    Quality.DOM7SUS4: "sus4",
}
AUG_SIXTHS: tuple[Quality, ...] = (Quality.ITA6, Quality.GER6, Quality.FRA6)

#: libelle canonique des sixtes augmentees
AUG6_LABELS: dict[Quality, str] = {
    Quality.ITA6: "It+6",
    Quality.GER6: "Ger+6",
    Quality.FRA6: "Fr+6",
}

#: triade de reference d'une septieme (classement des candidats)
_BASE_OF: dict[Quality, Quality] = {
    Quality.DOM7: Quality.MAJ,
    Quality.MAJ7: Quality.MAJ,
    Quality.MIN7: Quality.MIN,
    Quality.DIM7: Quality.DIM,
    Quality.HALFDIM7: Quality.DIM,
    # famille dominante : MAJ sert de triade de reference (casse et rang de
    # vocabulaire) ; 7sus4 n'a pas de tierce, ce n'est pas une triade majeure
    Quality.DOM7B9: Quality.MAJ,
    Quality.DOM7SHARP9: Quality.MAJ,
    Quality.DOM7SUS4: Quality.MAJ,
}

#: figure de basse par renversement
TRIAD_FIGURES: tuple[str, ...] = ("", "6", "6/4")
SEVENTH_FIGURES: tuple[str, ...] = ("7", "6/5", "4/3", "4/2")

#: vocabulaire etayable : (deg alteration, qualite de base) admis en etiquette.
#: Les dominantes secondaires passent par `secondary` et sont classees avant
#: les chromatismes a une alteration.
CHROMATIC_VOCAB: frozenset[tuple[int, int, Quality]] = frozenset(
    {
        # diatoniques majeurs
        (1, 0, Quality.MAJ),
        (2, 0, Quality.MIN),
        (3, 0, Quality.MIN),
        (4, 0, Quality.MAJ),
        (5, 0, Quality.MAJ),
        (6, 0, Quality.MIN),
        (7, 0, Quality.DIM),
        # diatoniques mineurs (gamme naturelle + V harmonique)
        (1, 0, Quality.MIN),
        (2, 0, Quality.DIM),
        (3, 0, Quality.MAJ),
        (4, 0, Quality.MIN),
        (5, 0, Quality.MIN),  # v modal
        (6, 0, Quality.MAJ),
        (7, -1, Quality.MAJ),  # bVII naturel du mineur / emprunt modal
        # emprunts et chromatismes documentes
        (2, -1, Quality.MAJ),  # napolitaine bII
        (4, -1, Quality.MAJ),  # bIV (emprunt)
        (6, -1, Quality.MAJ),  # bVI (emprunt au majeur)
        (3, -1, Quality.MAJ),  # bIII (emprunt)
        (7, -1, Quality.MIN),  # vii mineur modal
        (2, 1, Quality.MIN),  # #ii emprunte
        (5, -1, Quality.MAJ),  # bV (rare, transgression assumee)
        # sixtes augmentees : fondamentale b6 (majeur) / 6 (mineur)
        (6, -1, Quality.ITA6),
        (6, -1, Quality.GER6),
        (6, -1, Quality.FRA6),
        (6, 0, Quality.ITA6),
        (6, 0, Quality.GER6),
        (6, 0, Quality.FRA6),
    }
)

#: chiffres romains par degre (1..7)
ROMAN_NUMERALS: tuple[str, ...] = ("I", "II", "III", "IV", "V", "VI", "VII")
_ROMAN = {numeral: index + 1 for index, numeral in enumerate(ROMAN_NUMERALS)}


def base_quality(quality: Quality) -> Quality:
    """Triade de reference d'une qualite (DOM7 -> MAJ, HALFDIM7 -> DIM...)."""
    return _BASE_OF.get(quality, quality)


def is_seventh(quality: Quality) -> bool:
    return quality in SEVENTHS


def default_quality(key: Key, degree: int) -> Quality:
    """Qualite attendue du degre dans le mode (V harmonique en mineur)."""
    if key.mode == "major":
        table = {
            1: Quality.MAJ, 2: Quality.MIN, 3: Quality.MIN, 4: Quality.MAJ,
            5: Quality.MAJ, 6: Quality.MIN, 7: Quality.DIM,
        }
    else:
        table = {
            1: Quality.MIN, 2: Quality.DIM, 3: Quality.MAJ, 4: Quality.MIN,
            5: Quality.MAJ, 6: Quality.MAJ, 7: Quality.DIM,
        }
    return table[degree]


def harmonic_alter(key: Key, degree: int, alter: int) -> int:
    """Alteration effective : le degre 7 du mineur est sensible par defaut."""
    if key.mode == "minor" and degree == 7 and alter == 0:
        return 1
    return alter


@dataclass(frozen=True, slots=True)
class Chord:
    """Accord absolu : fondamentale + qualite + basse (renversement)."""

    root: int
    quality: Quality
    bass: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "root", pc(self.root))
        if self.bass is not None:
            bass = pc(self.bass)
            object.__setattr__(self, "bass", None if bass == self.root else bass)

    @property
    def intervals(self) -> tuple[int, ...]:
        return INTERVALS[self.quality]

    @property
    def pcs(self) -> tuple[int, ...]:
        return tuple(pc(self.root + step) for step in self.intervals)

    @property
    def bass_pc(self) -> int:
        return self.root if self.bass is None else self.bass

    @property
    def inversion(self) -> int:
        """Index (0..3) de la basse dans l'accord ; -1 si la basse est etrangere."""
        try:
            return self.pcs.index(self.bass_pc)
        except ValueError:
            return -1

    @property
    def has_seventh(self) -> bool:
        return is_seventh(self.quality)

    def with_bass(self, bass: int) -> Chord:
        return Chord(root=self.root, quality=self.quality, bass=pc(bass))

    def to_dict(self) -> dict[str, object]:
        return {"root": self.root, "quality": self.quality.value, "bass": self.bass_pc}


@dataclass(frozen=True, slots=True)
class RomanChord:
    """Chiffrage relatif : degre + alteration + qualite + renversement.

    `secondary` est le degre cible d'une dominante secondaire ("V/V" -> "V").
    """

    degree: int
    alter: int = 0
    quality: Quality = Quality.MAJ
    inversion: int = 0
    secondary: str = ""
    neapolitan: bool = False

    def __post_init__(self) -> None:
        if self.degree < 1 or self.degree > 7:
            raise ValueError(f"degres attendus entre 1 et 7: {self.degree}")
        if self.inversion < 0:
            raise ValueError("renversement négatif")

    @property
    def is_seventh(self) -> bool:
        return is_seventh(self.quality)

    @property
    def figure(self) -> str:
        if self.is_seventh:
            if self.quality is Quality.MAJ7:
                if self.inversion == 0:
                    return "maj7"
                return "maj" + SEVENTH_FIGURES[min(self.inversion, len(SEVENTH_FIGURES) - 1)]
            figure = SEVENTH_FIGURES[min(self.inversion, len(SEVENTH_FIGURES) - 1)]
            suffix = ALTERED_DOMINANT_SUFFIXES.get(self.quality, "")
            return figure + suffix
        return TRIAD_FIGURES[min(self.inversion, len(TRIAD_FIGURES) - 1)]

    @property
    def is_altered_dominant(self) -> bool:
        """Dominante alteree jazz (7b9, 7#9, 7sus4), primaire ou secondaire."""
        return self.quality in ALTERED_DOMINANTS

    @property
    def function_degree(self) -> int:
        """Degre porteur de la fonction (la cible d'une dominante secondaire)."""
        if self.secondary:
            return _ROMAN[self.secondary]
        return self.degree

    @property
    def is_neapolitan(self) -> bool:
        """Napolitaine : triade majeure sur bII, hors dominante secondaire.

        Une septieme sur bII (`bII7`, sixte augmentee allemande equivalente)
        n'est **pas** une napolitaine.
        """
        if self.neapolitan:
            return True
        return (
            self.degree == 2
            and self.alter == -1
            and base_quality(self.quality) is Quality.MAJ
            and not is_seventh(self.quality)
            and not self.secondary
        )

    @property
    def is_augmented_sixth(self) -> bool:
        """Sixte augmentee (italienne, allemande, francaise) hors dominante secondaire."""
        return self.quality in AUG_SIXTHS and not self.secondary

    def label(self) -> str:
        """Chiffrage lisible : `bII6`, `V7`, `V7b9`, `V7#9`, `V7sus4`, `vii°7`, `V6/5`, `V/V`, `N6`, `Ger+6`."""
        numeral = ROMAN_NUMERALS[self.degree - 1]
        if self.is_neapolitan and not self.secondary and not self.is_seventh:
            return "N" if self.inversion == 0 else "N6"
        if self.is_augmented_sixth:
            return AUG6_LABELS[self.quality]
        if base_quality(self.quality) in (Quality.MAJ, Quality.AUG):
            head = accidental(self.alter) + numeral
        else:
            head = (accidental(self.alter) + numeral).lower()
        marks = {
            Quality.DIM: "°",
            Quality.AUG: "+",
            Quality.HALFDIM7: "ø",
            Quality.DIM7: "°",
        }
        text = head + marks.get(self.quality, "") + self.figure
        if self.secondary:
            text += f"/{self.secondary}"
        return text

    def to_dict(self) -> dict[str, object]:
        return {
            "degree": self.degree,
            "alter": self.alter,
            "quality": self.quality.value,
            "inversion": self.inversion,
            "secondary": self.secondary,
            "neapolitan": self.neapolitan,
            "label": self.label(),
        }


# --------------------------------------------------------------------------- #
# Realisation : chiffrage -> accord absolu
# --------------------------------------------------------------------------- #


def realize(roman: RomanChord, key: Key) -> Chord:
    """Construit l'accord absolu d'un chiffrage dans une tonalite."""
    alter = harmonic_alter(key, roman.degree, roman.alter)
    if roman.secondary:
        target = _ROMAN[roman.secondary.upper()]
        if roman.quality is Quality.DIM7:
            root = pc(key.degree_pc(target) - 1)
        else:
            root = pc(key.degree_pc(target) + 7)
        quality = roman.quality if is_seventh(roman.quality) else Quality.MAJ
    else:
        root = key.degree_pc(roman.degree, alter)
        quality = roman.quality
    tones = INTERVALS[quality]
    bass = pc(root + tones[min(roman.inversion, len(tones) - 1)])
    return Chord(root=root, quality=quality, bass=bass)


# --------------------------------------------------------------------------- #
# Etiquetage : accord absolu -> chiffrage
# --------------------------------------------------------------------------- #


def label(chord: Chord, key: Key) -> RomanChord:
    """Etiquette la mieux etayee par le vocabulaire.

    Ordre de preference : diatonique (alteration nulle) > dominante secondaire >
    chromatique a une alteration > reste (classement par |alter| puis degre).
    """
    inversion = chord.inversion
    inversion = inversion if inversion >= 0 else 0
    quality = chord.quality
    base = base_quality(quality)
    candidates: list[tuple[tuple[int, int, int], RomanChord]] = []

    def add(rank: tuple[int, int, int], degree: int, alter: int, *, secondary: str = "") -> None:
        neo = (
            degree == 2
            and alter == -1
            and base is Quality.MAJ
            and not is_seventh(quality)
            and not secondary
        )
        candidates.append(
            (
                rank,
                RomanChord(
                    degree=degree,
                    alter=alter,
                    quality=quality,
                    inversion=inversion,
                    secondary=secondary,
                    neapolitan=neo,
                ),
            )
        )

    for degree in range(1, 8):
        for alter in range(-2, 3):
            if key.degree_pc(degree, alter) != chord.root:
                continue
            if (degree, alter, base) in CHROMATIC_VOCAB:
                rank = (0, degree, alter) if alter == 0 else (2, degree, alter)
                add(rank, degree, alter)
            else:
                add((3 + abs(alter), degree, alter), degree, alter)

    if base is Quality.MAJ:
        for target, degree in sorted(_ROMAN.items(), key=lambda item: item[1]):
            if pc(key.degree_pc(degree) + 7) == chord.root:
                add((1, degree, 0), degree, 0, secondary=target)

    if not candidates:  # pragma: no cover - toute pc est un degre altere
        raise ValueError(f"accord hors vocabulaire: {chord.to_dict()}")
    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]


# --------------------------------------------------------------------------- #
# Parsing de chiffrage
# --------------------------------------------------------------------------- #

_ACC = {"♯": "#", "♭": "b", "♮": "n"}
#: chiffres romains dans l'ordre de longueur (IV avant I, VII avant VI/V...)
_NUMERAL_RE = re.compile(
    r"^([#b♯♭n]?)(IV|VII|VI|III|II|V|I)(.*)$", re.IGNORECASE
)
_FIGURES: tuple[tuple[str, int], ...] = (
    ("6/4", 2),
    ("6/5", 1),
    ("4/3", 2),
    ("4/2", 3),
    ("2", 3),
    ("7", 0),
    ("6", 1),
)
_SEVENTH_OF: dict[Quality, Quality] = {
    Quality.MAJ: Quality.DOM7,
    Quality.MIN: Quality.MIN7,
    Quality.DIM: Quality.DIM7,
    Quality.AUG: Quality.MAJ7,
}
_SEVENTH_FIGURES = frozenset({"7", "6/5", "4/3", "4/2", "2"})

#: dominantes alterees : suffixe apres la figure (`7b9`, `6/5#9`, `7sus4`...)
_ALTERED_RE = re.compile(r"^(7|6/5|4/3|4/2|2)?(b9|#9|sus4)$", re.IGNORECASE)
_ALTERED_KIND: dict[str, Quality] = {
    "b9": Quality.DOM7B9,
    "#9": Quality.DOM7SHARP9,
    "sus4": Quality.DOM7SUS4,
}
_ALTERED_FIGURES: dict[str, int] = {"7": 0, "6/5": 1, "4/3": 2, "4/2": 3, "2": 3}

#: sixtes augmentees : `It+6`, `It6`, `Ger+6`, `Fr6`... (prefixe, `+` et `6` optionnels)
_AUG6_RE = re.compile(r"^(it|ger|fr)\+?6?$", re.IGNORECASE)
_AUG6_KIND: dict[str, Quality] = {
    "it": Quality.ITA6,
    "ger": Quality.GER6,
    "fr": Quality.FRA6,
}


def parse_roman(text: str, key: Key) -> RomanChord:
    """Parse un chiffrage : `'ii6'`, `'bII6'`, `'V6/5'`, `'V7/V'`, `'V7b9'`, `'V6/5#9/V'`, `'N6'`, `'vii°7'`.

    La casse est significative sans marque explicite : **capitale** = tierce
    majeure (`V`, `II`, `bVI`), **minuscule** = tierce mineure (`v`, `ii`) ;
    `vii` sans marque reste diminue. Les marques `°`, `ø`, `+`, `maj`, `7`
    priment sur la casse. Le degre diatonique reel (`ii°` en mineur) se
    demande explicitement — cf. `default_quality`.
    """
    raw = "".join(_ACC.get(ch, ch) for ch in text.strip())
    if not raw:
        raise ValueError("chiffrage vide")

    secondary = ""
    if "/" in raw:
        # derniere barre : une figure ("6/5") finit par un chiffre, une cible
        # secondaire est un chiffrage ("V7b9/V", "V6/5/V")
        head, _, tail = raw.rpartition("/")
        if tail and tail[0].isalpha():
            raw, secondary = head, tail.upper()
            if secondary not in _ROMAN:
                raise ValueError(f"dominante secondaire illisible: {text!r}")

    if raw.upper() in ("N", "N6"):
        inversion = 1 if raw.endswith("6") else 0
        return RomanChord(
            degree=2, alter=-1, quality=Quality.MAJ, inversion=inversion, neapolitan=True
        )

    aug_match = _AUG6_RE.match(raw)
    if aug_match:
        if secondary:
            raise ValueError(f"sixte augmentee sans dominante secondaire: {text!r}")
        quality = _AUG6_KIND[aug_match.group(1).lower()]
        # fondamentale : 6e degre — b6 en majeur, 6 naturelle en mineur
        alter = -1 if key.mode == "major" else 0
        return RomanChord(degree=6, alter=alter, quality=quality)

    match = _NUMERAL_RE.match(raw)
    if not match:
        raise ValueError(f"chiffrage illisible: {text!r}")
    acc_text, numeral, rest = match.groups()
    alter = {"#": 1, "b": -1, "n": 0}.get(acc_text, 0)
    degree = _ROMAN[numeral.upper()]
    rest = rest.strip()

    explicit: Quality | None = None
    mark = ""
    inversion = 0
    # le suffixe altere prime sur la casse, comme les marques (°/ø/+/maj)
    altered_match = _ALTERED_RE.match(rest)
    if altered_match:
        explicit = _ALTERED_KIND[altered_match.group(2).lower()]
        inversion = _ALTERED_FIGURES.get(altered_match.group(1) or "7", 0)
        rest = ""
    elif rest.lower().startswith("maj"):
        explicit = Quality.MAJ7
        rest = rest[3:]
    elif rest[:1] in ("°", "o"):
        mark = "dim"
        rest = rest[1:]
    elif rest[:1] == "ø":
        mark = "halfdim"
        rest = rest[1:]
    elif rest[:1] == "+":
        mark = "aug"
        rest = rest[1:]

    # la marque peut porter elle-meme la septieme ("°7", "o7", "ø7")
    if mark and rest[:1] == "7":
        rest = rest[1:]
        seventh_figure = True
    else:
        seventh_figure = False

    for figure, index in _FIGURES:
        if rest.startswith(figure):
            inversion = index
            seventh_figure = seventh_figure or figure in _SEVENTH_FIGURES
            rest = rest[len(figure) :]
            break

    if rest:
        raise ValueError(f"qualite illisible: {text!r}")

    if explicit is not None:
        quality = explicit
    elif mark == "dim":
        quality = Quality.DIM7 if seventh_figure else Quality.DIM
    elif mark == "halfdim":
        quality = Quality.HALFDIM7
    elif mark == "aug":
        quality = Quality.AUG
    else:
        default = (
            Quality.DIM
            if degree == 7 and alter == 0
            else (Quality.MAJ if numeral.isupper() else Quality.MIN)
        )
        quality = _SEVENTH_OF[default] if seventh_figure else default

    return RomanChord(
        degree=degree,
        alter=alter,
        quality=quality,
        inversion=inversion,
        secondary=secondary,
        neapolitan=(
            degree == 2
            and alter == -1
            and base_quality(quality) is Quality.MAJ
            and not is_seventh(quality)
        ),
    )


# --------------------------------------------------------------------------- #
# Reconnaissance d'un accord sonne
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Recognition:
    """Meilleure lecture d'un ensemble de classes de hauteur + ambiguite."""

    chord: Chord
    roman: RomanChord
    score: float
    candidates: tuple[str, ...]
    ambiguous: bool
    exact: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "chord": self.chord.to_dict(),
            "roman": self.roman.label(),
            "score": round(self.score, 4),
            "candidates": list(self.candidates),
            "ambiguous": self.ambiguous,
            "exact": self.exact,
        }


def _match_score(observed: frozenset[int], chord_pcs: frozenset[int]) -> float:
    """Couverte + purete : une note etrangere penalise autant qu'une note manquante."""
    if not observed:
        return -1.0
    common = len(observed & chord_pcs)
    return (2 * common - len(chord_pcs - observed) - len(observed - chord_pcs)) / max(
        len(observed), len(chord_pcs)
    )


def recognize(pitch_classes: object, key: Key, bass_pc: int | None = None) -> Recognition:
    """Chiffre le mieux etaye par le vocabulaire un ensemble de classes de hauteur.

    Le classement privilegie l'accord exact, puis la diatonie, puis la concision.
    Les lectures egalement etayees sont exposees (`candidates`, `ambiguous`).
    """
    observed = frozenset(pc(int(p)) for p in pitch_classes)  # type: ignore[union-attr]
    if not observed:
        raise ValueError("aucune hauteur a reconnaitre")

    scored: list[tuple[float, int, int, Chord]] = []
    for root in range(12):
        for quality in TRIADS + SEVENTHS + AUG_SIXTHS:
            chord_pcs = frozenset(pc(root + step) for step in INTERVALS[quality])
            if bass_pc is not None and pc(bass_pc) not in chord_pcs:
                continue
            score = _match_score(observed, chord_pcs)
            diatonic_bonus = 0.2 if chord_pcs <= key.scale_set else 0.0
            size_penalty = 0.05 * abs(len(chord_pcs) - len(observed))
            total = score + diatonic_bonus - size_penalty
            scored.append(
                (
                    total,
                    -len(chord_pcs),
                    root,
                    Chord(root=root, quality=quality, bass=pc(bass_pc) if bass_pc is not None else None),
                )
            )

    if not scored:
        raise ValueError(f"aucun accord compatible de la basse {bass_pc}")

    scored.sort(key=lambda item: (-item[0], item[1], item[2]))
    best_total = scored[0][0]
    tied = [item for item in scored if abs(item[0] - best_total) < 1e-9]
    exact_ties = [item for item in tied if frozenset(item[3].pcs) == observed] or tied
    chosen = exact_ties[0][3]

    romans = tuple(dict.fromkeys(label(item[3], key).label() for item in exact_ties))
    return Recognition(
        chord=chosen,
        roman=label(chosen, key),
        score=best_total,
        candidates=romans,
        ambiguous=len(romans) > 1,
        exact=frozenset(chosen.pcs) == observed,
    )


__all__ = [
    "ALTERED_DOMINANTS",
    "ALTERED_DOMINANT_SUFFIXES",
    "CHROMATIC_VOCAB",
    "INTERVALS",
    "Quality",
    "Recognition",
    "RomanChord",
    "SEVENTHS",
    "TRIADS",
    "Chord",
    "base_quality",
    "default_quality",
    "harmonic_alter",
    "is_seventh",
    "label",
    "parse_roman",
    "realize",
    "recognize",
]