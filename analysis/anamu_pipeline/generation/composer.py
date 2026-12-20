"""Compositeur principal : GenerationSpec + seed -> Score (deterministe)."""

from __future__ import annotations

import random

from anamu_pipeline.contracts.ports import Context
from anamu_pipeline.core import ControlChange, Note, Score, Track
from anamu_pipeline.core.spec import GenerationSpec
from anamu_pipeline.core.timemap import MeterEvent, TempoEvent, TimeMap
from anamu_pipeline.generation.harmony import resolve_progression
from anamu_pipeline.generation.markov import MarkovMelodyModel, degrees_to_pitches
from anamu_pipeline.generation.rhythm import build_rhythm
from anamu_pipeline.generation.rules import RuleSet

BASS_PROGRAM = 33
CHORD_PROGRAM = 48
MELODY_PROGRAM = 73


class MelodicComposer:
    """Adaptateur `Generator` : melodie + harmonie + basse, deterministe par seed."""

    name = "melodic-composer"
    version = "1.0.0"

    def __init__(self, model: MarkovMelodyModel | None = None, rules: RuleSet | None = None) -> None:
        self.model = model or MarkovMelodyModel.default(n_states=15)
        self.rules = rules or RuleSet()

    def generate(self, spec: GenerationSpec, ctx: Context | None = None) -> Score:
        ctx = ctx or Context.seeded(spec.seed)
        seed = spec.seed if ctx.seed is None else ctx.seed
        rng = random.Random(seed)

        timemap = TimeMap(
            ticks_per_beat=spec.ticks_per_beat,
            tempo_events=(TempoEvent(0, spec.tempo_bpm),),
            meter_events=(MeterEvent(0, spec.time_signature[0], spec.time_signature[1]),),
        )
        chords = resolve_progression(spec)
        tpb = spec.ticks_per_beat
        beats_per_bar = spec.time_signature[0]

        # ---- harmonie : un accord par barre (renversement le plus proche) ----
        harmony_events: list[Note] = []
        harmony_pc_by_beat: list[set[int]] = []
        for bar, chord in enumerate(chords):
            start_beat = bar * beats_per_bar
            start_tick = int(round(start_beat * tpb))
            duration = int(round(beats_per_bar * tpb))
            voicing = chord.voicing(octave=3)
            lo, hi = spec.pitch_range
            for p in voicing:
                pitch = min(max(p, max(0, lo - 12)), min(127, hi))
                harmony_events.append(
                    Note(
                        pitch=pitch,
                        velocity=80,
                        start_tick=start_tick,
                        duration_ticks=max(1, duration - 10),
                        channel=0,
                    )
                )
            for _ in range(beats_per_bar):
                harmony_pc_by_beat.append(set(chord.pitches))

        # ---- melodie Markov ----
        rhythm = build_rhythm(spec.length_beats, rng, density=spec.density, grid=0.25)
        degrees = self.model.generate(len(rhythm), start=7, rng=rng)
        pitches = degrees_to_pitches(degrees, spec.tonic, spec.mode, center=67)
        harmony_sets = [
            harmony_pc_by_beat[min(int(off), len(harmony_pc_by_beat) - 1)] if harmony_pc_by_beat else set()
            for off, _ in rhythm
        ]
        pitches = self.rules.post_process(pitches, spec.pitch_range[0], spec.pitch_range[1], harmony_sets)

        melody_events: list[Note] = []
        vlo, vhi = spec.velocity_range
        for (offset, dur), pitch in zip(rhythm, pitches):
            start_tick = int(round(offset * tpb))
            duration = max(1, int(round(dur * tpb)) - 6)
            swing_shift = 0
            if spec.swing > 0 and int(offset * 2) % 2 == 1:
                swing_shift = int(spec.swing * 0.16 * tpb)
            vel = rng.randint(vlo, vhi)
            melody_events.append(
                Note(
                    pitch=pitch,
                    velocity=vel,
                    start_tick=start_tick + swing_shift,
                    duration_ticks=duration,
                    channel=1,
                )
            )

        # ---- basse : fondamentale sur les temps 1 et 3 ----
        bass_events: list[Note] = []
        for bar, chord in enumerate(chords):
            start_beat = bar * beats_per_bar
            for beat in (0, beats_per_bar // 2):
                tick = int(round((start_beat + beat) * tpb))
                root = 12 * 2 + chord.root  # octave 2
                bass_events.append(
                    Note(
                        pitch=min(max(root, 0), 127),
                        velocity=95,
                        start_tick=tick,
                        duration_ticks=max(1, int(round(tpb * 1.5))),
                        channel=2,
                    )
                )

        tracks = (
            Track(name="harmony", program=CHORD_PROGRAM, channel=0, events=tuple(harmony_events)),
            Track(name="melody", program=MELODY_PROGRAM, channel=1, events=tuple(melody_events)),
            Track(name="bass", program=BASS_PROGRAM, channel=2, events=tuple(bass_events)),
        )
        score = Score(
            metadata={
                "generator": self.name,
                "generator_version": self.version,
                "seed": seed,
                "style": spec.style,
                "tonic": spec.tonic,
                "mode": spec.mode,
            },
            timemap=timemap,
            tracks=tracks,
        )
        # CC volume en tete de piste pour un rendu stable
        out = []
        for t in score.tracks:
            out.append(t.add_event(ControlChange(controller=7, value=100, tick=0, channel=t.channel)))
        return score.with_tracks(out)


class RandomComposer:
    """Generateur minimal de controle : notes aleatoires dans l'echelle (smoke tests)."""

    name = "random"
    version = "1.0.0"

    def generate(self, spec: GenerationSpec, ctx: Context | None = None) -> Score:
        ctx = ctx or Context.seeded(spec.seed)
        rng = random.Random(ctx.seed if ctx.seed is not None else spec.seed)
        tpb = spec.ticks_per_beat
        events: list[Note] = []
        pos = 0.0
        lo, hi = spec.pitch_range
        while pos < spec.length_beats:
            dur = 0.5 if rng.random() < spec.density else 1.0
            events.append(
                Note(
                    pitch=rng.randint(lo, hi),
                    velocity=rng.randint(*spec.velocity_range),
                    start_tick=int(round(pos * tpb)),
                    duration_ticks=max(1, int(round(dur * tpb)) - 4),
                    channel=0,
                )
            )
            pos += dur
        score = Score.empty(
            bpm=spec.tempo_bpm,
            ticks_per_beat=tpb,
            numerator=spec.time_signature[0],
            denominator=spec.time_signature[1],
            metadata={"generator": self.name, "seed": ctx.seed or spec.seed},
        )
        return score.add_track(Track(name="random", events=tuple(events)))
