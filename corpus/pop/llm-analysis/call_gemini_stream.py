import json, base64, os, urllib.request, urllib.error, time, sys
print("START", flush=True)
key=json.load(open(os.path.expanduser("~/.local/share/opencode/auth.json")))["openrouter"]["key"]
audio_path="/tmp/opencode/gemini-taylor/blankspace_api.wav"
out_md="/tmp/opencode/gemini-taylor/gemini4carbon_blankspace.md"
prompt = """Tu es un analyste musical expert. Analyse UNIQUEMENT l'audio ci-joint, en français, de façon détaillée et reproductible.
Contexte : rendu WAV TiMidity/General MIDI du MIDI "Blank Space — Taylor Swift" (3558 notes, 14 pistes). Ce N'EST PAS l'enregistrement original : pas de vraie voix, pas de mix d'origine. Sépare "entendu dans le rendu" de "connu par ailleurs". Horodates (mm:ss), signale l'incertitude.
1. Identification : tempo BPM (méthode), mesure/pulsation, tonalité/mode, durée, caractère.
2. Structure section par section avec horodatages début/fin et changements de texture/densité/registre.
3. Mélodie principale (chant MIDI) : ambitus, tessiture, contours par section, motifs, rapport aux phrases, culminants, degrés si sûr — pas de transcription inventée.
4. Harmonie par section : progressions, cadences, basses, modulations éventuelles entendues.
5. Rythme/groove : batterie audible, syncopes, entrées/sorties, contrastes.
6. Orchestration du rendu MIDI : rôles/familles audibles, doublages, artefacts GM/TiMidity.
7. Dynamique/texture du rendu, répétitivité, climax.
8. Paroles : l'audio est instrumental, dis-le, n'invente rien d'entendu.
9. Synthèse : 5 forces saillantes révélées par le rendu, 3 limites/artefacts, ce qu'il faudrait pour l'original.
10. Limites : certain/probable/incertain.
Précis, dense, en français. Vise une réponse complète mais pas interminable."""
b64=base64.b64encode(open(audio_path,'rb').read()).decode()
print(f"AUDIO_OK bytes_b64={len(b64)}", flush=True)
payload={"model":"google/gemini-4-carbon","stream":True,"stream_options":{"include_usage":True},
 "messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"input_audio","input_audio":{"data":b64,"format":"wav"}}]}],
 "max_tokens":32000,"temperature":0.2,"reasoning":{"effort":"low","exclude":True}}
req=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(payload).encode(), headers={"Authorization":f"Bearer {key}","Content-Type":"application/json","X-Title":"AnaMu Gemini4Carbon test"})
t0=time.time(); n=0
fo=open(out_md,"w")
try:
    with urllib.request.urlopen(req, timeout=900) as r:
        print("HTTP", r.status, "elapsed", round(time.time()-t0,1), flush=True)
        for raw in r:
            line=raw.decode('utf-8','replace').strip()
            if not line: continue
            if line.startswith("data:"):
                data=line[5:].strip()
                if data=="[DONE]": print("DONE_SSE", flush=True); break
                try: obj=json.loads(data)
                except Exception: continue
                if obj.get("usage"): print("USAGE", obj["usage"], flush=True)
                for ch in obj.get("choices") or []:
                    delta=(ch.get("delta") or ch.get("message") or {})
                    txt=delta.get("content") or ""
                    if txt:
                        fo.write(txt); fo.flush(); n+=len(txt)
                        if n%2000<50: print(f"...{n} chars, {round(time.time()-t0,1)}s", flush=True)
except urllib.error.HTTPError as e:
    print("HTTP_ERROR", e.code, e.read().decode('utf-8','replace')[:4000], flush=True); sys.exit(1)
finally:
    fo.close()
print(f"FINI chars={n} elapsed={round(time.time()-t0,1)}s saved={out_md}", flush=True)
