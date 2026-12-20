"""Rapport d'analyse unifié H01 — chantier 01, chantier 19 (répartition, conduite).

Combine lecture, séquence, géométrie de voicing, répartition à quatre voix et
conduite des voix par rôles en un seul rapport examinable : c'est la synthèse
opérationnelle de « Sonorités, fondamentales, renversements et accords
incomplets ».

Usage : ``python -m anamu.sonority.report`` ou via `build_report`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .four_voice import (
    STATE_EXCESS,
    STATE_FOUR,
    STATE_MISSING,
    FourVoiceLayout,
    four_voice_layout,
)
from .models import Sonority
from .reading import Lecture, lire
from .sequence import SequenceAnalysis, analyze_sequence
from .voice_leading import (
    ParallelEvent,
    RoleLeading,
    RoleMove,
    sequence_role_voice_leading,
)
from .voicing import VoicingGeometry, voicing_geometry


@dataclass(frozen=True, slots=True)
class SonorityReport:
    """Rapport complet d'une sonorité : lecture + géométrie + répartition."""

    index: int
    lecture: Lecture
    geometry: VoicingGeometry
    four_voice: FourVoiceLayout

    def __post_init__(self) -> None:
        if sorted(self.lecture.sonority.keys) != sorted(self.four_voice.keys):
            raise ValueError(
                "four_voice disparate de la lecture : "
                f"{sorted(self.four_voice.keys)} != {sorted(self.lecture.sonority.keys)}"
            )

    @property
    def root(self) -> int:
        return self.lecture.root

    @property
    def quality(self) -> str:
        return self.lecture.quality.value

    @property
    def figure(self) -> str:
        return self.lecture.figure

    @property
    def kind(self) -> str:
        return self.lecture.completeness.kind

    @property
    def rootless(self) -> bool:
        return self.lecture.rootless

    @property
    def foreign_bass(self) -> bool:
        return self.lecture.foreign_bass

    @property
    def non_chord_tones(self) -> tuple[int, ...]:
        return self.lecture.non_chord_tones

    @property
    def missing_core(self) -> tuple[int, ...]:
        return self.lecture.completeness.missing_core

    @property
    def spread(self) -> bool:
        return self.geometry.spread

    @property
    def close(self) -> bool:
        return self.geometry.close

    @property
    def span(self) -> int:
        return self.geometry.span

    @property
    def doublings(self) -> tuple[int, ...]:
        return self.geometry.doublings

    @property
    def layout_state(self) -> str:
        return self.four_voice.state

    @property
    def layout_missing_roles(self) -> tuple[str, ...]:
        return self.four_voice.missing_roles

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "root": self.root,
            "quality": self.quality,
            "figure": self.figure or "fondamentale",
            "kind": self.kind,
            "rootless": self.rootless,
            "foreign_bass": self.foreign_bass,
            "non_chord_tones": list(self.non_chord_tones),
            "missing_core": list(self.missing_core),
            "span": self.span,
            "close": self.close,
            "spread": self.spread,
            "doublings": list(self.doublings),
            "keys": list(self.lecture.sonority.keys),
            "four_voice": self.four_voice.to_dict(),
        }

    def line(self) -> str:
        figure_text = self.figure or ("aucune figure" if self.foreign_bass else "fondamentale")
        parts = [
            f"  [{self.index}] {self.root} {self.quality} — {figure_text} — {self.kind}",
            f"       basse={self.lecture.bass_pc} span={self.span}"
            f" {'serre' if self.close else ''}{' etale' if self.spread else ''}",
        ]
        if self.rootless:
            parts.append("       sans fondamentale (declaree absente)")
        if self.foreign_bass:
            parts.append("       basse independante")
        if self.non_chord_tones:
            parts.append(f"       notes etrangeres={list(self.non_chord_tones)}")
        if self.missing_core:
            parts.append(f"       noyau manquant={list(self.missing_core)}")
        parts.append(self._four_voice_line())
        return "\n".join(parts)

    def _four_voice_line(self) -> str:
        """Répartition SATB déclarée (bornes de `anamu.harmony.voices`).

        Describe la répartition enregistrée sans la qualifier ; les états
        `voix_manquantes` / `voix_excedentes` sont exposés tels quels, aucune
        voix n'est ajoutée ni supprimée.
        """
        layout = self.four_voice
        roles = ", ".join(
            f"{v.role}={v.key}({v.member}"
            + ("" if v.in_declared_range else f", hors tessiture SATB declaree {list(v.declared_range)}")
            + ")"
            for v in layout.voices
        )
        parts = [f"       quatre voix [{layout.state}] : {roles}"]
        if layout.missing_roles:
            parts.append(f"       roles manquants : {', '.join(layout.missing_roles)}")
        if layout.extra_keys:
            extra = ", ".join(f"{k.key}({k.member})" for k in layout.extra_keys)
            parts.append(f"       touches excedentaires : {extra}")
        if layout.doublings:
            doublings = "; ".join(
                f"{d.member} (classe {d.pitch_class}) doublure par {', '.join(d.roles)}"
                for d in layout.doublings
            )
            parts.append(f"       doublures par role : {doublings}")
        over = [g for g in layout.gaps if g.over_max_span]
        if over:
            gaps = ", ".join(f"{g.semitones} {g.lower_role}-{g.upper_role}" for g in over)
            parts.append(f"       ecarts > max ({layout.max_adjacent_span}) : {gaps}")
        return "\n".join(parts)


@dataclass(frozen=True, slots=True)
class RoleTransition:
    """Conduite par identités de rôles entre deux pas consécutifs.

    Reprend telle quelle une transition `RoleLeading` (moves par rôle, tons
    communs et rôles des tons communs, parallèles entre identités et
    parallèles glouton-seul, rôles manquants/excédents et conflits
    d'identité déclarés). Aucune voix ni correspondance n'est inventée : les
    rôles manquants ou excédents restent exposés sans move.
    """

    from_index: int
    to_index: int
    leading: RoleLeading

    @property
    def moves(self) -> tuple[RoleMove, ...]:
        return self.leading.moves

    @property
    def common_tones(self) -> tuple[int, ...]:
        return self.leading.common_tones

    @property
    def common_tone_roles(self) -> tuple[str, ...]:
        return self.leading.common_tone_roles

    @property
    def parallels(self) -> tuple[ParallelEvent, ...]:
        return self.leading.parallels

    @property
    def greedy_only_parallels(self) -> tuple[ParallelEvent, ...]:
        return self.leading.greedy_only_parallels

    @property
    def missing_from_roles(self) -> tuple[str, ...]:
        return self.leading.missing_from_roles

    @property
    def missing_to_roles(self) -> tuple[str, ...]:
        return self.leading.missing_to_roles

    @property
    def extra_from_keys(self) -> tuple[int, ...]:
        return self.leading.extra_from_keys

    @property
    def extra_to_keys(self) -> tuple[int, ...]:
        return self.leading.extra_to_keys

    def to_dict(self) -> dict[str, object]:
        data = self.leading.to_dict()
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            **data,
        }

    def line(self) -> str:
        leading = self.leading
        moves_text = ", ".join(
            f"{m.role} {m.from_key}->{m.to_key} ({m.interval:+d})" for m in leading.moves
        )
        parts = [
            f"  {self.from_index}->{self.to_index} : "
            f"{moves_text or '(aucun role apparie)'}"
        ]
        common_roles = ", ".join(leading.common_tone_roles) or "-"
        parts.append(
            f"       tons communs={list(leading.common_tones)} roles={common_roles}"
        )
        identity_fifths = [e for e in leading.parallels if e.interval_size == 7]
        identity_octaves = [e for e in leading.parallels if e.interval_size == 12]
        greedy_fifths = [e for e in leading.greedy_only_parallels if e.interval_size == 7]
        greedy_octaves = [e for e in leading.greedy_only_parallels if e.interval_size == 12]
        if identity_fifths:
            parts.append(
                f"       paralleles de quintes (identites) : {_format_parallels(identity_fifths)}"
            )
        if identity_octaves:
            parts.append(
                f"       paralleles d'octaves (identites) : {_format_parallels(identity_octaves)}"
            )
        if greedy_fifths:
            parts.append(
                f"       paralleles de quintes glouton-seul : {_format_parallels(greedy_fifths)}"
            )
        if greedy_octaves:
            parts.append(
                f"       paralleles d'octaves glouton-seul : {_format_parallels(greedy_octaves)}"
            )
        if leading.missing_from_roles:
            parts.append(
                f"       roles manquants (depart) : {', '.join(leading.missing_from_roles)}"
            )
        if leading.missing_to_roles:
            parts.append(
                f"       roles manquants (arrivee) : {', '.join(leading.missing_to_roles)}"
            )
        if leading.extra_from_keys:
            parts.append(f"       touches excedentaires (depart) : {list(leading.extra_from_keys)}")
        if leading.extra_to_keys:
            parts.append(f"       touches excedentaires (arrivee) : {list(leading.extra_to_keys)}")
        if leading.identity_conflicts:
            conflicts = "; ".join(
                f"{c.side} {c.role} touches {list(c.keys)} retenue {c.kept_key}"
                for c in leading.identity_conflicts
            )
            parts.append(f"       conflits d'identite : {conflicts}")
        return "\n".join(parts)


def _format_parallels(events: Sequence[ParallelEvent]) -> str:
    return "; ".join(f"{'-'.join(e.roles)} {list(e.from_keys)}->{list(e.to_keys)}" for e in events)


@dataclass(frozen=True, slots=True)
class UnifiedReport:
    """Rapport unifié : séquence de sonorités + analyse des mouvements."""

    sonorities: tuple[SonorityReport, ...]
    sequence: SequenceAnalysis
    summary: dict[str, int] | None = None
    transitions: tuple[RoleTransition, ...] = ()

    def __post_init__(self) -> None:
        if self.summary is None:
            object.__setattr__(self, "summary", _compute_summary(self))

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "sonorities": [s.to_dict() for s in self.sonorities],
            "sequence": self.sequence.to_dict(),
        }
        if self.summary is not None:
            result["summary"] = dict(self.summary)
        result["transitions"] = [t.to_dict() for t in self.transitions]
        return result

    def render(self) -> str:
        lines = [
            "# Rapport H01 — Sonorites, fondamentales, renversements, incomplets",
            "",
            f"## Sonorites ({len(self.sonorities)})",
        ]
        for report in self.sonorities:
            lines.append(report.line())
        lines.append("")
        lines.append("## Conduite par roles")
        for transition in self.transitions:
            lines.append(transition.line())
        lines.append("")
        lines.append("## Mouvements")
        lines.append(self.sequence.summary())
        lines.append("")
        lines.append("## Compteurs")
        for key, value in sorted((self.summary or {}).items()):
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)


def _compute_summary(report: UnifiedReport) -> dict[str, int]:
    """Résumé du rapport unifié : compteurs de sonorités et de transitions.

    Les parallèles `identites_*` sont les parallèles de quintes/octaves lus
    entre voix identifiées par rôle (`RoleLeading.parallels`) ; les
    `glouton_seul_*` sont les parallèles visibles seulement sous
    l'appariement glouton (`greedy_only_parallels`), distingués tels quels.
    """
    transitions = report.transitions
    return {
        "sonorites": len(report.sonorities),
        "complets": sum(1 for r in report.sonorities if r.kind == "complet"),
        "coquilles": sum(1 for r in report.sonorities if r.kind == "coquille"),
        "sans_fondamentale": sum(1 for r in report.sonorities if r.rootless),
        "basses_independantes": sum(1 for r in report.sonorities if r.foreign_bass),
        "renversements": sum(
            1 for r in report.sonorities if r.figure in ("6", "6/4", "6/5", "4/3", "4/2")
        ),
        "voicings_serrés": sum(1 for r in report.sonorities if r.close),
        "voicings_etalés": sum(1 for r in report.sonorities if r.spread),
        "avec_doublures": sum(1 for r in report.sonorities if r.doublings),
        "notes_etrangeres": sum(1 for r in report.sonorities if r.non_chord_tones),
        "voix_manquantes": sum(1 for r in report.sonorities if r.layout_state == STATE_MISSING),
        "voix_excedentes": sum(1 for r in report.sonorities if r.layout_state == STATE_EXCESS),
        "quatre_voix": sum(1 for r in report.sonorities if r.layout_state == STATE_FOUR),
        "avec_doublures_par_role": sum(
            1 for r in report.sonorities if r.four_voice.doublings
        ),
        "roles_hors_tessiture_satb": sum(
            1
            for r in report.sonorities
            if any(not v.in_declared_range for v in r.four_voice.voices)
        ),
        "ecarts_hors_max_span": sum(
            1
            for r in report.sonorities
            if any(g.over_max_span for g in r.four_voice.gaps)
        ),
        "transitions": len(transitions),
        "transitions_avec_mouvements": sum(1 for t in transitions if t.leading.moves),
        "tons_communs": sum(len(t.leading.common_tones) for t in transitions),
        "mouvements_conjoints": sum(t.leading.stepwise_count for t in transitions),
        "mouvements_disjoints": sum(t.leading.leap_count for t in transitions),
        "paralleles_identites_quintes": sum(
            1
            for t in transitions
            for e in t.leading.parallels
            if e.interval_size == 7
        ),
        "paralleles_identites_octaves": sum(
            1
            for t in transitions
            for e in t.leading.parallels
            if e.interval_size == 12
        ),
        "paralleles_glouton_seul_quintes": sum(
            1
            for t in transitions
            for e in t.leading.greedy_only_parallels
            if e.interval_size == 7
        ),
        "paralleles_glouton_seul_octaves": sum(
            1
            for t in transitions
            for e in t.leading.greedy_only_parallels
            if e.interval_size == 12
        ),
        "transitions_avec_paralleles_identites": sum(
            1 for t in transitions if t.leading.parallels
        ),
        "transitions_avec_paralleles_glouton_seul": sum(
            1 for t in transitions if t.leading.greedy_only_parallels
        ),
        "conflits_identite": sum(len(t.leading.identity_conflicts) for t in transitions),
        "roles_manquants_depart": sum(
            len(t.leading.missing_from_roles) for t in transitions
        ),
        "roles_manquants_arrivee": sum(
            len(t.leading.missing_to_roles) for t in transitions
        ),
        "touches_excedentaires_depart": sum(
            len(t.leading.extra_from_keys) for t in transitions
        ),
        "touches_excedentaires_arrivee": sum(
            len(t.leading.extra_to_keys) for t in transitions
        ),
    }


def build_report(
    sonorities: Sequence[Sonority | Sequence[int]],
    *,
    bass_pcs: Sequence[int | None] | None = None,
) -> UnifiedReport:
    """Construit le rapport unifié d'une progression de sonorités."""
    items: list[Sonority] = []
    for entry in sonorities:
        if isinstance(entry, Sonority):
            items.append(entry)
        else:
            items.append(Sonority.from_keys(int(k) for k in entry))  # type: ignore[union-attr]
    if not items:
        raise ValueError("progression vide")

    reports: list[SonorityReport] = []
    for i, sonority in enumerate(items):
        bass = None if bass_pcs is None else bass_pcs[i]
        lecture = lire(sonority, bass_pc=bass)
        geometry = voicing_geometry(sonority)
        four_voice = four_voice_layout(sonority, lecture=lecture)
        reports.append(
            SonorityReport(index=i, lecture=lecture, geometry=geometry, four_voice=four_voice)
        )

    analysis = analyze_sequence(items, bass_pcs=bass_pcs)

    role_leadings = sequence_role_voice_leading([r.four_voice for r in reports])
    transitions = tuple(
        RoleTransition(from_index=i, to_index=i + 1, leading=leading)
        for i, leading in enumerate(role_leadings)
    )

    draft = UnifiedReport(
        sonorities=tuple(reports), sequence=analysis, transitions=transitions
    )
    return UnifiedReport(
        sonorities=draft.sonorities,
        sequence=draft.sequence,
        summary=_compute_summary(draft),
        transitions=draft.transitions,
    )
