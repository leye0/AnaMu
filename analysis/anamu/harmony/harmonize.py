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
    BlockageCause,
    VoicingAlternative,
    VoicingDiagnosis,
    diagnose_voicings,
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

    # Options par pas, réutilisées dans cet appel pour un même
    # (roman, clé, soprano, rôle) : `voicings_for`/`foreign_voicings_for`
    # sont déterministes à ces arguments fixés, le cache est borné à
    # l'appel et ne traverse jamais une clé différente.
    options_cache: dict[tuple[RomanChord, Key, int, ForeignToneKind], tuple[Voicing, ...]] = {}
    per_step: list[tuple[Voicing, ...]] = []
    for pitch, roman, tone in zip(pitches, romans, foreign_tones):
        cache_key = (roman, key, pitch, tone.kind)
        options = options_cache.get(cache_key)
        if options is None:
            if tone.kind is ForeignToneKind.CHORD_TONE:
                options = voicings_for(roman, key, soprano=pitch, limit=256)
            else:
                options = foreign_voicings_for(roman, key, soprano=pitch, limit=256)
            options_cache[cache_key] = options
        if not options:
            return ()
        per_step.append(options)

    results: list[Harmonization] = []

    # Mémoïsation DP des états morts de `extend` (preuve de vide
    # polynomiale, sémantique inchangée). L'état suffisant est
    # `(index, voicing précédent)` : la mélodie `pitches` et la suite
    # `romans` sont fixées par cet appel, donc à `index` donné tout le
    # reste dont dépend la suite est constant du run — le ton étranger
    # `foreign_tones[index - 1]` (classification dérivée de la mélodie
    # et des accords, `classify_foreign_tones`), la hauteur mélodique
    # `pitches[index - 2]` passée comme `previous_pitch`, les accords
    # `romans[index - 1]`/`romans[index]` et les options
    # `per_step[index]`. Seul `chain[-1]` varie selon le préfixe.
    # Un état est marqué mort seulement après exploration exhaustive
    # (limite non atteinte) ayant produit zéro candidat : aucun
    # préfixe menant à ce même `(index, voicing précédent)` ne peut
    # alors fermer une chaîne, et le visiter à nouveau ne referait
    # que rejouer les mêmes contrôles. Les contrôles eux-mêmes
    # (`check_voice_leading`, `check_foreign_resolutions`) sont
    # inchangés et toujours appliqués à chaque transition nouvelle ;
    # leurs résultats sont seulement réutilisés pour une même
    # transition `(index, précédent, courant)` dans cet appel.
    dead_states: set[tuple[int, tuple[int, int, int, int] | None]] = set()
    transition_cache: dict[
        tuple[int, tuple[int, int, int, int], tuple[int, int, int, int]],
        VoiceCheck | None,
    ] = {}

    def combined_check(index: int, previous: Voicing, voicing: Voicing) -> VoiceCheck | None:
        cache_key = (index, previous.parts, voicing.parts)
        if cache_key in transition_cache:
            return transition_cache[cache_key]
        check = check_voice_leading(previous, voicing, key, romans[index - 1], romans[index])
        resolution = check_foreign_resolutions(
            previous,
            voicing,
            key,
            romans[index - 1],
            romans[index],
            first_tone=foreign_tones[index - 1],
            previous_pitch=pitches[index - 2] if index >= 2 else None,
        )
        violations = check.violations + resolution.violations
        if violations:
            combined: VoiceCheck | None = None
        else:
            combined = VoiceCheck(violations, check.warnings + resolution.warnings)
        transition_cache[cache_key] = combined
        return combined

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
        state: tuple[int, tuple[int, int, int, int] | None] = (
            index,
            chain[-1].parts if chain else None,
        )
        if state in dead_states:
            return
        results_before = len(results)
        for voicing in per_step[index]:
            if index == 0:
                extend(index + 1, chain + (voicing,), checks)
                continue
            combined = combined_check(index, chain[-1], voicing)
            if combined is None:
                continue
            extend(
                index + 1,
                chain + (voicing,),
                checks + (combined,),
            )
        if len(results) == results_before and len(results) < limit:
            dead_states.add(state)

    extend(0, (), ())
    return tuple(results)


@dataclass(frozen=True, slots=True)
class HarmonizationDiagnosis:
    """Diagnostic local d'une harmonisation bloquée (arbitrage local).

    `strict` est le tuple historique de `harmonize_soprano` : vide si la
    demande est impossible, jamais une harmonisation partielle présentée
    comme complète. `causes` nomme, par étape fautive, le verrou hors tons
    d'accord, la tessiture, l'espacement ou la couverture des degrés.
    `alternatives` ne contient que des réalisations closes variant un seul
    élément à la fois (autre renversement à même verrou, ou verrou relâché
    signalé) ; elles ne sont jamais présentées comme la stricte.
    """

    key: Key
    romans: tuple[RomanChord, ...]
    melody: tuple[int, ...]
    strict: tuple[Harmonization, ...]
    causes: tuple[BlockageCause, ...]
    alternatives: tuple[VoicingAlternative, ...]
    step_diagnoses: tuple[VoicingDiagnosis, ...] = ()

    @property
    def blocked(self) -> bool:
        return not self.strict

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key.to_dict(),
            "chords": [r.label() for r in self.romans],
            "melody": list(self.melody),
            "strict_count": len(self.strict),
            "causes": [c.to_dict() for c in self.causes],
            "alternatives": [a.to_dict() for a in self.alternatives],
            "steps": [
                {"index": i, "roman": d.roman.label(), **d.to_dict()}
                for i, d in enumerate(self.step_diagnoses)
            ],
        }


def diagnose_harmonization(
    key: Key,
    melody: Sequence[int],
    items: Sequence[RomanChord | str],
    *,
    limit: int = 16,
    alternative_limit: int = 4,
) -> HarmonizationDiagnosis:
    """Diagnostique `harmonize_soprano` sans modifier son contrat « tuple vide ».

    Exécute la demande stricte ; si elle aboutit, `causes`/`alternatives`
    sont vides. Sinon, nomme la première étape bloquée (diagnostic de
    `voices.diagnose_voicings` : verrou hors tons d'accord, tessiture de la
    voix verrouillée, espacement, couverture des degrés) puis, si toutes
    les étapes ont seules des voicings mais qu'aucune chaîne ne passe les
    contrôles de conduite, nomme ce blocage de chaîne. Les alternatives
    exposées sont closes (registres actuels, mêmes contrôles de réalisation)
    et distinguent le renversement à même verrou du verrou relâché signalé.
    """
    romans = tuple(item if isinstance(item, RomanChord) else parse_roman(item, key) for item in items)
    pitches = tuple(int(p) for p in melody)
    if len(pitches) != len(romans):
        raise ValueError(f"mélodie ({len(pitches)}) et suite ({len(romans)}) de longueurs différentes")
    if not romans:
        raise ValueError("suite vide")

    strict = harmonize_soprano(key, pitches, romans, limit=limit)
    if strict:
        return HarmonizationDiagnosis(
            key=key,
            romans=romans,
            melody=pitches,
            strict=strict,
            causes=(),
            alternatives=(),
        )

    step_diagnoses = tuple(
        diagnose_voicings(roman, key, soprano=pitch, limit=256, alternative_limit=1)
        for pitch, roman in zip(pitches, romans)
    )
    causes: list[BlockageCause] = []
    alternatives: list[VoicingAlternative] = []

    # première étape seule bloquée -> ses causes nommées (verrou/tessiture/...)
    blocked_steps = [i for i, d in enumerate(step_diagnoses) if d.blocked]
    if blocked_steps:
        for i in blocked_steps:
            for cause in step_diagnoses[i].causes:
                causes.append(
                    BlockageCause(
                        kind=cause.kind,
                        voice=cause.voice,
                        lock=cause.lock,
                        chord_label=cause.chord_label,
                        missing_pcs=cause.missing_pcs,
                        detail=f"étape {i} ({romans[i].label()}) : {cause.detail}",
                    )
                )
        # alternatives closes de la première étape bloquée uniquement
        first = blocked_steps[0]
        full = diagnose_voicings(
            romans[first], key, soprano=pitches[first], limit=256,
            alternative_limit=alternative_limit,
        )
        alternatives.extend(full.alternatives)
    else:
        # chaque étape seule est réalisable, mais aucune chaîne complète
        # ne passe check_voice_leading : blocage de conduite, nommé comme tel
        labels = ", ".join(r.label() for r in romans)
        causes.append(
            BlockageCause(
                kind="voice_leading",
                voice="soprano",
                lock=pitches[0],
                chord_label=romans[0].label(),
                detail=(
                    "conduite : chaque étape est réalisable seule "
                    f"({labels}), mais aucune chaîne ne passe les contrôles "
                    "de conduite (parallèles, suspensions, résolutions) — "
                    "harmonisation partielle impossible à présenter comme complète"
                ),
            )
        )
        # alternative close : verrou relâché sur la première étape, signalé
        for voicing in voicings_for(romans[0], key, limit=1):
            alt = VoicingAlternative(
                kind="lock_released",
                roman=romans[0],
                voicing=voicing,
                lock_released=True,
                detail=(
                    f"verrou soprano={pitches[0]} relâché à l'étape 0 "
                    f"({romans[0].label()}) : soprano={voicing.soprano} "
                    "(chaîne complète non garantie, à ne pas confondre avec la stricte)"
                ),
            )
            if alt not in alternatives:
                alternatives.append(alt)
            break

    return HarmonizationDiagnosis(
        key=key,
        romans=romans,
        melody=pitches,
        strict=(),
        causes=tuple(causes),
        alternatives=tuple(alternatives),
        step_diagnoses=step_diagnoses,
    )


#: patrons de cadence en trois accords : préparation (ou accord d'attente), V, tonique.
#: Le patron à septième (`ii7` majeur, `iiø7` mineur) s'ajoute aux patrons
#: triadiques historiques, inchangés ; son analyse reste la lecture littérale
#: à septième de `progression.analyze`.
_MAJOR_CADENCES: tuple[tuple[str, str, str], ...] = (
    ("ii", "V", "I"),
    ("ii7", "V", "I"),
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
    ("iiø7", "V", "i"),
    ("iv", "V", "i"),
    ("iv6", "V", "i"),
    ("N6", "V", "i"),
    ("I6/4", "V", "i"),
    ("It+6", "V", "i"),
    ("Fr+6", "V", "i"),
    ("Ger+6", "V", "i"),
)

#: patrons à préparation associée sur quatre hauteurs : la dominante secondaire
#: déclarée `V/ii` prépare le `ii` (triadique) de la séquence terminale
#: `ii–V–I` / `ii°–V–i` ; `progression.analyze` expose alors la préparation
#: imbriquée, sans inférence au-delà du chiffrage déclaré.
_MAJOR_ASSOCIATED_CADENCES: tuple[tuple[str, str, str, str], ...] = (
    ("V/ii", "ii", "V", "I"),
)
_MINOR_ASSOCIATED_CADENCES: tuple[tuple[str, str, str, str], ...] = (
    ("V/ii", "ii°", "V", "i"),
)


def cadence_proposals(
    key: Key,
    melody: Sequence[int],
    *,
    limit: int = 16,
) -> tuple[Harmonization, ...]:
    """Propose les cadences sous `melody` verrouillée, sans adoption automatique.

    Sur trois hauteurs (préparation, dominante, tonique) : les patrons
    triadiques historiques (`ii`, `ii°`, `ii°6`, `IV`, `N6`, `I6/4`, sixtes
    augmentées, `iv`/`iv6` en mineur) et, depuis l'alignement sur les lectures
    littérales à septième, `ii7–V–I` en majeur et `iiø7–V–i` en mineur.
    Sur quatre hauteurs : le patron à préparation associée
    `V/ii–ii–V–I` (majeur) / `V/ii–ii°–V–i` (mineur), dont l'analyse expose
    la préparation imbriquée portée par `progression.analyze`.

    Chaque patron compatible produit ses réalisations via
    `harmonize_soprano` (au plus `limit` par patron, soprano inchangée,
    contrôles de conduite portés par chaque candidat) ; les patrons
    incompatibles sont écartés sans erreur — tuple vide si la mélodie
    n'est compatible avec aucun patron de la longueur demandée.
    """
    pitches = tuple(int(p) for p in melody)
    if len(pitches) == 3:
        patterns: tuple[tuple[str, ...], ...] = _MINOR_CADENCES if key.mode == "minor" else _MAJOR_CADENCES
    elif len(pitches) == 4:
        patterns = _MINOR_ASSOCIATED_CADENCES if key.mode == "minor" else _MAJOR_ASSOCIATED_CADENCES
    else:
        raise ValueError(
            f"mélodie de cadence attendue sur 3 hauteurs (ou 4 avec préparation associée): {len(pitches)}"
        )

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
    "HarmonizationDiagnosis",
    "cadence_proposals",
    "diagnose_harmonization",
    "harmonize_soprano",
]
