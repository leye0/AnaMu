"""Dominantes appliquées (secondaires) : construction, libellés, résolution — H05.

Une dominante appliquée ``V7/x`` est la dominante septième **du degré cible x**
(dans do majeur : ``V7/ii`` = A7 → Dm, ``V7/V`` = D7 → G, ``V7/IV`` = C7 → F).
La résolution attendue : sensible du cible **vers le haut** d'un demi-ton
(tierce de l'accord appliqué → fondamentale du cible) et septième **vers le
bas** (septième → tierce du cible).

**Preuve chromatique** : l'accord appliqué doit contenir une note étrangère à la
collection de référence. Un accord entièrement diatonique (ex. triade do = V/IV
en do) est exposé comme ``ambiguous_diatonic`` et **jamais revendiqué** — le
contre-cas historique I–IV lu « V–I de IV ».

Chaînes : ``applied_chain(C, 5, depth=2)`` produit ``(V7/V/V, V7/V)`` en ordre de
résolution, vers la cible finale V. Chaque maillon est un chiffre romain imbriqué
(``roman.target`` = cible immédiate, ``roman.local_target`` = cible finale).

Module pur : analyse d'une suite chiffrée ou proposition de résolution, sans
générateur de musique.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .pitch import Key, Pitch, degree_pitch
from .roman import Roman, label_for_degree, parse_roman

__all__ = [
    "Evidence",
    "SecondaryDominant",
    "applied_chain",
    "build_applied",
    "resolve",
    "root_pitch",
    "spelled_pitches",
]


class Evidence(str, Enum):
    """Statut d'une dominante candidate pour la tonalité de référence."""

    CHROMATIC_APPLIED = "chromatic_applied"  # note étrangère : revendiquable
    AMBIGUOUS_DIATONIC = "ambiguous_diatonic"  # diatonique : exposé, jamais revendiqué
    OUT_OF_KEY_TARGET = "out_of_key_target"  # cible hors collection : abstention

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


#: Intervalles (semitons) et sauts de lettre par qualité.
_QUALITY_INTERVALS: dict[str, tuple[tuple[int, ...], tuple[int, ...]]] = {
    "maj": ((0, 4, 7), (0, 2, 4)),
    "min": ((0, 3, 7), (0, 2, 4)),
    "dim": ((0, 3, 6), (0, 2, 4)),
    "aug": ((0, 4, 8), (0, 2, 4)),
    "dom7": ((0, 4, 7, 10), (0, 2, 4, 6)),
    "min7": ((0, 3, 7, 10), (0, 2, 4, 6)),
    "maj7": ((0, 4, 7, 11), (0, 2, 4, 6)),
    "dim7": ((0, 3, 6, 9), (0, 2, 4, 6)),
    "min7b5": ((0, 3, 6, 10), (0, 2, 4, 6)),
    "aug7": ((0, 4, 8, 10), (0, 2, 4, 6)),
}

_LETTERS = ("C", "D", "E", "F", "G", "A", "B")
_NATURAL_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_MAJOR_QUALITIES = {1: "maj", 2: "min", 3: "min", 4: "maj", 5: "maj", 6: "min", 7: "dim"}
_MINOR_QUALITIES = {1: "min", 2: "dim", 3: "maj", 4: "min", 5: "min", 6: "maj", 7: "maj"}


def spelled_pitches(root: Pitch, quality: str) -> tuple[Pitch, ...]:
    """Graphie exacte des membres : sauts de lettre + intervalle visé."""
    if quality not in _QUALITY_INTERVALS:
        raise ValueError(f"qualité hors vocabulaire: {quality!r}")
    intervals, steps = _QUALITY_INTERVALS[quality]
    root_index = _LETTERS.index(root.letter)
    out: list[Pitch] = []
    for semitones, letter_shift in zip(intervals, steps, strict=True):
        letter = _LETTERS[(root_index + letter_shift) % 7]
        target_pc = (root.pc + semitones) % 12
        natural = _NATURAL_PC[letter]
        for alter in (0, 1, -1, 2, -2):
            if (natural + alter) % 12 == target_pc:
                out.append(Pitch(letter, alter))
                break
        else:  # pragma: no cover - bornes couvertes par le modèle de graphie
            out.append(Pitch(letter, 0))
    return tuple(out)


def root_pitch(key: Key, roman: Roman) -> Pitch:
    """Fondamentale exacte d'un chiffre romain relatif à la référence.

    La portée locale est la tonique de la cible quand il y en a une :
    ``V7/V`` en do a pour racine la dominante de sol = ré.
    """
    scope_tonic = root_pitch(key, roman.target) if roman.target is not None else key.tonic
    scope = Key(scope_tonic, "major")
    base = degree_pitch(scope, roman.degree)
    if roman.alter == 0:
        return base
    return Pitch(base.letter, base.alter + roman.alter)


def _arrival_quality(key: Key, degree: int) -> str:
    table = _MAJOR_QUALITIES if key.mode == "major" else _MINOR_QUALITIES
    return table[degree]


def _target_is_minor(key: Key, degree: int) -> bool:
    """Casse de la cible : qualité diatonique, avec V majeur en mineur.

    En mineur, la tonicisation de la dominante s'écrit ``V7/V`` (cible majeure,
    convention de région dominante) ; les autres degrés suivent le mode.
    """
    if key.mode == "minor" and degree == 5:
        return False
    return _arrival_quality(key, degree) in ("min", "dim")


@dataclass(frozen=True, slots=True)
class SecondaryDominant:
    """Dominante appliquée : ``V7/V``, ``vii°7/ii``, chaînes ``V7/V/V``."""

    key: Key
    target_degree: int  # cible finale (degré 2–6 de la référence)
    seventh: bool = True
    diminished: bool = False
    inversion: int | None = None
    depth: int = 1  # profondeur de chaîne : 1 = V7/x, 2 = V7/x/x, ...

    @property
    def quality(self) -> str:
        if self.diminished:
            return "dim7" if self.seventh else "dim"
        return "dom7" if self.seventh else "maj"

    @property
    def degree(self) -> int:
        return 7 if self.diminished else 5

    @property
    def figure(self) -> str | None:
        if self.inversion in (None, 0):
            return None
        if self.seventh:
            return {1: "6/5", 2: "4/3", 3: "4/2"}.get(self.inversion)
        return "6" if self.inversion == 1 else "6/4"

    @property
    def _arrival_roman(self) -> Roman:
        """Cible finale comme chiffre romain (ex. ``V``, ``ii``)."""
        numeral = label_for_degree(
            self.target_degree, 0, minor=_target_is_minor(self.key, self.target_degree)
        )
        return parse_roman(numeral)

    def roman(self) -> Roman:
        """Chiffre romain complet : ``V7/V``, ``V7/V/V``, ``vii°7/ii``."""
        # Chaîne imbriquée : la cible immédiate porte la structure du degré
        # intermédiaire, la cible locale porte le degré final.
        immediate: Roman = self._arrival_roman
        for level in range(1, self.depth):
            numeral = label_for_degree(5, 0, minor=False)
            immediate = parse_roman(f"{numeral}/{immediate.label()}")
        numeral = label_for_degree(self.degree, 0, minor=self.quality in ("dim", "dim7"))
        figure = self.figure or ""
        if figure:
            # La figure remplace le « 7 » : V6/5 (jamais V76/5) ; « ° » survit.
            marker = "°" if self.quality in ("dim", "dim7") else ""
        else:
            marker = {"dom7": "7", "dim7": "°7", "dim": "°"}.get(self.quality, "")
        return parse_roman(f"{numeral}{marker}{figure}/{immediate.label()}")

    def label(self) -> str:
        """Libellé normalisé : ``V7/V``, ``V6/5/ii``, ``V7/V/V``, ``vii°7/iv``."""
        return self.roman().label()

    def root(self) -> Pitch:
        return root_pitch(self.key, self.roman())

    def spelled(self) -> tuple[Pitch, ...]:
        """Membres (fondamentale, tierce, quinte [, septième]) en graphie exacte."""
        return spelled_pitches(self.root(), self.quality)

    @property
    def immediate_target(self) -> Roman:
        """Cible du prochain pas de résolution (``V7/V/V`` → ``V/V``)."""
        return self.roman().target

    @property
    def local_target(self) -> Roman:
        """Cible finale de la chaîne (``V7/V/V`` → ``V``)."""
        return self.roman().local_target

    def target_root(self) -> Pitch:
        """Fondamentale de la cible immédiate."""
        return root_pitch(self.key, self.immediate_target)

    def applied_leading_tone(self) -> Pitch:
        """Tierce de la dominante appliquée = sensible de la cible immédiate."""
        return self.spelled()[1]

    def seventh_pitch(self) -> Pitch | None:
        members = self.spelled()
        return members[3] if len(members) == 4 else None

    def evidence(self) -> Evidence:
        """Preuve chromatique dans la collection de référence — jamais fabriquée."""
        if self.target_degree in (1, 7):
            return Evidence.OUT_OF_KEY_TARGET
        collection = set(self.key.scale_pcs())
        if any(p.pc not in collection for p in self.spelled()):
            return Evidence.CHROMATIC_APPLIED
        return Evidence.AMBIGUOUS_DIATONIC

    @property
    def claimed(self) -> bool:
        """True seulement si la preuve chromatique est présente."""
        return self.evidence() is Evidence.CHROMATIC_APPLIED

    def expected_arrival(self) -> str:
        """Libellé du prochain pas : ``V7/V`` → ``V``."""
        return self.immediate_target.label()

    def target_quality(self) -> str:
        """Qualité de l'accord d'arrivée (déduit de la casse de la cible)."""
        target = self.immediate_target
        if target.quality in ("min", "min7"):
            return "min"
        if target.quality == "dim":
            return "dim"
        return "maj"

    def resolution_moves(self) -> tuple[tuple[Pitch, Pitch, str], ...]:
        """Mouvements attendus : (de, vers, direction) — sensible ↑, 7e ↓."""
        arrival_root = self.target_root()
        arrival_members = spelled_pitches(arrival_root, self.target_quality())
        moves: list[tuple[Pitch, Pitch, str]] = [
            (self.applied_leading_tone(), arrival_root, "up")
        ]
        seventh = self.seventh_pitch()
        if seventh is not None:
            moves.append((seventh, arrival_members[1], "down"))
        return tuple(moves)

    def as_dict(self) -> dict[str, object]:
        return {
            "label": self.label(),
            "key": self.key.name,
            "target_degree": self.target_degree,
            "depth": self.depth,
            "quality": self.quality,
            "evidence": self.evidence().value,
            "claimed": self.claimed,
            "root": self.root().name,
            "members": [p.name for p in self.spelled()],
            "expected_arrival": self.expected_arrival(),
            "resolution": [
                {"from": a.name, "to": b.name, "direction": d} for a, b, d in self.resolution_moves()
            ],
        }


def build_applied(
    key: Key,
    target_degree: int,
    *,
    seventh: bool = True,
    diminished: bool = False,
    inversion: int | None = None,
    depth: int = 1,
) -> SecondaryDominant:
    """Construit la dominante appliquée vers ``target_degree`` (2 à 6)."""
    if target_degree not in (2, 3, 4, 5, 6):
        raise ValueError(f"degré non tonisable: {target_degree}")
    if diminished and not seventh:
        raise ValueError("la septième diminuée appliquée exige seventh=True")
    if inversion not in (None, 0, 1, 2, 3):
        raise ValueError(f"renversement illisible: {inversion}")
    if depth < 1:
        raise ValueError(f"profondeur illisible: {depth}")
    return SecondaryDominant(
        key=key,
        target_degree=target_degree,
        seventh=seventh,
        diminished=diminished,
        inversion=inversion,
        depth=depth,
    )


def applied_chain(
    key: Key, target_degree: int, depth: int = 2, *, seventh: bool = True
) -> tuple[SecondaryDominant, ...]:
    """Chaîne vers ``target_degree``, en **ordre de résolution** (éloigné → cible).

    ``applied_chain(C, 5, 2)`` → ``(V7/V/V, V7/V)`` ; la suite naturelle se
    termine par l'arrivée ``V``. La profondeur p éloigne la cible de p quintes
    au-dessus de la cible finale (région éloignée sans modulation certifiée).
    """
    if depth < 1:
        raise ValueError(f"profondeur illisible: {depth}")
    links = tuple(
        build_applied(key, target_degree, seventh=seventh, depth=d)
        for d in range(depth, 0, -1)
    )
    return links


def resolve(key: Key, applied: SecondaryDominant) -> tuple[Pitch, Pitch, str]:
    """Résolution principale : la sensible du cible monte d'un demi-ton."""
    del key
    return applied.resolution_moves()[0]