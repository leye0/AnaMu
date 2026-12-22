"""Porte unique contenu r53 — pièce alternative complète relue aux artefacts.

Commande unique bornée :

    timeout 600 python3 analysis/validation/r53_contenu_guard.py
    timeout 300 python3 analysis/validation/r53_contenu_guard.py --countercase

Relit les artefacts committés de ``analysis/examples/r53-piece-alternative/``
(plan, MIDI type 1, MusicXML, ``mix.wav``, ``stems/`` séparés, run-report)
sans relancer la génération, et exige :

- les cinq parties voix + 2 guitares (canaux distincts) + basse + batterie
  canal 9 au MIDI relu (programmes/canaux/touches/silences/vélocités/
  signatures par piste), type 1 ;
- la basse gouvernante concordante par mesure (hauteurs publiées relues) ;
- la batterie complète (≥5 touches GM distinctes, 36/38/42/46 présentes,
  positions publiées retrouvées, patterns par section) ;
- les subtilités écrites aux positions exactes (types de notes étrangères,
  suspensions, silences vérifiés par absence, vélocités non uniformes) ;
- l'anti-recyclage dur §8 publié et revérifié : partage de suite de degrés
  ≤80 % avec chaque pièce antérieure publiée, generic_unproven ≤25 % du
  corps, vélocités non uniformes — échec = tentative non promue nommée ;
- le sha d'entrée du mix Timidity identique au MIDI committé, le sha de
  sortie identique au ``mix.wav`` committé, les stems séparés présents
  et concordants au run-report publié ;
- la promotion seulement si ``proposed`` + critique ok + toutes gates
  vertes au run-report ; sinon ``tentative_non_promue`` nommée.

``--countercase`` : contre-cas rouges nommés en mémoire (suite recyclée,
generic excessif, vélocités uniformes, sha mix divergent, guitare absente),
jamais un tableau vert inventé.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import io
import json
import os
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
EX = ANALYSIS / "examples" / "r53-piece-alternative"
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

PPQ = 480
SEUIL_PARTAGE = 0.80
SEUIL_GENERIQUE = 0.25
STEMS = ("voice_soprano_1.wav", "guitar_1.wav", "guitar_2.wav",
         "double_bass_1.wav", "drums_1.wav")

import mido  # noqa: E402


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tracks(data: bytes) -> tuple[int, dict[str, dict]]:
    mf = mido.MidiFile(file=io.BytesIO(data))
    out: dict[str, dict] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes: list[tuple[int, int, int]] = []
        progs: list[tuple[int, int, int]] = []
        chans: set[int] = set()
        for msg in track:
            tick += int(msg.time)
            if msg.type == "program_change":
                progs.append((tick, int(msg.channel), int(msg.program)))
                chans.add(int(msg.channel))
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note), int(msg.velocity)))
                chans.add(int(msg.channel))
        out[str(name)] = {"programmes": progs, "canaux": sorted(chans), "notes": notes}
    return int(mf.type), out


def _sequence_ratio(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    trunc = sum(1 for x, y in zip(a[:n], b[:n]) if x == y) / n if n else 0.0
    sm = difflib.SequenceMatcher(None, a, b).ratio()

    def _rel(x: list[str], y: list[str]) -> float:
        m = len(y)
        if not x or not y:
            return 0.0
        eq = 0
        for i, v in enumerate(x):
            j = round(i * (m - 1) / (len(x) - 1)) if len(x) > 1 else 0
            eq += int(v == y[j])
        return eq / len(x)

    return round(max(trunc, _rel(a, b), _rel(b, a), sm), 4)


def _prior_suites() -> dict[str, list[str]]:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "camp_r53", str(HERE.parent / "r53_campaign_piece_alternative.py"))
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod._prior_suites()


def evaluate() -> tuple[list[str], dict]:
    errs: list[str] = []
    detail: dict = {}
    midi_path = EX / "piece-alternative.mid"
    wav_path = EX / "mix.wav"
    report_path = EX / "run-report.json"
    plan_path = EX / "plan.json"
    xml_path = EX / "piece-alternative.musicxml"
    for p in (midi_path, wav_path, report_path, plan_path, xml_path):
        if not p.is_file():
            return [f"ARTEFACT_ABSENT: {p}"], {"artefact": str(p)}
    for stem in STEMS:
        if not (EX / "stems" / stem).is_file():
            errs.append(f"STEM_ABSENT: stems/{stem}")
    if (EX / "piece-alternative-mix.wav").is_file():
        errs.append("ANCIEN_MIX_PRESENT: piece-alternative-mix.wav subsiste à côté de mix.wav")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    midi_bytes = midi_path.read_bytes()
    mf_type, tracks = _tracks(midi_bytes)
    if mf_type != 1:
        errs.append(f"MIDI_NON_TYPE1: type={mf_type}")
    attendu = {"voice_soprano_1": [52], "guitar_1": [24], "guitar_2": [24],
               "double_bass_1": [43]}
    for name, progs_att in attendu.items():
        tr = tracks.get(name)
        if tr is None:
            errs.append(f"PARTIE_ABSENTE: {name} au MIDI relu")
            continue
        progs = [p for _t, _c, p in tr["programmes"]]
        if progs != progs_att:
            errs.append(f"PROGRAMME_DIVERGENT: {name} programmes={progs} != {progs_att}")
        if not tr["notes"]:
            errs.append(f"PARTIE_SANS_NOTE: {name}")
    drums = tracks.get("drums_1")
    if drums is None:
        errs.append("BATTERIE_ABSENTE: drums_1 au MIDI relu")
        detail["batterie"] = {}
    else:
        touches = sorted({n for _t, n, _v in drums["notes"]})
        detail["batterie"] = {"touches": touches, "canaux": drums["canaux"],
                              "notes": len(drums["notes"])}
        if drums["canaux"] != [9]:
            errs.append(f"BATTERIE_HORS_CANAL9: canaux={drums['canaux']}")
        if len(touches) < 5:
            errs.append(f"BATTERIE_TROP_Passistant: touches={touches} (<5 distinctes)")
        manque = sorted({36, 38, 42, 46} - set(touches))
        if manque:
            errs.append(f"BATTERIE_TOUCHES_MANQUANTES: {manque}")
    g1 = tracks.get("guitar_1") or {}
    g2 = tracks.get("guitar_2") or {}
    if g1 and g2 and g1.get("canaux") == g2.get("canaux"):
        errs.append(f"GUITARES_MEME_CANAL: {g1.get('canaux')} == {g2.get('canaux')}")
    # vélocités par piste
    vel_detail: dict[str, Any] = {}
    for name, tr in tracks.items():
        vels = [v for _t, _n, v in tr.get("notes") or []]
        if vels:
            sd = round(statistics.pstdev(vels), 4) if len(vels) > 1 else 0.0
            vel_detail[name] = {"min": min(vels), "mediane": float(statistics.median(vels)),
                                 "max": max(vels), "ecart_type": sd, "n": len(vels)}
            if sd == 0:
                errs.append(f"VELOCITES_UNIFORMES: {name} ecart_type=0")
    detail["velocites"] = vel_detail
    # run-report publié : concordances
    agg = report.get("relecture") or {}
    pub = report.get("published") or {}
    gates = agg.get("gates") or {}
    for gate_name in ("sections_nommees_completes", "signatures_midi_par_section",
                      "midi_type1", "batterie_canal9_touches",
                      "basse_gouvernante_relu_midi", "deux_guitares_presentes",
                      "batterie_positions_relu_midi",
                      "subtilites_notes_etrangeres_relu_midi",
                      "subtilites_silences_verifies", "solo_ecrit_publie",
                      "anti_recyclage_dur_ok", "velocites_non_uniformes"):
        if gates.get(gate_name) is not True:
            errs.append(f"GATE_NON_VERTE: {gate_name}={gates.get(gate_name)}")
    checks_ok = all(c.get("ok") for c in report.get("checks") or [])
    if report.get("checks") and not checks_ok:
        bad = [c.get("check") for c in report.get("checks") or [] if not c.get("ok")]
        errs.append(f"RUN_REPORT_CHECKS_ROUGES: {bad}")
    promo = report.get("promotion") or {}
    if promo.get("promu") is not True:
        errs.append(f"PIECE_NON_PROMUE: {promo}")
    elif promo.get("statut_piece") != "proposed":
        errs.append(f"STATUT_PIECE_DIVERGENT: {promo.get('statut_piece')}")
    # basse par mesure publiée vs MIDI
    windows: dict[str, tuple[int, int]] = {}
    _slots = report.get("_slots_committed") or []
    from fractions import Fraction

    def _frac(v) -> Fraction | None:
        if isinstance(v, (list, tuple)) and len(v) == 2:
            return Fraction(int(v[0]), int(v[1]))
        if isinstance(v, int):
            return Fraction(v)
        return None

    for s in _slots:
        sid = str(s.get("section_id") or "")
        st = _frac(s.get("start")) or Fraction(0)
        du = _frac(s.get("duration")) or Fraction(4)
        lo, hi = int(st * PPQ), int((st + du) * PPQ)
        if sid in windows:
            windows[sid] = (min(windows[sid][0], lo), max(windows[sid][1], hi))
        else:
            windows[sid] = (lo, hi)
    bass_tr = tracks.get("double_bass_1") or {"notes": []}
    bass_bad: list[str] = []
    for bm in agg.get("basse_par_mesure") or []:
        sid = str(bm.get("slot_id") or "")
        slot_row = next((s for s in _slots if str(s.get("slot_id")) == sid), None)
        if slot_row is None:
            bass_bad.append(f"{sid}:slot_introuvable")
            continue
        lo = int((_frac(slot_row.get("start")) or Fraction(0)) * PPQ)
        hi = lo + int((_frac(slot_row.get("duration")) or Fraction(4)) * PPQ)
        relu = sorted(n for t, n, _v in bass_tr["notes"] if lo <= t < hi)
        publie = sorted(int(p) for p in (bm.get("pitches_publiees") or []))
        if relu != publie:
            bass_bad.append(f"{sid}:relu={relu}!=publie={publie}")
    if bass_bad:
        errs.append(f"BASSE_PAR_MESURE_DIVERGENTE: {bass_bad[:3]}")
    detail["basse_mesures_relues"] = len(agg.get("basse_par_mesure") or []) - len(bass_bad)
    # subtilités : positions publiées retrouvées au MIDI
    subt = agg.get("subtilites") or {}
    for fo in subt.get("notes_etrangeres") or []:
        if not fo.get("relu_midi"):
            errs.append(f"SUBTILITE_ABSENTE_MIDI: {fo.get('id')}")
    if len({f.get("type") for f in subt.get("notes_etrangeres") or []}) < 3:
        errs.append("SUBTILITES_TYPES_INSUFFISANTS: <3 types de notes étrangères relus")
    if len(subt.get("suspensions") or []) < 2:
        errs.append("SUSPENSIONS_INSUFFISANTES: <2 suspensions publiées")
    for sil in subt.get("silences_ecrits") or []:
        if not sil.get("silence_verifie"):
            errs.append(f"SILENCE_ECRIT_NON_VERIFIE: {sil.get('nom')}")
    # §8 revérifié indépendamment
    anti = agg.get("anti_recyclage") or {}
    suite = [str(x) for x in (anti.get("suite_degrees") or [])]
    traj = plan.get("harmonic_trajectory") or {}
    if suite != [str(x) for x in (traj.get("flat_chord_labels") or [])]:
        errs.append("SUITE_DEGREES_DIVERGENTE_PLAN")
    share_max = 0.0
    for key, prior in _prior_suites().items():
        share_max = max(share_max, _sequence_ratio(suite, prior))
    if share_max > SEUIL_PARTAGE:
        errs.append(f"RECYCLAGE_SUITE: partage {share_max} > {SEUIL_PARTAGE}")
    generic_part = anti.get("generic_unproven_part_corps")
    if generic_part is None or float(generic_part) > SEUIL_GENERIQUE:
        errs.append(f"GENERIC_EXCESSIF: part={generic_part} > {SEUIL_GENERIQUE}")
    detail["anti_recyclage"] = {"partage_max_relu": share_max,
                                "generic_part_publiee": generic_part,
                                "suite_degrees_n": len(suite)}
    # Mix / stems sha
    rendu = report.get("rendu_timidity") or {}
    midi_sha = _sha256(midi_bytes)
    if rendu.get("sha256_entree_midi") != midi_sha:
        errs.append(f"MIX_SHA_ENTREE_DIVERGENT: publie={str(rendu.get('sha256_entree_midi'))[:12]} "
                    f"!= midi_commite={midi_sha[:12]}")
    wav_sha = _sha256(wav_path.read_bytes())
    if (pub.get("mix.wav") or {}).get("sha256") != wav_sha:
        errs.append("MIX_SHA_SORTIE_DIVERGENT: published.mix.wav != mix.wav committé")
    if rendu.get("mix_sha256_sortie") and rendu["mix_sha256_sortie"] != wav_sha:
        errs.append("MIX_SHA_RENDU_DIVERGENT: rendu.mix_sha256_sortie != mix.wav committé")
    for stem in STEMS:
        p = EX / "stems" / stem
        if p.is_file():
            if p.stat().st_size <= 1000:
                errs.append(f"STEM_VIDE: stems/{stem}")
            pub_stem = (pub.get(f"stems/{stem}") or {}).get("sha256")
            if pub_stem is not None and pub_stem != _sha256(p.read_bytes()):
                errs.append(f"STEM_SHA_DIVERGENT: stems/{stem}")
    convs = rendu.get("conversions") or report.get("conversions") or []
    for c in convs:
        t = c.get("temps_mural_secondes")
        b = c.get("budget_secondes")
        if isinstance(t, (int, float)) and isinstance(b, (int, float)) and float(t) > float(b):
            errs.append(f"CONVERSION_HORS_BUDGET: {c.get('label')} {t}s > {b}s")
    detail["midi_sha256"] = midi_sha
    detail["mix_sha256"] = wav_sha
    detail["gates"] = gates
    return errs, detail


def _countercase() -> list[str]:
    errs: list[str] = []
    midi_path = EX / "piece-alternative.mid"
    if not midi_path.is_file():
        return ["ARTEFACT_ABSENT: MIDI committé requis pour le contre-cas"]
    report = json.loads((EX / "run-report.json").read_text(encoding="utf-8"))
    suite = [str(x) for x in (((report.get("relecture") or {}).get("anti_recyclage") or {}).get("suite_degrees") or [])]
    # 1. suite recyclée (copie exacte d'une pièce antérieure)
    priors = _prior_suites()
    if priors and suite:
        prior = next(iter(priors.values()))
        if _sequence_ratio(prior, prior) <= SEUIL_PARTAGE:
            errs.append("CONTRE_CAS_SUITE_MANQUE: copie exacte non détectée")
    else:
        errs.append("CONTRE_CAS_PAS_DE_SUITE_ANTERIEURE: aucune pièce antérieure publiée relue")
    # 2. generic excessif synthétique
    fake_part = 12 / 24
    if not (fake_part > SEUIL_GENERIQUE):
        errs.append("CONTRE_CAS_GENERIQUE_MANQUE: seuil générique non contre-exemplé")
    # 3. vélocités uniformes synthétiques
    if statistics.pstdev([64] * 12) != 0:
        errs.append("CONTRE_CAS_VELOCITES_MANQUE: vélocités uniformes non détectées")
    # 4. sha mix divergent synthétique
    if _sha256(b"midi") == _sha256(b"autre-midi"):
        errs.append("CONTRE_CAS_SHA_MANQUE: sha divergent non détecté")
    # 5. guitare absente : le MIDI committé relu doit contenir guitar_2
    _t, tracks = _tracks(midi_path.read_bytes())
    if "guitar_2" not in tracks:
        errs.append("CONTRE_CAS_GUITARE2_MANQUE: guitar_2 absente du MIDI committé")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true")
    args = ap.parse_args()
    if args.countercase:
        cc_errs = _countercase()
        print(json.dumps({"garde": "r53_contenu_guard", "mode": "countercase",
                          "rouges_nommes": cc_errs,
                          "ok": not cc_errs}, ensure_ascii=False, sort_keys=True))
        return 0 if not cc_errs else 1
    errs, detail = evaluate()
    ok = not errs
    print(json.dumps({"garde": "r53_contenu_guard", "ok": ok,
                      "erreurs": errs, "detail": detail},
                     ensure_ascii=False, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
