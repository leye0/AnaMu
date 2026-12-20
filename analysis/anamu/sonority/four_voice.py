"""Repartition d'un voicing enregistre a quatre voix — chantier 01 (H01).

Decrit la **repartition** d'un voicing enregistre en quatre roles
(basse, tenor, alto, soprano) a partir des touches MIDI reellement jouees :

- **roles** : attribution deterministe par registre (du grave vers l'aigu) ;
- **membres portes** : fondamentale, tierce, quinte, septieme, extension ou
  note etrangere, selon la `Lecture` du noyau (fondamentale + qualite) ;
- **espacement** : ecarts entre voix adjacentes, compares a l'espacement
  maximal declare ;
- **doublures** : memes portes par plusieurs roles, identifiees par role ;
- **croisement** : drapeau quand une voix n'est pas strictement au-dessus de
  la precedente (inversion ou unisson).

Les bornes de registre (`BASS_RANGE`, `TENOR_RANGE`, `ALTO_RANGE`,
`SOPRANO_RANGE`) et l'espacement maximal (`MAX_ADJACENT_SPAN`) proviennent
d'`anamu.harmony.voices` : aucune constante n'est dupliquee ici. Ce module
decrit sans qualifier un voicing de « bon » ou « mauvais » ; il ne realise
pas de SATB et ne controle pas la conduite (`voicings_for`,
`check_voice_leading` restent dans `anamu.harmony.voices`).

Etat explicite hors quatre touches :

- moins de quatre touches -> `voix_manquantes` : les roles superieurs non
  atteints sont nommes, aucune voix n'est fabriquee ;
- plus de quatre touches -> `voix_excedentes` : les touches en exces sont
  conservees et nommees, aucune voix n'est supprimee.

Convention d'attribution : les touches enregistrees sont triees du grave a
l'aigu, puis les roles sont remplis depuis la basse (`basse`, `tenor`,
`alto`, `soprano`). Sans `Lecture`, le membre porte est explicitement
`inconnu` ; une touche hors gabarit est explicitement `etrangere`.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from anamu.harmony.voices import (
    ALTO_RANGE,
    BASS_RANGE,
    MAX_ADJACENT_SPAN,
    SOPRANO_RANGE,
    TENOR_RANGE,
)

from .models import Sonority, pc
from .qualities import SPECS
from .reading import Lecture

#: roles dans l'ordre deterministe du grave vers l'aigu
ROLE_ORDER: tuple[str, ...] = ("basse", "tenor", "alto", "soprano")

#: borne de registre declaree pour chaque role (celles d'anamu.harmony.voices)
ROLE_RANGES: dict[str, tuple[int, int]] = {
    "basse": BASS_RANGE,
    "tenor": TENOR_RANGE,
    "alto": ALTO_RANGE,
    "soprano": SOPRANO_RANGE,
}

#: nombre de voix attendu pour une repartition complete
EXPECTED_VOICES = 4

#: membres portes possibles
MEMBER_ROOT = "fondamentale"
MEMBER_THIRD = "tierce"
MEMBER_FIFTH = "quinte"
MEMBER_SEVENTH = "septieme"
MEMBER_EXTENSION = "extension"
MEMBER_FOREIGN = "etrangere"
MEMBER_UNKNOWN = "inconnu"

#: etats de texture hors quatre touches
STATE_FOUR = "quatre_voix"
STATE_MISSING = "voix_manquantes"
STATE_EXCESS = "voix_excedentes"

_THIRDS = (3, 4)


@dataclass(frozen=True, slots=True)
class VoiceRole:
    """Une voix enregistree : role, touche et membre porte de l'accord."""

    role: str
    key: int
    member: str
    interval: int | None
    pitch_class: int
    declared_range: tuple[int, int]
    in_declared_range: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role,
            "key": self.key,
            "member": self.member,
            "interval": self.interval,
            "pitch_class": self.pitch_class,
            "declared_range": list(self.declared_range),
            "in_declared_range": self.in_declared_range,
        }


@dataclass(frozen=True, slots=True)
class VoiceGap:
    """Ecart entre deux voix adjacentes (rôle grave, rôle aigu)."""

    lower_role: str
    upper_role: str
    lower_key: int
    upper_key: int
    semitones: int
    over_max_span: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "lower_role": self.lower_role,
            "upper_role": self.upper_role,
            "lower_key": self.lower_key,
            "upper_key": self.upper_key,
            "semitones": self.semitones,
            "over_max_span": self.over_max_span,
        }


@dataclass(frozen=True, slots=True)
class RoleDoubling:
    """Doublure : un membre (classe de hauteur) porte par plusieurs roles."""

    member: str
    pitch_class: int
    roles: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "member": self.member,
            "pitch_class": self.pitch_class,
            "roles": list(self.roles),
        }


@dataclass(frozen=True, slots=True)
class ExtraKey:
    """Touche enregistree en excedant du schema a quatre voix, jamais supprimee."""

    key: int
    member: str
    interval: int | None
    pitch_class: int

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "member": self.member,
            "interval": self.interval,
            "pitch_class": self.pitch_class,
        }


@dataclass(frozen=True, slots=True)
class FourVoiceLayout:
    """Repartition enregistree d'un voicing selon quatre roles."""

    keys: tuple[int, ...]
    state: str
    voices: tuple[VoiceRole, ...]
    gaps: tuple[VoiceGap, ...]
    doublings: tuple[RoleDoubling, ...]
    has_crossing: bool
    crossing_pairs: tuple[tuple[str, str], ...]
    missing_roles: tuple[str, ...]
    extra_keys: tuple[ExtraKey, ...]
    max_adjacent_span: int

    @property
    def size(self) -> int:
        return len(self.keys)

    @property
    def is_complete_four_voice(self) -> bool:
        return self.state == STATE_FOUR

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "size": self.size,
            "state": self.state,
            "voices": [v.to_dict() for v in self.voices],
            "gaps": [g.to_dict() for g in self.gaps],
            "doublings": [d.to_dict() for d in self.doublings],
            "has_crossing": self.has_crossing,
            "crossing_pairs": [list(p) for p in self.crossing_pairs],
            "missing_roles": list(self.missing_roles),
            "extra_keys": [k.to_dict() for k in self.extra_keys],
            "expected_voices": EXPECTED_VOICES,
            "max_adjacent_span": self.max_adjacent_span,
        }


def member_for(key: int, lecture: Lecture | None) -> tuple[str, int | None]:
    """Membre de l'accord porte par une touche, selon la lecture du noyau.

    Retourne `(membre, intervalle_depuis_la_fondamentale)`. Sans `Lecture`,
    le membre est `inconnu` et l'intervalle `None`. Une classe de hauteur
    hors gabarit est `etrangere`, jamais absorbee.
    """
    if lecture is None:
        return MEMBER_UNKNOWN, None
    interval = (pc(key) - lecture.root) % 12
    if any(pc(note) == pc(key) for note in lecture.foreign_notes):
        return MEMBER_FOREIGN, interval
    return _member_of_interval(interval, lecture), interval


def _member_of_interval(interval: int, lecture: Lecture) -> str:
    spec = SPECS[lecture.quality]
    if interval == 0:
        return MEMBER_ROOT
    if interval in _THIRDS and interval in spec.shell:
        return MEMBER_THIRD
    if interval == spec.fifth:
        return MEMBER_FIFTH
    if interval in spec.shell:
        return MEMBER_SEVENTH
    if interval in spec.extensions:
        return MEMBER_EXTENSION
    return MEMBER_FOREIGN


def four_voice_layout(
    source: Sonority | Lecture,
    lecture: Lecture | None = None,
) -> FourVoiceLayout:
    """Repartition a quatre voix d'une sonorite enregistree.

    `source` est une `Sonority` (avec eventuellement une `Lecture` fournie
    separement) ou une `Lecture` directe. L'attribution des roles suit
    l'ordre des registres enregistres : la touche la plus grave recoit
    `basse`, puis `tenor`, `alto`, `soprano`. Les touches excédentes sont
    conservees ; les roles non atteints sont nommes manquants. Aucune voix
    n'est fabriquee ni supprimee.
    """
    if isinstance(source, Lecture):
        if lecture is not None:
            raise ValueError("lecture fournie deux fois")
        lecture = source
        sonority = source.sonority
    else:
        sonority = source

    keys = tuple(sorted(sonority.keys))
    if not keys:
        raise ValueError("sonorite vide")

    n = len(keys)
    if n == EXPECTED_VOICES:
        state = STATE_FOUR
    elif n < EXPECTED_VOICES:
        state = STATE_MISSING
    else:
        state = STATE_EXCESS

    assigned_count = min(n, EXPECTED_VOICES)
    voices: list[VoiceRole] = []
    for role, key in zip(ROLE_ORDER[:assigned_count], keys[:assigned_count]):
        member, interval = member_for(key, lecture)
        declared = ROLE_RANGES[role]
        voices.append(
            VoiceRole(
                role=role,
                key=key,
                member=member,
                interval=interval,
                pitch_class=pc(key),
                declared_range=declared,
                in_declared_range=declared[0] <= key <= declared[1],
            )
        )

    extra_keys = []
    for key in keys[assigned_count:]:
        member, interval = member_for(key, lecture)
        extra_keys.append(
            ExtraKey(key=key, member=member, interval=interval, pitch_class=pc(key))
        )

    missing_roles = ROLE_ORDER[assigned_count:]

    gaps: list[VoiceGap] = []
    for lower, upper in itertools.pairwise(voices):
        span = upper.key - lower.key
        gaps.append(
            VoiceGap(
                lower_role=lower.role,
                upper_role=upper.role,
                lower_key=lower.key,
                upper_key=upper.key,
                semitones=span,
                over_max_span=span > MAX_ADJACENT_SPAN,
            )
        )

    crossing_pairs: list[tuple[str, str]] = []
    for lower, upper in itertools.pairwise(voices):
        if upper.key <= lower.key:
            crossing_pairs.append((lower.role, upper.role))

    return FourVoiceLayout(
        keys=keys,
        state=state,
        voices=tuple(voices),
        gaps=tuple(gaps),
        doublings=_role_doublings(voices),
        has_crossing=bool(crossing_pairs),
        crossing_pairs=tuple(crossing_pairs),
        missing_roles=tuple(missing_roles),
        extra_keys=tuple(extra_keys),
        max_adjacent_span=MAX_ADJACENT_SPAN,
    )


def _role_doublings(voices: tuple[VoiceRole, ...]) -> tuple[RoleDoubling, ...]:
    """Doublures par role : meme classe de hauteur portee par plusieurs roles."""
    by_pc: dict[int, list[VoiceRole]] = {}
    for voice in voices:
        by_pc.setdefault(voice.pitch_class, []).append(voice)
    doublings: list[RoleDoubling] = []
    for pitch_class in sorted(by_pc):
        group = by_pc[pitch_class]
        if len(group) < 2:
            continue
        doublings.append(
            RoleDoubling(
                member=group[0].member,
                pitch_class=pitch_class,
                roles=tuple(v.role for v in group),
            )
        )
    return tuple(doublings)


__all__ = [
    "EXPECTED_VOICES",
    "MEMBER_EXTENSION",
    "MEMBER_FIFTH",
    "MEMBER_FOREIGN",
    "MEMBER_ROOT",
    "MEMBER_SEVENTH",
    "MEMBER_THIRD",
    "MEMBER_UNKNOWN",
    "ROLE_ORDER",
    "ROLE_RANGES",
    "STATE_EXCESS",
    "STATE_FOUR",
    "STATE_MISSING",
    "ExtraKey",
    "FourVoiceLayout",
    "RoleDoubling",
    "VoiceGap",
    "VoiceRole",
    "four_voice_layout",
    "member_for",
]
