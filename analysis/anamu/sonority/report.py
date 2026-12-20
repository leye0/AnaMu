"""Rapport d'analyse unifié H01 — chantier 01, chantier 19 (répartition).

Combine lecture, séquence, géométrie de voicing et répartition à quatre voix
en un seul rapport examinable : c'est la synthèse opérationnelle de « Sonorités,
fondamentales, renversements et accords incomplets ».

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
class UnifiedReport:
    """Rapport unifié : séquence de sonorités + analyse des mouvements."""

    sonorities: tuple[SonorityReport, ...]
    sequence: SequenceAnalysis
    summary: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "sonorities": [s.to_dict() for s in self.sonorities],
            "sequence": self.sequence.to_dict(),
            "summary": dict(self.summary),
        }

    def render(self) -> str:
        lines = [
            "# Rapport H01 — Sonorites, fondamentales, renversements, incomplets",
            "",
            f"## Sonorites ({len(self.sonorities)})",
        ]
        for report in self.sonorities:
            lines.append(report.line())
        lines.append("")
        lines.append("## Mouvements")
        lines.append(self.sequence.summary())
        lines.append("")
        lines.append("## Compteurs")
        for key, value in sorted(self.summary.items()):
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)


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

    summary = {
        "sonorites": len(reports),
        "complets": sum(1 for r in reports if r.kind == "complet"),
        "coquilles": sum(1 for r in reports if r.kind == "coquille"),
        "sans_fondamentale": sum(1 for r in reports if r.rootless),
        "basses_independantes": sum(1 for r in reports if r.foreign_bass),
        "renversements": sum(1 for r in reports if r.figure in ("6", "6/4", "6/5", "4/3", "4/2")),
        "voicings_serrés": sum(1 for r in reports if r.close),
        "voicings_etalés": sum(1 for r in reports if r.spread),
        "avec_doublures": sum(1 for r in reports if r.doublings),
        "notes_etrangeres": sum(1 for r in reports if r.non_chord_tones),
        "voix_manquantes": sum(1 for r in reports if r.layout_state == STATE_MISSING),
        "voix_excedentes": sum(1 for r in reports if r.layout_state == STATE_EXCESS),
        "quatre_voix": sum(1 for r in reports if r.layout_state == STATE_FOUR),
        "avec_doublures_par_role": sum(1 for r in reports if r.four_voice.doublings),
        "roles_hors_tessiture_satb": sum(
            1 for r in reports if any(not v.in_declared_range for v in r.four_voice.voices)
        ),
        "ecarts_hors_max_span": sum(
            1 for r in reports if any(g.over_max_span for g in r.four_voice.gaps)
        ),
    }

    return UnifiedReport(sonorities=tuple(reports), sequence=analysis, summary=summary)
