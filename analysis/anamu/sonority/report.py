"""Rapport d'analyse unifié H01 — chantier 01.

Combine lecture, séquence et géométrie de voicing en un seul rapport
examinable : c'est la synthèse opérationnelle de « Sonorités, fondamentales,
renversements et accords incomplets ».

Usage : ``python -m anamu.sonority.report`` ou via `build_report`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .models import Sonority
from .reading import Lecture, lire
from .sequence import SequenceAnalysis, analyze_sequence
from .voicing import VoicingGeometry, voicing_geometry


@dataclass(frozen=True, slots=True)
class SonorityReport:
    """Rapport complet d'une sonorité : lecture + géométrie."""

    index: int
    lecture: Lecture
    geometry: VoicingGeometry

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
        reports.append(SonorityReport(index=i, lecture=lecture, geometry=geometry))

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
    }

    return UnifiedReport(sonorities=tuple(reports), sequence=analysis, summary=summary)
