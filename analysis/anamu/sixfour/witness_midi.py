"""Ingestion des témoins MIDI réels en événements et tranches — H07.

Décodage SMF minimal des flux de notes (delta ticks, running status,
appariement note_on / note_off FIFO par piste/canal/hauteur, division PPQ
par fichier), construction des ``NoteEvent`` puis ``SliceRecord`` via
``events.build_slices``, avec identités d'événements, réattaques/tenues et
positions de grille conservées.

Module pur : les fonctions pures ne lisent aucun fichier et n'écrivent
nulle part ; les octets sont fournis par l'appelant (``bytes`` dans ce
module). Seul ``main`` touche le système : il lit les cinq témoins par
``git show origin/main:<chemin>`` (lecture seule, aucun octet écrit dans
``corpus/`` ni dans ``docs/courses/``) et imprime l'inventaire JSON.

Tranches : ``build_slices`` produit une tranche par attaque distincte.
Les comptes audités H07 (273 tranches, cf.
``analysis/examples/six-four-closure-execution.md``) sont les segments
aux frontières onset+offset (chaque instant où l'ensemble actif change,
standard ``score_frames``) : 253 tranches aux attaques, +12 pour Rameau 3
et +8 pour Rameau 35 aux offsets où le reste tenu change d'ensemble actif.
L'inventaire sérialisé expose les deux comptages et la réconciliation
chiffrée par témoin ; le jeu de tranches canonique sérialisé est celui
aux frontières (273), construit comme ``SliceRecord`` depuis les mêmes
``NoteEvent`` par conservation de l'ensemble actif à chaque frontière,
avec réattaques/tenues déduites des chevauchements. Le parcours
``build_slices`` aux attaques (253) reste exposé à titre de contrôle.

Graphie des hauteurs MIDI nues : un midi nu n'a pas de graphie de source.
La convention explicite (classe naturelle la plus proche, préférence
diésée) produit une ``Pitch`` marquée ``convention`` dans toutes les
sorties sérialisées — jamais revendiquée comme fait de source, et
aucune graphie n'est attribuée aux témoins sans partition vérifiée
(Rameau 3, 12, 35).

Hors périmètre : codec MIDI général (C01), écriture SMF, DSP, lecture de
fichier dans les fonctions pures, confrontation des figures ou
résolutions (tâches distinctes).

Exécution bornée : ``python -m anamu.sixfour.witness_midi [--json]``
lit les cinq témoins H07 via git et imprime l'inventaire.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

from .events import NoteEvent, SliceRecord, build_slices
from .figures import Slice
from .pitch import Pitch

__all__ = [
    "CONVENTION_SPELLING",
    "EXPECTED_BLOB_SHA",
    "WITNESS_PATHS",
    "MidiWitnessError",
    "RawNote",
    "SpellingConvention",
    "WitnessInventory",
    "conventional_pitch",
    "decode_notes",
    "inventory_witness",
    "main",
    "notes_to_events",
    "parse_smf_division",
    "slices_at_boundaries",
]

#: Statut porté par toute graphie dérivée d'une hauteur MIDI nue.
CONVENTION_SPELLING = "convention"

#: (nom court, chemin dépôt) des cinq témoins H07, en lecture seule.
WITNESS_PATHS: tuple[tuple[str, str], ...] = (
    ("CM-211", "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"),
    ("MTE-1221", "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid"),
    ("Rameau-12", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-12/score.mid"),
    ("Rameau-3", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-3/score.mid"),
    ("Rameau-35", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-35/score.mid"),
)

#: Empreintes blob Git attendues (``origin/main``), vérifiées à l'exécution.
EXPECTED_BLOB_SHA: dict[str, str] = {
    "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid": "903eba91fc5867c8d6389a128cdbb040e8fef521",
    "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid": "17700a57c7d95f4dfb825c63042113fa8970d928",
    "corpus/opera/items/mutopia-1035-lesFetesDeRamire-3/score.mid": "68176d401a78778d4d5feb56c0b4a0787f4dc41c",
    "corpus/opera/items/mutopia-1035-lesFetesDeRamire-12/score.mid": "f2e1ecd1b2af828c370d0605599b43c764daa9f6",
    "corpus/opera/items/mutopia-1035-lesFetesDeRamire-35/score.mid": "b47ef87a3e0ea57a9522f5d30b366831afdc7d82",
}

#: (lettre, altération) par classe de hauteur — convention explicite :
#: étendue diésée naturelle, aucun bemol ; jamais un fait de source.
_CONVENTION_BY_PC: tuple[tuple[str, int], ...] = (
    ("C", 0),
    ("C", 1),
    ("D", 0),
    ("D", 1),
    ("E", 0),
    ("F", 0),
    ("F", 1),
    ("G", 0),
    ("G", 1),
    ("A", 0),
    ("A", 1),
    ("B", 0),
)


class MidiWitnessError(ValueError):
    """Flux SMF illisible ou hors périmètre minimal."""


@dataclass(frozen=True, slots=True)
class SpellingConvention:
    """Convention de graphie pour hauteurs MIDI nues (jamais un fait de source)."""

    status: str = CONVENTION_SPELLING
    description: str = (
        "graphie dérivée d'une hauteur MIDI nue par convention explicite "
        "(étendue diésée naturelle) ; aucune graphie de source n'est revendiquée"
    )

    def as_dict(self) -> dict:
        return {"status": self.status, "description": self.description}


@dataclass(frozen=True, slots=True)
class RawNote:
    """Attaque brute décodée : piste, canal, hauteur MIDI, ticks, vélocité."""

    track: int
    channel: int
    midi: int
    onset_tick: int
    offset_tick: int | None
    velocity: int

    @property
    def duration_ticks(self) -> int | None:
        if self.offset_tick is None:
            return None
        return self.offset_tick - self.onset_tick


def conventional_pitch(midi: int) -> Pitch:
    """Hauteur MIDI nue → ``Pitch`` par convention explicite (diésée naturelle).

    Le statut ``convention`` est porté par les sorties sérialisées
    (``SpellingConvention``) ; cette fonction ne prétend jamais restituer
    une graphie de source.
    """
    if not 0 <= midi <= 127:
        raise MidiWitnessError(f"hauteur MIDI hors plage: {midi}")
    pc = midi % 12
    letter, alter = _CONVENTION_BY_PC[pc]
    octave = (midi - alter) // 12 - 1
    # Pitch.midi = (octave+1)*12 + naturel + alter ; vérifier la cohérence.
    pitch = Pitch(letter, alter, octave)
    if pitch.midi != midi:  # pragma: no cover - garde interne
        raise MidiWitnessError(f"convention incohérente pour MIDI {midi}: {pitch.full_name}")
    return pitch


def _varlen(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    while True:
        if pos >= len(data):
            raise MidiWitnessError("varlen tronquée")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, pos


def _u16(data: bytes, pos: int) -> int:
    return (data[pos] << 8) | data[pos + 1]


def _u32(data: bytes, pos: int) -> int:
    return (data[pos] << 24) | (data[pos + 1] << 16) | (data[pos + 2] << 8) | data[pos + 3]


def parse_smf_division(data: bytes) -> tuple[int, int, int]:
    """``(format, nombre de pistes, division)`` du header MThd."""
    if len(data) < 14 or data[:4] != b"MThd":
        raise MidiWitnessError("en-tête MThd absent")
    hlen = _u32(data, 4)
    if hlen < 6 or 8 + hlen > len(data):
        raise MidiWitnessError("en-tête MThd tronqué")
    fmt = _u16(data, 8)
    ntrk = _u16(data, 10)
    division = _u16(data, 12)
    return fmt, ntrk, division


def _track_payloads(data: bytes) -> list[bytes]:
    fmt, ntrk, _division = parse_smf_division(data)
    if fmt == 2:
        raise MidiWitnessError("SMF type 2 hors périmètre (séquences indépendantes)")
    hlen = _u32(data, 4)
    pos = 8 + hlen
    payloads: list[bytes] = []
    for _ in range(ntrk):
        if pos + 8 > len(data) or data[pos : pos + 4] != b"MTrk":
            raise MidiWitnessError("chunk MTrk absent")
        length = _u32(data, pos + 4)
        start = pos + 8
        end = start + length
        if end > len(data):
            raise MidiWitnessError("chunk MTrk tronqué")
        payloads.append(data[start:end])
        pos = end
    return payloads


def _decode_track(raw: bytes, track_index: int) -> list[RawNote]:
    """Flux de notes d'une piste : delta ticks, running status, FIFO."""
    notes: list[RawNote] = []
    pending: dict[tuple[int, int], deque[tuple[int, int]]] = {}
    pos = 0
    tick = 0
    running: int | None = None
    while pos < len(raw):
        delta, pos = _varlen(raw, pos)
        tick += delta
        if pos >= len(raw):
            raise MidiWitnessError(f"piste {track_index}: événement tronqué")
        byte = raw[pos]
        if byte & 0x80:
            status = byte
            pos += 1
            if status < 0xF0:
                running = status
        else:
            if running is None:
                raise MidiWitnessError(f"piste {track_index}: running status sans statut")
            status = running
        high = status >> 4
        if status == 0xFF:
            running = None
            if pos >= len(raw):
                raise MidiWitnessError(f"piste {track_index}: méta tronqué")
            pos += 1  # type de méta
            length, pos = _varlen(raw, pos)
            if pos + length > len(raw):
                raise MidiWitnessError(f"piste {track_index}: méta tronqué")
            pos += length
        elif status in (0xF0, 0xF7):
            running = None
            length, pos = _varlen(raw, pos)
            if pos + length > len(raw):
                raise MidiWitnessError(f"piste {track_index}: sysex tronqué")
            pos += length
        elif high in (0x8, 0x9, 0xA, 0xB, 0xE):
            if pos + 2 > len(raw):
                raise MidiWitnessError(f"piste {track_index}: événement tronqué")
            data1, data2 = raw[pos], raw[pos + 1]
            pos += 2
            channel = status & 0x0F
            if high == 0x9 and data2 > 0:
                pending.setdefault((channel, data1), deque()).append((tick, data2))
            elif high == 0x8 or (high == 0x9 and data2 == 0):
                queue = pending.get((channel, data1))
                if queue:
                    onset, velocity = queue.popleft()
                    notes.append(RawNote(track_index, channel, data1, onset, tick, velocity))
                # note_off sans attaque : ignoré (aucun événement inventé)
        elif high in (0xC, 0xD):
            if pos >= len(raw):
                raise MidiWitnessError(f"piste {track_index}: événement tronqué")
            pos += 1
        else:
            raise MidiWitnessError(f"piste {track_index}: statut inconnu {status:#x}")
    for (channel, midi), queue in pending.items():
        for onset, velocity in queue:
            notes.append(RawNote(track_index, channel, midi, onset, None, velocity))
    return notes


def decode_notes(data: bytes) -> tuple[int, tuple[RawNote, ...]]:
    """Décode les octets SMF : ``(division PPQ, notes appariées)``.

    Division SMPTE (bit 15) refusée : aucune grille PPQ n'est inventée.
    Appariement FIFO par (piste, canal, hauteur), convention déclarée —
    identique à ``midi_io.read_midi`` du moteur historique.
    """
    _fmt, _ntrk, division = parse_smf_division(data)
    if division & 0x8000:
        raise MidiWitnessError("division SMPTE hors périmètre : PPQ requis")
    if division <= 0:
        raise MidiWitnessError("division PPQ nulle")
    notes: list[RawNote] = []
    for index, payload in enumerate(_track_payloads(data)):
        notes.extend(_decode_track(payload, index))
    notes.sort(key=lambda n: (n.onset_tick, n.track, n.channel, n.midi))
    return division, tuple(notes)


def _event_id(note: RawNote) -> str:
    return f"t{note.track}:c{note.channel}:m{note.midi}@{note.onset_tick}"


def notes_to_events(
    raw_notes: Sequence[RawNote], ppq: int
) -> tuple[NoteEvent, ...]:
    """``RawNote`` -> ``NoteEvent`` (fractions de noire déclarée : ticks/PPQ).

    Hauteurs MIDI nues : graphie convention explicite, jamais un fait de
    source. Notes sans fin ou de durée nulle écartss des événements
    (comptees comme attaques, aucun événement invente) : sur les cinq
    témoins H07, aucune ; la garde reste pour les flux dégénérés.
    """
    if ppq <= 0:
        raise MidiWitnessError("PPQ strictement positif requis")
    events: list[NoteEvent] = []
    for n in raw_notes:
        if n.offset_tick is None or n.offset_tick <= n.onset_tick:
            continue
        events.append(
            NoteEvent(
                pitch=conventional_pitch(n.midi),
                onset=Fraction(n.onset_tick, ppq),
                duration=Fraction(n.offset_tick - n.onset_tick, ppq),
                voice=f"t{n.track}:c{n.channel}",
                event_id=_event_id(n),
            )
        )
    return tuple(events)


def slices_at_boundaries(
    events: Sequence[NoteEvent], ppq: int
) -> tuple[SliceRecord, ...]:
    """Tranches ``SliceRecord`` aux frontières onset+offset, ensemble non vide.

    Même construction que ``build_slices`` (actives, reattaques/tenues par
    chevauchement, basse observee, grille onset/beat avec beat=1 noire
    déclarée), instanciee a chaque frontière ou l'ensemble actif change :
    attaques et fins réelles. C'est le comptage audite H07 (273) ;
    ``build_slices`` seul (253 aux attaques) manque les offsets ou le
    reste tenu change d'ensemble actif (Rameau 3 : +12, Rameau 35 : +8).
    """
    if ppq <= 0:
        raise MidiWitnessError("PPQ strictement positif requis")
    if not events:
        return ()
    boundaries = sorted({e.onset for e in events} | {e.offset for e in events})
    records: list[SliceRecord] = []
    for onset in boundaries:
        active = [e for e in events if e.sounds_at(onset)]
        if not active:
            continue
        pitches = tuple(
            sorted((e.pitch for e in active), key=lambda p: (p.midi, p.letter, p.alter))
        )
        reattacks = frozenset(e.pitch for e in active if e.onset == onset)
        held = frozenset(p for p in pitches if p not in reattacks)
        bass = min(pitches, key=lambda p: (p.midi, p.letter, p.alter))
        event_ids = tuple(
            e.event_id
            for e in sorted(active, key=lambda e: (e.pitch.midi, e.onset, e.event_id))
        )
        sl = Slice(pitches, bass, onset=onset, spelling_status=CONVENTION_SPELLING)
        records.append(
            SliceRecord(
                onset=onset,
                pitches=pitches,
                bass=bass,
                reattacks=reattacks,
                held=held,
                grid=Fraction(onset),
                event_ids=event_ids,
                slice=sl,
                judge="sounding",
            )
        )
    return tuple(records)


@dataclass(frozen=True, slots=True)
class WitnessInventory:
    """Inventaire sérialisé d'un témoin MIDI reel."""

    name: str
    path: str
    blob_sha: str
    blob_sha_expected: str
    ppq: int
    convention: SpellingConvention
    attacks: int
    attack_slices: int
    boundary_slices: int
    offset_only_slices: int
    notes: tuple[dict, ...]
    slices: tuple[SliceRecord, ...]
    attack_records: tuple[SliceRecord, ...]
    events: tuple[NoteEvent, ...]

    @property
    def distinct_boundary_onsets(self) -> int:
        return len({s.onset for s in self.slices})

    @property
    def sha_verified(self) -> bool:
        return self.blob_sha == self.blob_sha_expected

    def as_dict(self) -> dict:
        onset_by_id = {e.event_id: e.onset for e in self.events}
        slices = []
        for rec in self.slices:
            d = rec.as_dict()
            slices.append(
                {
                    "onset_tick": int(rec.onset * self.ppq),
                    "end_tick": None,
                    "onset_fraction": str(rec.onset),
                    "grid_fraction": str(rec.grid),
                    "bass": d["bass"],
                    "bass_midi": rec.bass.midi,
                    "bass_status": CONVENTION_SPELLING,
                    "pitches": d["pitches"],
                    "pitches_midi": [p.midi for p in rec.pitches],
                    "pitch_status": CONVENTION_SPELLING,
                    "reattacks": d["reattacks"],
                    "held": d["held"],
                    "event_ids": list(rec.event_ids),
                    "reattack_ids": sorted(
                        eid for eid in rec.event_ids if onset_by_id.get(eid) == rec.onset
                    ),
                    "held_ids": sorted(
                        eid for eid in rec.event_ids if onset_by_id.get(eid) != rec.onset
                    ),
                }
            )
        return {
            "name": self.name,
            "path": self.path,
            "blob_sha": self.blob_sha,
            "blob_sha_expected": self.blob_sha_expected,
            "sha_verified": self.sha_verified,
            "ppq": self.ppq,
            "division": {"type": "PPQ", "ticks_per_quarter": self.ppq},
            "spelling": self.convention.as_dict(),
            "pitches_status": CONVENTION_SPELLING,
            "attacks": self.attacks,
            "slices_at_attacks": self.attack_slices,
            "slices_at_boundaries": self.boundary_slices,
            "slices_distinct": self.distinct_boundary_onsets,
            "offset_only_slices": self.offset_only_slices,
            "reconciliation": {
                "slices_at_attacks": self.attack_slices,
                "slices_at_boundaries": self.boundary_slices,
                "offset_only": self.offset_only_slices,
                "note": (
                    "build_slices = tranches aux attaques ; les tranches aux "
                    "frontières ajoutent les offsets ou l'ensemble actif change "
                    "(comptage audite H07)"
                    if self.offset_only_slices
                    else "aucun offset créant une tranche distincte"
                ),
            },
            "notes": list(self.notes),
            "slices": slices,
        }


def inventory_witness(
    name: str, path: str, data: bytes, blob_sha: str
) -> WitnessInventory:
    """Construit l'inventaire d'un témoin depuis ses octets (fonction pure).

    ``build_slices`` est applique aux ``NoteEvent`` (positions en fractions
    de noire déclarée : ticks / PPQ) pour les tranches aux attaques ;
    les tranches aux frontières completent aux offsets. Aucune lecture
    de fichier, aucune ecriture.
    """
    ppq, raw_notes = decode_notes(data)
    convention = SpellingConvention()
    events = notes_to_events(raw_notes, ppq)
    note_dicts = []
    for n in raw_notes:
        pitch = conventional_pitch(n.midi)
        duration_ticks = n.duration_ticks
        note_dicts.append(
            {
                "midi": n.midi,
                "conventional_pitch": pitch.full_name,
                "pitch_status": CONVENTION_SPELLING,
                "track": n.track,
                "channel": n.channel,
                "onset_tick": n.onset_tick,
                "offset_tick": n.offset_tick,
                "duration_ticks": duration_ticks,
                "onset_fraction": str(Fraction(n.onset_tick, ppq)),
                "grid_fraction": str(Fraction(n.onset_tick, ppq)),
                "event_id": _event_id(n),
                "velocity": n.velocity,
            }
        )
    expected_sha = EXPECTED_BLOB_SHA.get(path, blob_sha)
    attack_records = build_slices(events, beat=1)
    boundary_records = slices_at_boundaries(events, ppq)
    return WitnessInventory(
        name=name,
        path=path,
        blob_sha=blob_sha,
        blob_sha_expected=expected_sha,
        ppq=ppq,
        convention=convention,
        attacks=len(raw_notes),
        attack_slices=len(attack_records),
        boundary_slices=len(boundary_records),
        offset_only_slices=len(boundary_records) - len(attack_records),
        notes=tuple(note_dicts),
        slices=boundary_records,
        attack_records=attack_records,
        events=events,
    )


def _git_blob(path: str) -> tuple[bytes, str]:
    """Octets + empreinte blob Git d'un témoin (lecture seule)."""
    data = subprocess.check_output(
        ["git", "show", f"origin/main:{path}"], stderr=subprocess.DEVNULL
    )
    listing = subprocess.check_output(
        ["git", "ls-tree", "origin/main", "--", path], stderr=subprocess.DEVNULL
    ).decode()
    parts = listing.split()
    sha = parts[2] if len(parts) >= 3 else ""
    computed = hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()
    if sha and computed != sha:
        raise MidiWitnessError(f"empreinte incohérente pour {path}: {computed} != {sha}")
    expected = EXPECTED_BLOB_SHA.get(path)
    if expected is not None and computed != expected:
        raise MidiWitnessError(
            f"empreinte blob inattendue pour {path}: {computed} != {expected}"
        )
    return data, computed


def _build_report() -> dict:
    witnesses = []
    for name, path in WITNESS_PATHS:
        data, sha = _git_blob(path)
        witnesses.append(inventory_witness(name, path, data, sha))
    total_attacks = sum(w.attacks for w in witnesses)
    total_boundary = sum(w.boundary_slices for w in witnesses)
    total_attack_slices = sum(w.attack_slices for w in witnesses)
    total_offset = sum(w.offset_only_slices for w in witnesses)
    return {
        "schema": "anamu.sixfour.witness_midi/1",
        "convention": SpellingConvention().as_dict(),
        "pitches_status": CONVENTION_SPELLING,
        "note": (
            "hauteurs MIDI nues : graphie conventionnelle explicite, "
            "jamais un fait de source ; aucune graphie attribuée aux "
            "témoins sans partition vérifiée (Rameau 3, 12, 35)"
        ),
        "slice_definition": (
            "tranches aux frontières onset+offset (ensemble actif non vide) : "
            "comptage audité H07 (273) ; tranches aux attaques = build_slices "
            "(253, sous-ensemble) ; écart = offsets où l'ensemble actif change "
            "(Rameau 3 : +12, Rameau 35 : +8)"
        ),
        "totals": {
            "attacks": total_attacks,
            "slices_at_attacks": total_attack_slices,
            "slices_at_boundaries": total_boundary,
            "offset_only_slices": total_offset,
        },
        "sha_verified_all": all(w.sha_verified for w in witnesses),
        "audited_counts": {
            "CM-211": {"attacks": 108, "slices": 27},
            "MTE-1221": {"attacks": 64, "slices": 16},
            "Rameau-12": {"attacks": 120, "slices": 39},
            "Rameau-3": {"attacks": 196, "slices": 124},
            "Rameau-35": {"attacks": 360, "slices": 67},
            "total": {"attacks": 848, "slices": 273},
        },
        "witnesses": [w.as_dict() for w in witnesses],
    }


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée borné : ``python -m anamu.sixfour.witness_midi``."""
    parser = argparse.ArgumentParser(
        description="Inventaire MIDI des témoins H07 (lecture seule via git show)"
    )
    parser.add_argument(
        "--json", action="store_true", help="inventaire JSON (défaut : résumé)"
    )
    args = parser.parse_args(argv)
    import json

    report = _build_report()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("# H07 — inventaire des témoins MIDI réels")
        print(f"graphie des hauteurs MIDI nues : {CONVENTION_SPELLING} (convention explicite)")
        for w in report["witnesses"]:
            print(
                f"- {w['name']} : {w['attacks']} attaques, "
                f"{w['slices_at_boundaries']} tranches (frontières), "
                f"{w['slices_at_attacks']} aux attaques, PPQ {w['ppq']}, blob {w['blob_sha'][:12]}..."
            )
        t = report["totals"]
        print(
            f"Total : {t['attacks']} attaques, {t['slices_at_boundaries']} tranches "
            f"distinctes ({t['slices_at_attacks']} aux attaques)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
