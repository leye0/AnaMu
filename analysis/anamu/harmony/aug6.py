"""Sixtes augmentées : graphies, résolutions et équivalences enharmoniques (H12).

Comparaison des trois variantes — italienne (It+6), française (Fr+6), allemande
(Ger+6) — de leur orthographe écrite, de leurs résolutions et de leurs lectures
enharmoniques concurrentes :

- **directe** vers V : b6 → 5 et #4 → 5 (la sixte augmentée s'ouvre en octave) ;
- **via l'accord d'attente** (6/4 cadentielle), route privilégiée de l'allemande
  qui évite les quintes parallèles de la résolution directe ;
- **enharmonique** : lecture de septième de dominante (complète pour Ger+6,
  incomplète pour It+6, altérée de quinte pour Fr+6) ouvrant la résolution
  déceptive vers bII.

Le module est pur (`Key` + `Quality`) et consommable dans les deux sens :
l'analyse compare les lectures d'une sonorité, la composition vérifie une
conduite proposée. Les lectures concurrentes sont exposées côte à côte ;
aucune n'est tranchée en silence.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.harmony.chords import Quality
from anamu.harmony.pitch import Key, pc

#: variantes comparées, dans l'ordre du brief
AUG6_VARIANTS: tuple[Quality, ...] = (Quality.ITA6, Quality.FRA6, Quality.GER6)

#: libellés stables (mêmes libellés que `chords.AUG6_LABELS`)
AUG6_VARIANT_LABELS: dict[Quality, str] = {
    Quality.ITA6: "It+6",
    Quality.FRA6: "Fr+6",
    Quality.GER6: "Ger+6",
}

#: rôles des degrés de chaque variante, dans l'ordre des tons
_ROLES: dict[Quality, tuple[str, ...]] = {
    Quality.ITA6: ("sixth", "tonic", "sharp_four"),
    Quality.FRA6: ("sixth", "tonic", "second", "sharp_four"),
    Quality.GER6: ("sixth", "tonic", "third", "sharp_four"),
}

#: (degré, altération) d'un rôle ; l'altération est relative à la gamme du mode
_ROLE_DEGREE: dict[str, tuple[int, int]] = {
    "sixth": (6, 0),  # altération ajustée selon le mode (b6 en majeur)
    "tonic": (1, 0),
    "second": (2, 0),
    "third": (3, 0),  # b3 en majeur, 3 naturelle en mineur
    "sharp_four": (4, 1),
}


def _role_alter(key: Key, role: str) -> int:
    base_alter = _ROLE_DEGREE[role][1]
    if role == "sixth" and key.mode == "major":
        return -1
    if role == "third" and key.mode == "major":
        return -1
    return base_alter


def _role_label(key: Key, role: str) -> str:
    alter = _role_alter(key, role)
    if role == "sharp_four":
        return "#4"
    if alter < 0:
        return "b" * (-alter) + {"sixth": "6", "third": "3", "second": "2"}[role]
    if alter > 0:
        return "#" * alter + {"sixth": "6", "third": "3", "second": "2"}[role]
    return {"sixth": "6", "tonic": "1", "second": "2", "third": "3"}[role]


@dataclass(frozen=True, slots=True)
class Tone:
    """Ton écrit d'une sixte augmentée ou d'une lecture concurrente."""

    role: str
    label: str
    degree: int
    alter: int
    spelling: str
    pitch_class: int

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role,
            "label": self.label,
            "degree": self.degree,
            "alter": self.alter,
            "spelling": self.spelling,
            "pitch_class": self.pitch_class,
        }


@dataclass(frozen=True, slots=True)
class Motion:
    """Mouvement de voix attendu d'un rôle vers une cible."""

    role: str
    label: str
    spelling: str
    to_label: str
    to_spelling: str
    to_pitch_class: int
    chromatic: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role,
            "label": self.label,
            "spelling": self.spelling,
            "to_label": self.to_label,
            "to_spelling": self.to_spelling,
            "to_pitch_class": self.to_pitch_class,
            "chromatic": self.chromatic,
        }


@dataclass(frozen=True, slots=True)
class Graphie:
    """Graphie écrite d'une variante dans une tonalité."""

    label: str
    quality: Quality
    tones: tuple[Tone, ...]
    spellings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "quality": self.quality.value,
            "tones": [tone.to_dict() for tone in self.tones],
            "spellings": list(self.spellings),
        }


@dataclass(frozen=True, slots=True)
class SixFourRoute:
    """Étape par l'accord d'attente : 6/4 cadentielle puis V."""

    to_six_four: tuple[Motion, ...]
    to_dominant: tuple[Motion, ...]
    six_four_spellings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "to_six_four": [motion.to_dict() for motion in self.to_six_four],
            "to_dominant": [motion.to_dict() for motion in self.to_dominant],
            "six_four_spellings": list(self.six_four_spellings),
        }


@dataclass(frozen=True, slots=True)
class EnharmonicReading:
    """Lecture enharmonique concurrente d'une variante."""

    label: str
    partner_quality: str
    root_role: str
    tones: tuple[Tone, ...]
    spellings: tuple[str, ...]
    respelled: tuple[str, ...]
    target_label: str
    target_spellings: tuple[str, ...]
    deceptive: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "partner_quality": self.partner_quality,
            "root_role": self.root_role,
            "tones": [tone.to_dict() for tone in self.tones],
            "spellings": list(self.spellings),
            "respelled": list(self.respelled),
            "target_label": self.target_label,
            "target_spellings": list(self.target_spellings),
            "deceptive": self.deceptive,
        }


@dataclass(frozen=True, slots=True)
class ResolutionReport:
    """Résolutions d'une variante : directe, via 6/4, enharmonique."""

    label: str
    direct: tuple[Motion, ...]
    parallel_fifth_risk: bool
    risk_note: str
    via_six_four: SixFourRoute | None
    enharmonic: EnharmonicReading

    def to_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "direct": [motion.to_dict() for motion in self.direct],
            "parallel_fifth_risk": self.parallel_fifth_risk,
            "risk_note": self.risk_note,
            "via_six_four": self.via_six_four.to_dict() if self.via_six_four else None,
            "enharmonic": self.enharmonic.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class VariantComparison:
    """Comparaison des trois graphies et résolutions dans une tonalité."""

    key: dict[str, str]
    shared_roles: tuple[str, ...]
    shared_spellings: tuple[str, ...]
    variants: tuple[Graphie, ...]
    resolutions: tuple[ResolutionReport, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "key": dict(self.key),
            "shared_roles": list(self.shared_roles),
            "shared_spellings": list(self.shared_spellings),
            "variants": [variant.to_dict() for variant in self.variants],
            "resolutions": [resolution.to_dict() for resolution in self.resolutions],
        }


def _tone(key: Key, role: str) -> Tone:
    degree = _ROLE_DEGREE[role][0]
    alter = _role_alter(key, role)
    pitch = pc(key.degree_pc(degree, alter))
    return Tone(
        role=role,
        label=_role_label(key, role),
        degree=degree,
        alter=alter,
        spelling=key.spelling(degree, alter),
        pitch_class=pitch,
    )


def aug6_tones(key: Key, quality: Quality) -> tuple[Tone, ...]:
    """Tons écrits d'une sixte augmentée dans une tonalité."""
    if quality not in AUG6_VARIANTS:
        raise ValueError(f"variante de sixte augmentée attendue: {quality!r}")
    return tuple(_tone(key, role) for role in _ROLES[quality])


def graphie(key: Key, quality: Quality) -> Graphie:
    """Graphie écrite d'une variante : orthographe et rôles des degrés."""
    tones = aug6_tones(key, quality)
    return Graphie(
        label=AUG6_VARIANT_LABELS[quality],
        quality=quality,
        tones=tones,
        spellings=tuple(tone.spelling for tone in tones),
    )


def _dominant_spelling(key: Key) -> tuple[str, int, tuple[tuple[str, int], ...]]:
    """V : (libellé, pcs de la fondamentale, tons écrits (libellé, alter))."""
    leading_alter = 1 if key.mode == "minor" else 0
    tones = (
        ("5", key.degree_pc(5), ("5", 0)),
        ("7", key.degree_pc(7, leading_alter), ("7", leading_alter)),
        ("2", key.degree_pc(2), ("2", 0)),
    )
    return "V", key.degree_pc(5), tones


def _motion(
    key: Key, tone: Tone, to_label: str, to_degree: int, to_alter: int, *, chromatic: bool = False
) -> Motion:
    return Motion(
        role=tone.role,
        label=tone.label,
        spelling=tone.spelling,
        to_label=to_label,
        to_spelling=key.spelling(to_degree, to_alter),
        to_pitch_class=pc(key.degree_pc(to_degree, to_alter)),
        chromatic=chromatic,
    )


def direct_resolution(key: Key, quality: Quality) -> tuple[tuple[Motion, ...], bool, str]:
    """Résolution directe vers V, risque de quintes parallèles et note.

    Invariants communs : b6 → 5 et #4 → 5 (ouverture en octave), 1 → 7.
    La française garde son 2̂ (commun avec V) ; l'allemande descend b3 → 2,
    ce qui produit les quintes parallèles b6/b3 → 5/2 avec la basse.
    """
    leading_alter = 1 if key.mode == "minor" else 0
    tones = {tone.role: tone for tone in aug6_tones(key, quality)}
    motions: list[Motion] = [
        _motion(key, tones["sixth"], "5", 5, 0),
        _motion(key, tones["sharp_four"], "5", 5, 0),
        _motion(key, tones["tonic"], "7", 7, leading_alter),
    ]
    if quality is Quality.FRA6:
        motions.append(_motion(key, tones["second"], "2", 2, 0))
        return tuple(motions), False, "le 2̂ de la française est commun avec V ; aucune quinte parallèle"
    if quality is Quality.GER6:
        motions.append(_motion(key, tones["third"], "2", 2, 0))
        return (
            tuple(motions),
            True,
            "b6/b3 (quinte) → 5/2 (quinte) : quintes parallèles entre basse et tierce ; route via 6/4 recommandée",
        )
    # italienne : 1̂ doublé, la doublure rejoint 2̂ (5e de V)
    motions.append(_motion(key, tones["tonic"], "2", 2, 0))
    return tuple(motions), False, "italienne sans tierce ajoutée : aucune quinte parallèle"


def six_four_route(key: Key) -> SixFourRoute | None:
    """Route de l'allemande par l'accord d'attente (6/4 cadentielle puis V).

    En mineur, le b3 de Ger+6 est commun avec i6/4 (Eb-G-C… : Eb tenu) ; la
    résolution directe est alors contournée. En majeur, le b3 doit monter
    chromatiquement vers la tierce de I6/4 — signalé comme tel.
    """
    leading_alter = 1 if key.mode == "minor" else 0
    third_alter = 0  # tierce de l'accord de tonique (naturelle en mineur)
    tones = {tone.role: tone for tone in aug6_tones(key, Quality.GER6)}
    chromatic_rise = key.mode == "major"
    to_six_four = (
        _motion(key, tones["sixth"], "5", 5, 0),
        _motion(key, tones["sharp_four"], "5", 5, 0),
        _motion(key, tones["tonic"], "1", 1, 0),
        _motion(key, tones["third"], "3", 3, third_alter, chromatic=chromatic_rise),
    )
    # les tons sources de cette deuxième jambe sont ceux de la 6/4 (tierce 3)
    third_now = Tone(
        role="third",
        label="3",
        degree=3,
        alter=third_alter,
        spelling=key.spelling(3, third_alter),
        pitch_class=pc(key.degree_pc(3, third_alter)),
    )
    to_dominant = (
        _motion(key, _tone(key, "tonic"), "7", 7, leading_alter),
        _motion(key, third_now, "2", 2, 0),
    )
    spellings = (
        key.spelling(5, 0),
        key.spelling(1, 0),
        key.spelling(3, third_alter),
    )
    return SixFourRoute(
        to_six_four=to_six_four,
        to_dominant=to_dominant,
        six_four_spellings=spellings,
    )


def _partner_tone(key: Key, role: str) -> Tone:
    """Ton d'une lecture enharmonique (rôles réattribués, même vocabulaire)."""
    return _tone(key, role)


def enharmonic_reading(key: Key, quality: Quality) -> EnharmonicReading:
    """Lecture enharmonique concurrente d'une variante.

    - It+6 : septième de dominante **incomplète** sur b6 (sans quinte) ;
    - Ger+6 : septième de dominante **complète** sur b6 ;
    - Fr+6 : septième de dominante **quinte bémol** sur 2̂ (lecture par
      rotation : mêmes lettres, fondamentale différente).

    It+6 et Ger+6 mènent alors déceptivement vers bII ; la française reste
    dirigée vers V (elle est déjà un dominant altéré de V).
    """
    if quality is Quality.FRA6:
        tones = (
            _partner_tone(key, "second"),
            _partner_tone(key, "sharp_four"),
            _partner_tone(key, "sixth"),
            _partner_tone(key, "tonic"),
        )
        respelled: tuple[str, ...] = ()
        return EnharmonicReading(
            label="V7b5/V",
            partner_quality="dom7♭5",
            root_role="second",
            tones=tones,
            spellings=tuple(tone.spelling for tone in tones),
            respelled=respelled,
            target_label="V",
            target_spellings=(
                key.spelling(5, 0),
                key.spelling(7, 1 if key.mode == "minor" else 0),
                key.spelling(2, 0),
            ),
            deceptive=False,
        )

    seventh = _partner_tone(key, "sharp_four")  # même pcs que #4, autre lettre
    seventh_respelled = Tone(
        role="flat_seventh",
        label="b7",
        degree=5,
        alter=-1,
        spelling=key.spelling(5, -1),
        pitch_class=seventh.pitch_class,
    )
    if quality is Quality.GER6:
        tones = (
            _partner_tone(key, "sixth"),
            _partner_tone(key, "tonic"),
            _partner_tone(key, "third"),
            seventh_respelled,
        )
        partner_quality = "dom7"
        label = "V7/bII"
    elif quality is Quality.ITA6:
        tones = (
            _partner_tone(key, "sixth"),
            _partner_tone(key, "tonic"),
            seventh_respelled,
        )
        partner_quality = "dom7 incomplet (sans quinte)"
        label = "V7 incomplet/bII"
    else:
        raise ValueError(f"variante de sixte augmentée attendue: {quality!r}")

    orig = {tone.role: tone for tone in aug6_tones(key, quality)}
    respelled = (f"{orig['sharp_four'].spelling} → {seventh_respelled.spelling}",)
    return EnharmonicReading(
        label=label,
        partner_quality=partner_quality,
        root_role="sixth",
        tones=tones,
        spellings=tuple(tone.spelling for tone in tones),
        respelled=respelled,
        target_label="bII",
        target_spellings=(
            key.spelling(2, -1),
            key.spelling(4, 0),
            key.spelling(6, -1 if key.mode == "major" else 0),
        ),
        deceptive=True,
    )


def resolution_report(key: Key, quality: Quality) -> ResolutionReport:
    """Résolutions comparées d'une variante : directe, via 6/4, enharmonique."""
    direct, risk, note = direct_resolution(key, quality)
    via = six_four_route(key) if quality is Quality.GER6 else None
    return ResolutionReport(
        label=AUG6_VARIANT_LABELS[quality],
        direct=direct,
        parallel_fifth_risk=risk,
        risk_note=note,
        via_six_four=via,
        enharmonic=enharmonic_reading(key, quality),
    )


def compare_variants(key: Key) -> VariantComparison:
    """Comparaison des trois graphies et résolutions dans une tonalité."""
    shared_roles = ("sixth", "tonic", "sharp_four")
    shared = tuple(_tone(key, role) for role in shared_roles)
    return VariantComparison(
        key=key.to_dict(),
        shared_roles=shared_roles,
        shared_spellings=tuple(tone.spelling for tone in shared),
        variants=tuple(graphie(key, quality) for quality in AUG6_VARIANTS),
        resolutions=tuple(resolution_report(key, quality) for quality in AUG6_VARIANTS),
    )


def aug6_pcs(key: Key, quality: Quality) -> frozenset[int]:
    """Classes de hauteur de la variante dans une tonalité (fondamentale = b6/6)."""
    return frozenset(tone.pitch_class for tone in aug6_tones(key, quality))


__all__ = [
    "AUG6_VARIANTS",
    "AUG6_VARIANT_LABELS",
    "EnharmonicReading",
    "Graphie",
    "Motion",
    "ResolutionReport",
    "SixFourRoute",
    "Tone",
    "VariantComparison",
    "aug6_pcs",
    "aug6_tones",
    "compare_variants",
    "direct_resolution",
    "enharmonic_reading",
    "graphie",
    "resolution_report",
    "six_four_route",
]
