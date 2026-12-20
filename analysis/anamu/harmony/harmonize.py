"""Harmonisation d'une voix et propositions de cadence — C03 (D01/D02).

Répond au premier lot annoncé par architecture.md : « réalisations paramétrées
(cadence, harmonisation d'une voix) soumises aux mêmes évaluateurs ». La voix
supérieure (mélodie, numéros MIDI) est **verrouillée** ; les voix intérieures
et la basse sont choisies par `voices.voicings_for`, et chaque mouvement est
contrôlé par `voices.check_voice_leading`. La suite est en plus analysée par
`progression.analyze` (préparation de V, cadence, littéral/substitué).

Une hauteur mélodique hors des tons de son accord n'est admise que si elle se
classe en **appoggiature** (approche par saut ou par pas, résolution
descendante par pas vers un ton d'accord) ou en **broderie** (pas hors du ton
d'accord puis retour au même ton) — voir `voices.classify_foreign_tones` ;
la classification est consignée sur chaque candidat (`foreign_tones`) et la
résolution est contrôlée (`voices.check_foreign_resolutions`). Toute autre
hauteur étrangère donne le tuple vide : jamais un résultat partiel présenté
comme complet.

Aucune adoption automatique : chaque proposition est un candidat examinable,
avec ses avertissements et la trace de ses contrôles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from anamu.harmony.chords import RomanChord, parse_roman
from anamu.harmony.pitch import Key
from anamu.harmony.progression import ProgressionAnalysis, analyze
from anamu.harmony.voices import (
    ForeignTone,
    ForeignToneKind,
    VoiceCheck,
    Voicing,
    check_foreign_resolutions,
    check_voice_leading,
    classify_foreign_tones,
    foreign_voicings_for,
    voicings_for,
)


@dataclass(frozen=True, slots=True)
class Harmonization:
    """Candidat d'harmonisation : chiffrages + réalisations SATB + contrôles.

    `origin` déclare le producteur de la proposition (par défaut vide pour
    les constructions anciennes) ; il ne change ni les voicings ni les
    contrôles, il rend la provenance lisible par les couches documentaires.
    """

    key: Key
    romans: tuple[RomanChord, ...]
    voicings: tuple[Voicing, ...]
    checks: tuple[VoiceCheck, ...]
    analysis: ProgressionAnalysis
    origin: str = ""
    foreign_tones: tuple[ForeignTone, ...] = ()

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key.to_dict(),
            "chords": [roman.label() for roman in self.romans],
            "voicings": [voicing.to_dict() for voicing in self.voicings],
            "checks": [check.to_dict() for check in self.checks],
            "analysis": self.analysis.to_dict(),
            "origin": self.origin,
            "foreign_tones": [tone.to_dict() for tone in self.foreign_tones],
        }


def harmonize_soprano(
    key: Key,
    melody: Sequence[int],
    items: Sequence[RomanChord | str],
    *,
    limit: int = 16,
    origin: str = "",
) -> tuple[Harmonization, ...]:
    """Harmonise `melody` (voix supérieure verrouillée) sur la suite `items`.

    `melody` et `items` ont la même longueur ; chaque hauteur MIDI en ton
    d'accord doit pouvoir figurer à la voix supérieure de l'accord
    correspondant. Une hauteur étrangère n'est admise que classée libre
    (appoggiature résolue par pas descendant, ou broderie revenant au même
    ton d'accord — `voices.classify_foreign_tones`, contexte des hauteurs
    voisines) ; sa résolution est contrôlée par
    `voices.check_foreign_resolutions`. Retourne les candidats sans violation
    dure, ordre stable ; **tuple vide** si aucune réalisation n'existe —
    jamais un résultat partiel présenté comme complet. `origin` est reporté
    tel quel sur chaque candidat (provenance déclarée). Chaque candidat
    consigne `foreign_tones` : tons d'accord partout sauf mention explicite
    d'une note libre classée.
    """
    romans = tuple(item if isinstance(item, RomanChord) else parse_roman(item, key) for item in items)
    pitches = tuple(int(p) for p in melody)
    if len(pitches) != len(romans):
        raise ValueError(f"mélodie ({len(pitches)}) et suite ({len(romans)}) de longueurs différentes")
    if not romans:
        raise ValueError("suite vide")

    foreign_tones = classify_foreign_tones(key, pitches, romans)
    if any(tone.kind is ForeignToneKind.UNCLASSIFIED for tone in foreign_tones):
        return ()

    per_step: list[tuple[Voicing, ...]] = []
    for pitch, roman, tone in zip(pitches, romans, foreign_tones):
        if tone.kind is ForeignToneKind.CHORD_TONE:
            options = voicings_for(roman, key, soprano=pitch, limit=256)
        else:
            options = foreign_voicings_for(roman, key, soprano=pitch, limit=256)
        if not options:
            return ()
        per_step.append(options)

    results: list[Harmonization] = []

    def extend(index: int, chain: tuple[Voicing, ...], checks: tuple[VoiceCheck, ...]) -> None:
        if len(results) >= limit:
            return
        if index == len(romans):
            results.append(
                Harmonization(
                    key=key,
                    romans=romans,
                    voicings=chain,
                    checks=checks,
                    analysis=analyze(key, romans),
                    origin=origin,
                    foreign_tones=foreign_tones,
                )
            )
            return
        for voicing in per_step[index]:
            if index == 0:
                extend(index + 1, chain + (voicing,), checks)
                continue
            check = check_voice_leading(chain[-1], voicing, key, romans[index - 1], romans[index])
            resolution = check_foreign_resolutions(
                chain[-1],
                voicing,
                key,
                romans[index - 1],
                romans[index],
                first_tone=foreign_tones[index - 1],
                previous_pitch=pitches[index - 2] if index >= 2 else None,
            )
            violations = check.violations + resolution.violations
            warnings = check.warnings + resolution.warnings
            if violations:
                continue
            extend(
                index + 1,
                chain + (voicing,),
                checks + (VoiceCheck(violations, warnings),),
            )

    extend(0, (), ())
    return tuple(results)


#: patrons de cadence en trois accords : préparation (ou accord d'attente), V, tonique
_MAJOR_CADENCES: tuple[tuple[str, str, str], ...] = (
    ("ii", "V", "I"),
    ("IV", "V", "I"),
    ("N6", "V", "I"),
    ("I6/4", "V", "I"),
    ("It+6", "V", "I"),
    ("Fr+6", "V", "I"),
    ("Ger+6", "V", "I"),
)
_MINOR_CADENCES: tuple[tuple[str, str, str], ...] = (
    ("ii°", "V", "i"),
    ("ii°6", "V", "i"),
    ("iv", "V", "i"),
    ("iv6", "V", "i"),
    ("N6", "V", "i"),
    ("I6/4", "V", "i"),
    ("It+6", "V", "i"),
    ("Fr+6", "V", "i"),
    ("Ger+6", "V", "i"),
)


def cadence_proposals(
    key: Key,
    melody: Sequence[int],
    *,
    limit: int = 16,
) -> tuple[Harmonization, ...]:
    """Propose les cadences (ii/IV/napolitaine/6aug/64 -> V -> tonique) sous `melody`.

    `melody` porte trois hauteurs (préparation, dominante, tonique). Chaque
    patron dont la mélodie est compatible produit ses réalisations (au plus
    `limit` par patron) ; les patrons incompatibles sont écartés sans erreur.
    """
    pitches = tuple(int(p) for p in melody)
    if len(pitches) != 3:
        raise ValueError(f"mélodie de cadence attendue sur 3 hauteurs: {len(pitches)}")

    patterns = _MINOR_CADENCES if key.mode == "minor" else _MAJOR_CADENCES
    results: list[Harmonization] = []
    for pattern in patterns:
        try:
            romans: list[RomanChord] = [parse_roman(text, key) for text in pattern]
        except ValueError:  # pragma: no cover - patrons toujours valides
            continue
        results.extend(
            harmonize_soprano(
                key,
                pitches,
                romans,
                limit=limit,
                origin=f"cadence_proposals:{'-'.join(pattern)}",
            )
        )
    return tuple(results)


__all__ = [
    "Harmonization",
    "cadence_proposals",
    "harmonize_soprano",
]
