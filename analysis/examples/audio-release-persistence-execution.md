# Caisse claire : durée de commande et persistance numérique

## Source et limites du parcours

CM-343, étude « O6 — snare : deux durées de note MIDI n'établissent pas deux durées de son » et section « De la commande à la résonance : deux banques, gain commun (18 novembre 2026) ». Le [manifeste antérieur](../../docs/data/percussion-resonance-2026-11-18.json) indique FluidSynth 2.4.4, gain 0,72 commun, sans réverbération ni chorus, et décrit des mesures PCM avant encodage. Les observations ci-dessous sont nouvelles et portent sur le PCM **décodé de fragments MP3**, pas sur ce PCM original.

- MIDI complet `docs/courses/berklee/CM-343/caisse-noteoff-court-long-reverberation-inconnue.mid`, blob Git `483d07b84e6a2fbc94004a63c17adb967b3ff3b0`, SHA-256 `c736cc7fde96ab08003bd66e980fce08d4fd341d7550843c216b854f3e661e7f`. 32 attaques, 108 BPM nominal (555556 µs/noire), PPQ 480, première note `track:1:event:1`, canal 9, touche GM38, vélocité 100, Note Off tick 45. Le SysEx de reset n'est pas interprété; le profil gm1 est déclaré. Pas d'ambiguïté d'appariement de cette note.
- GeneralUser GS : fichier `caisse-noteoff-court-long-reverberation-inconnue-generaluser-gain072.mp3`, blob source `60c88d6d994f10192043f69ab0aa627615fe0a9a`, 250278 octets; fragment [130,3891) (12 trames incluant Info), FNV-1a 32 bits `d9d8be98`, SHA-256 `d879afd4549c9734e99482b315f7a7839068fa8571c32f79f8d6b45379a8f1b0`.
- TimGM6mb : fichier `caisse-noteoff-court-long-reverberation-inconnue-timgm-gain072.mp3`, blob source `81c97add90486e8b93c1d11cfc5783b1d6e8cf71`, 250272 octets; fragment [124,3885), FNV-1a `602a4934`, SHA-256 `1b3f6f8547e46f5fc3ac70d4b5af4c3019ce86f949c40e7462f9785ee6966466`.

Les octets sont récupérés par le connecteur GitHub et les FNV vérifiés après transfert local. FFmpeg 7.1.5 décode chaque fragment en 11567 échantillons par canal, stéréo, 44100 Hz, soit 262,290 ms. La longueur annoncée par Info pour le fichier complet n'est pas utilisée comme longueur de données. Le dépôt intégral n'est pas accessible dans l'environnement d'exécution (DNS); seuls les fragments sont vérifiés et décodés. Pas d'écoute humaine, pas de mesures de sonie. Les deux extraits contiennent uniquement la première attaque nominale sur les 32; ils ne permettent pas de mesurer à nouveau le bloc de gate 380 ticks.

## Spécification commune

```json
{
  "midi_clock": {"audio_seconds_at_midi_tick_zero": 0},
  "gate_profiles": [{
    "id": "first_snare_gate",
    "note_id": "track:1:event:1",
    "horizon_seconds_after_attack": 0.25,
    "reference_seconds_after_attack": [0, 0.04],
    "thresholds_db": [-25, -40],
    "window_ms": 10,
    "hop_ms": 2,
    "run": 3
  }],
  "windows": [
    {"id": "postrelease_60_120ms", "seconds": [0.06, 0.12]},
    {"id": "late_200_250ms", "seconds": [0.2, 0.25]}
  ]
}
```

Décalage zéro déclaré d'après le repère de section du manifeste, non estimé ni calibré. Relâchement projeté à 183750147/80000 échantillons, arrondi à 2297 (52,086 ms); horizon 11025 échantillons (250 ms). La prochaine attaque MIDI est à environ 555,556 ms. Moyenne des puissances des deux canaux, pas de somme mono. Les 31 autres attaques sont hors du signal décodé. Les seuils sont **conventions de mesure relatives**, pas des seuils auditifs. Les observations terminales concernent seulement les trames complètes disponibles (dernier centre à environ 244,66 ms).

## Résultats calculés

| Mesure | GeneralUser | TimGM |
|---|---:|---:|
| RMS pendant la commande | -20,018 dBFS | -21,364 dBFS |
| RMS après Note Off jusqu'à 250 ms | -40,450 dBFS | -35,768 dBFS |
| Part de l'énergie observée après Note Off | 3,326 % | 12,111 % |
| RMS 60–120 ms | -37,817 dBFS | -31,912 dBFS |
| RMS 200–250 ms | -53,233 dBFS | -109,949 dBFS |
| Début de la suite terminale sous -25 dB, après Note Off (centre de trame) | 70,850 ms | 74,841 ms |
| Début de la suite terminale sous -40 dB, après Note Off (centre de trame) | Non établi | 118,741 ms |

La référence RMS de crête vaut 0,146092 pour GeneralUser et 0,133331 pour TimGM. Le seuil -40 dB n'est pas établi pour GeneralUser dans les trames disponibles; le moteur n'extrapole pas. L'écart tardif (-56,716 dB TimGM moins GeneralUser) est une mesure sur le signal décodé, dont les valeurs proches de zéro peuvent être affectées par l'encodage. Il ne constitue pas une mesure de différence audible.

Le même relâchement nominal coïncide avec deux distributions temporelles différentes. TimGM contient davantage d'énergie postérieure au Note Off dans ce span, mais moins de signal à sa fin. Ni une fraction d'énergie ni un seuil unique ne définissent une durée musicale, une résonance physique ou un geste. Le contraste long/court gate déjà mesuré dans le manifeste reste une preuve documentaire distincte, non recalculée ici.

## Exécution

Exécution de `analyze_audio` avec le lecteur MIDI gm1, les fichiers audio récupérés et la spécification commune sur les deux fragments. Les rapports JSON ont été écrits localement avec sérialisation stricte des nombres finis. Le noyau `audio_persistence.py` et l'intégration `audio_relations.py` correspondent aux blobs `5e3d803c81d7b3c6a7495dadc9b132f605f797ae` et `ed4804e9a7b94d9f0c53f56d71fd6763b9c6e69a`. Le parcours complet `analyse` et la compilation du corpus n'ont pas été exécutés. Aucun nouveau morceau ni rendu audio, aucune suite de tests ou modification de CI; les sources existantes restent intactes.
