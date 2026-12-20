"""Classification cadentielle / de passage / de pédale / arpégiante — H07.d.

Les quatre fonctions classiques de la figure exacte 6/4 sont **observées** à
partir des faits de tranche et de basse, jamais imposées :

- **cadentielle** : la basse est préservée jusqu'à la tranche d'arrivée et
  celle-ci est l'accord fondamental sur cette basse, avec résolution locale
  4→3 / 6→5 (simultanée ou décalée : l'arrivée est alors la tranche où la
  dernière voix atteint sa cible) ; un retour de pédale observé bloque la
  lecture cadentielle et est conservé à part ;
- **de passage** : la basse de la figure passe d'un pas écrit entre les basses
  précédente et suivante, même direction, entre deux collections extérieures
  identiques et distinctes de la figure ;
- **de pédale** : la basse enregistrée est constante avec les deux voisines,
  dont au moins une à collection distincte de la figure (une voisine à même
  collection et même basse n'est que la continuation littérale de la figure) ;
- **arpégiante** : une voisine au moins partage la même triade exacte avec
  la basse déplacée sur un membre de la triade (lecture unilatérale, comme
  la géométrie historique).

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


def _arrival_slice(
    nxt: SliceRecord | Slice | None,
    following: Sequence[SliceRecord],
    resolution,
) -> SliceRecord | Slice | None:
    """Tranche d'arrivée de la résolution locale, pour le fait « fondamentale ».

    Quand la résolution est décalée, ``nxt`` n'est que la première tranche
    intermédiaire : la collection fondamentale visée est celle de la tranche
    où la dernière voix atteint sa cible (``resolution``), pas celle de
    ``nxt``. Sans résolution complète, l'arrivée reste ``nxt``.
    """
    seq: tuple[SliceRecord, ...] = ()
    if isinstance(nxt, SliceRecord):
        seq = (nxt,) + tuple(following)
    elif following:
        seq = tuple(following)
    if resolution is None or not resolution.fully_resolved or not seq:
        return nxt
    at = max(
        (t for t in (resolution.fourth_resolved_at, resolution.sixth_resolved_at) if t is not None),
        default=None,
    )
    if at is None:
        return nxt
    for rec in seq:
        if rec.onset == at:
            return rec
    return nxt


def _same_pcs(a: SliceRecord | Slice, b: SliceRecord | Slice) -> bool:
    return _slice_of(a).pcs == _slice_of(b).pcs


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
    arrival = _arrival_slice(nxt, following, resolution)

    # --- lecture cadentielle ---
    ev_cad: list[str] = []
    ce_cad: list[str] = []
    if resolution is not None and resolution.fully_resolved:
        ev_cad.append("résolution locale 4→3 et 6→5 observée")
        if resolution.kind.value == "décalée":
            ev_cad.append("résolution décalée observée (dates d'atteinte distinctes)")
    elif resolution is not None:
        ce_cad.append("résolution locale incomplète ou absente")
    if arrival is not None and _same_registered_bass(fig, arrival):
        ev_cad.append("basse enregistrée préservée vers la tranche d'arrivée")
    elif arrival is not None:
        ce_cad.append("basse non préservée")
    else:
        ce_cad.append("aucune tranche suivante fournie")
    if arrival is not None and _is_root_position_on_bass(_slice_of(arrival), bass.midi):
        ev_cad.append("accord fondamental sur la basse à la tranche d'arrivée")
    elif arrival is not None:
        ce_cad.append("tranche d'arrivée non fondamentale sur la basse")
    if pedal_return:
        ce_cad.append("retour de pédale observé : lecture cadentielle concurrente, non retenue seule")
    readings.append(KindEvidence(FigureKind.CADENTIAL, tuple(ev_cad), tuple(ce_cad)))

    # --- lecture de passage ---
    # La basse passe par pas conjoints de part et d'autre, entre deux
    # collections extérieures identiques et distinctes de la figure : une
    # simple marche de basse entre collections distinctes (par ex.
    # F#→E→D sous trois collections différentes) ne suffit pas — la figure
    # doit être ce que le pas traverse, non un membre d'une descente.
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
            if _same_pcs(prev, nxt) and not _same_pcs(prev, fig):
                ev_pas.append(
                    "collections extérieures identiques, distinctes de la figure : "
                    "la figure est traversée par le pas"
                )
            else:
                ce_pas.append(
                    "collections extérieures non identiques entre elles ou "
                    "indistinctes de la figure : pas de passage établi"
                )
        else:
            ce_pas.append("basse non conjointe en même direction de part et d'autre")
            if _same_registered_bass(prev, fig) or _same_registered_bass(fig, nxt):
                ce_pas.append("basse constante avec une voisine : non-passante")
    readings.append(KindEvidence(FigureKind.PASSING, tuple(ev_pas), tuple(ce_pas)))

    # --- lecture de pédale ---
    # Géométrie historique stricte : basse constante des deux côtés entre
    # deux collections extérieures identiques et distinctes de la figure
    # (b0 == bass == b1 et before == after != p). Une voisine à la même
    # collection et à la même basse est la continuation littérale de la
    # même figure (réattaque/tenue intra-groupe) : elle ne fonde aucune
    # pédale — les tranches de continuation d'un groupe restent sans
    # lecture de pédale, seule la tranche entourée de part et d'autre
    # d'une même collection distincte la porte. Une voisine à la même
    # collection mais à basse déplacée signale un arpège concurrent.
    ev_ped: list[str] = []
    ce_ped: list[str] = []
    if prev is None or nxt is None:
        ce_ped.append("voisins incomplets pour une pédale bilatérale")
    else:
        both_constant = _same_registered_bass(fig, prev) and _same_registered_bass(fig, nxt)
        outer_same = _same_pcs(prev, nxt) and not _same_pcs(prev, fig)
        arpeggiating_neighbor = any(
            _slice_of(s).pcs == fig_verdict_pcs and _slice_of(s).bass_pitch.midi != bass.midi
            for s in (prev, nxt)
        )
        if both_constant and outer_same and not arpeggiating_neighbor:
            ev_ped.append(
                "basse enregistrée constante des deux côtés entre deux "
                "collections extérieures identiques et distinctes de la figure"
            )
        elif arpeggiating_neighbor:
            ce_ped.append("voisine à la même collection mais basse déplacée : possible arpège, pas pédale seule")
        elif both_constant and _same_pcs(prev, fig) and _same_pcs(nxt, fig):
            ce_ped.append(
                "voisines toutes à la même collection et à la même basse : "
                "continuation littérale de la figure, pédale non établie"
            )
        elif both_constant and not outer_same:
            ce_ped.append(
                "collections extérieures distinctes entre elles ou "
                "indistinctes de la figure : pédale bilatérale non établie"
            )
        else:
            ce_ped.append("basse non constante avec les tranches voisines")
    if prev is not None and _same_registered_bass(prev, fig) and not _same_pcs(prev, fig):
        ev_ped.append("la figure s'élève au-dessus d'un appui grave déjà tenu")
    readings.append(KindEvidence(FigureKind.PEDAL, tuple(ev_ped), tuple(ce_ped)))

    # --- lecture arpégiante ---
    # La géométrie historique est unilatérale : une seule voisine à la même
    # collection exacte mais à basse déplacée sur un membre de la triade
    # suffit (l'autre voisine peut porter la résolution ou une autre
    # collection). Exiger les deux côtés effacerait le cas Rameau-35
    # (13632 sol3 → 13824 ré4, même collection, puis résolution à 14208).
    # En revanche, une voisine à la même collection et à la même basse
    # (continuation littérale à grave constant) ne fonde aucun arpège : la
    # basse n'a pas arpégé, elle a seulement tenu ou réattaqué.
    # Une voisine fondamentale (basse = racine de la collection commune)
    # n'atteste un arpège que si les lignes graves correspondantes se
    # déplacent réellement de la voisine vers la figure (identités
    # d'événements par voix conservées dans les tranches) : c'est le fait
    # documenté de Rameau-35 (deux lignes sol3→ré4, +7). Sans ce trajet
    # attesté, une voisine fondamentale n'est que la position de départ
    # usuelle d'une cadentielle ou d'une pédale (parcours historique).
    ev_arp: list[str] = []
    ce_arp: list[str] = []
    if prev is None and nxt is None:
        ce_arp.append("voisins incomplets pour un arpège de basse")
    else:
        from .figures import triad_readings as _triad_readings

        roots = {r.root_pc for r in _triad_readings(fig_verdict_pcs)}

        def _voice_of(event_id: str) -> str:
            # L'identité MIDI est « t<piste>:c<canal>:m<hauteur>@<attaque> » :
            # la ligne (piste/canal) est le préfixe avant « :m », jamais la
            # hauteur — sinon deux attaques de la même ligne à des hauteurs
            # différentes ne se correspondent jamais.
            head = event_id.split("@", 1)[0]
            return head.rsplit(":m", 1)[0] if ":m" in head else head

        def _corresponding_bass_shift(side) -> int:
            """Déplacement commun des lignes graves entre voisine et figure.

            Retourne le déplacement signé (demi-tons) si au moins une ligne
            (préfixe d'identité d'événement) porte la basse de la voisine
            puis celle de la figure avec le même déplacement non nul ;
            ``0`` sinon. Aucune ligne inventée : seules les identités
            fournies dans les tranches sont lues.
            """
            if not isinstance(side, SliceRecord) or not isinstance(fig, SliceRecord):
                return 0
            fig_by_voice: dict[str, list[Pitch]] = {}
            for eid, p in zip(fig.event_ids, fig.pitches):
                fig_by_voice.setdefault(_voice_of(eid), []).append(p)
            side_by_voice: dict[str, list[Pitch]] = {}
            for eid, p in zip(side.event_ids, side.pitches):
                side_by_voice.setdefault(_voice_of(eid), []).append(p)
            shifts: set[int] = set()
            for voice, side_pitches in side_by_voice.items():
                if _slice_of(side).bass_pitch not in side_pitches:
                    continue
                for fp in fig_by_voice.get(voice, []):
                    if fp == bass:
                        shifts.add(fp.midi - _slice_of(side).bass_pitch.midi)
            nonzero = {s for s in shifts if s != 0}
            return nonzero.pop() if len(nonzero) == 1 else 0

        sides: list[str] = []
        fundamental_sides: list[str] = []
        for label, side in (("précédente", prev), ("suivante", nxt)):
            if side is None:
                continue
            if _slice_of(side).pcs == fig_verdict_pcs and not _same_registered_bass(fig, side):
                if _slice_of(side).bass_pitch.pc in fig_verdict_pcs:
                    if _slice_of(side).bass_pitch.pc in roots:
                        fundamental_sides.append(label)
                    else:
                        sides.append(label)
        # Une voisine fondamentale ne fonde l'arpège que par trajet attesté.
        for label in list(fundamental_sides):
            side = prev if label == "précédente" else nxt
            shift = _corresponding_bass_shift(side)
            if shift != 0:
                sides.append(label)
                ev_arp.append(
                    f"trajet de basse attesté par lignes correspondantes "
                    f"({label}, déplacement {shift:+d} demi-tons) vers la figure"
                )
        bass_moves = any(not _same_registered_bass(fig, s) for s in (prev, nxt) if s is not None)
        if sides:
            ev_arp.append(
                "même triade exacte d'un côté (" + ", ".join(sides) + ") ; "
                "basse déplacée sur un membre de la triade"
            )
            moved = [s for s in (prev, nxt) if s is not None and not _same_registered_bass(fig, s)]
            if moved and all(
                _slice_of(s).bass_pitch.pc in fig_verdict_pcs for s in moved
            ):
                ev_arp.append("basse déplacée vers un membre de la triade")
        else:
            present = [s for s in (prev, nxt) if s is not None]
            if not any(_slice_of(s).pcs == fig_verdict_pcs for s in present):
                ce_arp.append("collections voisines distinctes de la triade de la figure")
            elif not bass_moves:
                ce_arp.append("basse non déplacée entre les tranches")
            elif fundamental_sides:
                ce_arp.append(
                    "voisine fondamentale à la même collection sans trajet "
                    "de lignes graves attesté : départ usuel, pas arpège"
                )
            else:
                ce_arp.append("voisine à la même collection sans basse sur un membre de la triade")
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
