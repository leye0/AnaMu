"""Pont entre tonicisation H05 et vocabulaire tonal — chantier 05.

Convertit les représentations de `anamu.tonicization` (Roman, SecondaryDominant,
épisodes) en objets du vocabulaire public `anamu.tonal.function` (RomanChord,
DegreeReading, statut ``tonicization_candidate``), sans recopier ce vocabulaire
ni dupliquer de règle musicale : les champs sont recopiés, jamais redérivés.
Aller-retour documenté pour les chiffres romains ; les lectures restent en sens
unique, le vocabulaire tonal ne portant ni Evidence, ni résolution
sensible/7e, ni continuation, ni cibles emboîtées.

Convention : l'adaptateur **declare les pertes** — une cible emboîtée
``V7/V/V`` n'est jamais aplatie silencieusement en cible plate ; les
informations propres à H05 (Evidence, résolution, continuation, chaînes,
sort d'épisode) restent lisibles sur les objets source.

Module frère optionnel, importable explicitement sous
``anamu.tonicization.bridge_tonal`` : aucun module du cœur de tonicisation
n'importe ``anamu.tonal``. Le vocabulaire de destination n'est pas recopié ici
— les classes `RomanChord`, `DegreeReading` et `HarmonicFunction` sont
importées depuis `anamu.tonal.function`.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.tonal.chords import Chord as TonalChord
from anamu.tonal.function import DegreeReading, HarmonicFunction, RomanChord
from anamu.tonal.pitch import Pitch as TonalPitch

from .episodes import TonicizationEpisode
from .pitch import Pitch
from .roman import Roman, label_for_degree, parse_roman
from .secondary import SecondaryDominant

__all__ = [
    "TonalReadingBridge",
    "TonalRomanBridge",
    "bridge_episode",
    "bridge_roman",
    "bridge_secondary",
    "to_degree_reading",
    "to_h05_roman",
    "to_tonal_roman",
]

#: Pertes structurelles : absentes du vocabulaire tonal, toujours déclarées.
_VOCABULARY_LOSSES: tuple[str, ...] = (
    "Evidence (preuve chromatique) absente du vocabulaire tonal",
    "résolution sensible/7e absente du vocabulaire tonal",
    "continuation (appui, retour, clôture) absente du vocabulaire tonal",
)


@dataclass(frozen=True, slots=True)
class TonalRomanBridge:
    """Conversion d'un chiffre romain H05 vers `tonal.function.RomanChord`."""

    roman: RomanChord
    losses: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "roman": self.roman.label(),
            "losses": list(self.losses),
        }


@dataclass(frozen=True, slots=True)
class TonalReadingBridge:
    """Conversion d'une dominante appliquée vers `tonal.function.DegreeReading`."""

    reading: DegreeReading
    losses: tuple[str, ...]

    @property
    def status(self) -> str:
        return self.reading.status

    @property
    def target_pc(self) -> int | None:
        return self.reading.target_pc

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.reading.status,
            "target_pc": self.reading.target_pc,
            "quality": self.reading.quality,
            "losses": list(self.losses),
        }


def _to_tonal_pitch(pitch: Pitch) -> TonalPitch:
    """Recopie de champs lettre + altération vers la hauteur du vocabulaire tonal."""
    return TonalPitch(pitch.letter, pitch.alter)


def _flatten_target(roman: Roman) -> tuple[int | None, int, bool, tuple[str, ...]]:
    """Cible plate (degré, altération, casse) + pertes déclarées.

    Une cible emboîtée (``V/V`` dans ``V7/V/V``) n'est **jamais** reconstruite :
    elle n'est pas exprimable en cible plate et les champs cible restent vides.
    Une cible plate conserve degré, altération et casse ; figure, renversement
    ou qualité au-delà de maj/min sont déclarés perdus.
    """
    target = roman.target
    if target is None:
        return None, 0, False, ()
    if target.target is not None:
        return (
            None,
            0,
            False,
            (
                (
                    f"cible emboîtée « {target.label()} » de « {roman.label()} » "
                    "non exprimable en cible plate : aucune cible reconstruite"
                ),
            ),
        )
    losses: list[str] = []
    if target.inversion not in (None, 0) or target.figure not in (None, "", "7"):
        losses.append(f"figure de la cible « {target.label()} » non exprimable en cible plate")
    if target.quality not in ("maj", "min"):
        losses.append(
            f"qualité de la cible « {target.label()} » non exprimable en cible plate "
            "(seule la casse l'est)"
        )
    return target.degree, target.alter, target.minor_case, tuple(losses)


def to_tonal_roman(roman: Roman) -> RomanChord:
    """Champs documentés d'un `Roman` H05 vers un `tonal.function.RomanChord`.

    Degré, altération, qualité, figure, renversement et cible (quand elle est
    plate) sont recopiés tels quels. La cible emboîtée n'est pas reconstruite —
    `bridge_roman` déclare la perte.
    """
    target_degree, target_alteration, target_minor, _ = _flatten_target(roman)
    return RomanChord(
        degree=roman.degree,
        alteration=roman.alter,
        quality=roman.quality,
        figure=roman.figure,
        inversion=roman.inversion,
        target_degree=target_degree,
        target_alteration=target_alteration,
        target_minor=target_minor,
        source=roman.source,
    )


def to_h05_roman(roman: RomanChord) -> Roman:
    """Champs documentés d'un `tonal.function.RomanChord` vers un `Roman` H05.

    La cible plate (``target_degree``, ``target_alteration``, ``target_minor``)
    est rendue par les règles propres à H05 (`label_for_degree`, `parse_roman`),
    sans règle musicale recopiée ici.
    """
    target: Roman | None = None
    if roman.target_degree is not None:
        target = parse_roman(
            label_for_degree(roman.target_degree, roman.target_alteration, minor=roman.target_minor)
        )
    return Roman(
        degree=roman.degree,
        alter=roman.alteration,
        quality=roman.quality,
        figure=roman.figure,
        inversion=roman.inversion,
        target=target,
        source=roman.source,
    )


def bridge_roman(roman: Roman) -> TonalRomanBridge:
    """Conversion complète avec déclaration des pertes de vocabulaire."""
    return TonalRomanBridge(roman=to_tonal_roman(roman), losses=_flatten_target(roman)[3])


def to_degree_reading(applied: SecondaryDominant) -> DegreeReading:
    """Dominante appliquée vers `tonal.function.DegreeReading` (sens composition).

    Le statut est la constante publique ``DegreeReading.TONICIZATION_CANDIDATE`` ;
    ``target_pc`` est la fondamentale de la cible immédiate, calculée par les
    règles propres à H05 (`SecondaryDominant.target_root`) — jamais redérivée.
    """
    members = applied.spelled()
    inversion = applied.inversion
    bass: TonalPitch | None = None
    if inversion:
        if inversion >= len(members):
            raise ValueError(f"renversement hors accord: {inversion}")
        bass = _to_tonal_pitch(members[inversion])
    chord = TonalChord(root=_to_tonal_pitch(applied.root()), quality=applied.quality, bass=bass)
    return DegreeReading(
        chord=chord,
        tonic_pc=applied.key.tonic_pc,
        mode=applied.key.mode,
        degree=None,
        alteration=0,
        quality=applied.quality,
        function=HarmonicFunction.TONICIZATION,
        status=DegreeReading.TONICIZATION_CANDIDATE,
        compatible=True,
        target_pc=applied.target_root().pc,
        inversion=chord.inversion,
    )


def bridge_secondary(applied: SecondaryDominant) -> TonalReadingBridge:
    """Conversion d'une dominante appliquée avec pertes déclarées.

    Déclare toujours l'absence d'Evidence, de résolution sensible/7e et de
    continuation dans le vocabulaire tonal ; la chaîne emboîtée (``V7/V/V``)
    et le degré appliqué ``vii°`` (non porté par ``DegreeReading``) sont
    déclarés quand ils concernent la source.
    """
    losses = list(_flatten_target(applied.roman())[3])
    losses.extend(_VOCABULARY_LOSSES)
    if applied.diminished:
        losses.append(
            "degré appliqué vii° non porté par DegreeReading (degree=None) : "
            f"libellé tonal divergent du libellé source « {applied.label()} »"
        )
    return TonalReadingBridge(reading=to_degree_reading(applied), losses=tuple(losses))


def bridge_episode(episode: TonicizationEpisode) -> TonalReadingBridge:
    """Épisode de tonicisation vers le vocabulaire tonal, pertes déclarées.

    Le sort de l'épisode (confirmé, chaîné, évadé, interrompu), son arrivée et
    la continuation n'appartiennent pas au vocabulaire tonal : ils restent
    lisibles sur l'épisode source et sont déclarés perdus ici.
    """
    inner = bridge_secondary(episode.applied)
    losses = inner.losses + (
        f"statut d'épisode « {episode.status} » absent du vocabulaire tonal",
        "arrivée ou évasion de l'épisode absente du vocabulaire tonal",
    )
    return TonalReadingBridge(reading=inner.reading, losses=losses)