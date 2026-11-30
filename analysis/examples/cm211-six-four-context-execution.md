# Exécution musicale — trois sixtes et quartes de CM-211

Source musicale : `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid`, blob Git `903eba91fc5867c8d6389a128cdbb040e8fef521`. Source de connaissance : CM-211, sections « Trois sixtes et quartes, trois fonctions » et « Q3 — Conduite des voix ». 

Le 29 novembre 2026, le fichier MIDI original (1464 octets, cinq pistes, 480 PPQ) a été décodé par mido. Les 108 attaques appariées ont donné 27 tranches de touches actives. Le module Python `voice_leading.py` (blob Git `580ca1443f70dc4dfc92dd2bed265fedbd14338a`) a été exécuté directement sur les lignes sources et leurs tranches contiguës. Ce parcours local ciblé n'est pas une exécution de la CLI complète, ni une suite de tests.

| Mesure absolue | Tranche en ticks | Lecture calculée et justification |
|---|---|---|
| 7 | 11520–12480 | Cadentielle candidate : sol stable, do→si et mi→ré, puis arrivée compatible avec do en position fondamentale. |
| 16 | 29760–30720 | De passage candidate : basse do→ré→mi (+2, +2 demi-tons), retour de la collection initiale. |
| 25 | 47040–48000 | De pédale candidate : do stable, sol→la→sol et mi→fa→mi. Une lecture cadentielle concurrente présente également 4→3 et 6→5, mais elle est moins soutenue par le retour exact aux lignes précédentes et l'absence d'une arrivée tonique ultérieure compatible. |

Les trois tranches correspondent respectivement aux attaques `track:1:event:17` à `track:4:event:17`, `track:1:event:37` à `track:4:event:37` et `track:1:event:55` à `track:4:event:55`. La lecture de la troisième variante montre pourquoi une figure ou sa seule résolution ne suffit pas à établir sa fonction.

La relation commune prend des lignes explicites et des hauteurs, indépendamment du MIDI. La future composition pourra évaluer ses propres réalisations selon ces mêmes mouvements et relations; aucun générateur n'a été créé.

Limites : correspondance des pistes/canaux comme hypothèse de ligne, graphies non interprétées, pas de preuve de clôture perceptive ni de généralisation. Le moteur principal appelle désormais cette relation et expose les candidats et leurs événements. La compilation intégrale de la connaissance et le parcours CLI restent à vérifier dans un checkout complet, indisponible dans cette session.
