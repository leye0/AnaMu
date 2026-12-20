"""Pont tonicisation ↔ vocabulaire harmonique — chantier 05.

Convertit les dominantes appliquées de la tonicisation (`roman.Roman` avec
cible, `secondary.SecondaryDominant`) vers et depuis le vocabulaire public
`anamu.harmony.chords.RomanChord` (degree, alter, quality, inversion, secondary)
**sans recopier** ce vocabulaire ni dupliquer la classification
`anamu.harmony.functions.function_of`. Frontière conservée : harmony classe la
fonction de dominante ; la tonicisation porte l'inférence de cible, la preuve
chromatique et le suivi d'épisode.

Convention de `secondary` : la **cible mono-niveau** est portée avec sa casse
(``"ii"``, ``"V"``) pour que l'aller-retour des champs soit exact. Les classes
publiques `anamu.harmony` qui consomment ce champ acceptent la casse
(``realize`` normalise en capitale, ``function_of`` lit la simple présence) ;
seul ``RomanChord.function_degree`` exige une capitale — limite d'harmony,
pas du pont.

Pertes déclarées (jamais aplaties en silence) :

- cibles emboîtées ``V7/V/V`` : ``harmony.secondary`` est mono-niveau, le champ
  reste vide (null) et la chaîne complète est nommée dans la perte ;
- ``Evidence``, résolution sensible ↑ / 7e ↓, statut d'épisode et continuation :
  sans équivalent dans ``harmony.RomanChord``, déclarés en perte par
  ``bridge_applied`` ;
- ``aug7`` ramenée à ``aug`` (septième sans classe harmonique dédiée) ;
- ``vii°7/x`` et cibles altérées : ``harmony.realize`` calcule la racine comme
  dominante de la cible — non réalisable, déclaré ;
- drapeau napolitain ``harmony.RomanChord.neapolitan`` non porté par
  ``tonicization.Roman``.

Autonomie préservée : ce pont est un module frère **optionnel**, non réexporté
par ``anamu.tonicization`` ; les modules du cœur n'importent ni ``anamu.harmony``
ni ``anamu.tonal``.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.harmony.chords import Quality as HarmonyQuality
from anamu.harmony.chords import RomanChord
from anamu.harmony.chords import is_seventh as harmony_is_seventh

from .pitch import Key
from .roman import Roman, RomanError, parse_roman
from .secondary import SecondaryDominant

__all__ = [
    "HarmonyBridge",
    "HarmonyBridgeError",
    "TonicizationBridge",
    "bridge_applied",
    "bridge_from_harmony",
    "bridge_roman",
    "to_harmony_applied",
    "to_harmony_roman",
    "to_secondary_dominant",
    "to_tonicization_roman",
]


class HarmonyBridgeError(ValueError):
    """Conversion impossible sans aplatir silencieusement le vocabulaire."""


#: qualité de `tonicization.roman` -> qualité publique `anamu.harmony.chords`
_QUALITY_TO_HARMONY: dict[str, HarmonyQuality] = {
    "maj": HarmonyQuality.MAJ,
    "min": HarmonyQuality.MIN,
    "dim": HarmonyQuality.DIM,
    "aug": HarmonyQuality.AUG,
    "dom7": HarmonyQuality.DOM7,
    "maj7": HarmonyQuality.MAJ7,
    "min7": HarmonyQuality.MIN7,
    "dim7": HarmonyQuality.DIM7,
    "min7b5": HarmonyQuality.HALFDIM7,
    # perte declaree dans bridge_roman : pas de classe « aug7 » harmonique
    "aug7": HarmonyQuality.AUG,
}

#: qualité publique -> qualité de `tonicization.roman` (les 6tes augmentées
#: n'ont aucun équivalent : conversion refusee, jamais fabriquee)
_QUALITY_TO_TONICIZATION: dict[HarmonyQuality, str] = {
    HarmonyQuality.MAJ: "maj",
    HarmonyQuality.MIN: "min",
    HarmonyQuality.DIM: "dim",
    HarmonyQuality.AUG: "aug",
    HarmonyQuality.DOM7: "dom7",
    HarmonyQuality.MAJ7: "maj7",
    HarmonyQuality.MIN7: "min7",
    HarmonyQuality.DIM7: "dim7",
    HarmonyQuality.HALFDIM7: "min7b5",
}

#: figure de continuo -> renversement (les figures a barre sont des
#: renversements, jamais des cibles secondaires)
_FIGURE_INVERSION: dict[str, int] = {
    "": 0,
    "7": 0,
    "6": 1,
    "6/4": 2,
    "6/5": 1,
    "4/3": 2,
    "4/2": 3,
    "2": 3,
}

#: renversement -> figure canonique (septieme / triade)
_SEVENTH_FIGURE: dict[int, str] = {0: "7", 1: "6/5", 2: "4/3", 3: "4/2"}
_TRIAD_FIGURE: dict[int, str | None] = {0: None, 1: "6", 2: "6/4"}


def _source_inversion(roman: Roman) -> int:
    if roman.inversion is not None:
        return roman.inversion
    return _FIGURE_INVERSION.get(roman.figure or "", 0)


def _secondary_of(roman: Roman) -> str:
    """Cible mono-niveau en `secondary` ; les chaînes restent en perte (null)."""
    if roman.target is None:
        return ""
    if roman.target.target is not None:
        return ""
    return roman.target.label()


def to_harmony_roman(roman: Roman) -> RomanChord:
    """Convertis les champs (degree, alter, quality, inversion, secondary)."""
    try:
        quality = _QUALITY_TO_HARMONY[roman.quality]
    except KeyError:
        raise HarmonyBridgeError(f"qualite hors pont: {roman.quality!r}") from None
    return RomanChord(
        degree=roman.degree,
        alter=roman.alter,
        quality=quality,
        inversion=_source_inversion(roman),
        secondary=_secondary_of(roman),
    )


def to_harmony_applied(applied: SecondaryDominant) -> RomanChord:
    """Convertit une dominante appliquée construite en `RomanChord`."""
    return to_harmony_roman(applied.roman())


def to_tonicization_roman(chord: RomanChord) -> Roman:
    """Reconstruis un chiffre romain à cible depuis un `RomanChord` public."""
    try:
        quality = _QUALITY_TO_TONICIZATION[chord.quality]
    except KeyError:
        raise HarmonyBridgeError(
            f"qualite harmony sans equivalent tonicisation: {chord.quality.value!r}"
        ) from None
    try:
        figure = (_SEVENTH_FIGURE if harmony_is_seventh(chord.quality) else _TRIAD_FIGURE)[
            chord.inversion
        ]
    except KeyError:
        raise HarmonyBridgeError(f"renversement hors figures: {chord.inversion!r}") from None
    target: Roman | None = None
    if chord.secondary:
        try:
            target = parse_roman(chord.secondary)
        except RomanError as exc:
            raise HarmonyBridgeError(f"secondary illisible: {chord.secondary!r}") from exc
    return Roman(
        degree=chord.degree,
        alter=chord.alter,
        quality=quality,
        figure=figure,
        inversion=chord.inversion,
        target=target,
    )


def to_secondary_dominant(chord: RomanChord, key: Key) -> SecondaryDominant:
    """Reconstruis une `SecondaryDominant` depuis un `RomanChord` à secondary.

    La chaîne de `secondary` doit être dans l'image de `build_applied` :
    maillons ``V`` (degré 5, sans altération) jusqu'à la cible finale 2–6.
    """
    if not chord.secondary:
        raise HarmonyBridgeError("secondary vide : pas de dominante appliquée")
    if chord.alter != 0:
        raise HarmonyBridgeError(f"altération {chord.alter} non portée par SecondaryDominant")
    try:
        target = parse_roman(chord.secondary)
    except RomanError as exc:
        raise HarmonyBridgeError(f"secondary illisible: {chord.secondary!r}") from exc
    depth = 1 + target.chain_depth
    node: Roman = target
    while node.target is not None:
        if node.degree != 5 or node.alter != 0 or node.quality != "maj":
            raise HarmonyBridgeError(
                f"chaîne hors image de build_applied (maillon {node.label()!r})"
            )
        node = node.target
    if node.alter != 0:
        raise HarmonyBridgeError(f"cible altérée {node.label()!r} hors SecondaryDominant")
    if node.degree not in (2, 3, 4, 5, 6):
        raise HarmonyBridgeError(f"cible {node.degree} hors 2-6")
    if chord.quality is HarmonyQuality.DOM7:
        seventh, diminished = True, False
    elif chord.quality is HarmonyQuality.MAJ:
        seventh, diminished = False, False
    elif chord.quality is HarmonyQuality.DIM7:
        seventh, diminished = True, True
    elif chord.quality is HarmonyQuality.DIM:
        seventh, diminished = False, True
    else:
        raise HarmonyBridgeError(
            f"qualité {chord.quality.value!r} hors vocabulaire de SecondaryDominant"
        )
    if chord.inversion > 3:
        raise HarmonyBridgeError(f"renversement hors figures: {chord.inversion!r}")
    return SecondaryDominant(
        key=key,
        target_degree=node.degree,
        seventh=seventh,
        diminished=diminished,
        inversion=chord.inversion or None,
        depth=depth,
    )


@dataclass(frozen=True, slots=True)
class HarmonyBridge:
    """Conversion tonicisation -> `anamu.harmony` avec pertes déclarées."""

    roman: RomanChord
    losses: tuple[str, ...]
    source_label: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "roman": self.roman.to_dict(),
            "source_label": self.source_label,
            "losses": list(self.losses),
        }


@dataclass(frozen=True, slots=True)
class TonicizationBridge:
    """Conversion `anamu.harmony` -> tonicisation avec pertes déclarées."""

    roman: Roman
    losses: tuple[str, ...]
    source_label: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "roman": self.roman.label(),
            "source_label": self.source_label,
            "losses": list(self.losses),
        }


def bridge_roman(roman: Roman) -> HarmonyBridge:
    """Conversion complète avec déclaration des pertes de vocabulaire."""
    losses: list[str] = []
    if roman.target is not None and roman.target.target is not None:
        losses.append(
            f"cible emboîtée « {roman.label()} » : harmony.secondary est mono-niveau, "
            "champ secondary laissé vide (null) ; la chaîne reste lisible dans la source"
        )
        losses.append(
            f"harmony.realize ne porte pas la chaîne « {roman.label()} » "
            "(racine calculée sur la tonalité de référence)"
        )
    if roman.quality == "aug7":
        losses.append(
            "qualité aug7 ramenée à aug (la septième n'a pas de classe dans harmony.Quality)"
        )
    if roman.target is not None and roman.target.target is None and roman.degree != 5:
        losses.append(
            f"réalisation harmony.realize non portée pour « {roman.label()} » : "
            "racine calculée comme dominante de la cible, pas comme sensible"
        )
    if roman.target is not None and roman.target.target is None and roman.target.alter != 0:
        losses.append(
            f"cible « {roman.target.label()} » altérée : "
            "harmony.realize / function_degree n'acceptent que les degrés nus"
        )
    return HarmonyBridge(
        roman=to_harmony_roman(roman),
        losses=tuple(losses),
        source_label=roman.label(),
    )


def bridge_applied(applied: SecondaryDominant) -> HarmonyBridge:
    """Conversion d'une dominante appliquée, pertes de contexte déclarées."""
    result = bridge_roman(applied.roman())
    evidence = applied.evidence()
    losses = list(result.losses)
    losses.append(
        f"preuve chromatique Evidence=« {evidence.value} » non portée par harmony.RomanChord"
    )
    losses.append(
        "résolution sensible ↑ / 7e ↓ non portée par harmony.RomanChord"
    )
    losses.append(
        "statut d'épisode (episodes.EpisodeStatus) et continuation "
        "(continuation.Continuation) non portés par harmony.RomanChord"
    )
    return HarmonyBridge(
        roman=result.roman,
        losses=tuple(losses),
        source_label=result.source_label,
    )


def bridge_from_harmony(chord: RomanChord) -> TonicizationBridge:
    """Conversion inverse avec déclaration des pertes de vocabulaire."""
    losses: list[str] = []
    if chord.neapolitan:
        losses.append(
            "drapeau napolitain non porté par tonicization.Roman (degré lisible en bII)"
        )
    return TonicizationBridge(
        roman=to_tonicization_roman(chord),
        losses=tuple(losses),
        source_label=chord.label(),
    )
