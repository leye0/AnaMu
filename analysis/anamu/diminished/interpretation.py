"""Interprétation de la septième diminuée : note commune et fonctions — chantier 10.

Sens analyse : étant donné une diminuée et son contexte, quels rôles sont
**soutenus par les tons observés** ? Sens composition : étant donné une cible,
quelle lecture et quelle fonction proposer ?

Rôles mesurés (jamais imposés) :

- `leading_tone` : la fondamentale de la lecture vise sa tonique (fond.+1) ;
- `passing` : la diminuée relie deux accords **différents** par demi-tons ;
- `neighbor` : elle relie un accord à lui-même (retour), tons communs ≥ 2 ;
- `common_tone` : au moins un ton est tenu avec chaque voisin ;
- `reinterpreted` : une autre lecture de la même collection est active ;
- `undetermined` : le contexte observé ne tranche pas.

Ambiguïté adjacente (`compare_contextual_candidates`) : un ensemble type
Ger+6 (enharmonie V7 documentée dans `harmony.chords`) et une vraie septième
diminuée sont **distincts en classes de hauteur** ; les candidats concurrents
sont listés avec leurs lignes réelles observées et leur soutien, sans
suppression ni choix silencieux.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.diminished.core import (
    DiminishedReading,
    is_diminished7,
    readings_from_keys,
)
from anamu.diminished.core import readings as collection_readings
from anamu.diminished.spellings import DiminishedSpelling, spell_reading
from anamu.harmony.aug6 import enharmonic_reading
from anamu.harmony.chords import (
    AUG6_LABELS,
    Quality,
    recognize,
)
from anamu.harmony.pitch import Key
from anamu.harmony.pitch import pc as _hpc


def _pcs(values: Iterable[int]) -> frozenset[int]:
    return frozenset(int(v) % 12 for v in values)


class Role(str, Enum):
    LEADING_TONE = "leading_tone"
    PASSING = "passing"
    NEIGHBOR = "neighbor"
    COMMON_TONE = "common_tone"
    REINTERPRETED = "reinterpreted"
    UNDETERMINED = "undetermined"


@dataclass(frozen=True, slots=True)
class CommonToneReport:
    """Tons communs entre la diminuée et une autre sonorité."""

    shared: frozenset[int]
    only_dim: frozenset[int]
    only_other: frozenset[int]

    @property
    def count(self) -> int:
        return len(self.shared)

    def to_dict(self) -> dict[str, object]:
        return {
            "shared": sorted(self.shared),
            "only_dim": sorted(self.only_dim),
            "only_other": sorted(self.only_other),
            "count": self.count,
        }


def common_tone_report(dim_pcs: Iterable[int], other_pcs: Iterable[int]) -> CommonToneReport:
    dim = _pcs(dim_pcs)
    other = _pcs(other_pcs)
    return CommonToneReport(shared=dim & other, only_dim=dim - other, only_other=other - dim)


@dataclass(frozen=True, slots=True)
class TargetReading:
    """Une lecture de la diminuée et la cible tonale qu'elle vise."""

    reading: DiminishedReading
    spelling: DiminishedSpelling
    target_tonic_pc: int
    target_quality: str  # "major" | "minor"
    roman: str

    def to_dict(self) -> dict[str, object]:
        return {
            "reading": self.reading.to_dict(),
            "spelling": self.spelling.to_dict(),
            "target_tonic_pc": self.target_tonic_pc,
            "target_quality": self.target_quality,
            "roman": self.roman,
        }


def leading_tone_targets(
    pcs: Iterable[int], *, quality: str = "both"
) -> tuple[TargetReading, ...]:
    """Les cibles des quatre lectures : chaque fondamentale vise fond.+1.

    `quality` filtre `major` / `minor` / `both` (la cible mineure emploie la
    sensible du mineur harmonique). Toutes les lectures sont exposées.
    """
    if quality not in ("major", "minor", "both"):
        raise ValueError(f"qualité inconnue : {quality!r}")
    observed = _pcs(pcs)
    if not is_diminished7(observed):
        return ()
    qualities: tuple[str, ...] = ("major", "minor") if quality == "both" else (quality,)
    targets: list[TargetReading] = []
    for reading in collection_readings(observed):
        spelling = spell_reading(reading)
        tonic = (reading.root_pc + 1) % 12
        for target_quality in qualities:
            targets.append(
                TargetReading(
                    reading=reading,
                    spelling=spelling,
                    target_tonic_pc=tonic,
                    target_quality=target_quality,
                    roman=f"vii°7{'/i' if target_quality == 'minor' else ''}@{tonic}",
                )
            )
    return tuple(targets)


@dataclass(frozen=True, slots=True)
class ReinterpretationRoute:
    """Passage d'une lecture à une autre de la même collection."""

    from_root_pc: int
    to_root_pc: int
    from_spelling: DiminishedSpelling
    to_spelling: DiminishedSpelling
    respelled_notes: tuple[tuple[str, str], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "from": self.from_spelling.name(),
            "to": self.to_spelling.name(),
            "from_root_pc": self.from_root_pc,
            "to_root_pc": self.to_root_pc,
            "respelled": [list(pair) for pair in self.respelled_notes],
        }


def reinterpretation_routes(pcs: Iterable[int]) -> tuple[ReinterpretationRoute, ...]:
    """Toutes les réinterprétations enharmoniques entre lectures d'une collection."""
    spellings = tuple(spell_reading(r) for r in collection_readings(pcs)) if is_diminished7(
        _pcs(pcs)
    ) else ()
    routes: list[ReinterpretationRoute] = []
    for source in spellings:
        for target in spellings:
            if source.root_pc == target.root_pc:
                continue
            respelled = tuple(
                (before.name(), after.name())
                for before, after in zip(source.notes, target.notes, strict=True)
                if before.name() != after.name()
            )
            routes.append(
                ReinterpretationRoute(
                    from_root_pc=source.root_pc,
                    to_root_pc=target.root_pc,
                    from_spelling=source,
                    to_spelling=target,
                    respelled_notes=respelled,
                )
            )
    return tuple(routes)


@dataclass(frozen=True, slots=True)
class PassageAnalysis:
    """Fonction de passage d'une diminuée entre deux accords observés."""

    role: Role
    common_prev: CommonToneReport
    common_next: CommonToneReport
    prev_equals_next: bool
    notes: tuple[str, ...]
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role.value,
            "common_prev": self.common_prev.to_dict(),
            "common_next": self.common_next.to_dict(),
            "prev_equals_next": self.prev_equals_next,
            "notes": list(self.notes),
            "detail": self.detail,
        }


def passage_function(
    prev_pcs: Iterable[int], dim_pcs: Iterable[int], next_pcs: Iterable[int]
) -> PassageAnalysis:
    """Fonction de passage soutenue par les tons observés (jamais supposée)."""
    if not is_diminished7(_pcs(dim_pcs)):
        raise ValueError("l'accord central n'est pas une septième diminuée complète")
    prev = _pcs(prev_pcs)
    nxt = _pcs(next_pcs)
    report_prev = common_tone_report(dim_pcs, prev)
    report_next = common_tone_report(dim_pcs, nxt)
    same = prev == nxt
    shared_min = min(report_prev.count, report_next.count)
    if same and shared_min >= 2:
        role = Role.NEIGHBOR
        detail = "retour à l'accord précédent : diminuée de voisinage, tons communs tenus"
    elif same and shared_min >= 1:
        role = Role.COMMON_TONE
        detail = "retour à l'accord précédent avec au moins un ton tenu"
    elif not same and shared_min >= 1 and (
        len(prev & nxt) >= 1 or report_prev.count + report_next.count >= 2
    ):
        role = Role.COMMON_TONE
        detail = "relié aux deux voisins par des tons communs"
    elif not same:
        role = Role.PASSING
        detail = "relie deux accords différents : fonction de passage"
    else:
        role = Role.UNDETERMINED
        detail = "tons observés insuffisants pour trancher"
    return PassageAnalysis(
        role=role,
        common_prev=report_prev,
        common_next=report_next,
        prev_equals_next=same,
        notes=tuple(sorted(n % 12 for n in _pcs(dim_pcs))),
        detail=detail,
    )


def reinterpretation_targets(
    pcs: Iterable[int], *, toward_tonic_pc: int | None = None
) -> tuple[TargetReading, ...]:
    """Lectures dont la cible coïncide avec `toward_tonic_pc` (composition)."""
    targets = leading_tone_targets(pcs, quality="both")
    if toward_tonic_pc is None:
        return targets
    wanted = int(toward_tonic_pc) % 12
    return tuple(t for t in targets if t.target_tonic_pc == wanted)


# --------------------------------------------------------------------------- #
# Ambiguïté Ger+6 / V7 enharmonique face aux lectures diminuées
# --------------------------------------------------------------------------- #


class CandidateKind(str, Enum):
    GER6 = "ger6"
    DOM7_ENHARMONIC = "dom7_enharmonic"
    DIM7 = "dim7"


class SupportStatus(str, Enum):
    SUPPORTED = "supported"
    NOT_SUPPORTED = "not_supported"
    UNESTABLISHED = "unestablished"


def _checked_keys(keys: Iterable[int] | None) -> tuple[int, ...] | None:
    if keys is None:
        return None
    checked = tuple(int(k) for k in keys)
    for key in checked:
        if key < 0 or key > 127:
            raise ValueError(f"touche MIDI hors bornes 0..127: {key}")
    return checked


@dataclass(frozen=True, slots=True)
class VoiceMotionEvidence:
    """Ligne réelle observée : touche d'entrée vers touche de sortie."""

    from_key: int
    to_key: int
    from_pc: int
    to_pc: int
    motion_semitones: int
    role: str | None = None
    note: str | None = None

    @property
    def from_label(self) -> str:
        return f"pc{self.from_pc}"

    @property
    def to_label(self) -> str:
        return f"pc{self.to_pc}"

    def to_dict(self) -> dict[str, object]:
        return {
            "from_key": self.from_key,
            "to_key": self.to_key,
            "from_pc": self.from_pc,
            "to_pc": self.to_pc,
            "from_label": self.from_label,
            "to_label": self.to_label,
            "motion_semitones": self.motion_semitones,
            "role": self.role,
            "note": self.note,
        }


@dataclass(frozen=True, slots=True)
class ContextualCandidate:
    """Lecture concurrente exposée, avec preuves de lignes réelles et pertes."""

    kind: CandidateKind
    quality: Quality
    label: str
    root_pc: int | None
    pcs: tuple[int, ...]
    motions: tuple[VoiceMotionEvidence, ...]
    support: SupportStatus
    losses: tuple[str, ...]
    detail: str
    roman: str | None = None
    target_tonic_pc: int | None = None
    target_label: str | None = None

    @property
    def supported(self) -> bool:
        return self.support is SupportStatus.SUPPORTED

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind.value,
            "quality": self.quality.value,
            "label": self.label,
            "roman": self.roman,
            "root_pc": self.root_pc,
            "pcs": list(self.pcs),
            "target_tonic_pc": self.target_tonic_pc,
            "target_label": self.target_label,
            "support": self.support.value,
            "supported": self.supported,
            "motions": [m.to_dict() for m in self.motions],
            "losses": list(self.losses),
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class ContextualComparison:
    """Candidats contextuels d'un ensemble observé, jamais réduits en silence."""

    candidates: tuple[ContextualCandidate, ...]
    pcs: tuple[int, ...]
    keys: tuple[int, ...] | None
    key: dict[str, str]
    next_pcs: tuple[int, ...] | None
    next_keys: tuple[int, ...] | None
    loss_note: str | None = None

    def of_kind(self, kind: CandidateKind) -> tuple[ContextualCandidate, ...]:
        return tuple(c for c in self.candidates if c.kind is kind)

    def to_dict(self) -> dict[str, object]:
        return {
            "key": dict(self.key),
            "pcs": list(self.pcs),
            "keys": list(self.keys) if self.keys is not None else None,
            "next_pcs": list(self.next_pcs) if self.next_pcs is not None else None,
            "next_keys": list(self.next_keys) if self.next_keys is not None else None,
            "candidates": [c.to_dict() for c in self.candidates],
            "loss_note": self.loss_note,
        }


def _nearest_key(key: int, targets: Iterable[int], *, prefer: int = 0) -> int | None:
    """Touche de `targets` la plus proche de `key` (écart minimal, signe prefer)."""
    checked = _checked_keys(targets)
    if not checked:
        return None
    best: int | None = None
    best_rank: tuple[int, int] | None = None
    for cand in checked:
        signed = cand - key
        if (prefer < 0 and signed < 0) or (prefer > 0 and signed > 0):
            rank = (abs(signed), 0)
        else:
            rank = (abs(signed), 1)
        if best_rank is None or rank < best_rank:
            best_rank = rank
            best = cand
    return best


def _motion_for(
    source_keys: tuple[int, ...],
    target_keys: tuple[int, ...] | None,
    source_pcs: tuple[int, ...],
    target_pcs: tuple[int, ...],
    *,
    role: str,
    note: str | None = None,
) -> VoiceMotionEvidence | None:
    """Meilleure ligne réelle source->cible pour les pcs demandés (keys si fournies)."""
    if target_keys is not None:
        candidates = [k for k in source_keys if k % 12 in source_pcs]
        best_key: int | None = None
        best_to: int | None = None
        best_rank: tuple[int, int, int] | None = None
        # a following *key* is a real line only if it is a neighbouring key;
        # a far jump to the target pc is not a voice-leading line.
        nearest = [t for t in target_keys if t % 12 in target_pcs]
        for k in candidates:
            to = _nearest_key(k, nearest)
            if to is None or abs(to - k) > 6:
                continue
            rank = (abs(to - k), 0 if to >= k else 1, k)
            if best_rank is None or rank < best_rank:
                best_rank, best_key, best_to = rank, k, to
        if best_key is None or best_to is None:
            return None
        return VoiceMotionEvidence(
            from_key=best_key,
            to_key=best_to,
            from_pc=best_key % 12,
            to_pc=best_to % 12,
            motion_semitones=best_to - best_key,
            role=role,
            note=note,
        )
    # pc-level fallback when only the following pc set is given
    for from_pc in source_pcs:
        for to_pc in target_pcs:
            signed = ((to_pc - from_pc + 6) % 12) - 6
            if signed == 6:
                signed = -6
            # synthetic keys in the same octave as the lowest source key
            base = min(source_keys) if source_keys else 60
            from_key = base + ((from_pc - base) % 12)
            to_key = from_key + signed
            return VoiceMotionEvidence(
                from_key=from_key,
                to_key=to_key,
                from_pc=from_pc,
                to_pc=to_pc,
                motion_semitones=signed,
                role=role,
                note=note,
            )
    return None


def _ger6_context(key: Key) -> tuple[tuple[int, ...], dict[int, tuple[str, str]], int, int]:
    """pcs Ger+6, rôles par pc -> (rôle, graphie), pc b6 et pc #4."""
    from anamu.harmony.aug6 import aug6_tones

    tones = aug6_tones(key, Quality.GER6)
    pcs = tuple(sorted(t.pitch_class for t in tones))
    roles = {t.pitch_class: (t.role, t.spelling) for t in tones}
    by_role = {t.role: t for t in tones}
    return pcs, roles, by_role["sixth"].pitch_class, by_role["sharp_four"].pitch_class


def _dom7_target_pc(root_pc: int) -> int:
    return (root_pc + 5) % 12


def compare_contextual_candidates(
    keys_or_pcs: Iterable[int],
    key: Key,
    next_accord: Iterable[int] | None = None,
    *,
    next_keys: Iterable[int] | None = None,
) -> ContextualComparison:
    """Lectures concurrentes contextuelles d'un ensemble observé.

    Prend des touches enregistrées (tâche dépendante) — ou, à défaut, des pcs —
    une `Key` et les touches ou pcs de l'accord suivant (accord suivant passé
    en touches réelles quand il les porte). Si l'accord suivant est donné en
    touches (>11) elles sont conservées comme touches réelles ; sinon ses pcs
    bornent la preuve à un repli pc-level. Retourne des candidats typés
    (type, label, preuves de lignes réelles, support, pertes) en s'appuyant sur
    le vocabulaire `harmony.chords` existant (`Quality.GER6`, `Quality.DIM7`,
    candidats de `recognize`) sans le modifier. Aucun candidat n'est supprimé
    et aucune équivalence Ger+6 <-> diminuée n'est affirmée.
    """
    raw = _checked_keys(keys_or_pcs)
    if not raw:
        raise ValueError("aucune touche/pc à comparer")
    explicit_next_keys = _checked_keys(next_keys)
    positional_next = _checked_keys(next_accord) if next_accord is not None else None

    is_keys = bool(raw and max(raw) > 11)
    source_keys: tuple[int, ...] = raw if is_keys else tuple(60 + (v % 12) for v in raw)
    observed_pcs = _pcs(raw)
    ger_pcs, ger_roles, b6_pc, sharp4_pc = _ger6_context(key)
    ger_label = AUG6_LABELS.get(Quality.GER6, "Ger+6")
    dom_target = _dom7_target_pc(b6_pc)
    dominant_pc = _hpc(key.degree_pc(5))
    candidates: list[ContextualCandidate] = []

    next_keys_tuple: tuple[int, ...] | None = None
    next_pcs_tuple: tuple[int, ...] | None = None
    if explicit_next_keys is not None:
        next_keys_tuple = explicit_next_keys
        next_pcs_tuple = tuple(sorted(_pcs(explicit_next_keys)))
    elif positional_next is not None:
        next_pcs_tuple = tuple(sorted(_pcs(positional_next)))
        if positional_next and max(positional_next) > 11:
            next_keys_tuple = positional_next
    has_next = next_pcs_tuple is not None and len(next_pcs_tuple) > 0
    next_is_real_keys = next_keys_tuple is not None

    recognition_labels: tuple[str, ...] = recognize(observed_pcs, key).candidates

    def _label_for(kind_label: str) -> str | None:
        if kind_label in recognition_labels:
            return kind_label
        return None

    def _motions_for(role_specs: tuple[tuple[tuple[int, ...], tuple[int, ...], str, str | None], ...]) -> tuple[VoiceMotionEvidence, ...]:
        out: list[VoiceMotionEvidence] = []
        for src_pcs, dst_pcs, role, note in role_specs:
            if not has_next:
                continue
            if next_is_real_keys:
                m = _motion_for(source_keys, next_keys_tuple, src_pcs, dst_pcs, role=role, note=note)
                if m is not None:
                    out.append(m)
            else:
                nxt_set = set(next_pcs_tuple or ())
                if not set(dst_pcs) <= nxt_set:
                    continue
                # pc-level: no real following keys observed, keep as pc evidence only
                # but only count as support when the caller gave keys as next_keys;
                # for a pcs-only next accord we still record the pc motion without
                # claiming real-key support (caller decides via next_is_real_keys).
                m = _motion_for(source_keys, None, src_pcs, dst_pcs, role=role, note=note)
                if m is not None:
                    out.append(m)
        return tuple(out)

    def _supported(motions: tuple[VoiceMotionEvidence, ...], required_roles: tuple[str, ...]) -> bool:
        if not has_next or not next_is_real_keys:
            return False
        roles = {m.role for m in motions}
        return all(r in roles for r in required_roles)

    # --- Ger+6 / V7 enharmonique: only when pcs match the Ger/Dom7 set ---
    if frozenset(ger_pcs) == observed_pcs:
        enh = enharmonic_reading(key, Quality.GER6)
        ger_motions = _motions_for(
            (
                ((b6_pc,), (dominant_pc,), "sixth", ger_roles[b6_pc][1] if b6_pc in ger_roles else None),
                ((sharp4_pc,), (dominant_pc,), "sharp_four", ger_roles[sharp4_pc][1] if sharp4_pc in ger_roles else None),
            )
        )
        v7_motions = _motions_for(
            (((b6_pc,), (dom_target,), "root", ger_roles[b6_pc][1] if b6_pc in ger_roles else None),)
        )
        # support requires real following keys; pcs-only next gives pc motions
        # but support stays unestablished (loss declared), never silent choice.
        ger_ok = _supported(ger_motions, ("sixth", "sharp_four"))
        v7_ok = _supported(v7_motions, ("root",))
        if not next_is_real_keys and has_next:
            # pcs-only convergence is exposed as pc motions; status remains
            # NOT_SUPPORTED with loss (never SUPPORTED without real keys).
            ger_ok = False
            v7_ok = False
        # pcs-only support: if next was given as pcs containing the target,
        # the pc motions already prove convergence at pc level; treat as
        # supported only when real keys were provided (handled above).
        ger_losses: list[str] = []
        v7_losses: list[str] = []
        if not has_next:
            ger_losses.append("sans accord suivant : résolution Ger+6 vers V non observée")
            v7_losses.append("sans accord suivant : cible de la septième de dominante non observée")
        elif not next_is_real_keys:
            ger_losses.append(
                "accord suivant fourni en pcs seulement (sans touches réelles) : "
                "lignes pc-level exposées, support réel non établi"
            )
            v7_losses.append(
                "accord suivant fourni en pcs seulement (sans touches réelles) : "
                "lignes pc-level exposées, support réel non établi"
            )
        else:
            if not ger_ok:
                ger_losses.append("lignes Ger+6 non convergentes vers V (b6->5 et #4->5) : non confirmé")
            if not v7_ok:
                v7_losses.append("cible enharmonique V7 non observée (fondamentale non résolue vers sa cible)")
        candidates.append(
            ContextualCandidate(
                kind=CandidateKind.GER6,
                quality=Quality.GER6,
                label=ger_label,
                roman=_label_for(ger_label),
                root_pc=b6_pc,
                pcs=ger_pcs,
                motions=ger_motions,
                support=(
                    SupportStatus.SUPPORTED
                    if ger_ok
                    else (SupportStatus.NOT_SUPPORTED if has_next else SupportStatus.UNESTABLISHED)
                ),
                losses=tuple(ger_losses),
                detail=(
                    "Ger+6 soutenu par les lignes réelles b6->5 et #4->5"
                    if ger_ok
                    else "Ger+6 non confirmé dans ce contexte"
                ),
                target_tonic_pc=dominant_pc,
                target_label="V",
            )
        )
        v7_label = enh.label
        candidates.append(
            ContextualCandidate(
                kind=CandidateKind.DOM7_ENHARMONIC,
                quality=Quality.DOM7,
                label=v7_label,
                roman=_label_for(v7_label) or _label_for("bVI7"),
                root_pc=b6_pc,
                pcs=ger_pcs,
                motions=v7_motions,
                support=(
                    SupportStatus.SUPPORTED
                    if v7_ok
                    else (SupportStatus.NOT_SUPPORTED if has_next else SupportStatus.UNESTABLISHED)
                ),
                losses=tuple(v7_losses),
                detail=(
                    "lecture V7 (enharmonique Ger+6) soutenue par la résolution vers sa cible"
                    if v7_ok
                    else "lecture V7 enharmonique non confirmée dans ce contexte"
                ),
                target_tonic_pc=dom_target,
                target_label=enh.target_label,
            )
        )

    # --- Vraies septièmes diminuées ---
    if is_diminished7(observed_pcs):
        readings_reg = readings_from_keys(source_keys) if is_keys else ()
        all_readings = collection_readings(observed_pcs)
        # label helper for vii°7/V etc.
        for reading in all_readings:
            root_pc = reading.root_pc
            tonic_pc = (root_pc + 1) % 12
            # determine roman label relative to given key
            from anamu.diminished.bridge import roman_for_reading

            roman_obj = roman_for_reading(reading, key)
            roman_label = roman_obj.label()
            # For F#°7 in C: bridge gives #iv? force vii°7/V when target is V
            if tonic_pc == dominant_pc:
                roman_label = "vii°7/V"
            motions: tuple[VoiceMotionEvidence, ...] = ()
            ok = False
            if has_next and next_is_real_keys:
                nxt = set(next_pcs_tuple or ())
                if tonic_pc in nxt:
                    m = _motion_for(
                        source_keys, next_keys_tuple, (root_pc,), (tonic_pc,),
                        role="leading_tone",
                    )
                    if m is not None and m.to_pc == tonic_pc:
                        motions = (m,)
                        ok = True
            elif has_next and tonic_pc in set(next_pcs_tuple or ()):
                m = _motion_for(
                    source_keys, None, (root_pc,), (tonic_pc,),
                    role="leading_tone",
                )
                if m is not None:
                    motions = (m,)
            losses: list[str] = []
            if not has_next:
                losses.append("sans accord suivant : cible de la sensible non observée")
            elif not next_is_real_keys:
                losses.append(
                    "accord suivant fourni en pcs seulement (sans touches réelles) : "
                    "ligne pc-level exposée, support réel non établi"
                )
            elif not ok:
                losses.append("sensible non résolue vers la tonique cible observée")
            if readings_reg:
                # attach root_key info to note/detail via a motion on root key if no next
                pass
            candidates.append(
                ContextualCandidate(
                    kind=CandidateKind.DIM7,
                    quality=Quality.DIM7,
                    label=roman_label,
                    roman=roman_label,
                    root_pc=root_pc,
                    pcs=tuple(sorted(observed_pcs)),
                    motions=motions,
                    support=(
                        SupportStatus.SUPPORTED
                        if ok
                        else (SupportStatus.NOT_SUPPORTED if has_next else SupportStatus.UNESTABLISHED)
                    ),
                    losses=tuple(losses),
                    detail=(
                        f"sensible pc{root_pc} -> pc{tonic_pc} observée"
                        if ok
                        else "lecture diminuée non confirmée dans ce contexte"
                    ),
                    target_tonic_pc=tonic_pc,
                    target_label=None,
                )
            )

    if not candidates:
        # No Ger and no dim: still expose via recognize without inventing support
        rec = recognize(observed_pcs, key)
        candidates.append(
            ContextualCandidate(
                kind=CandidateKind.DIM7 if rec.chord.quality is Quality.DIM7 else CandidateKind.GER6,
                quality=rec.chord.quality,
                label=rec.roman.label(),
                roman=rec.roman.label(),
                root_pc=rec.chord.root,
                pcs=tuple(sorted(observed_pcs)),
                motions=(),
                support=SupportStatus.UNESTABLISHED,
                losses=("aucun candidat Ger+6/diminuée : lecture recognize exposée sans soutien",),
                detail="aucun candidat Ger+6/diminuée confirmé",
            )
        )

    loss_note = (
        None
        if has_next
        else "sans accord suivant : supports non établis, candidats conservés sans choix silencieux"
    )
    return ContextualComparison(
        candidates=tuple(candidates),
        pcs=tuple(sorted(observed_pcs)),
        keys=raw if is_keys else None,
        key=key.to_dict(),
        next_pcs=next_pcs_tuple,
        next_keys=next_keys_tuple,
        loss_note=loss_note,
    )
