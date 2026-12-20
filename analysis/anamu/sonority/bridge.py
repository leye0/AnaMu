"""Pont entre lectures de sonorite et vocabulaire harmonique — chantier 01.

Convertit une `Lecture` (fondamentale + qualite + renversement + incompletude)
en objets du vocabulaire existant `anamu.harmony` (Chord, RomanChord), sans
recopier ce vocabulaire. Les informations propres a H01 (coquille, sans
fondamentale, notes etrangeres) restent accessibles via la `Lecture` d'origine.

Convention : l'adaptateur **declare les pertes** — un accord sans fondamentale
est converti en `Chord` avec la fondamentale candidate, mais `rootless` reste
lisible dans la lecture source.

Chantier 19 — voicings enregistres : un adaptateur `FourVoiceLayout` complet
(etat `quatre_voix`) vers `harmony.voices.Voicing` et une confrontation, sur
paires consecutives avec `Key` declaree par l'appelant, entre
`harmony.voices.check_voice_leading` (controle fonctionnel/stylistique) et les
paralleles geometriques de `sonority.voice_leading.role_voice_leading`
(paralleles d'identite et glouton-seul). Les deux verdicts restent **separes** :
aucune tonalite, fonction ou qualification globale unique n'est deduite, les
pertes du pont sont exposees, et toute entree incomplete ou sans `Key` donne
une abstention explicite, sans `Voicing` ni verdict fabrique.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.harmony.chords import Chord as HarmonyChord
from anamu.harmony.chords import Quality as HarmonyQuality
from anamu.harmony.chords import RomanChord
from anamu.harmony.chords import label as harmony_label
from anamu.harmony.pitch import Key
from anamu.harmony.voices import VoiceCheck, Voicing, check_voice_leading

from .four_voice import (
    STATE_EXCESS,
    STATE_FOUR,
    STATE_MISSING,
    FourVoiceLayout,
    VoiceRole,
)
from .qualities import Quality as SonorityQuality
from .reading import Lecture
from .voice_leading import ParallelEvent, RoleLeading, role_voice_leading

#: correspondance explicite role de sonorite -> champ SATB de `harmony.Voicing`
_ROLE_TO_SATB: dict[str, str] = {
    "basse": "bass",
    "tenor": "tenor",
    "alto": "alto",
    "soprano": "soprano",
}

#: etats d'abstention de l'adaptateur / de la confrontation
ABSTENTION_MISSING_VOICES = "voix_manquantes"
ABSTENTION_EXCESS_VOICES = "voix_excedentes"
ABSTENTION_MISSING_KEY = "key_non_declaree"
ABSTENTION_INCOMPLETE_LAYOUT = "repartition_incomplete"

#: pertes declarees du pont, suffixees par role dans la confrontation
LOSS_PREFIX = "pont: "

#: correspondance qualité de sonorite -> qualite harmonique existante
_QUALITY_MAP: dict[SonorityQuality, HarmonyQuality] = {
    SonorityQuality.MAJ: HarmonyQuality.MAJ,
    SonorityQuality.MIN: HarmonyQuality.MIN,
    SonorityQuality.DIM: HarmonyQuality.DIM,
    SonorityQuality.AUG: HarmonyQuality.AUG,
    SonorityQuality.DOM7: HarmonyQuality.DOM7,
    SonorityQuality.MAJ7: HarmonyQuality.MAJ7,
    SonorityQuality.MIN7: HarmonyQuality.MIN7,
    SonorityQuality.MINMAJ7: HarmonyQuality.MAJ7,  # perte declaree : pas de MINMAJ7 harmonique
    SonorityQuality.HALFDIM7: HarmonyQuality.HALFDIM7,
    SonorityQuality.DIM7: HarmonyQuality.DIM7,
    SonorityQuality.MAJ6: HarmonyQuality.MAJ,  # perte declaree : la sixte n'a pas de qualite dediee
    SonorityQuality.MIN6: HarmonyQuality.MIN,  # perte declaree
}


@dataclass(frozen=True, slots=True)
class HarmonyBridge:
    """Resultat de la conversion d'une lecture vers le vocabulaire harmonique."""

    chord: HarmonyChord
    roman: RomanChord
    losses: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "chord": self.chord.to_dict(),
            "roman": self.roman.label(),
            "losses": list(self.losses),
        }


def to_harmony_chord(lecture: Lecture) -> HarmonyChord:
    """Convertit la fondamentale + qualite + basse d'une lecture en `harmony.Chord`."""
    quality = _QUALITY_MAP[lecture.quality]
    return HarmonyChord(root=lecture.root, quality=quality, bass=lecture.bass_pc)


def to_roman(lecture: Lecture, key: Key) -> RomanChord:
    """Chiffre la lecture dans une tonalite via `anamu.harmony.label`."""
    return harmony_label(to_harmony_chord(lecture), key)


def bridge(lecture: Lecture, key: Key) -> HarmonyBridge:
    """Conversion complete avec declaration des pertes de vocabulaire."""
    losses: list[str] = []
    if lecture.quality is SonorityQuality.MINMAJ7:
        losses.append("qualite minmaj7 ramenee a maj7 (perte de la tierce mineure)")
    if lecture.quality is SonorityQuality.MAJ6:
        losses.append("qualite maj6 ramenee a maj (la sixte est une extension)")
    if lecture.quality is SonorityQuality.MIN6:
        losses.append("qualite min6 ramenee a min (la sixte est une extension)")
    if lecture.rootless:
        losses.append("accord sans fondamentale : la fondamentale candidate est fournie au Chord, mais elle n'est pas dans la sonorite")
    if lecture.foreign_bass:
        losses.append("basse independante : le renversement n'est pas encode dans harmony.Chord")
    if lecture.incomplete:
        missing = ", ".join(str(i) for i in lecture.completeness.missing_core)
        losses.append(f"accord incomplet : noyau manquant ({missing})")
    return HarmonyBridge(
        chord=to_harmony_chord(lecture),
        roman=to_roman(lecture, key),
        losses=tuple(losses),
    )


# --------------------------------------------------------------------------- #
# Chantier 19 : repartition enregistree complete -> SATB, confrontation
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class VoicingBridge:
    """Adaptation d'une repartition enregistree vers `harmony.Voicing`.

    - `voicing` est `None` des que la repartition n'est pas complete
      (`voix_manquantes` / `voix_excedentes`) : aucune voix n'est fabriquee
      ni supprimee, la raison est dans `abstention` / `abstention_reason`.
    - En cas de succes, les quatre touches enregistrees sont conservees
      telles quelles (aucune modification de hauteur ni d'ordre de role),
      via le mapping explicite basse->bass, tenor->tenor, alto->alto,
      soprano->soprano.
    """

    voicing: Voicing | None
    abstention: str | None
    abstention_reason: str | None
    source_keys: tuple[int, ...]
    source_state: str
    missing_roles: tuple[str, ...]
    extra_keys: tuple[int, ...]

    @property
    def ok(self) -> bool:
        return self.voicing is not None

    def to_dict(self) -> dict[str, object]:
        return {
            "voicing": self.voicing.to_dict() if self.voicing is not None else None,
            "abstention": self.abstention,
            "abstention_reason": self.abstention_reason,
            "source_keys": list(self.source_keys),
            "source_state": self.source_state,
            "missing_roles": list(self.missing_roles),
            "extra_keys": list(self.extra_keys),
        }


def _voice_by_role(layout: FourVoiceLayout) -> dict[str, VoiceRole]:
    return {voice.role: voice for voice in layout.voices}


def _abstention_for_layout(layout: FourVoiceLayout) -> tuple[str, str] | None:
    if layout.state == STATE_FOUR:
        by_role = _voice_by_role(layout)
        if set(by_role) != set(_ROLE_TO_SATB):
            return (
                ABSTENTION_INCOMPLETE_LAYOUT,
                "repartition declaree quatre_voix mais roles "
                f"{sorted(by_role)} != {sorted(_ROLE_TO_SATB)} : abstention, "
                "aucun Voicing fabrique",
            )
        return None
    if layout.state == STATE_MISSING:
        return (
            ABSTENTION_MISSING_VOICES,
            "repartition voix_manquantes : roles manquants "
            f"{list(layout.missing_roles)} (touches {list(layout.keys)}) ; "
            "aucune voix fabriquee, aucun Voicing fabrique",
        )
    if layout.state == STATE_EXCESS:
        extras = [item.key for item in layout.extra_keys]
        return (
            ABSTENTION_EXCESS_VOICES,
            "repartition voix_excedentes : touches en exces "
            f"{extras} conservees et nommees ; aucune voix supprimee, "
            "aucun Voicing fabrique",
        )
    return (
        ABSTENTION_INCOMPLETE_LAYOUT,
        f"etat de repartition inconnu {layout.state!r} : abstention, "
        "aucun Voicing fabrique",
    )


def to_satb_voicing(layout: FourVoiceLayout) -> VoicingBridge:
    """Adapte une `FourVoiceLayout` complete en `harmony.voices.Voicing`.

    Mapping explicite de role : basse->bass, tenor->tenor, alto->alto,
    soprano->soprano. Seul un layout d'etat `quatre_voix` avec les quatre
    roles produits donne un `Voicing`, avec les quatre touches enregistrees
    telles quelles. Tout autre etat donne une abstention explicite avec
    raison, sans `Voicing` fabrique. Aucune `Key` n'est requise ni deduite
    ici : la tonalite n'intervient que dans `check_pair` / `check_sequence`
    ou dans `bridge` / `to_roman`.
    """
    abstention = _abstention_for_layout(layout)
    if abstention is not None:
        kind, reason = abstention
        return VoicingBridge(
            voicing=None,
            abstention=kind,
            abstention_reason=reason,
            source_keys=tuple(layout.keys),
            source_state=layout.state,
            missing_roles=tuple(layout.missing_roles),
            extra_keys=tuple(item.key for item in layout.extra_keys),
        )
    by_role = _voice_by_role(layout)
    return VoicingBridge(
        voicing=Voicing(
            soprano=int(by_role["soprano"].key),
            alto=int(by_role["alto"].key),
            tenor=int(by_role["tenor"].key),
            bass=int(by_role["basse"].key),
        ),
        abstention=None,
        abstention_reason=None,
        source_keys=tuple(layout.keys),
        source_state=layout.state,
        missing_roles=tuple(layout.missing_roles),
        extra_keys=tuple(item.key for item in layout.extra_keys),
    )


@dataclass(frozen=True, slots=True)
class PairConfrontation:
    """Confrontation separee d'une paire consecutive complete, `Key` declaree.

    Les deux controles restent lisibles separement, sans fusion :

    - `functional` : violations/avertissements de
      `harmony.voices.check_voice_leading` (fonctionnel/stylistique, relatif
      a la `Key` declaree et aux chiffrages `to_roman`) ;
    - `role_leading` : paralleles geometriques de
      `sonority.voice_leading.role_voice_leading` (`parallels` d'identite,
      `greedy_only_parallels` glouton-seul) ;

    plus `losses`, les pertes du pont `bridge` des deux lectures precedees
    du role (`from: ` / `to: `). Aucune tonalite, fonction ou qualification
    globale unique n'est deduite : il n'y a ni verdict global ni fusion des
    deux sorties.
    """

    from_layout: FourVoiceLayout
    to_layout: FourVoiceLayout
    from_voicing: Voicing | None
    to_voicing: Voicing | None
    functional: VoiceCheck | None
    role_leading: RoleLeading | None
    identity_parallels: tuple[ParallelEvent, ...]
    greedy_only_parallels: tuple[ParallelEvent, ...]
    losses: tuple[str, ...]
    abstention: str | None
    abstention_reason: str | None
    from_roman_label: str | None
    to_roman_label: str | None

    @property
    def abstained(self) -> bool:
        return self.abstention is not None

    def to_dict(self) -> dict[str, object]:
        return {
            "from_keys": list(self.from_layout.keys),
            "from_state": self.from_layout.state,
            "to_keys": list(self.to_layout.keys),
            "to_state": self.to_layout.state,
            "from_voicing": self.from_voicing.to_dict() if self.from_voicing is not None else None,
            "to_voicing": self.to_voicing.to_dict() if self.to_voicing is not None else None,
            "from_roman": self.from_roman_label,
            "to_roman": self.to_roman_label,
            "functional_check_voice_leading": (
                self.functional.to_dict() if self.functional is not None else None
            ),
            "role_voice_leading": (
                self.role_leading.to_dict() if self.role_leading is not None else None
            ),
            "identity_parallels": [e.to_dict() for e in self.identity_parallels],
            "greedy_only_parallels": [e.to_dict() for e in self.greedy_only_parallels],
            "bridge_losses": list(self.losses),
            "abstention": self.abstention,
            "abstention_reason": self.abstention_reason,
        }


def _abstained_pair(
    from_layout: FourVoiceLayout,
    to_layout: FourVoiceLayout,
    *,
    abstention: str,
    reason: str,
    losses: tuple[str, ...] = (),
) -> PairConfrontation:
    return PairConfrontation(
        from_layout=from_layout,
        to_layout=to_layout,
        from_voicing=None,
        to_voicing=None,
        functional=None,
        role_leading=None,
        identity_parallels=(),
        greedy_only_parallels=(),
        losses=losses,
        abstention=abstention,
        abstention_reason=reason,
        from_roman_label=None,
        to_roman_label=None,
    )


def check_pair(
    from_layout: FourVoiceLayout,
    to_layout: FourVoiceLayout,
    from_lecture: Lecture,
    to_lecture: Lecture,
    key: Key | None = None,
) -> PairConfrontation:
    """Confronte deux repartitions completes consecutives, `Key` declaree.

    - Sans `key` declaree par l'appelant : abstention explicite
      (`key_non_declaree`), sans `Voicing` ni verdict fabrique. La `Key`
      n'est jamais inferée.
    - Repartition `voix_manquantes` ou `voix_excedentes` (de l'un des deux
      cotes) : abstention explicite avec la raison du layout fautif, sans
      `Voicing` ni verdict fabrique.
    - Paire complete avec `Key` : expose separement les
      violations/avertissements de `check_voice_leading` (via les
      chiffrages `to_roman` existants) et les paralleles d'identite /
      glouton-seul de `role_voice_leading`, plus les pertes du pont
      (`bridge`) des deux lectures. Aucun verdict global fusionne.
    """
    if key is None:
        return _abstained_pair(
            from_layout,
            to_layout,
            abstention=ABSTENTION_MISSING_KEY,
            reason=(
                "Key non declaree par l'appelant : abstention, aucune "
                "tonalite inferée, aucun Voicing ni verdict fabrique"
            ),
        )
    for side_label, layout in (("from", from_layout), ("to", to_layout)):
        abstention = _abstention_for_layout(layout)
        if abstention is not None:
            kind, detail = abstention
            return _abstained_pair(
                from_layout,
                to_layout,
                abstention=kind,
                reason=f"{side_label}: {detail}",
            )

    from_bridge = bridge(from_lecture, key)
    to_bridge = bridge(to_lecture, key)
    losses = tuple(
        f"from: {loss}" for loss in from_bridge.losses
    ) + tuple(f"to: {loss}" for loss in to_bridge.losses)

    from_voicing = to_satb_voicing(from_layout).voicing
    to_voicing = to_satb_voicing(to_layout).voicing
    assert from_voicing is not None and to_voicing is not None

    functional = check_voice_leading(
        from_voicing, to_voicing, key, from_bridge.roman, to_bridge.roman
    )
    role_leading = role_voice_leading(from_layout, to_layout)
    return PairConfrontation(
        from_layout=from_layout,
        to_layout=to_layout,
        from_voicing=from_voicing,
        to_voicing=to_voicing,
        functional=functional,
        role_leading=role_leading,
        identity_parallels=tuple(role_leading.parallels),
        greedy_only_parallels=tuple(role_leading.greedy_only_parallels),
        losses=losses,
        abstention=None,
        abstention_reason=None,
        from_roman_label=from_bridge.roman.label(),
        to_roman_label=to_bridge.roman.label(),
    )


def check_sequence(
    layouts: tuple[FourVoiceLayout, ...] | list[FourVoiceLayout],
    lectures: tuple[Lecture, ...] | list[Lecture],
    key: Key | None = None,
) -> tuple[PairConfrontation, ...]:
    """Confrontation de chaque paire consecutive d'une sequence repartie.

    Meme contrat que `check_pair` applique paire par paire : sans `Key`
    declaree ou des qu'une repartition est incomplete, la paire concernee
    abstient explicitement ; les paires completes exposent les deux
    controles separement. Aucune qualification globale n'est deduite.
    """
    items_layouts = tuple(layouts)
    items_lectures = tuple(lectures)
    if len(items_layouts) != len(items_lectures):
        raise ValueError(
            "layouts et lectures de longueurs differentes : "
            f"{len(items_layouts)} != {len(items_lectures)}"
        )
    return tuple(
        check_pair(
            items_layouts[i],
            items_layouts[i + 1],
            items_lectures[i],
            items_lectures[i + 1],
            key,
        )
        for i in range(len(items_layouts) - 1)
    )


__all__ = [
    "ABSTENTION_EXCESS_VOICES",
    "ABSTENTION_INCOMPLETE_LAYOUT",
    "ABSTENTION_MISSING_KEY",
    "ABSTENTION_MISSING_VOICES",
    "HarmonyBridge",
    "PairConfrontation",
    "VoicingBridge",
    "bridge",
    "check_pair",
    "check_sequence",
    "to_harmony_chord",
    "to_roman",
    "to_satb_voicing",
]
