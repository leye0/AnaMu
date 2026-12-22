#!/usr/bin/env python3
"""Analyses LLM aveugles en parallèle (workers concurrents).

Même contrat que llm_analyse_aveugle.py (prompt sans titre ni artiste ni
métadonnées, reprise idempotente sur les .md/.json existants), mais les
chansons sont traitées par un pool de workers : les appels audio sont
concurrents. Paramètres par variables d'environnement :
LLM_SELECTION, LLM_SORTIE_DIR, LLM_BANQUE_DIR, LLM_PREFIX, LLM_MAPPING,
LLM_WORKERS (défaut 5).
"""
import base64
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
BANQUE = Path(os.environ.get("LLM_BANQUE_DIR", str(Path.home() / "projects/anamu-data/pop/banque-1000/midi")))
SORTIE = Path(os.environ.get("LLM_SORTIE_DIR", str(RACINE / "corpus/pop/llm-analysis-blind50")))
TMP = RACINE / ".tmp-vague3/llm50-tmp"
MAPPING = Path(os.environ.get("LLM_MAPPING", str(RACINE / ".tmp-vague3/llm50_mapping.json")))
PREFIX = os.environ.get("LLM_PREFIX", "a")
OFFSET = int(os.environ.get("LLM_OFFSET", "0"))
SELECTION = os.environ.get("LLM_SELECTION", str(RACINE / ".tmp-vague3/llm50_selection2.json"))
WORKERS = int(os.environ.get("LLM_WORKERS", "5"))
MODEL = "google/gemini-4-carbon"

PROMPT = """Tu es un analyste musical expert. Analyse UNIQUEMENT l'audio ci-joint, en français, de façon détaillée et reproductible.
Contexte : rendu WAV TiMidity/General MIDI d'un fichier MIDI dont le titre et l'artiste ne te sont pas fournis, et que tu ne dois pas chercher à identifier. Ce N'EST PAS l'enregistrement original : pas de vraie voix, pas de mix d'origine. Décris seulement ce qui est entendu dans ce rendu. Horodatages (mm:ss), signale l'incertitude.
1. Identification : tempo BPM (méthode), mesure/pulsation, tonalité/mode, durée, caractère.
2. Structure section par section avec horodatages début/fin et changements de texture/densité/registre.
3. Mélodie principale (celle qui correspond au chant dans le MIDI) : ambitus, tessiture, contours par section, motifs, rapport aux phrases, culminants, degrés si sûr — pas de transcription inventée.
4. Harmonie par section : progressions, cadences, basses, modulations éventuelles entendues.
5. Rythme/groove : batterie audible, syncopes, entrées/sorties, contrastes.
6. Orchestration du rendu MIDI : rôles/familles audibles, doublages, artefacts GM/TiMidity.
7. Dynamique/texture du rendu, répétitivité, climax.
8. Paroles : l'audio est instrumental, dis-le, n'invente rien d'entendu.
9. Synthèse : 5 forces saillantes révélées par le rendu, 3 limites/artefacts, ce qu'il faudrait pour l'original.
10. Limites : certain/probable/incertain.
Précis, dense, en français. Vise une réponse complète mais pas interminable."""


def sha256_fichier(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for bloc in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def traiter(cle, i, total, chanson):
    code = chanson.get("code") or f"{PREFIX}{i+OFFSET:02d}"
    midi_path = BANQUE / f"{chanson['id']}.mid"
    if not midi_path.exists():
        print(f"[{code}] MIDI_ABSENT", flush=True)
        return code, "absent"
    wav_path = TMP / f"{code}.wav"
    api_path = TMP / f"{code}-api.wav"
    subprocess.run(["timidity", "-Ow", "-o", str(wav_path), str(midi_path)],
                   check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
                    "-ac", "1", "-ar", "22050", "-sample_fmt", "s16", str(api_path)], check=True)
    midi_sha = sha256_fichier(midi_path)
    b64 = base64.b64encode(api_path.read_bytes()).decode()
    payload = {"model": MODEL, "stream": True, "stream_options": {"include_usage": True},
               "messages": [{"role": "user", "content": [
                   {"type": "text", "text": PROMPT},
                   {"type": "input_audio", "input_audio": {"data": b64, "format": "wav"}}]}],
               "max_tokens": 32000, "temperature": 0.2,
               "reasoning": {"effort": "low", "exclude": True}}
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                 "X-Title": "AnaMu analyse aveugle banque"})
    print(f"[{code}] APPEL {MODEL} (worker demarre)", flush=True)
    t0 = time.time()
    n = 0
    usage = None
    md_path = SORTIE / f"{code}.md"
    json_path = SORTIE / f"{code}.json"
    ecrit = md_path.open("w", encoding="utf-8")
    try:
        with urllib.request.urlopen(req, timeout=900) as rep:
            for raw in rep:
                ligne = raw.decode("utf-8", "replace").strip()
                if not ligne.startswith("data:"):
                    continue
                data = ligne[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    obj = json.loads(data)
                except Exception:
                    continue
                if obj.get("usage"):
                    usage = obj["usage"]
                for ch in obj.get("choices") or []:
                    txt = (ch.get("delta") or ch.get("message") or {}).get("content") or ""
                    if txt:
                        ecrit.write(txt)
                        n += len(txt)
            ecrit.flush()
    except urllib.error.HTTPError as e:
        corps = e.read().decode("utf-8", "replace")
        print(f"[{code}] HTTP_ERROR {e.code} {corps[:300]}", flush=True)
        ecrit.close()
        if md_path.exists():
            md_path.unlink()
        return code, "erreur_http"
    except Exception as e:
        print(f"[{code}] ERREUR {type(e).__name__}: {str(e)[:150]}", flush=True)
        ecrit.close()
        if md_path.exists() and md_path.stat().st_size == 0:
            md_path.unlink()
        return code, "erreur"
    ecrit.close()
    elapsed = round(time.time() - t0, 1)
    side = {"code": code, "midi_sha256": midi_sha, "model": MODEL,
            "prompt": "aveugle_sans_titre_ni_artiste_ni_metadonnees",
            "elapsed_s": elapsed, "chars": n, "usage": usage}
    json_path.write_text(json.dumps(side, ensure_ascii=False, indent=1), encoding="utf-8")
    api_path.unlink(missing_ok=True)
    wav_path.unlink(missing_ok=True)
    print(f"[{code}] FINI chars={n} elapsed={elapsed}s", flush=True)
    return code, "fini"


def main():
    selection = json.loads(Path(SELECTION).read_text(encoding="utf-8"))
    SORTIE.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    mapping = {}
    if MAPPING.exists():
        mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    for i, chanson in enumerate(selection, 1):
        mapping[chanson.get("code") or f"{PREFIX}{i+OFFSET:02d}"] = {"source_id": chanson["id"], "source": chanson.get("source"),
                                      "titre": chanson.get("titre_reel") or chanson.get("titre"),
                                      "artiste": chanson.get("artiste_reel") or chanson.get("artiste")}
    MAPPING.write_text(json.dumps(mapping, ensure_ascii=False, indent=1), encoding="utf-8")
    cle = json.loads(Path.home().joinpath(".local/share/opencode/auth.json").read_text(encoding="utf-8"))["openrouter"]["key"]
    total = len(selection)
    a_faire = []
    for i, chanson in enumerate(selection, 1):
        code = chanson.get("code") or f"{PREFIX}{i+OFFSET:02d}"
        md = SORTIE / f"{code}.md"
        js = SORTIE / f"{code}.json"
        if md.exists() and md.stat().st_size > 0 and js.exists():
            print(f"[{code}] DEJA_FAIT", flush=True)
        else:
            if md.exists():
                md.unlink()
            a_faire.append((i, chanson))
    print(f"PARALLELE workers={WORKERS} prefix={PREFIX} a_faire={len(a_faire)}/{total}", flush=True)
    faits = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futurs = {pool.submit(traiter, cle, i, total, ch): f"{PREFIX}{i:02d}" for i, ch in a_faire}
        for fut in as_completed(futurs):
            code, statut = fut.result()
            faits += 1
            print(f"PROGRESSION {faits}/{len(a_faire)} ({code} {statut})", flush=True)
    print("BATCH TERMINE", flush=True)


if __name__ == "__main__":
    main()
