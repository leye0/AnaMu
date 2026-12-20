"""Conduite des voix entre sonorites — chantier 01 (H01).

Decrit le **mouvement** des notes entre deux sonorites consecutives :
tons communs, mouvements conjoints/disjoints, paralleles de quintes et
d'octaves. C'est le complement des renversements : la meme progression peut
etre lue de facon differente selon la conduite.

Deux modes d'appariement coexistent :

- **appariement glouton** (`voice_leading`) : chaque note de depart lie la
  note d'arrivee la plus proche non encore utilisee. C'est le mode des
  textures sans identites de voix ; son comportement est inchange.
- **appariement par identites de roles** (`role_voice_leading`) : les voix
  de deux voicings a quatre voix reparties (produites par
  `sonority.four_voice`) sont appariees role a role (basse vers basse,
  tenor vers tenor, etc.), de facon deterministe. Les mouvements de chaque
  voix (intervalle, conjoint/disjoint, ton commun) sont exposes, et les
  paralleles de quintes (7) et d'octaves (12) sont calcules sur ces paires
  identifiees. Un parallele ne se manifestant que sous l'appariement
  glouton est distingue d'un parallele reel entre identites.

Un conflit d'identite (doublure : deux touches pour un meme role) est
resolu de facon deterministe (la touche la plus grave est retenue) et
declare dans le resultat, jamais masque.

Le module decrit geometriquement — il ne qualifie pas une conduite de
« correcte » selon un style donne : les regles contextuelles (sensible,
napolitaine) et `check_voice_leading` restent dans `anamu.harmony.voices`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Sequence

from .four_voice import ROLE_ORDER, FourVoiceLayout, four_voice_layout
from .models import Sonority, pc


@dataclass(frozen=True, slots=True)
class VoiceMove:
    """Mouvement d'une paire de notes entre deux sonorites."""

    from_key: int
    to_key: int
    interval: int
    conjoint: bool
    common_tone: bool

    @property
    def from_pc(self) -> int:
        return pc(self.from_key)

    @property
    def to_pc(self) -> int:
        return pc(self.to_key)

    def to_dict(self) -> dict[str, object]:
        return {
            "from_key": self.from_key,
            "to_key": self.to_key,
            "interval": self.interval,
            "conjoint": self.conjoint,
            "common_tone": self.common_tone,
        }


@dataclass(frozen=True, slots=True)
class VoiceLeading:
    """Conduite des voix entre deux sonorites."""

    from_keys: tuple[int, ...]
    to_keys: tuple[int, ...]
    moves: tuple[VoiceMove, ...]
    common_tones: tuple[int, ...]
    stepwise_count: int
    leap_count: int
    parallel_fifths: bool
    parallel_octaves: bool

    @property
    def size(self) -> int:
        return len(self.moves)

    @property
    def has_common_tones(self) -> bool:
        return bool(self.common_tones)

    @property
    def all_stepwise(self) -> bool:
        return self.leap_count == 0 and self.size > 0

    def to_dict(self) -> dict[str, object]:
        return {
            "from_keys": list(self.from_keys),
            "to_keys": list(self.to_keys),
            "moves": [m.to_dict() for m in self.moves],
            "common_tones": list(self.common_tones),
            "stepwise_count": self.stepwise_count,
            "leap_count": self.leap_count,
            "parallel_fifths": self.parallel_fifths,
            "parallel_octaves": self.parallel_octaves,
        }


def _pair_moves(from_keys: tuple[int, ...], to_keys: tuple[int, ...]) -> tuple[VoiceMove, ...]:
    """Apparie les notes de deux sonorites par la plus proche dans l'ordre.

    Strategie gloutonne : chaque note de depart est liee a la note d'arrivee
    la plus proche non encore utilisee. C'est un appariement simplifie, pas
    une affectation de voix canonique (qui exigerait des identites de voix).
    """
    if not from_keys or not to_keys:
        return ()
    remaining = sorted(to_keys)
    moves: list[VoiceMove] = []
    for source in sorted(from_keys):
        if not remaining:
            break
        best = min(remaining, key=lambda t: abs(t - source))
        remaining.remove(best)
        interval = best - source
        moves.append(
            VoiceMove(
                from_key=source,
                to_key=best,
                interval=interval,
                conjoint=abs(interval) <= 2,
                common_tone=pc(source) == pc(best),
            )
        )
    return tuple(moves)


def _parallel_pairs(
    moves: Sequence[VoiceMove] | Sequence[RoleMove],
    interval_size: int,
) -> tuple[tuple[int, int], ...]:
    """Paires de mouvements paralleles a l'intervalle donne (7 = quinte, 12 = octave).

    L'intervalle est mesure **entre les deux voix** (pas le mouvement) :
    quintes paralleles = intervalle 7 entre les voix, octaves = 12.
    Seuls les mouvements memes sens (strictement) sont retenus.
    """
    pairs: list[tuple[int, int]] = []
    for i, a in enumerate(moves):
        for j in range(i + 1, len(moves)):
            b = moves[j]
            from_gap = abs(a.from_key - b.from_key)
            to_gap = abs(a.to_key - b.to_key)
            if from_gap == interval_size and to_gap == interval_size:
                same_sense = (a.interval > 0 and b.interval > 0) or (
                    a.interval < 0 and b.interval < 0
                )
                if same_sense:
                    pairs.append((i, j))
    return tuple(pairs)


def _has_parallel(moves: tuple[VoiceMove, ...], interval_size: int) -> bool:
    """Paralleles exactes : deux voix a l'intervalle donne, mouvement dans le meme sens."""
    return bool(_parallel_pairs(moves, interval_size))


def voice_leading(
    from_sonority: Sonority | Sequence[int],
    to_sonority: Sonority | Sequence[int],
) -> VoiceLeading:
    """Conduite des voix entre deux sonorites consecutives."""
    if isinstance(from_sonority, Sonority):
        from_keys = from_sonority.registered_keys
    else:
        from_keys = tuple(sorted(int(k) for k in from_sonority))  # type: ignore[union-attr]
    if isinstance(to_sonority, Sonority):
        to_keys = to_sonority.registered_keys
    else:
        to_keys = tuple(sorted(int(k) for k in to_sonority))  # type: ignore[union-attr]

    moves = _pair_moves(from_keys, to_keys)
    common = tuple(sorted({m.from_key for m in moves if m.common_tone}))
    stepwise = sum(1 for m in moves if m.conjoint)
    leaps = sum(1 for m in moves if not m.conjoint)
    return VoiceLeading(
        from_keys=from_keys,
        to_keys=to_keys,
        moves=moves,
        common_tones=common,
        stepwise_count=stepwise,
        leap_count=leaps,
        parallel_fifths=_has_parallel(moves, 7),
        parallel_octaves=_has_parallel(moves, 12),
    )


def sequence_voice_leading(
    sonorities: Sequence[Sonority | Sequence[int]],
) -> tuple[VoiceLeading, ...]:
    """Conduite des voix sur toute une progression."""
    items = [
        s if isinstance(s, Sonority) else Sonority.from_keys(int(k) for k in s)
        for s in sonorities
    ]
    return tuple(voice_leading(items[i], items[i + 1]) for i in range(len(items) - 1))


# --- conduite par identites de roles (quatre voix reparties) -----------------

#: intervalle entre voix d'un parallele de quintes
INTERVAL_FIFTH = 7

#: intervalle entre voix d'un parallele d'octaves
INTERVAL_OCTAVE = 12

#: appariement par identites de roles
ASSIGNMENT_IDENTITY = "identite"

#: appariement glouton (sans identites)
ASSIGNMENT_GREEDY = "glouton"

#: cote d'un conflit d'identite
SIDE_FROM = "from"
SIDE_TO = "to"

#: sources acceptees pour l'appariement par identites de roles
RoleSource = FourVoiceLayout | Sonority | Mapping[str, "Sequence[int] | int"] | Sequence[int]


@dataclass(frozen=True, slots=True)
class RoleMove:
    """Mouvement d'une voix identifiee (par role) entre deux voicings."""

    role: str
    from_key: int
    to_key: int
    interval: int
    conjoint: bool
    common_tone: bool

    @property
    def from_pc(self) -> int:
        return pc(self.from_key)

    @property
    def to_pc(self) -> int:
        return pc(self.to_key)

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role,
            "from_key": self.from_key,
            "to_key": self.to_key,
            "interval": self.interval,
            "conjoint": self.conjoint,
            "common_tone": self.common_tone,
        }


@dataclass(frozen=True, slots=True)
class IdentityConflict:
    """Conflit d'identite : doublure, deux touches pour un meme role.

    Resolution deterministe : la touche la plus grave est retenue ; toutes
    les touches candidates et la touche retenue sont declarees.
    """

    role: str
    side: str
    keys: tuple[int, ...]
    kept_key: int

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role,
            "side": self.side,
            "keys": list(self.keys),
            "kept_key": self.kept_key,
        }


@dataclass(frozen=True, slots=True)
class ParallelEvent:
    """Parallele de quintes (7) ou d'octaves (12) entre deux voix identifiees."""

    interval_size: int
    roles: tuple[str, str]
    from_keys: tuple[int, int]
    to_keys: tuple[int, int]
    assignment: str

    @property
    def kind(self) -> str:
        return "quinte" if self.interval_size == INTERVAL_FIFTH else "octave"

    def to_dict(self) -> dict[str, object]:
        return {
            "interval_size": self.interval_size,
            "kind": self.kind,
            "roles": list(self.roles),
            "from_keys": list(self.from_keys),
            "to_keys": list(self.to_keys),
            "assignment": self.assignment,
        }


@dataclass(frozen=True, slots=True)
class RoleLeading:
    """Conduite des voix entre deux voicings a quatre voix reparties.

    L'appariement est fait par identite de role (basse vers basse, tenor
    vers tenor, etc.). Les paralleles de `parallels` sont reels entre
    identites ; ceux de `greedy_only_parallels` ne se manifestent que sous
    l'appariement glouton et sont distingues. Les conflits d'identite
    resolus sont dans `identity_conflicts`.
    """

    from_keys: tuple[int, ...]
    to_keys: tuple[int, ...]
    moves: tuple[RoleMove, ...]
    common_tones: tuple[int, ...]
    common_tone_roles: tuple[str, ...]
    stepwise_count: int
    leap_count: int
    parallel_fifths: bool
    parallel_octaves: bool
    greedy_parallel_fifths: bool
    greedy_parallel_octaves: bool
    parallels: tuple[ParallelEvent, ...]
    greedy_parallels: tuple[ParallelEvent, ...]
    greedy_only_parallels: tuple[ParallelEvent, ...]
    identity_conflicts: tuple[IdentityConflict, ...]
    missing_from_roles: tuple[str, ...]
    missing_to_roles: tuple[str, ...]
    extra_from_keys: tuple[int, ...]
    extra_to_keys: tuple[int, ...]

    @property
    def size(self) -> int:
        return len(self.moves)

    @property
    def has_common_tones(self) -> bool:
        return bool(self.common_tones)

    @property
    def all_stepwise(self) -> bool:
        return self.leap_count == 0 and self.size > 0

    @property
    def greedy_only_parallel_fifths(self) -> bool:
        return any(e.interval_size == INTERVAL_FIFTH for e in self.greedy_only_parallels)

    @property
    def greedy_only_parallel_octaves(self) -> bool:
        return any(e.interval_size == INTERVAL_OCTAVE for e in self.greedy_only_parallels)

    def to_dict(self) -> dict[str, object]:
        return {
            "from_keys": list(self.from_keys),
            "to_keys": list(self.to_keys),
            "moves": [m.to_dict() for m in self.moves],
            "common_tones": list(self.common_tones),
            "common_tone_roles": list(self.common_tone_roles),
            "stepwise_count": self.stepwise_count,
            "leap_count": self.leap_count,
            "parallel_fifths": self.parallel_fifths,
            "parallel_octaves": self.parallel_octaves,
            "greedy_parallel_fifths": self.greedy_parallel_fifths,
            "greedy_parallel_octaves": self.greedy_parallel_octaves,
            "parallels": [e.to_dict() for e in self.parallels],
            "greedy_parallels": [e.to_dict() for e in self.greedy_parallels],
            "greedy_only_parallels": [e.to_dict() for e in self.greedy_only_parallels],
            "identity_conflicts": [c.to_dict() for c in self.identity_conflicts],
            "missing_from_roles": list(self.missing_from_roles),
            "missing_to_roles": list(self.missing_to_roles),
            "extra_from_keys": list(self.extra_from_keys),
            "extra_to_keys": list(self.extra_to_keys),
        }


def _role_key_map(source: RoleSource) -> tuple[dict[str, tuple[int, ...]], tuple[int, ...]]:
    """Extrait role -> touches candidates et touches excedentes, sans resoudre.

    Accepte un `FourVoiceLayout` (roles produits par `sonority.four_voice`),
    une `Sonorite` ou une suite de touches (reparties via `four_voice_layout`),
    ou un mapping role -> touches (eventuellement plusieurs touches par role).
    """
    if isinstance(source, FourVoiceLayout):
        raw: dict[str, list[int]] = {}
        for voice in source.voices:
            raw.setdefault(voice.role, []).append(int(voice.key))
        extras = tuple(int(item.key) for item in source.extra_keys)
        return {role: tuple(keys) for role, keys in raw.items()}, extras
    if isinstance(source, Sonority):
        return _role_key_map(four_voice_layout(source))
    if isinstance(source, Mapping):
        mapped: dict[str, tuple[int, ...]] = {}
        for role, keys in source.items():
            if isinstance(keys, int):
                mapped[role] = (int(keys),)
            else:
                mapped[role] = tuple(int(k) for k in keys)
        return mapped, ()
    keys = tuple(int(k) for k in source)
    if not keys:
        return {}, ()
    return _role_key_map(four_voice_layout(Sonority.from_keys(keys)))


def _resolve_role_keys(
    raw: dict[str, tuple[int, ...]],
    side: str,
) -> tuple[dict[str, int], tuple[IdentityConflict, ...]]:
    """Resolution deterministe role -> touche ; conflits declares, jamais masques.

    Une touche est retenue par role (la plus grave). Plusieurs touches pour un
    meme role forment un conflit d'identite (doublure) : toutes les candidates
    et la touche retenue sont exposees dans `IdentityConflict`.
    """
    for role in raw:
        if role not in ROLE_ORDER:
            raise ValueError(f"role inconnu: {role}")
    resolved: dict[str, int] = {}
    conflicts: list[IdentityConflict] = []
    for role in ROLE_ORDER:
        keys = raw.get(role, ())
        if not keys:
            continue
        ordered = tuple(sorted(keys))
        kept = ordered[0]
        resolved[role] = kept
        if len(ordered) > 1:
            conflicts.append(
                IdentityConflict(role=role, side=side, keys=ordered, kept_key=kept)
            )
    return resolved, tuple(conflicts)


def _role_index(role: str) -> int:
    return ROLE_ORDER.index(role)


def _parallel_events(
    moves: Sequence[RoleMove] | Sequence[VoiceMove],
    interval_size: int,
    role_of: Callable[[RoleMove | VoiceMove], str],
    assignment: str,
) -> tuple[ParallelEvent, ...]:
    """Construit les evenements de paralleles a partir des paires de mouvements."""
    events: list[ParallelEvent] = []
    for i, j in _parallel_pairs(moves, interval_size):
        a, b = moves[i], moves[j]
        role_a = role_of(a)
        role_b = role_of(b)
        if _role_index(role_a) <= _role_index(role_b):
            first, second, first_role, second_role = a, b, role_a, role_b
        else:
            first, second, first_role, second_role = b, a, role_b, role_a
        events.append(
            ParallelEvent(
                interval_size=interval_size,
                roles=(first_role, second_role),
                from_keys=(first.from_key, second.from_key),
                to_keys=(first.to_key, second.to_key),
                assignment=assignment,
            )
        )
    return tuple(events)


def role_voice_leading(
    from_source: RoleSource,
    to_source: RoleSource,
) -> RoleLeading:
    """Conduite des voix par identites de roles entre deux voicings repartis.

    Les voix sont appariees role a role (basse vers basse, tenor vers tenor,
    alto vers alto, soprano vers soprano) de facon deterministe, a partir des
    roles produits par `sonority.four_voice`. Les mouvements de chaque voix
    (intervalle, conjoint/disjoint, ton commun) sont exposes ; les paralleles
    de quintes (7) et d'octaves (12) sont calcules sur ces paires identifiees,
    puis compares a ceux de l'appariement glouton sur les memes touches : un
    parallele glouton non confirme par les identites est distingue
    (`greedy_only_parallels`) d'un parallele reel entre identites
    (`parallels`).

    Un conflit d'identite (doublure : deux touches pour un meme role) est
    resolu en retenant la touche la plus grave, et declare dans
    `identity_conflicts`. Les touches excedentes (hors roles) sont declarees
    dans `extra_from_keys` / `extra_to_keys`, jamais supprimees en silence.
    L'appariement glouton sans roles (`voice_leading`) reste le mode des
    textures sans identites et n'est pas change par cette fonction.
    """
    from_raw, extra_from = _role_key_map(from_source)
    to_raw, extra_to = _role_key_map(to_source)
    from_resolved, from_conflicts = _resolve_role_keys(from_raw, SIDE_FROM)
    to_resolved, to_conflicts = _resolve_role_keys(to_raw, SIDE_TO)

    moves: list[RoleMove] = []
    for role in ROLE_ORDER:
        if role not in from_resolved or role not in to_resolved:
            continue
        source = from_resolved[role]
        target = to_resolved[role]
        interval = target - source
        moves.append(
            RoleMove(
                role=role,
                from_key=source,
                to_key=target,
                interval=interval,
                conjoint=abs(interval) <= 2,
                common_tone=pc(source) == pc(target),
            )
        )
    role_moves = tuple(moves)

    from_keys = tuple(sorted(from_resolved.values()))
    to_keys = tuple(sorted(to_resolved.values()))
    greedy_moves = _pair_moves(from_keys, to_keys)

    role_of_key: dict[int, str] = {}
    for role in ROLE_ORDER:
        if role in from_resolved:
            role_of_key.setdefault(from_resolved[role], role)

    identity_events = _parallel_events(
        role_moves, INTERVAL_FIFTH, lambda m: m.role, ASSIGNMENT_IDENTITY
    ) + _parallel_events(role_moves, INTERVAL_OCTAVE, lambda m: m.role, ASSIGNMENT_IDENTITY)
    greedy_events = _parallel_events(
        greedy_moves, INTERVAL_FIFTH, lambda m: role_of_key[m.from_key], ASSIGNMENT_GREEDY
    ) + _parallel_events(
        greedy_moves, INTERVAL_OCTAVE, lambda m: role_of_key[m.from_key], ASSIGNMENT_GREEDY
    )

    identity_pairs = {(e.interval_size, e.from_keys) for e in identity_events}
    greedy_only = tuple(
        e for e in greedy_events if (e.interval_size, e.from_keys) not in identity_pairs
    )

    common = tuple(sorted({m.from_key for m in role_moves if m.common_tone}))
    common_roles = tuple(m.role for m in role_moves if m.common_tone)

    return RoleLeading(
        from_keys=from_keys,
        to_keys=to_keys,
        moves=role_moves,
        common_tones=common,
        common_tone_roles=common_roles,
        stepwise_count=sum(1 for m in role_moves if m.conjoint),
        leap_count=sum(1 for m in role_moves if not m.conjoint),
        parallel_fifths=any(e.interval_size == INTERVAL_FIFTH for e in identity_events),
        parallel_octaves=any(e.interval_size == INTERVAL_OCTAVE for e in identity_events),
        greedy_parallel_fifths=any(e.interval_size == INTERVAL_FIFTH for e in greedy_events),
        greedy_parallel_octaves=any(e.interval_size == INTERVAL_OCTAVE for e in greedy_events),
        parallels=identity_events,
        greedy_parallels=greedy_events,
        greedy_only_parallels=greedy_only,
        identity_conflicts=from_conflicts + to_conflicts,
        missing_from_roles=tuple(r for r in ROLE_ORDER if r not in from_resolved),
        missing_to_roles=tuple(r for r in ROLE_ORDER if r not in to_resolved),
        extra_from_keys=extra_from,
        extra_to_keys=extra_to,
    )


def sequence_role_voice_leading(
    items: Sequence[RoleSource],
) -> tuple[RoleLeading, ...]:
    """Conduite des voix par identites de roles sur toute une progression."""
    return tuple(role_voice_leading(items[i], items[i + 1]) for i in range(len(items) - 1))
