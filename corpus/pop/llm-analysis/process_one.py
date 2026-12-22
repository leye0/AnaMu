import json, base64, os, sys, time, subprocess, hashlib, urllib.request, urllib.error
import mido
slug = sys.argv[1]
base_items = os.path.expanduser("~/projects/anamu-data/pop/lot-01/items")
outdir = os.path.abspath("corpus/pop/llm-analysis")
wavdir = os.path.join(outdir, "wav"); apidir = os.path.join(outdir, "api")
os.makedirs(wavdir, exist_ok=True); os.makedirs(apidir, exist_ok=True)
src = os.path.join(base_items, slug)
meta = json.load(open(os.path.join(src, "metadata.json")))
title = meta.get("title", slug); artist = meta.get("artist", "")
midi_path = os.path.join(src, "score.mid")
mid = mido.MidiFile(midi_path)
notes = sum(1 for t in mid.tracks for m in t if m.type=='note_on' and m.velocity>0)
print(f"[{slug}] DEBUT {artist} - {title} duree_midi={mid.length:.1f}s tracks={len(mid.tracks)} notes={notes}", flush=True)
md_path = os.path.join(outdir, slug + ".md")
meta_path = os.path.join(outdir, slug + ".json")
if os.path.exists(md_path) and os.path.getsize(md_path) > 0:
    print(f"[{slug}] DEJA_FAIT chars={os.path.getsize(md_path)}", flush=True); sys.exit(0)
wav_path = os.path.join(wavdir, slug + ".wav")
if not (os.path.exists(wav_path) and os.path.getsize(wav_path) > 0):
    subprocess.run(["timidity","-Ow","-o",wav_path,midi_path], check=True)
print(f"[{slug}] WAV_OK {wav_path}", flush=True)
api_path = os.path.join(apidir, slug + ".wav")
subprocess.run(["ffmpeg","-y","-v","error","-i",wav_path,"-ac","1","-ar","22050","-sample_fmt","s16",api_path], check=True)
key = json.load(open(os.path.expanduser("~/.local/share/opencode/auth.json")))["openrouter"]["key"]
prompt = f"""Tu es un analyste musical expert. Analyse UNIQUEMENT l'audio ci-joint, en français, de façon détaillée et reproductible.
Contexte : rendu WAV TiMidity/General MIDI du MIDI "{title} — {artist}" ({notes} notes, {len(mid.tracks)} pistes, duree MIDI {mid.length:.0f}s). Ce N'EST PAS l'enregistrement original : pas de vraie voix, pas de mix d'origine. Sépare "entendu dans le rendu" de "connu par ailleurs". Horodates (mm:ss), signale l'incertitude.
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
b64 = base64.b64encode(open(api_path,'rb').read()).decode()
print(f"[{slug}] AUDIO_OK b64={len(b64)} APPEL google/gemini-4-carbon...", flush=True)
payload = {"model":"google/gemini-4-carbon","stream":True,"stream_options":{"include_usage":True},
 "messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"input_audio","input_audio":{"data":b64,"format":"wav"}}]}],
 "max_tokens":32000,"temperature":0.2,"reasoning":{"effort":"low","exclude":True}}
req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(payload).encode(),
    headers={"Authorization":f"Bearer {key}","Content-Type":"application/json","X-Title":"AnaMu Gemini4Carbon batch"})
t0=time.time(); n=0; usage=None
fo=open(md_path,"w")
try:
    with urllib.request.urlopen(req, timeout=900) as r:
        print(f"[{slug}] HTTP {r.status} elapsed={round(time.time()-t0,1)}s", flush=True)
        for raw in r:
            line=raw.decode('utf-8','replace').strip()
            if not line.startswith("data:"): continue
            data=line[5:].strip()
            if data=="[DONE]": break
            try: obj=json.loads(data)
            except Exception: continue
            if obj.get("usage"): usage=obj["usage"]
            for ch in obj.get("choices") or []:
                txt=(ch.get("delta") or ch.get("message") or {}).get("content") or ""
                if txt:
                    fo.write(txt); fo.flush(); n+=len(txt)
                    if n%4000<100: print(f"[{slug}] ...{n} chars {round(time.time()-t0,1)}s", flush=True)
except urllib.error.HTTPError as e:
    body=e.read().decode('utf-8','replace')
    print(f"[{slug}] HTTP_ERROR {e.code} {body[:4000]}", flush=True); fo.close(); os.remove(md_path); sys.exit(1)
fo.close()
elapsed=round(time.time()-t0,1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
side={"slug":slug,"title":title,"artist":artist,"source_midi":midi_path,"midi_sha256":sha(midi_path),
 "midi_duration_s":round(mid.length,2),"tracks":len(mid.tracks),"notes":notes,
 "wav":wav_path,"wav_sha256":sha(wav_path),"model":"google/gemini-4-carbon",
 "elapsed_s":elapsed,"chars":n,"usage":usage,"md":md_path}
json.dump(side, open(meta_path,"w"), ensure_ascii=False, indent=2)
os.remove(api_path)
print(f"[{slug}] FINI chars={n} elapsed={elapsed}s usage={usage} md={md_path} api_wav_supprime", flush=True)
