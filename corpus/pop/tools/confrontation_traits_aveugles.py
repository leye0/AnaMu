#!/usr/bin/env python3
"""Confronte les valeurs mesurables des traits calcules (L1) aux 50 analyses
aveugles (reference) : tempo ecrit median pondere, duree MIDI, signatures
metriques. Sortie console uniquement (aucun fichier produit)."""
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
traits = json.loads((RACINE / "corpus/pop/genre/traits-calcules-50.json").read_text(encoding="utf-8"))["resultats"]
blind_dir = RACINE / "corpus/pop/llm-analysis-blind50"


def duree_blind(txt):
    m = re.search(r"[Dd]ur[ée]e[^\n]{0,40}?(\d+):(\d{2})", txt)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def tempo_blind(txt):
    m = re.search(r"(\d{2,3})\s*BPM", txt)
    return int(m.group(1)) if m else None


rows = []
for code in sorted(traits):
    txt = (blind_dir / f"{code}.md").read_text(errors="ignore")
    ours_tempo = traits[code]["traits"]["meta.tempo_ecrit_mediane"]["valeur"]
    ours_duree = traits[code]["duree_midi_secondes"]
    sigs = traits[code]["traits"]["meta.signatures_metriques_ecrites"]["valeur"]["signatures"]
    rows.append((code, ours_tempo, tempo_blind(txt), ours_duree, duree_blind(txt),
                 sigs, sorted(set(re.findall(r"\b(\d+/\d+)\b", txt)))))

t_ok = sum(1 for _, ot, bt, *_ in rows if bt and ot and abs(ot - bt) / bt <= 0.10)
d_ok = sum(1 for _, _, _, od, bd, *_ in rows if bd and od and abs(od - bd) / bd <= 0.10)
m_ok = sum(1 for r in rows if r[6] and any(s in r[6] for s in r[5]))
print(f"tempo: accord ±10% sur {t_ok}/{len(rows)}")
print(f"duree: accord ±10% sur {d_ok}/{len(rows)}")
print(f"metrique: notre signature presente dans le texte aveugle sur {m_ok}/{len(rows)}")
print("\necarts tempo restants (ratio ours/blind hors 0,9-1,1) :")
for code, ot, bt, od, bd, sigs, bm in rows:
    if bt and ot and not (0.9 <= ot / bt <= 1.1):
        print(f"  {code} ours={ot} blind={bt} ratio={ot/bt:.2f}")
