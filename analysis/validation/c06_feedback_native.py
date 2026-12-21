"""Retour analytique sur le rendu du document courant (chantier 6) — parcours natif.

Importe le MIDI de partition réel du corpus opéra
(``corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid``), en extrait
la piste vocale track 8 (document courant, horloge ``score-qn``, carte de
tempo déclarée 833333 µs/noire), la rend deux fois avec
``render_document_wav`` :

- rendu de base : ``triangle`` (défaut du moteur) ;
- variante explicite : ``saw``, seul paramètre modifié (déclaré).

Les deux WAV sont ensuite mesurés par ``analyze_audio`` (fenêtres
déclarées sur la tenue de l'événement ``track:8:event:11``, pitch 70,
d'une noire à partir de la noire 5) et comparés en fenêtres appariées.
Chaque mesure est reliée à l'empreinte SHA-256 du fichier et aux
paramètres complets du rendu qui l'a produite (``analyse_rendu``).

Contre-cas exécutés sans être promus en réussite :

- une variante dont le paramètre modifié diffère de la déclaration est
  refusée par ``analyse_rendu`` (``parametres_modifies`` incorrect) ;
- un événement à horloge différente reste refusé au rendu et signalé
  dans le rapport de rendu (aucune conversion inventée).

Aucune qualité perceptive ni fidélité instrumentale n'est déduite des
mesures : le rapport conserve les limites des deux couches et ne décrit
que des différences effectivement mesurées. Ce script n'est pas une suite
de tests : il émet un rapport JSON ligne par ligne et termine par un
statut global lu dans les faits observés.

Exécution locale (depuis la racine du dépôt) :
    python analysis/validation/c06_feedback_native.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir

SOURCE = "corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid"
EXPECTED_SHA256 = "67c4d8cb7350a40edb8d736940c1b6afcc081eb413f8a084b1b2f20c919f2c24"
VOCAL_TRACK_PREFIX = "track:8:"
WINDOW_EVENT_ID = "track:8:event:11"
BASE_WAVEFORM = "triangle"
VARIANT_WAVEFORM = "saw"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def _frac(value) -> Fraction:
    if isinstance(value, (list, tuple)):
        return Fraction(int(value[0]), int(value[1]))
    return Fraction(value)


def _quarter_to_seconds_from_tempos(tempos, quarter: Fraction) -> float:
    """Conversion indépendante de contrôle : Σ (noires × µs/noire) / 1e6."""
    points = sorted(
        (Fraction(int(t["tick"]), 384), float(t["microseconds_per_quarter"]))
        for t in tempos
    )
    seconds = 0.0
    for i, (start_q, mpq) in enumerate(points):
        end_q = points[i + 1][0] if i + 1 < len(points) else None
        if end_q is None or quarter <= end_q:
            seconds += float(quarter - start_q) * mpq / 1_000_000.0
            return seconds
        seconds += float(end_q - start_q) * mpq / 1_000_000.0
    return seconds


def main() -> int:
    from anamu.application.model import MusicalDocument
    from anamu_analysis.application_bridge import import_and_analyse
    from anamu_analysis.realization import (
        analyse_rendu,
        lecture_mesures,
        render_document_wav,
    )
    from anamu_analysis.realization.synth import midi_to_hz

    steps: list[dict] = []
    ok = True

    def step(name: str, status: str, **extra) -> None:
        nonlocal ok
        if status not in ("observed", "refused_explicitly"):
            ok = False
        row = {"step": name, "status": status}
        row.update(extra)
        steps.append(row)
        emit(row)

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    emit({"checkout": commit, "source": SOURCE})

    # --- 1. import réel, piste vocale, fenêtre déclarée sur l'événement -- #
    source_path = ROOT / SOURCE
    data = source_path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if sha != EXPECTED_SHA256:
        step("import_source", "failed", sha256=sha, expected=EXPECTED_SHA256)
        return 1
    imported = import_and_analyse(source_path, profile="gm1")
    document = imported.document
    events = [dict(e) for e in (document.payload.get("events") or ())]
    vocal = [e for e in events if str(e.get("id", "")).startswith(VOCAL_TRACK_PREFIX)]
    if not vocal:
        step("extraire_piste_vocale", "failed", raison="aucun événement track 8")
        return 1
    vocal_payload = dict(document.payload)
    vocal_payload["events"] = vocal
    vocal_payload["document_id"] = f"{document.document_id}#track8-vocal"
    vocal_document = MusicalDocument(payload=vocal_payload)

    target = next((e for e in vocal if e.get("id") == WINDOW_EVENT_ID), None)
    if target is None or target.get("duration") is None:
        step("fenetre_evenement", "failed", evenement=WINDOW_EVENT_ID)
        return 1
    tempos = (document.payload.get("meta_unmapped") or {}).get("tempos") or []
    start_s = _quarter_to_seconds_from_tempos(tempos, _frac(target["start"]))
    end_s = _quarter_to_seconds_from_tempos(
        tempos, _frac(target["start"]) + _frac(target["duration"])
    )
    # Fenêtre de tenue centrale : moitié médiane de la note, hors attaque/relâchement ADSR.
    mid = (start_s + end_s) / 2.0
    half = (end_s - start_s) / 4.0
    window_seconds = [round(mid - half, 6), round(mid + half, 6)]
    fundamental_hz = midi_to_hz(int(target["pitch"]))
    windows = [
        {
            "id": "tenue-track8-event11",
            "seconds": window_seconds,
            "fundamental_hz": fundamental_hz,
            "harmonics": 8,
        }
    ]
    step(
        "import_et_fenetre",
        "observed",
        source_sha256=sha,
        document_id=document.document_id,
        clock_id=document.payload.get("clock_id"),
        evenements_vocaux=len(vocal),
        evenement_cible=WINDOW_EVENT_ID,
        pitch=int(target["pitch"]),
        fenetre_secondes=window_seconds,
        fondamentale_hz=round(fundamental_hz, 6),
        note_secondes=[round(start_s, 6), round(end_s, 6)],
    )

    with _run_tempdir('c06-feedback') as tmp:
        tmp_path = Path(tmp)
        base_wav = tmp_path / "base-triangle.wav"
        variant_wav = tmp_path / "variante-saw.wav"
        _, rep_base = render_document_wav(vocal_document, base_wav, waveform=BASE_WAVEFORM)
        _, rep_variant = render_document_wav(
            vocal_document, variant_wav, waveform=VARIANT_WAVEFORM
        )
        step(
            "rendus",
            "observed",
            base={
                "audio_sha256": rep_base.get("audio_sha256"),
                "duree_secondes": rep_base.get("duree_secondes"),
                "rendus": rep_base.get("rendus"),
                "refuses": rep_base.get("refuses"),
                "parametres": rep_base.get("parametres"),
            },
            variante={
                "audio_sha256": rep_variant.get("audio_sha256"),
                "duree_secondes": rep_variant.get("duree_secondes"),
                "rendus": rep_variant.get("rendus"),
                "refuses": rep_variant.get("refuses"),
                "parametres": rep_variant.get("parametres"),
            },
        )

        # --- 2. retour analytique relié aux paramètres -------------------- #
        retour = analyse_rendu(
            base_wav,
            rep_base,
            fenetres=windows,
            chemin_variante=variant_wav,
            rapport_variante=rep_variant,
            parametres_modifies=["waveform"],
            description_variante=(
                f"forme d'onde {VARIANT_WAVEFORM} au lieu de {BASE_WAVEFORM}, "
                "tout autre paramètre de rendu identique"
            ),
        )
        lecture = lecture_mesures(retour)
        base_window = retour["mesures_base"]["windows"]["tenue-track8-event11"]
        variant_window = retour["mesures_variante"]["windows"]["tenue-track8-event11"]
        step(
            "mesures_et_comparaison",
            "observed",
            base_sha256=retour["base"]["audio_sha256"],
            variante_sha256=retour["variante"]["audio_sha256"],
            parametres_modifies=retour["variante"]["parametres_modifies"],
            niveau_rms_dbfs_base=base_window["level"]["rms_dbfs"],
            niveau_rms_dbfs_variante=variant_window["level"]["rms_dbfs"],
            harmoniques_relatives_base=[
                {
                    "rang": h["rank"],
                    "relatif_db": h["relative_to_fundamental_db"],
                }
                for h in base_window["harmonics"]["harmonics"]
            ],
            harmoniques_relatives_variante=[
                {
                    "rang": h["rank"],
                    "relatif_db": h["relative_to_fundamental_db"],
                }
                for h in variant_window["harmonics"]["harmonics"]
            ],
            fenetres_comparees=lecture["fenetres"],
            lecture=lecture["lecture"],
            limites=lecture["limites"],
        )

        # --- 3. contre-cas : déclaration de modification incorrecte ------- #
        try:
            analyse_rendu(
                base_wav,
                rep_base,
                fenetres=windows,
                chemin_variante=variant_wav,
                rapport_variante=rep_variant,
                parametres_modifies=["gain"],
            )
        except ValueError as exc:
            step(
                "contre_cas_declaration_incorrecte",
                "refused_explicitly",
                raison=str(exc),
            )
        else:
            step("contre_cas_declaration_incorrecte", "failed", raison="aucun refus")

        # --- 4. contre-cas : horloge d'événement différente --------------- #
        bad_events = [dict(e) for e in vocal]
        bad_events[0] = {**bad_events[0], "clock_id": "autre-horloge"}
        bad_payload = dict(vocal_payload)
        bad_payload["events"] = bad_events
        bad_document = MusicalDocument(payload=bad_payload)
        _, rep_bad = render_document_wav(bad_document, tmp_path / "horloge.wav")
        refused_clock = [
            r for r in rep_bad.get("refuses") or () if r.get("champ") == "clock_id"
        ]
        if refused_clock and rep_bad.get("rendus") == len(vocal) - 1:
            step(
                "contre_cas_horloge_differente",
                "refused_explicitly",
                refuses=refused_clock,
                rendus=rep_bad.get("rendus"),
            )
        else:
            step(
                "contre_cas_horloge_differente",
                "failed",
                refuses=rep_bad.get("refuses"),
                rendus=rep_bad.get("rendus"),
            )

    emit(
        {
            "statut_global": "complet" if ok else "incomplet",
            "etapes": len(steps),
            "limites": [
                "mesures du signal decode des WAV produits par ce rendu borne ; aucune qualite d'ecoute, sonie, masquage, fusion ni identite instrumentale n'en est deduite",
                "une seule fenetre de tenue de la piste vocale reelle du corpus ; la comparaison ne generalise a aucun autre passage",
            ],
        }
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
