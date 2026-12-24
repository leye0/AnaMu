#!/usr/bin/env python3
"""Générateur LLM aval : brief musical anglais -> prose type analyse aveugle.

Contrat :
- prompt **aveugle** : aucun titre, artiste ou métadonnée identifiante ;
- entrée unique : le **brief musical anglais déterministe** produit par
  ``anamu_analysis.musical_brief`` depuis le paquet culturel — jamais le
  JSON brut du moteur (zéro tick, canal, numéro de programme, hash) ;
- gabarit 10 rubriques du §3.1 de ``new_chantiers.md`` ;
- garde-fous écrits : fait du brief ou limite nommée ; instruments =
  sons déclarés en langage courant ; piste ≠ voix chantée sans paroles
  horodatées ; centres concurrents présentés ; densité encodée ≠ climax.

Modèle par défaut : meta/muse-ember-1.1 via OpenRouter — rédaction
texte seul depuis le brief, aucune analyse audio n'est demandée au
modèle (les aveugles de référence audio étaient en Gemini Carbon ;
le batch est donc mixte et documenté comme tel). Clé lue dans
``~/.local/share/opencode/auth.json`` (jamais en argument).
Sortie : ``<code>-depuis-culturel.md`` + sidecar ``.json``.
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE / "analysis"))

MODEL_DEFAUT = "meta/muse-ember-1.1"

PROMPT = """You are a music analyst. Below is a MUSICAL BRIEF in English: facts extracted from a file by an analysis engine, already translated into plain musical language. Write ONLY from this brief.

Hard rules:
- Blind: no title or artist is given; do not try to identify the work.
- Musical language only. NEVER mention ticks, channels, tracks, MIDI or program numbers, hashes, JSON, field names, observation ids or detector names — or any internal representation. NEVER use the words "file" or "declared": the subject is always the music, never a container. Use mm:ss times only.
- Instruments: name sounds directly in plain words (for example "violins enter", "a bright synth lead"); never claim a live instrument was heard, and never assign a sung voice unless lyric phrases are listed in the brief.
- Harmony: present the decided centre exactly as the brief states it; keep alternative centres open; an arrival is not a proven cadence unless the brief says so.
- Density describes the encoding, not loudness or a perceived climax: phrase conditionally.
- If a fact is not in the brief, write a named limit sentence instead of inventing it.

Produce a complete analysis in English with these 10 numbered sections:
1. Identification (written tempo, meter, duration, character bounded to the facts)
2. Structure, section by section (timed)
3. Melody and lines (range, motifs, dated peaks)
4. Harmony (timed chord cycles, degrees under the decided centre or alternatives kept open)
5. Rhythm and groove (drum sounds and measured backbeat if present)
6. Orchestration and sounds (plain instrument names)
7. Dynamics, texture and climax (timed density, conditional)
8. Lyrics (dated phrases if present; otherwise a named limit)
9. Critical synthesis (forces and limits drawn only from the facts above)
10. Certainty level (established / probable / not established, from the brief's limits)

Dense, precise English. mm:ss timestamps throughout. No fact absent from the brief."""


def appeler(cle: str, brief: str, modele: str):
    payload = {
        "model": modele,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "text", "text": "MUSICAL BRIEF (English):\n" + brief}]}],
        "max_tokens": 16000, "temperature": 0.2, "stream": True,
        "stream_options": {"include_usage": True},
        "reasoning": {"effort": "low", "exclude": True},
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                 "X-Title": "AnaMu texte depuis brief musical"})
    texte, usage = [], None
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
                texte.append(txt)
    return "".join(texte), usage


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("lecture_json", type=Path, help="lecture.json du moteur (compact ou non)")
    ap.add_argument("--code", default=None, help="code de sortie (défaut: stem de lecture_json)")
    ap.add_argument("--out-dir", type=Path, default=RACINE / "corpus/pop/genre/analyses-depuis-culturel")
    ap.add_argument("--modele", default=MODEL_DEFAUT)
    args = ap.parse_args()

    from anamu_analysis.cultural_elements import transform_file
    from anamu_analysis.musical_brief import musical_brief

    paquet = transform_file(args.lecture_json)
    brief = musical_brief(paquet)
    code = args.code or args.lecture_json.stem
    print(f"[{code}] brief musical: {len(brief)} octets, rubriques couvertes "
          f"{sum(1 for s in paquet['couverture_rubriques_gemini'].values() if s['statut']=='couverte')}/10",
          flush=True)
    cle = json.loads(Path.home().joinpath(".local/share/opencode/auth.json").read_text(encoding="utf-8"))["openrouter"]["key"]
    t0 = time.time()
    print(f"[{code}] APPEL {args.modele}", flush=True)
    texte, usage = appeler(cle, brief, args.modele)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"{code}-depuis-culturel.md").write_text(texte, encoding="utf-8")
    side = {"code": code, "entree": str(args.lecture_json),
            "brief_octets": len(brief), "modele": args.modele,
            "prompt": "aveugle_depuis_brief_musical_anglais_sans_titre_ni_artiste",
            "elapsed_s": round(time.time() - t0, 1), "chars": len(texte),
            "usage": usage}
    (args.out_dir / f"{code}-depuis-culturel.json").write_text(
        json.dumps(side, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{code}] FINI chars={len(texte)} elapsed={side['elapsed_s']}s -> {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
