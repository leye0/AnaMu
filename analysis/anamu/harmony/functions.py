"""Fonctions harmoniques : tonique, pre-dominante, dominante — C03 (D01).

La fonction est une lecture **contextuelle** d'un chiffrage dans une tonalite :
elle n'implique aucune contrainte de style par elle meme. Les regles de
convention (ce qui est strict, conventionnel ou transgresse volontairement)
vivent dans `progression.evaluation`, pas ici.

Sources assumees : la pratique common-practice (Piston, Aldwell/Schachter) ou
les degrés II, IV (et leurs emprunts) préparent la dominante ; la napolitaine
bII est une pre-dominante chromaticisee ; V, vii° et les dominantes
secondaires portent la fonction de dominante, y compris les dominantes
alterees du jazz (7b9, 7#9, 7sus4).
"""

from __future__ import annotations

from enum import Enum

from anamu.harmony.chords import (
    ALTERED_DOMINANTS,
    AUG_SIXTHS,
    Quality,
    RomanChord,
    base_quality,
)
from anamu.harmony.pitch import Key


class HarmonyFunction(str, Enum):
    TONIC = "tonic"
    PREDOMINANT = "predominant"
    DOMINANT = "dominant"
    UNDETERMINED = "undetermined"


#: degres porteurs de chaque fonction (qualite de base indifferenciee)
_PREDOMINANT_DEGREES = frozenset({2, 4})
_TONIC_DEGREES = frozenset({1, 3, 6})
_DOMINANT_DEGREES = frozenset({5, 7})


def function_of(roman: RomanChord, key: Key | None = None) -> HarmonyFunction:
    """Fonction d'un chiffrage.

    - dominantes secondaires (`V/x`, `V7/x`) -> dominante (elles appellent
      une resolution vers leur cible) ;
    - dominantes alterees jazz (`V7b9`, `V7#9`, `V7sus4`, y compris leurs
      formes secondaires `V7b9/V`...) -> dominante, quel que soit le degre
      porteur : la qualite elle-meme porte l'appel de resolution ;
    - sixtes augmentées (`It+6`, `Ger+6`, `Fr+6`) -> pré-dominante
      chromatique, quel que soit le degré porteur ;
    - degre 1, 3, 6 -> tonique (iii/VI en emprunt incluse) ;
    - degre 2, 4 (dont bII napolitain, iv emprunte) -> pre-dominante ;
    - degre 5 (V, v) et 7 diminue -> dominante ;
    - bVII majeur modal et degres hors vocabulaire -> indetermine.
    """
    if roman.secondary:
        return HarmonyFunction.DOMINANT
    if roman.quality in ALTERED_DOMINANTS:
        return HarmonyFunction.DOMINANT
    if roman.quality in AUG_SIXTHS:
        return HarmonyFunction.PREDOMINANT
    degree = roman.degree
    base = base_quality(roman.quality)

    if degree in _PREDOMINANT_DEGREES:
        # bII reste pre-dominante : la napolitaine prepare la dominante
        return HarmonyFunction.PREDOMINANT
    if degree == 5:
        return HarmonyFunction.DOMINANT
    if degree == 7:
        if base is Quality.DIM:
            return HarmonyFunction.DOMINANT
        # bVII / VII majeur modal : ni dominante ni pre-dominante etablie
        return HarmonyFunction.UNDETERMINED
    if degree in _TONIC_DEGREES:
        return HarmonyFunction.TONIC
    return HarmonyFunction.UNDETERMINED


def is_cadential_64(roman: RomanChord) -> bool:
    """Accord d'attente : I en position 6/4 (degre 1, deuxieme renversement)."""
    return roman.degree == 1 and roman.alter == 0 and roman.inversion == 2 and not roman.secondary


def describes_dominant(roman: RomanChord) -> bool:
    """V, v, vii°, dominantes alterees et secondaires : tout ce qui appelle une resolution."""
    if roman.secondary:
        return True
    if roman.quality in ALTERED_DOMINANTS:
        return True
    degree = roman.degree
    base = base_quality(roman.quality)
    if degree == 5:
        return True
    if degree == 7 and base is Quality.DIM:
        return True
    return False


def is_secondary_dominant_to(roman: RomanChord, degree: int) -> bool:
    """Dominante secondaire **déclarée** visant `degree` (ex. `V/ii` vise 2).

    La marque secondaire doit être écrite dans le chiffrage (`secondary`) :
    aucun accord ordinaire n'est promu dominant secondaire par inférence.
    """
    if not roman.secondary or not describes_dominant(roman):
        return False
    try:
        return roman.function_degree == degree
    except (KeyError, ValueError):
        return roman.secondary.upper() == {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}.get(degree, "")


def is_applied_dominant(roman: RomanChord) -> bool:
    """V (ou V7) secondaire déclarée : degré 5 majeur/dominante, sans altération.

    `vii°/x` reste une sensible secondaire, pas la `V/x` exigée ici.
    """
    return (
        bool(roman.secondary)
        and roman.degree == 5
        and roman.alter == 0
        and base_quality(roman.quality) is Quality.MAJ
    )


def is_neapolitan(roman: RomanChord) -> bool:
    return roman.is_neapolitan


def is_augmented_sixth(roman: RomanChord) -> bool:
    """Sixte augmentée (It+6 / Ger+6 / Fr+6) : préparation chromatique de V."""
    return roman.is_augmented_sixth


def predominant_candidates(
    key: Key,
    *,
    seventh: bool = False,
    neapolitan: bool = True,
    aug6: bool = False,
) -> tuple[str, ...]:
    """Chiffrages de pre-dominante disponibles dans la tonalite (ordre stable).

    Ordonnes du plus courant au plus marque : ii/ii6, IV/IV6, iv (mineur),
    puis la napolitaine bII6, les sixtes augmentees, puis les variantes a
    septieme.
    """
    minor = key.mode == "minor"
    base = [
        "ii" if not minor else "ii°",
        "ii6" if not minor else "ii°6",
        "IV",
        "IV6",
    ]
    if minor:
        base.extend(["iv", "iv6"])
    if neapolitan:
        base.append("bII6")
    if aug6:
        base.extend(["It+6", "Fr+6", "Ger+6"])
    if seventh:
        base.extend(["ii7", "ii6/5", "IV7" if not minor else "iv7"])
    return tuple(base)


__all__ = [
    "HarmonyFunction",
    "describes_dominant",
    "function_of",
    "is_augmented_sixth",
    "is_cadential_64",
    "is_applied_dominant",
    "is_neapolitan",
    "is_secondary_dominant_to",
    "predominant_candidates",
]