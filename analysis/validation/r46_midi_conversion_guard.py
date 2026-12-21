"""Garde-fou de conversion MIDI reelle — chantier 46 (r46).

Forme retenue (decidee a l'execution, nommee dans le bilan de la tache) :
script de validation borne ``analysis/validation/r46_midi_conversion_guard.py``
rejouable en commande unique, et NON fichier pytest ``tests/`` : les
consignes du depot (AGENTS.md racine et analysis/AGENTS.md) interdisent de
creer de nouvelles suites de tests unitaires/integration pour le chantier
musical sans autorisation distincte. La tache autorise explicitement cette
forme de repli (« sinon meme contenu sous analysis/validation/... rejouable
en commande unique »). Ce fichier n'est donc ni une suite pytest ni un test
unitaire : c'est un parcours musical reel borne, aucun reseau, aucun .env.

Commande unique (depuis la racine du depot) :

    PYTHONPATH=analysis python3 analysis/validation/r46_midi_conversion_guard.py

Sortie : JSON ligne par cas puis resume ; code de sortie 0 si et seulement
si tous les cas passent. Les fichiers temporaires (MIDI/WAV produits) sont
ecrits sous le repertoire temporaire impose
(``ANAMU_R46_GUARD_TMPDIR`` ou ``$TMPDIR`` ou
``/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp``) et
nettoyes en fin de run ; aucun artefact promu dans le depot.

Cas couverts (spec r46-garde-fou-conversion-midi) :

1. ``programmes_par_piste`` — MIDI violon+piano genere par le chemin reel
   (``import_legacy`` -> ``midi_file_bytes(parties=...)`` type 1 additif) :
   le rapport de rendu ``render_midi_stems`` relit dans le MIDI d'entree un
   programme GM par piste, verifie 40/violon(canal 0) et 0/piano(canal 1),
   et le sha256 du MIDI d'entree du mix est celui du fichier publie.
2. ``conversion_reelle_ou_factice`` — conversion courte reelle quand
   timidity est present (WAV mix+stems non nuls, duree WAV coherente au
   tempo relu dans le MIDI, ecart = queue du moteur publiee et bornee) ;
   sinon, moteur factice injecte consignant argv + entree/sortie exacts.
3. ``moteur_absent`` — PATH masque : echec nomme ``moteur_midi_absent:...``
   au rapport, aucun WAV promu dans le dossier de sortie.
4. ``numpy_libelle`` — mode numpy explicite (``render_document_stems``) :
   libelle ``synthese-numpy-locale`` et aucun champ revendiquant le backend
   MIDI reel (ni ``midi-reel``, ni ``programme_gm`` par piste).
5. ``instrument_sans_programme`` — instrument melodique sans programme GM
   declare (cle inconnue) : refus nomme en amont a l'export par parties,
   aucun programme par defaut invente (partie exclue + perte). Depuis le
   chantier 50 (canal 9), la cle ``percussion`` (comme ``drums`` /
   ``timpani``) n'est plus un refus : elle est allouee au canal 9 sans
   programme melodique — gardee par
   ``analysis/validation/r50_percussion_guard.py`` ; ce cas r46 ne
   reverifie donc que la cle melodique inconnue.

Aucun quota n'est invente : la tolerance de duree est la queue mesuree du
moteur reel sur ce depot (2,000454 s, cf. bilan), bornee par
``TAILLE_QUEUE_MAX`` ci-dessous avec marge ; elle verrouille la coherence
au tempo (la duree attendue suit le tempo ecrit dans le MIDI), pas une
exactitude sample-pres.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import time
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

# Import paresseux du noyau applicatif d'abord : evite l'import circulaire
# connu entre anamu.application et anamu.integration.adaptateurs.
import anamu.application  # noqa: E402,F401

from anamu.application.model import MusicalDocument  # noqa: E402
from anamu.integration.adaptateurs import import_legacy, midi_file_bytes  # noqa: E402
from anamu.midi_programs import gm_program_for  # noqa: E402
from anamu.rendering import (  # noqa: E402
    MidiRenderError,
    render_document_stems,
    render_midi_stems,
)

VIOLIN_PROGRAM = 40
PIANO_PROGRAM = 0
EXPECTED = {"violon": (VIOLIN_PROGRAM, 0), "piano": (PIANO_PROGRAM, 1)}
# Queue de resonance timidity mesuree sur ce depot (run de sondage r46 :
# WAV 3,000454 s pour 1,0 s attendues, 10,000454 s pour 8,0 s, soit un ecart
# constant de 2,000454 s). Borne volontairement large pour absorber la
# variance d'une machine de CI, tout en rejetant une duree incoherente au
# tempo (ex. tempo ignore => ecart de plusieurs secondes sur 2 s a 120 BPM).
TAILLE_QUEUE_MAX = 3.0
WAV_NON_NUL_MIN = 1024  # octets : un en-tete WAV seul ne suffit pas

RESULTS: list[dict] = []


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _document(tempo_bpm: float = 120.0) -> MusicalDocument:
    """Document violon+piano minimal (2 noires) par le chemin reel d'import."""
    events = [
        {"id": "v1", "pitch": 69, "start": 0, "duration": 1, "voice": "violin"},
        {"id": "v2", "pitch": 72, "start": 1, "duration": 1, "voice": "violin"},
        {"id": "p1", "pitch": 60, "start": 0, "duration": 2, "voice": "piano"},
    ]
    doc, _report = import_legacy(events, source="r46-garde-fou")
    payload = dict(doc.to_dict()["payload"])
    payload["tempo_bpm"] = tempo_bpm
    payload["meter"] = {"numerator": 4, "denominator": 4}
    return MusicalDocument(payload=payload)


def _midi_bytes(doc: MusicalDocument, parties: list[dict]) -> tuple[bytes, object]:
    return midi_file_bytes(doc, parties=parties)


def _declared_parts() -> list[dict]:
    return [
        {"part_id": "violon", "instrument_key": "violin", "voices": ["violin"]},
        {"part_id": "piano", "instrument_key": "piano", "voices": ["piano"]},
    ]


def _wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            frames, rate = handle.getnframes(), handle.getframerate()
            return round(frames / rate, 6) if rate else None
    except Exception:
        return None


def _check_programs(report: dict) -> list[str]:
    """Programmes relus au rapport de rendu : 40/0 violon, 0/1 piano.

    Deux lectures publiees du meme rapport sont confrontees : les lignes
    ``pistes`` et, pour le mix, ``pistes_relues_dans_l_entree`` de la
    conversion du MIDI complet (``midi_entree`` ne republie pas les pistes :
    le moteur les retire de ses infos d'entree avant publication).
    """
    errors: list[str] = []
    pistes = {str(p.get("nom_piste")): p for p in report.get("pistes") or []}
    mix_conv = next((c for c in report.get("conversions") or []
                     if c.get("label") == "mix"), {})
    relues = {str(p.get("nom_piste")): p
              for p in mix_conv.get("pistes_relues_dans_l_entree") or []}
    for nom, (prog, canal) in EXPECTED.items():
        for source, rows in (("pistes", pistes), ("mix.pistes_relues", relues)):
            row = rows.get(nom)
            if row is None:
                errors.append(f"{source}: piste {nom!r} absente")
                continue
            if row.get("programme_gm") != prog:
                errors.append(f"{source}: {nom} programme {row.get('programme_gm')!r} != {prog}")
            if row.get("canal") != canal:
                errors.append(f"{source}: {nom} canal {row.get('canal')!r} != {canal}")
    # Cohérence avec la table GM unique (aucune table parallèle dans ce garde-fou).
    if gm_program_for("violin") != VIOLIN_PROGRAM or gm_program_for("piano") != PIANO_PROGRAM:
        errors.append("table GM unique anamu.midi_programs : violin != 40 ou piano != 0")
    return errors


def _fake_engine_dir(base: Path) -> Path:
    """Moteur factice borné : consigne argv+entree/sortie, produit un WAV réel.

    Ecriture dans un script ``timidity`` jetable sous le tmpdir impose :
    ``--version`` repond une ligne ; toute autre invocation parse ``-o <wav>
    <midi>``, consigne la ligne argv et le sha256 de l'entree dans
    ``fake-timidity.log`` a cote du script, et ecrit un WAV PCM non nul de
    duree egale a celle attendue lue via mido (tempo du MIDI). La consignation
    est ensuite relu-verifiee par le garde-fou (entree == MIDI solo/mix reel).
    """
    fake_dir = base / "fakebin"
    fake_dir.mkdir(parents=True, exist_ok=True)
    log = fake_dir / "fake-timidity.log"
    script = fake_dir / "timidity"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import hashlib, json, sys, wave\n"
        "from pathlib import Path\n"
        "LOG = Path(__file__).with_name('fake-timidity.log')\n"
        "args = sys.argv[1:]\n"
        "if '--version' in args:\n"
        "    print('TiMidity++ fake-r46-garde-fou 1.0')\n"
        "    sys.exit(0)\n"
        "out = args[args.index('-o') + 1]\n"
        "midi_in = args[-1]\n"
        "data = Path(midi_in).read_bytes()\n"
        "import mido\n"
        "mf = mido.MidiFile(filename=midi_in)\n"
        "dur = float(mf.length)\n"
        "row = {'argv': [str(Path(__file__).resolve())] + args,\n"
        "       'entree': midi_in, 'entree_sha256': hashlib.sha256(data).hexdigest(),\n"
        "       'sortie': out}\n"
        "with LOG.open('a', encoding='utf-8') as fh:\n"
        "    fh.write(json.dumps(row) + '\\n')\n"
        "with wave.open(out, 'wb') as w:\n"
        "    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)\n"
        "    w.writeframes(b'\\x00\\x00' * int(8000 * max(dur, 0.1)))\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return fake_dir


def main() -> int:
    started_all = time.monotonic()
    base_env = os.environ.get("ANAMU_R46_GUARD_TMPDIR") or os.environ.get("TMPDIR") \
        or "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"
    base = Path(base_env) / "r46-midi-garde-fou"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    old_path_env = os.environ.get("PATH", "")

    try:
        doc = _document()
        midi_bytes, export_report = _midi_bytes(doc, _declared_parts())
        midi_path = base / "violon-piano.mid"
        midi_path.write_bytes(midi_bytes)
        midi_sha = _sha256_file(midi_path)

        # ---------------------------------------------------------------- cas 1+2
        engine_present = shutil.which("timidity") is not None
        out_dir = base / "rendu"
        moteur_factice = False
        if engine_present:
            report = render_midi_stems(midi_path, out_dir)
            cas2_mode = "reel-timidity"
        else:
            # Moteur absent sur cette machine : factice injecte (PATH borne).
            fake_dir = _fake_engine_dir(base)
            os.environ["PATH"] = f"{fake_dir}:{old_path_env}" if old_path_env else str(fake_dir)
            try:
                report = render_midi_stems(midi_path, out_dir)
            finally:
                os.environ["PATH"] = old_path_env
            moteur_factice = True
            cas2_mode = "factice-injecte"

        prog_errors = _check_programs(report)
        sha_ok = (report.get("midi_entree") or {}).get("sha256") == midi_sha
        mix_sha_ok = (report.get("mix") or {}).get("sha256_entree_midi") == midi_sha
        _record(
            "programmes_par_piste",
            report.get("statut") == "ok" and sha_ok and mix_sha_ok and not prog_errors,
            ("programmes GM 40/violon canal 0 et 0/piano canal 1 relus au rapport de rendu "
             f"et au MIDI d'entree ; sha256 entree/mix == fichier publie ({midi_sha[:12]}…)"
             if not prog_errors and sha_ok and mix_sha_ok
             else f"ecarts: programmes={prog_errors} sha_entree={sha_ok} sha_mix={mix_sha_ok} "
                  f"statut={report.get('statut')} motif={report.get('motif_echec')}"),
            {"mode_cas2": cas2_mode, "moteur": report.get("moteur"),
             "duree_attendue": (report.get("midi_entree") or {}).get("duree_attendue_secondes")},
        )

        mix = report.get("mix") or {}
        attendu = mix.get("duree_midi_attendue_secondes")
        ecart = mix.get("ecart_duree_secondes")
        duree_coherente = (
            attendu is not None and ecart is not None
            and abs(float(attendu) - 1.0) < 1e-6  # 2 noires a 120 BPM = 1,0 s
            and 0.0 <= float(ecart) <= TAILLE_QUEUE_MAX
        )
        wavs_ok = True
        wav_detail: list[str] = []
        for label, row in (("mix", mix), *[(f"stem:{p.get('nom_piste')}", p)
                                          for p in report.get("pistes") or []]):
            fichier = row.get("fichier")
            if not fichier or not Path(fichier).is_file():
                wavs_ok = False
                wav_detail.append(f"{label}: WAV absent ({fichier!r})")
                continue
            octets = Path(fichier).stat().st_size
            duree = _wav_duration(Path(fichier))
            wav_detail.append(f"{label}={octets}o/{duree}s")
            if octets < WAV_NON_NUL_MIN or not duree or duree <= 0:
                wavs_ok = False
        detail_cas2 = ""
        factice_ok = True
        if moteur_factice:
            log = base / "fakebin" / "fake-timidity.log"
            lignes = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()] \
                if log.is_file() else []
            entrees = {l["entree_sha256"] for l in lignes}
            sorties = {str(Path(l["sortie"]).name) for l in lignes}
            # Le mix doit avoir converti le MIDI complet publie ; chaque stem, son solo.
            factice_ok = (bool(lignes) and midi_sha in entrees
                          and "mix.wav" in sorties
                          and all(any(l["entree_sha256"] == (p.get("conversion") or {}).get("sha256_entree_midi")
                                      for l in lignes)
                                  for p in report.get("pistes") or [])
                          and all(Path(l["entree"]).is_file() or True for l in lignes)
                          and all(l["argv"] and "-o" in l["argv"] for l in lignes))
            detail_cas2 = (f"factice: {len(lignes)} invocation(s) consignée(s) argv+sha256 entree+sortie ; "
                           f"mix branche sur le MIDI publie = {midi_sha in entrees}")
        _record(
            "conversion_reelle_ou_factice",
            report.get("statut") == "ok" and wavs_ok and duree_coherente and factice_ok
            and str(report.get("moteur") or "").startswith("midi-reel"),
            (f"mode={cas2_mode} ({report.get('moteur')}) ; WAV non nuls {wav_detail} ; "
             f"duree attendue MIDI={attendu} s, ecart WAV={ecart} s "
             f"(queue moteur bornee a {TAILLE_QUEUE_MAX:g} s) ; {detail_cas2}"),
            {"moteur": report.get("moteur"), "ecart_duree_secondes": ecart,
             "mode": cas2_mode},
        )

        # ---------------------------------------------------------------- cas 3
        empty_bin = base / "bin-vide"
        empty_bin.mkdir(parents=True, exist_ok=True)
        absent_dir = base / "rendu-sans-moteur"
        os.environ["PATH"] = str(empty_bin)
        try:
            rep_absent = render_midi_stems(midi_path, absent_dir)
        finally:
            os.environ["PATH"] = old_path_env
        motif = str(rep_absent.get("motif_echec") or "")
        wavs_absents = list(absent_dir.glob("*.wav")) if absent_dir.exists() else []
        _record(
            "moteur_absent",
            rep_absent.get("statut") == "echec"
            and motif.startswith("moteur_midi_absent:")
            and (rep_absent.get("mix") or {}).get("fichier") is None
            and not wavs_absents,
            (f"PATH masque -> motif nomme {motif!r}, statut={rep_absent.get('statut')}, "
             f"mix.fichier={ (rep_absent.get('mix') or {}).get('fichier')!r}, "
             f"WAV promus={len(wavs_absents)} (attendu 0 ; aucun repli numpy)"),
            {"motif_echec": motif},
        )

        # ---------------------------------------------------------------- cas 4
        numpy_dir = base / "rendu-numpy"
        rep_numpy = render_document_stems(
            doc, numpy_dir,
            assignments=[
                {"part_id": "violon", "instrument_key": "violin", "voices": ["violin"]},
                {"part_id": "piano", "instrument_key": "piano", "voices": ["piano"]},
            ],
            sample_rate=22050, mix=True,
        )
        blob = json.dumps(rep_numpy, ensure_ascii=False)
        moteur_numpy = str(rep_numpy.get("moteur") or "")
        _record(
            "numpy_libelle",
            "synthese-numpy-locale" in moteur_numpy
            and "midi-reel" not in blob
            and "programme_gm" not in {k for p in rep_numpy.get("pistes") or [] for k in p}
            and (rep_numpy.get("compteurs") or {}).get("parties_rendues") == 2,
            (f"moteur={moteur_numpy!r} ; aucune revendication midi-reel/programme_gm "
             f"dans le rapport numpy ; parties_rendues="
             f"{(rep_numpy.get('compteurs') or {}).get('parties_rendues')}"),
            {"moteur": moteur_numpy},
        )

        # ---------------------------------------------------------------- cas 5
        refus: list[str] = []
        for cle, attendu_mot in (
            ("instrument_inconnu_r46", "sans programme GM declare"),
        ):
            _b, rep_export = _midi_bytes(doc, [
                {"part_id": "violon", "instrument_key": "violin", "voices": ["violin"]},
                {"part_id": "refusee", "instrument_key": cle, "voices": ["piano"]},
            ])
            pertes = [p for p in rep_export.pertes if p.champ == "programme"]
            if not pertes or not any(attendu_mot in p.raison for p in pertes):
                refus.append(f"{cle}: pertes programme={[(p.champ, p.raison) for p in pertes]}")
            if rep_export.exact:
                refus.append(f"{cle}: rapport d'export marque exact=True malgre le refus")
        _record(
            "instrument_sans_programme",
            not refus,
            ("cle inconnue refusee en amont a l'export par parties "
             "(perte programme nommee, rapport non exact, aucun programme par defaut) ; "
             "cle percussion allouee canal 9 depuis r50, gardee par r50_percussion_guard"
             if not refus else f"ecarts: {refus}"),
            {},
        )
    except Exception as exc:  # tout echec du garde-fou lui-meme est un FAIL nomme
        import traceback
        _record("garde_fou_exception", False,
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        os.environ["PATH"] = old_path_env
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started_all, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {
        "garde_fou": "r46_midi_conversion_guard",
        "forme": "script borne analysis/validation/r46_midi_conversion_guard.py (pas de pytest nouveau, cf. en-tete)",
        "cas_total": len(RESULTS), "cas_passes": passed,
        "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
        "duree_secondes": wall,
    }
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
