"""Résolutions locales, décalées et retour de pédale — H07.c / H07.f.

La résolution locale d'une figure exacte 6/4 observe le mouvement réel des
deux voix supérieures : la **quarte** écrite au-dessus de la basse descend
d'un pas vers la **tierce**, la **sixte** descend d'un pas vers la **quinte**,
sur la même basse enregistrée. Majeur et mineur ne changent pas la direction ;
la sensible haussée du mineur est un fait de graphie signalé, jamais supposée.

Le parcours s'arrête au premier changement de basse enregistrée et une voix
qui quitte sa hauteur de figure sans atteindre sa cible abandonne sa
trajectoire : l'arrivée ultérieure d'une hauteur de cible ne la résout plus.
Sous graphie ``convention`` (hauteur MIDI nue), la quarte/sixte écrite et le
nombre diatonique du pas sont des artefacts de la convention explicite — la
hauteur observée est le membre le plus bas au-dessus de la basse et le pas
est sonnant (1–2 demi-tons), sans nombre diatonique revendiqué ; sous
graphie de source, le comportement historique est inchangé.

Deux lectures concurrentes sont conservées :

- la **résolution locale** (4→3 et 6→5) ;
- le **retour de pédale** (les voix supérieures reprennent l'accord tenu sur
  la basse constante), typique des figures de pédale.

Une résolution **décalée** est observée quand les deux voix n'atteignent pas
leur cible sur la même tranche ; une trajectoire abandonnée est
**interrompue**, jamais déclarée résolue.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Sequence

from .events import SliceRecord
from .figures import SixFourFigure
from .pitch import Pitch, simple_number, written_interval

__all__ = [
    "Mode",
    "ResolutionKind",
    "ResolutionReport",
    "expected_targets",
    "resolve_local",
]


class Mode(Enum):
    MAJOR = "majeur"
    MINOR = "mineur"


class ResolutionKind(Enum):
    SIMULTANEOUS = "simultanée"
    DELAYED = "décalée"
    PEDAL_RETURN = "retour de pédale"
    INTERRUPTED = "interrompue"
    NOT_OBSERVED = "non observée"


def expected_targets(bass: Pitch, mode: Mode) -> tuple[Pitch, Pitch]:
    """Cibles orthographiées de la résolution : tierce puis quinte au-dessus de la basse.

    En mineur la tierce attendue est la sensible haussée (tierce majeure de la
    dominante) ; l'orthographe exacte est proposée, l'observation reste reine.
    """
    third_letter = bass.transposed_letters(2)
    fifth_letter = bass.transposed_letters(4)
    third_pc = (bass.pc + 4) % 12
    fifth_pc = (bass.pc + 7) % 12
    third_alter = _alter_for_letter(third_letter, third_pc, bass.octave)
    fifth_alter = _alter_for_letter(fifth_letter, fifth_pc, bass.octave)
    third = Pitch(third_letter, third_alter, bass.octave if _written_above(third_letter, bass) else bass.octave + 1)
    fifth = Pitch(fifth_letter, fifth_alter, bass.octave if _written_above(fifth_letter, bass) else bass.octave + 1)
    return third, fifth


def _written_above(letter: str, bass: Pitch) -> bool:
    from .pitch import LETTERS

    return LETTERS.index(letter) > LETTERS.index(bass.letter)


def _alter_for_letter(letter: str, target_pc: int, octave: int) -> int:
    from .pitch import NATURAL_PC

    alter = target_pc - NATURAL_PC[letter]
    while alter > 3:
        alter -= 12
    while alter < -3:
        alter += 12
    return alter


@dataclass(frozen=True, slots=True)
class ResolutionReport:
    """Constat de résolution : faits observés, décalage, lecture concurrente."""

    kind: ResolutionKind
    bass: Pitch
    fourth: Pitch
    sixth: Pitch
    fourth_to_third: bool
    sixth_to_fifth: bool
    bass_preserved: bool
    fourth_resolved_at: Fraction | None
    sixth_resolved_at: Fraction | None
    expected_third: Pitch
    expected_fifth: Pitch
    competing: tuple[str, ...]
    notes: tuple[str, ...]
    mode: Mode

    @property
    def fully_resolved(self) -> bool:
        return self.fourth_to_third and self.sixth_to_fifth

    def as_dict(self) -> dict:
        return {
            "kind": self.kind.value,
            "bass": self.bass.full_name,
            "fourth": self.fourth.full_name,
            "sixth": self.sixth.full_name,
            "fourth_to_third": self.fourth_to_third,
            "sixth_to_fifth": self.sixth_to_fifth,
            "bass_preserved": self.bass_preserved,
            "fourth_resolved_at": str(self.fourth_resolved_at)
            if self.fourth_resolved_at is not None
            else None,
            "sixth_resolved_at": str(self.sixth_resolved_at)
            if self.sixth_resolved_at is not None
            else None,
            "expected_third": self.expected_third.full_name,
            "expected_fifth": self.expected_fifth.full_name,
            "competing": list(self.competing),
            "notes": list(self.notes),
            "mode": self.mode.value,
        }


def _is_target_of_third(cand: Pitch, bass: Pitch) -> bool:
    wi = written_interval(bass, cand)
    return simple_number(wi.number) == 3 and wi.direction == 1


def _is_target_of_fifth(cand: Pitch, bass: Pitch) -> bool:
    wi = written_interval(bass, cand)
    return simple_number(wi.number) == 5 and wi.direction == 1


def _moved_down_by_step(before: Pitch, after: Pitch) -> bool:
    wi = written_interval(after, before)
    return simple_number(wi.number) == 2 and after.midi < before.midi


def _moved_down_sounding(before: Pitch, after: Pitch) -> bool:
    """Descente d'un pas sonnant sur hauteur MIDI nue (graphie convention).

    Sur une hauteur MIDI nue, la graphie est une convention (préférence
    diésée) : le nombre diatonique écrit est un artefact de la convention
    (mi♭ sonnant noté D♯4, si♭ sonnant noté A♯3), jamais un fait de source.
    Le pas est donc observé en demi-tons (1 ou 2, jamais 0 ni davantage),
    sans revendiquer de nombre diatonique. La cible, elle, reste définie
    par l'intervalle écrit au-dessus de la basse — la triade sonnante
    exacte l'impose — et doit en outre descendre d'un pas sonnant.
    """
    return 1 <= before.midi - after.midi <= 2


def _lowest_above_bass(members: Sequence[Pitch], bass: Pitch) -> Pitch | None:
    """Plus basse hauteur du membre au-dessus de la basse (sonnante).

    Sous graphie convention, la quarte/sixte *écrite* peut manquer ou être
    faussée par la convention même si la collection sonnante est exacte :
    la hauteur observée est alors le membre le plus bas au-dessus du grave
    (celui qu'une résolution 4→3 / 6→5 s'attache à faire descendre).
    """
    above = [p for p in members if p.midi > bass.midi]
    pool = above or list(members)
    return min(pool, key=lambda p: (p.midi, p.letter, p.alter)) if pool else None


def resolve_local(
    figure: SixFourFigure | SliceRecord,
    following: Sequence[SliceRecord],
    mode: Mode = Mode.MAJOR,
    previous: Sequence[SliceRecord] = (),
) -> ResolutionReport:
    """Observe la résolution locale d'une figure exacte 6/4 sur les tranches suivantes.

    ``previous`` permet de signaler la lecture concurrente « retour de pédale »
    quand l'accord précédent sur la même basse est restauré.

    Le parcours suit les tranches fournies en ordre et **s'arrête à la
    première tranche dont la basse enregistrée a changé** : une résolution
    locale se joue sur la même basse ; au-delà du changement de grave, la
    trajectoire est interrompue, jamais résolue par une cible lointaine
    aperçue après coup (la borne de recherche borne le nombre de tranches
    fournies, elle ne franchit pas un changement de grave).

    Une voix qui **quitte** sa hauteur de figure (présente au départ,
    absente dès la première tranche suivante suivie) sans avoir atteint sa
    cible abandonne sa trajectoire : l'arrivée ultérieure d'une hauteur de
    cible — autre ligne, réattaque ou retour — ne la *résout* plus. Une
    trajectoire dont une voix a ainsi disparu, ou dont une seule voix a
    atteint sa cible, est **interrompue**.

    Quand la figure vient d'une tranche à graphie ``convention`` (hauteur
    MIDI nue), la quarte/sixte *écrite* et le nombre diatonique du pas
    sont des artefacts de la convention explicite, jamais des faits de
    source : la hauteur observée est le membre le plus bas au-dessus de la
    basse et la descente d'un pas est sonnante (1–2 demi-tons), la cible
    restant l'intervalle écrit tierce/quinte au-dessus de la basse que la
    triade sonnante exacte impose. Sous graphie de source, le comportement
    historique est inchangé (quarte/sixte écrites requises, pas diatonique
    écrit, ``ValueError`` sans elles).
    """
    if isinstance(figure, SliceRecord):
        fig = figure.figure
        if fig is None:
            raise ValueError("la tranche ne porte aucune figure exacte 6/4")
    else:
        fig = figure
    bass = fig.bass
    fourth = fig.written_fourth
    sixth = fig.written_sixth
    convention = fig.spelling_status != "source"
    if fourth is None or sixth is None:
        if not convention:
            raise ValueError("figure sans quarte ni sixte écrite")
        fourth = _lowest_above_bass(fig.root_pitches, bass)
        sixth = _lowest_above_bass(fig.third_pitches, bass)
        if fourth is None or sixth is None:
            raise ValueError("figure convention sans membre au-dessus de la basse")
    moved_down = _moved_down_sounding if convention else _moved_down_by_step
    expected_third, expected_fifth = expected_targets(bass, mode)

    notes: list[str] = []
    competing: list[str] = []

    fourth_at: Fraction | None = None
    sixth_at: Fraction | None = None
    fourth_to_third = False
    sixth_to_fifth = False
    fourth_abandoned = False
    sixth_abandoned = False
    bass_preserved = False
    prev_pcs: set[frozenset[int]] = {frozenset(r.slice.pcs) for r in previous}

    for rec in following:
        if rec.bass.midi != bass.midi:
            break
        bass_preserved = True
        pcs = frozenset(rec.slice.pcs)
        if pcs in prev_pcs:
            competing.append(f"retour de pédale observé sur {rec.bass.full_name} à {rec.onset}")
        for p in rec.pitches:
            if (
                not fourth_to_third
                and not fourth_abandoned
                and _is_target_of_third(p, bass)
                and moved_down(fourth, p)
            ):
                fourth_to_third = True
                fourth_at = rec.onset
            if (
                not sixth_to_fifth
                and not sixth_abandoned
                and _is_target_of_fifth(p, bass)
                and moved_down(sixth, p)
            ):
                sixth_to_fifth = True
                sixth_at = rec.onset
        if not fourth_to_third and fourth not in rec.pitches:
            fourth_abandoned = True
        if not sixth_to_fifth and sixth not in rec.pitches:
            sixth_abandoned = True

    if convention:
        notes.append(
            "graphie convention (hauteur MIDI nue) : pas observé sonnant, "
            "aucun nombre diatonique revendiqué"
        )
    if mode is Mode.MINOR:
        notes.append("sensible haussée attendue en tierce de la résolution (graphie, non imposée)")

    if fourth_to_third and sixth_to_fifth and fourth_at == sixth_at:
        kind = ResolutionKind.SIMULTANEOUS
    elif fourth_to_third and sixth_to_fifth and fourth_at != sixth_at:
        kind = ResolutionKind.DELAYED
        notes.append(
            f"résolution décalée : quarte à {fourth_at}, sixte à {sixth_at}"
        )
    elif fourth_to_third or sixth_to_fifth or fourth_abandoned or sixth_abandoned:
        kind = ResolutionKind.INTERRUPTED
        if fourth_abandoned or sixth_abandoned:
            notes.append("une voix a quitté sa hauteur de figure sans atteindre sa cible ; trajectoire interrompue")
        else:
            notes.append("une seule voix a atteint sa cible ; trajectoire interrompue")
    elif competing:
        kind = ResolutionKind.PEDAL_RETURN
        notes.append("aucune résolution 4→3/6→5 ; retour de pédale observé")
    else:
        kind = ResolutionKind.NOT_OBSERVED
        notes.append("aucune cible observée sur les tranches fournies")

    if competing and kind in (ResolutionKind.SIMULTANEOUS, ResolutionKind.DELAYED):
        notes.append("lecture concurrente de retour de pédale conservée")

    return ResolutionReport(
        kind=kind,
        bass=bass,
        fourth=fourth,
        sixth=sixth,
        fourth_to_third=fourth_to_third,
        sixth_to_fifth=sixth_to_fifth,
        bass_preserved=bass_preserved,
        fourth_resolved_at=fourth_at,
        sixth_resolved_at=sixth_at,
        expected_third=expected_third,
        expected_fifth=expected_fifth,
        competing=tuple(competing),
        notes=tuple(notes),
        mode=mode,
    )
