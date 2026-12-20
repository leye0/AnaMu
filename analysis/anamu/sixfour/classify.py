"""Classification cadentielle / de passage / de pédale / arpégiante — H07.d.

Les quatre fonctions classiques de la figure exacte 6/4 sont **observées** à
partir des faits de tranche et de basse, jamais imposées :

- **cadentielle** : la basse est préservée et la tranche suivante est l'accord
  fondamental sur cette basse, avec résolution locale 4→3 / 6→5 ; un retour de
  pédale observé bloque la lecture cadentielle et est conservé à part ;
- **de passage** : la basse de la figure passe d'un pas écrit entre les basses
  précédente et suivante, même direction ;
- **de pédale** : la basse enregistrée est constante sur la figure et sa ou ses
  voisines, les voix supérieures portant la figure ;
- **arpégiante** : les tranches voisines partagent la même triade exacte et la
  basse arpège les membres.

Plusieurs règles peuvent entrer en compétition : les lectures sont toutes
conservées ; ``primary`` n'est posé que pour une lecture unique, sinon
``UNDETERMINED`` avec les alternatives et les contre-cas.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from .events import SliceRecord
from .figures import Slice
from .pitch import simple_number, written_interval
from .resolution import Mode, resolve_local

__all__ = [
    "FigureKind",
    "FigureReading",
    "KindEvidence",
    "classify_six_four",
]


class FigureKind(Enum):
    CADENTIAL = "cadentielle"
    PASSING = "de passage"
    PEDAL = "de pédale"
    ARPEGGIATED = "arpégiante"
    UNDETERMINED = "indéterminée"


@dataclass(frozen=True, slots=True)
class KindEvidence:
    """Une lecture candidate et ses faits."""

    kind: FigureKind
    evidence: tuple[str, ...]
    counterevidence: tuple[str, ...]

    @property
    def supported(self) -> bool:
        return bool(self.evidence) and not self.counterevidence

    def as_dict(self) -> dict:
        return {
            "kind": self.kind.value,
            "supported": self.supported,
            "evidence": list(self.evidence),
            "counterevidence": list(self.counterevidence),
        }


@dataclass(frozen=True, slots=True)
class FigureReading:
    """Lecture de fonction d'une figure exacte 6/4, alternatives conservées."""

    primary: FigureKind
    readings: tuple[KindEvidence, ...]
    bass_name: str
    grid: str
    notes: tuple[str, ...]

    @property
    def alternatives(self) -> tuple[FigureKind, ...]:
        return tuple(r.kind for r in self.readings if r.supported and r.kind is not self.primary)

    @property
    def ambiguous(self) -> bool:
        return self.primary is FigureKind.UNDETERMINED and len(
            [r for r in self.readings if r.supported]
        ) > 1

    def as_dict(self) -> dict:
        return {
            "primary": self.primary.value,
            "alternatives": [k.value for k in self.alternatives],
            "ambiguous": self.ambiguous,
            "bass": self.bass_name,
            "grid": self.grid,
            "readings": [r.as_dict() for r in self.readings],
            "notes": list(self.notes),
        }


def _slice_of(rec: SliceRecord | Slice) -> Slice:
    return rec.slice if isinstance(rec, SliceRecord) else rec


def _same_registered_bass(a: SliceRecord | Slice, b: SliceRecord | Slice) -> bool:
    return _slice_of(a).bass_pitch.midi == _slice_of(b).bass_pitch.midi


def _bass_step_between(lower: SliceRecord | Slice, upper: SliceRecord | Slice) -> int | None:
    a = _slice_of(lower).bass_pitch
    b = _slice_of(upper).bass_pitch
    wi = written_interval(a, b)
    if simple_number(wi.number) != 2:
        return None
    if b.midi > a.midi:
        return 1
    if b.midi < a.midi:
        return -1
    return 0


def _is_root_position_on_bass(sl: Slice, bass_midi: int) -> bool:
    from .figures import triad_readings

    bass = sl.bass_pitch
    if bass.midi != bass_midi:
        return False
    return any(r.root_pc == bass.pc and r.fifth_pc != bass.pc for r in triad_readings(sl.pcs)) or any(
        r.root_pc == bass.pc for r in triad_readings(sl.pcs)
    )


def classify_six_four(
    prev: SliceRecord | Slice | None,
    fig: SliceRecord,
    nxt: SliceRecord | Slice | None,
    following: Sequence[SliceRecord] = (),
    previous: Sequence[SliceRecord] = (),
    mode: Mode = Mode.MAJOR,
) -> FigureReading:
    """Observe la fonction d'une figure exacte 6/4 sans jamais forcer un verdict.

    ``following`` (tranches après ``nxt``) et ``previous`` (tranches avant
    ``prev``) affinent la résolution décalée et le retour de pédale.
    """
    fig_slice = fig.slice
    fig_verdict_pcs = fig_slice.pcs
    bass = fig_slice.bass_pitch
    notes: list[str] = []
    readings: list[KindEvidence] = []

    resolution = None
    try:
        seq = tuple(r for r in ((nxt,) if isinstance(nxt, SliceRecord) else ()) + tuple(following) if r is not None)
        if isinstance(nxt, SliceRecord) or following:
            resolution = resolve_local(fig, seq, mode=mode, previous=previous)
    except ValueError:
        resolution = None

    pedal_return = bool(resolution and resolution.competing)

    # --- lecture cadentielle ---
    ev_cad: list[str] = []
    ce_cad: list[str] = []
    if resolution is not None and resolution.fully_resolved:
        ev_cad.append("résolution locale 4→3 et 6→5 observée")
    elif resolution is not None:
        ce_cad.append("résolution locale incomplète ou absente")
    if nxt is not None and _same_registered_bass(fig, nxt):
        ev_cad.append("basse enregistrée préservée vers la tranche suivante")
    elif nxt is not None:
        ce_cad.append("basse non préservée")
    else:
        ce_cad.append("aucune tranche suivante fournie")
    if nxt is not None and _is_root_position_on_bass(_slice_of(nxt), bass.midi):
        ev_cad.append("accord fondamental sur la basse à la tranche suivante")
    elif nxt is not None:
        ce_cad.append("tranche suivante non fondamentale sur la basse")
    if pedal_return:
        ce_cad.append("retour de pédale observé : lecture cadentielle concurrente, non retenue seule")
    readings.append(KindEvidence(FigureKind.CADENTIAL, tuple(ev_cad), tuple(ce_cad)))

    # --- lecture de passage ---
    ev_pas: list[str] = []
    ce_pas: list[str] = []
    if prev is None or nxt is None:
        ce_pas.append("voisins incomplets pour un passage de basse")
    else:
        step_before = _bass_step_between(prev, fig)
        step_after = _bass_step_between(fig, nxt)
        if step_before is not None and step_after is not None and step_before == step_after:
            direction = "ascendante" if step_before > 0 else "descendante"
            ev_pas.append(f"basse en pas écrits conjoints ({direction}) à travers la figure")
        else:
            ce_pas.append("basse non conjointe en même direction de part et d'autre")
            if _same_registered_bass(prev, fig) or _same_registered_bass(fig, nxt):
                ce_pas.append("basse constante avec une voisine : non-passante")
    readings.append(KindEvidence(FigureKind.PASSING, tuple(ev_pas), tuple(ce_pas)))

    # --- lecture de pédale ---
    ev_ped: list[str] = []
    ce_ped: list[str] = []
    neighbors = [s for s in (prev, nxt) if s is not None]
    constant = neighbors and all(_same_registered_bass(fig, s) for s in neighbors)
    if constant:
        ev_ped.append("basse enregistrée constante avec les tranches voisines")
        if any(_slice_of(s).pcs == fig_verdict_pcs for s in neighbors):
            ce_ped.append("voisine à la même collection : possible arpège, pas pédale seule")
    else:
        ce_ped.append("basse non constante avec les tranches voisines")
    if prev is not None and _same_registered_bass(prev, fig):
        ev_ped.append("la figure s'élève au-dessus d'un appui grave déjà tenu")
    readings.append(KindEvidence(FigureKind.PEDAL, tuple(ev_ped), tuple(ce_ped)))

    # --- lecture arpégiante ---
    ev_arp: list[str] = []
    ce_arp: list[str] = []
    if prev is None or nxt is None:
        ce_arp.append("voisins incomplets pour un arpège de basse")
    else:
        same_collection = (
            _slice_of(prev).pcs == fig_verdict_pcs == _slice_of(nxt).pcs
        )
        bass_moves = not (
            _same_registered_bass(prev, fig) or _same_registered_bass(fig, nxt)
        )
        if same_collection and bass_moves:
            ev_arp.append("même triade exacte de part et d'autre ; basse en membres de la triade")
            if all(
                _slice_of(s).bass_pitch.pc in fig_verdict_pcs for s in (prev, fig, nxt)
            ):
                ev_arp.append("basses successives sur les membres de la triade")
        else:
            if not same_collection:
                ce_arp.append("collections voisines distinctes de la triade de la figure")
            if not bass_moves:
                ce_arp.append("basse non déplacée entre les tranches")
    readings.append(KindEvidence(FigureKind.ARPEGGIATED, tuple(ev_arp), tuple(ce_arp)))

    supported = [r for r in readings if r.supported]
    if len(supported) == 1:
        primary = supported[0].kind
        notes.append("lecture unique supportée par les faits observés")
    elif len(supported) == 0:
        primary = FigureKind.UNDETERMINED
        notes.append("aucune fonction supportée : figure conservée sans fonction imposée")
    else:
        primary = FigureKind.UNDETERMINED
        notes.append(
            "plusieurs lectures supportées (" + ", ".join(k.value for k in (r.kind for r in supported)) + ") : concurrence conservée"
        )
    if pedal_return:
        notes.append("retour de pédale : lecture concurrente de la résolution conservée")
    grid = str(fig.grid) if isinstance(fig, SliceRecord) else "—"
    return FigureReading(
        primary=primary,
        readings=tuple(readings),
        bass_name=bass.full_name,
        grid=grid,
        notes=tuple(notes),
    )
