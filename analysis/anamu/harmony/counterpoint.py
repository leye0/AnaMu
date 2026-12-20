"""Imitation entre deux voix — C03 (D02).

Relation entre deux lignes **extraites d'une suite de voicings** : une figure
(bedside `leader`) reprise transposée avec un délai fixe par l'autre ligne
(`follower`). La même relation sert à l'analyse (détection) et à la
composition (construction d'une réponse), évaluées par les mêmes contrôles
de conduite (`voices.check_voice_leading`) — une seule connaissance, deux
usages.

Définitions, bornées à deux voix, une hauteur par étape et par ligne
(durées égales par étape), délais fixes déclarés :

- **réponse réelle** : transposition chromatique exacte — l'écart MIDI
  follower − leader est constant, octave comprise, sur toute la figure ;
- **réponse tonale** : transposition diatonique — l'écart de degrés (dans
  la tonalité de référence) est constant (compté en pas de lettre :
  Mi->La = 3 pas), chaque note étant ajustée à la gamme (l'altération de
  la note du sujet est conservée relativement au degré visé). Elle ne
  requiert une tonalité que si `key` est fournie. Le coefficient
  `transposition_diatonic_steps` compte ces pas de lettre.

Hors périmètre : rythme, fugue complète, canon à délais variables,
imitation entre plus de deux lignes, inversion/augmentation.

Pour la construction, la réponse nominale (réelle ou tonale, à
l'intervalle déclaré) est essayée avec des déplacements d'octave globaux
(0, −12, +12, −24, +24 demi-tons, dans cet ordre déterministe) : un
déplacement d'octave ne change ni la forme de la figure ni les classes
d'intervalles verticales, mais il peut éviter un croisement avec l'autre
ligne — croisement que `check_voice_leading` ne contrôle pas entre voix
externes (soprano/basse), d'où la garde d'ordre explicite ci-dessous.
La première variante dont **tous les joints concernés** (entrée de la
réponse, joints internes à la réponse, sortie éventuelle) satisfont
`check_voice_leading` sans violation dure est retenue ; s'il n'y en a
aucune, `ValueError` est levée (p. ex. des quintes parallèles entre les
deux lignes, insensibles aux déplacements d'octave).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Sequence

from anamu.harmony.chords import RomanChord
from anamu.harmony.pitch import LETTERS, LETTER_PC, Key, pc
from anamu.harmony.voices import VoiceCheck, Voicing, check_voice_leading

#: voix SATB reconnues, de la plus aiguë à la plus grave
VOICE_NAMES: tuple[str, ...] = ("soprano", "alto", "tenor", "bass")

#: déplacements d'octave essayés pour la réponse construite, ordre fixe
_OCTAVE_OFFSETS: tuple[int, ...] = (0, -12, 12, -24, 24)


class AnswerKind(str, Enum):
    """Nature d'une réponse imitative."""

    REAL = "REAL"
    TONAL = "TONAL"


def _check_voice_names(leader_voice: str, follower_voice: str) -> None:
    for name in (leader_voice, follower_voice):
        if name not in VOICE_NAMES:
            raise ValueError(f"voix inconnue: {name!r} (attendu: {', '.join(VOICE_NAMES)})")
    if leader_voice == follower_voice:
        raise ValueError("la ligne meneuse et la ligne imitatrice doivent être deux voix distinctes")


def extract_line(voicings: Sequence[Voicing], voice: str) -> tuple[int, ...]:
    """Ligne (numéros MIDI) d'une voix extraite d'une suite de voicings."""
    if voice not in VOICE_NAMES:
        raise ValueError(f"voix inconnue: {voice!r} (attendu: {', '.join(VOICE_NAMES)})")
    return tuple(int(getattr(v, voice)) for v in voicings)


# --------------------------------------------------------------------------- #
# Transposition diatonique
# --------------------------------------------------------------------------- #


def _degree_of_pitch(pitch: int, key: Key) -> tuple[int, int, int]:
    """(degré 1..7, altération, index diatonique) d'une hauteur MIDI dans `key`.

    L'orthographe n'étant pas fournie (MIDI seul), l'ambiguïté éventuelle
    (p. ex. F# = #4 ou b5 en C) est arbitrée de façon déterministe : note
    diatonique d'abord, puis altération absolue minimale, puis altération
    positive (dièse) préférée, puis degré le plus bas.
    """
    best: tuple[tuple[int, int, int], int, int] | None = None
    for degree in range(1, 8):
        for alter in range(-2, 3):
            if key.degree_pc(degree, alter) != pc(pitch):
                continue
            rank = (abs(alter), 0 if alter >= 0 else 1, degree)
            if best is None or rank < best[0]:
                best = (rank, degree, alter)
    assert best is not None  # les 12 classes sont toujours atteignables
    _, degree, alter = best
    letter = key.letter(degree)
    block = (int(pitch) - LETTER_PC[letter]) // 12
    diatonic_index = block * 7 + LETTERS.index(letter)
    return degree, alter, diatonic_index


def diatonic_transpose(pitch: int, key: Key, steps: int) -> int:
    """Transposition diatonique d'`steps` degrés (une octave = 7) dans `key`.

    L'altération de la hauteur de départ relativement à son degré est
    conservée relativement au degré visé ; le numéro MIDI résultant est
    déterminé de façon unique (lettre visée + classe de hauteur visée).
    """
    _, alter, diatonic_index = _degree_of_pitch(pitch, key)
    block, letter_index = divmod(diatonic_index + int(steps), 7)
    letter = LETTERS[letter_index]
    degree = ((letter_index - key.tonic_letter_index) % 7) + 1
    target_pc = key.degree_pc(degree, alter)
    delta = ((target_pc - LETTER_PC[letter] + 6) % 12) - 6
    return 12 * block + LETTER_PC[letter] + delta


# --------------------------------------------------------------------------- #
# Détection (analyse)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ImitationDetection:
    """Figure imitée détectée entre deux lignes d'une suite de voicings."""

    leader_voice: str
    follower_voice: str
    leader_start: int
    follower_start: int
    length: int
    kind: AnswerKind
    transposition_semitones: int
    transposition_diatonic_steps: int | None
    leader_pitches: tuple[int, ...]
    follower_pitches: tuple[int, ...]

    @property
    def delay_steps(self) -> int:
        return self.follower_start - self.leader_start

    def to_dict(self) -> dict[str, object]:
        return {
            "leader_voice": self.leader_voice,
            "follower_voice": self.follower_voice,
            "leader_start": self.leader_start,
            "follower_start": self.follower_start,
            "delay_steps": self.delay_steps,
            "length": self.length,
            "kind": self.kind.value,
            "transposition_semitones": self.transposition_semitones,
            "transposition_diatonic_steps": self.transposition_diatonic_steps,
            "leader_pitches": list(self.leader_pitches),
            "follower_pitches": list(self.follower_pitches),
        }


def detect_imitations(
    voicings: Sequence[Voicing],
    key: Key | None = None,
    *,
    leader_voice: str = "soprano",
    follower_voice: str = "bass",
    min_length: int = 3,
) -> tuple[ImitationDetection, ...]:
    """Détections imitatives maximales entre deux lignes de `voicings`.

    Pour chaque couple de positions (début de figure chez la meneuse,
    début de reprise chez l'imitatrice, délai ≥ 1 étape), la plus longue
    reprise exacte est retenue : réponse réelle si la transposition
    chromatique exacte couvre au moins `min_length` notes (et au moins
    autant que la lecture tonale), sinon réponse tonale si `key` est
    fournie et que la transposition diatonique couvre au moins
    `min_length` notes. Ordre déterministe : positions croissantes.
    Sans tonalité (`key=None`), seules les réponses réelles sont rendues.
    """
    _check_voice_names(leader_voice, follower_voice)
    if min_length < 2:
        raise ValueError(f"min_length >= 2 attendu (figure non vide): {min_length}")
    leader = extract_line(voicings, leader_voice)
    follower = extract_line(voicings, follower_voice)
    n = len(leader)
    results: list[ImitationDetection] = []

    for leader_start in range(n):
        for follower_start in range(leader_start + 1, n):
            max_length = min(n - leader_start, n - follower_start)
            if max_length < min_length:
                continue

            semitones = follower[follower_start] - leader[leader_start]
            real_length = 0
            while (
                real_length < max_length
                and follower[follower_start + real_length] - leader[leader_start + real_length]
                == semitones
            ):
                real_length += 1

            tonal_length = 0
            diatonic_steps: int | None = None
            if key is not None:
                diatonic_steps = _degree_of_pitch(follower[follower_start], key)[2] - _degree_of_pitch(
                    leader[leader_start], key
                )[2]
                while tonal_length < max_length and follower[follower_start + tonal_length] == diatonic_transpose(
                    leader[leader_start + tonal_length], key, diatonic_steps
                ):
                    tonal_length += 1

            if tonal_length > real_length and tonal_length >= min_length:
                kind, length, steps_out = AnswerKind.TONAL, tonal_length, diatonic_steps
            elif real_length >= min_length:
                kind, length, steps_out = AnswerKind.REAL, real_length, None
            elif tonal_length >= min_length:
                kind, length, steps_out = AnswerKind.TONAL, tonal_length, diatonic_steps
            else:
                continue

            results.append(
                ImitationDetection(
                    leader_voice=leader_voice,
                    follower_voice=follower_voice,
                    leader_start=leader_start,
                    follower_start=follower_start,
                    length=length,
                    kind=kind,
                    transposition_semitones=semitones,
                    transposition_diatonic_steps=steps_out,
                    leader_pitches=leader[leader_start : leader_start + length],
                    follower_pitches=follower[follower_start : follower_start + length],
                )
            )
    return tuple(results)


# --------------------------------------------------------------------------- #
# Construction (composition)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class JointCheck:
    """Contrôle de conduite d'un joint `step -> step + 1`."""

    step: int
    check: VoiceCheck

    def to_dict(self) -> dict[str, object]:
        return {"step": self.step, "to_step": self.step + 1, "check": self.check.to_dict()}


@dataclass(frozen=True, slots=True)
class ImitativeAnswer:
    """Réponse imitative construite, insérée dans la suite de voicings."""

    leader_voice: str
    follower_voice: str
    leader_start: int
    follower_start: int
    length: int
    kind: AnswerKind
    transposition_semitones: int
    transposition_diatonic_steps: int | None
    motif_pitches: tuple[int, ...]
    answer_pitches: tuple[int, ...]
    voicings: tuple[Voicing, ...]
    joints: tuple[JointCheck, ...]

    @property
    def delay_steps(self) -> int:
        return self.follower_start - self.leader_start

    @property
    def ok(self) -> bool:
        return all(joint.check.ok for joint in self.joints)

    def to_dict(self) -> dict[str, object]:
        return {
            "leader_voice": self.leader_voice,
            "follower_voice": self.follower_voice,
            "leader_start": self.leader_start,
            "follower_start": self.follower_start,
            "delay_steps": self.delay_steps,
            "length": self.length,
            "kind": self.kind.value,
            "transposition_semitones": self.transposition_semitones,
            "transposition_diatonic_steps": self.transposition_diatonic_steps,
            "motif_pitches": list(self.motif_pitches),
            "answer_pitches": list(self.answer_pitches),
            "voicings": [v.to_dict() for v in self.voicings],
            "joints": [j.to_dict() for j in self.joints],
            "ok": self.ok,
        }


def build_imitative_answer(
    voicings: Sequence[Voicing],
    romans: Sequence[RomanChord],
    key: Key,
    *,
    motif_start: int,
    motif_length: int,
    delay_steps: int,
    leader_voice: str = "soprano",
    follower_voice: str = "bass",
    kind: AnswerKind | str = AnswerKind.REAL,
    transposition_semitones: int | None = None,
    transposition_diatonic_steps: int | None = None,
) -> ImitativeAnswer:
    """Construit la réponse au motif `leader[motif_start:+motif_length]`.

    La réponse entre `delay_steps` étapes après le motif, dans la voix
    `follower_voice` de la suite (les autres voix et les étapes hors
    réponse sont inchangées). Réelle : `transposition_semitones` requis.
    Tonale : `transposition_diatonic_steps` requis.

    Les variantes d'octave globale (0, −12, +12, −24, +24) sont essayées
    dans cet ordre ; la première qui respecte l'ordre des deux lignes
    (la ligne inférieure reste strictement sous l'autre) et dont tous les
    joints concernés — entrée, joints internes et sortie éventuelle —
    passent `check_voice_leading` sans violation dure est retenue.
    `ValueError` si aucune variante ne convient.
    """
    _check_voice_names(leader_voice, follower_voice)
    kind = AnswerKind(kind)
    if len(romans) != len(voicings):
        raise ValueError(f"romans ({len(romans)}) et voicings ({len(voicings)}) de longueurs différentes")
    if motif_length < 2:
        raise ValueError(f"motif_length >= 2 attendu: {motif_length}")
    if delay_steps < 1:
        raise ValueError(f"delay_steps >= 1 attendu: {delay_steps}")
    n = len(voicings)
    follower_start = motif_start + delay_steps
    if motif_start < 0 or motif_start + motif_length > n:
        raise ValueError(f"motif hors suite: départ {motif_start}, longueur {motif_length}, suite {n} étapes")
    if follower_start + motif_length > n:
        raise ValueError(
            f"réponse hors suite: entrée {follower_start}, longueur {motif_length}, suite {n} étapes"
        )
    if kind is AnswerKind.REAL:
        if transposition_semitones is None or transposition_diatonic_steps is not None:
            raise ValueError("réponse réelle : transposition_semitones requis, transposition_diatonic_steps interdit")
    else:
        if transposition_diatonic_steps is None or transposition_semitones is not None:
            raise ValueError("réponse tonale : transposition_diatonic_steps requis, transposition_semitones interdit")

    leader = extract_line(voicings, leader_voice)
    motif = leader[motif_start : motif_start + motif_length]
    follower_below = VOICE_NAMES.index(follower_voice) > VOICE_NAMES.index(leader_voice)

    if kind is AnswerKind.REAL:
        assert transposition_semitones is not None
        nominal = [p + int(transposition_semitones) for p in motif]
    else:
        assert transposition_diatonic_steps is not None
        nominal = [diatonic_transpose(p, key, int(transposition_diatonic_steps)) for p in motif]

    joint_steps = range(
        max(0, follower_start - 1),
        min(n - 2, follower_start + motif_length - 1) + 1,
    )

    for offset in _OCTAVE_OFFSETS:
        answer = [p + offset for p in nominal]
        if any(not 0 <= p <= 127 for p in answer):
            continue
        if any(
            (p >= leader[follower_start + i]) if follower_below else (p <= leader[follower_start + i])
            for i, p in enumerate(answer)
        ):
            continue
        candidate = list(voicings)
        for i, pitch in enumerate(answer):
            step = follower_start + i
            candidate[step] = replace(candidate[step], **{follower_voice: pitch})
        joints = tuple(
            JointCheck(
                step=t,
                check=check_voice_leading(candidate[t], candidate[t + 1], key, romans[t], romans[t + 1]),
            )
            for t in joint_steps
        )
        if all(joint.check.ok for joint in joints):
            return ImitativeAnswer(
                leader_voice=leader_voice,
                follower_voice=follower_voice,
                leader_start=motif_start,
                follower_start=follower_start,
                length=motif_length,
                kind=kind,
                transposition_semitones=answer[0] - motif[0],
                transposition_diatonic_steps=(
                    int(transposition_diatonic_steps) if kind is AnswerKind.TONAL else None
                ),
                motif_pitches=motif,
                answer_pitches=tuple(answer),
                voicings=tuple(candidate),
                joints=joints,
            )

    raise ValueError(
        "aucune réponse imitative sans violation dure sur les joints concernés "
        f"(motif {list(motif)}, entrée {follower_start}, délai {delay_steps}, "
        f"intervalle {'%+d demi-tons' % transposition_semitones if kind is AnswerKind.REAL else f'{transposition_diatonic_steps:+d} degrés'})"
    )


__all__ = [
    "VOICE_NAMES",
    "AnswerKind",
    "ImitationDetection",
    "ImitativeAnswer",
    "JointCheck",
    "build_imitative_answer",
    "detect_imitations",
    "diatonic_transpose",
    "extract_line",
]
