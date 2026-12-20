# H26.g — Réduction irrégulière, appuis non répétés et excursions explicites

## Connaissance commune et opération

[MUTH-528 Q1–Q2](../../docs/courses/mcgill/MUTH-528.md) distingue surface, structure et niveaux d'appui; [MUTH-150 Q3](../../docs/courses/mcgill/MUTH-150.md) distingue tension mélodique et changement d'harmonie; [CM-211](../../docs/courses/berklee/CM-211.md) demande de tenir compte des notes prolongées et des arpèges. Les relations de H26 complètent le modèle de fond stable de H18, sans remplacer ses observations ni les mécanismes contrapuntiques. Les sources sont des fiches de matière accessible et comparateurs, pas une attestation de maîtrise intégrale des cours.

Le nouveau noyau `irregular_reduction.py` est appelé par `metric_reduction`, via les deux routes existantes MIDI GM1 et MusicXML. Il ne change aucune partition métrique antérieure. Sur les mesures de niveau zéro non résolues, il isole les séquences contiguës de grave enregistré stable, sans traverser le silence ou le changement de grave. Les coupes candidates correspondent aux limites des tranches effectivement observées: préfixes, suffixes, fenêtre entière, au moins trois tranches pour les coupes (fenêtre entière seule au-delà de 64 tranches, limite signalée). Pas de sélection d'une sous-fenêtre arbitraire intérieure. Les lectures d'un même noyau et d'un même mode sont élaguées par inclusion; les noyaux concurrents et les coupes qui ne s'incluent pas restent accessibles.

La connaissance réutilise les gabarits d'accords communs, `step` et `dominant_relation`. Toute classe du noyau doit être observée. Chaque événement extérieur au noyau doit être couvert par une trajectoire de passage conjoint monotone ou une excursion conjointe revenant à la hauteur d'origine (1–3 événements intérieurs, un ou deux demi-tons par mouvement, ligne source non ambiguë, événements attaqués et contigus, extrémités membres du noyau). Les notes intérieures doivent toutes être extérieures à ce noyau. Sinon cette réduction n'est pas proposée. Une basse indépendante peut être observée en parallèle de la collection supérieure, sans retirer toutes ses classes d'octave et sans imposer sa fonction. Les événements communs aux tranches prouvent une tenue de touche, non une résonance. Une accumulation sans cooccurrence de toutes les classes exige au moins trois dates d'attaque du noyau supérieur et une basse tenue, une récurrence existante ou des trajectoires explicites. Les identités et les hauteurs sont conservées; le moteur distingue les tranches qui n'ont pas de noyau compatible et les parties non couvertes par une interprétation particulière. Les comparaisons de noyaux et d'arrivées sont limitées aux extrémités qui se touchent. Aucun passage ne devient une progression unique et aucune voix n'est synthétisée. Ces contraintes peuvent servir à évaluer une future élaboration compositionnelle sans redéfinir la théorie.

## Exécution réelle

Noyaux Python identiques aux blobs publiés : `irregular_reduction.py` `0a2131af7222fc044af0978e0c9e1ffdc6c060fa`, `harmonic_reduction.py` `b5233a01952badbec6b7dd7c0d315708680bfb71`. Exécution ciblée du paquet local minimal déjà décrit dans [H26.d/f](harmonic-return-network-execution.md) et [H26.f](held-bass-arpeggio-six-four-execution.md), avec les mêmes six entrées intégrales (BWV 999 événements issus de l'adaptateur local déjà vérifié; BWV 846 adaptateur kern local; deux lecteurs MIDI et MusicXML natifs avec sweeps extraits). Deux MIDI intégraux supplémentaires, lus via le lecteur MIDI natif GM1, zéro avertissement :
- `corpus/opera/items/mutopia-1035-lesFetesDeRamire-16/score.mid`, blob Git recalculé `5457fb19a23b6d5e2d2c2e49b1d28b5b88d7f2f2`, 1886 octets, 120 attaques, 107 tranches, 119 fenêtres.
- `corpus/opera/items/mutopia-1035-lesFetesDeRamire-23/score.mid`, blob Git recalculé `0894db38179410e7ce246eab44490a50ec47828f`, 4230 octets, 427 attaques, 371 tranches, 161 fenêtres.

| Entrée | Contextes irréguliers | Lectures | Lectures avec ornements | Trajectoires distinctes | Comparaisons contiguës | Séquences sans appui |
|---|---:|---:|---:|---:|---:|---:|
| BWV 846 | 4 | 19 | 7 | 5 | 31 | 2 |
| Rameau 3 | 4 | 5 | 3 | 3 | 0 | 68 |
| Rameau 35 | 4 | 4 | 0 | 0 | 0 | 37 |
| CM-211 MusicXML | 0 | 0 | 0 | 0 | 0 | 7 |
| MTE-1221 MusicXML | 0 | 0 | 0 | 0 | 0 | 4 |
| BWV 999 | 37 | 60 | 0 | 0 | 0 | 260 |
| Rameau 16 | 2 | 8 | 7 | 5 | 0 | 38 |
| Rameau 23 | 18 | 28 | 5 | 3 | 18 | 73 |
| Total | 69 | 124 | 22 | 16 | 49 | 489 |

2 333 attaques, 1 762 tranches, 1 393 fenêtres métriques; une arrivée de dominante compatible (BWV 846 m.34–35), aucun dépassement du budget de coupe. Les comptes de lectures sont des alternatives et non des identifications correctes indépendantes; les trajectoires sont dédupliquées par séquence d'IDs dans chaque entrée. Les 489 séquences non résolues comprennent de nombreuses séquences brèves après changement de grave; pas une mesure d'erreur musicale. Les six entrées précédentes et deux nouvelles ont produit des JSON sérialisés. Aucun nouveau morceau, aucune suite de tests automatisés, aucun changement CI.

### Bach BWV 846

- M.23 (42240–44160) : la lecture diminuée complète la♭–si–ré–fa retrouve quatre attaques de do étrangères à ce noyau, chacune couverte par si–do–ré conjoint; les quatre racines chromatiques compatibles sont gardées. La lecture si diminué au-dessus de la♭ demeure concurrente. La symétrie ne prouve pas une graphie ou une fonction.
- M.28 (51840–53760) : la basse sol est distincte de la collection supérieure do–mi♭–fa♯–la (septième diminuée), sans suppression de la basse réelle. Quatre lectures de fondamentale, autres coupes préfixes conservées.
- M.33 (61440–63360) : fa majeur sur 61440–63000, coupe à 1560 ticks de la mesure (13/16 de sa longueur), reste 360 ticks explicitement hors de cette interprétation. Sur la mesure entière ré mineur 7 et fa majeur avec sixte sont deux lectures de la même collection. Ne pas appeler le ré ornement simplement parce qu'il contredit une triade de fa : pas de trajectoire conjointe complète justificative.
- M.34 (63360–65280) : sol7 supérieur sur do grave MIDI 36, note mi64 au tick 65040 dans fa65 (64920)–mi64–ré62 (65160), même spine 1, trois notes contiguës de 120 ticks. Noyau [2,5,7,11] ; mi extérieur expliqué sans supprimer l'événement `spine:1:row:598:token:1`. Triade de sol préfixe et si diminué en suffixe restent distincts. La comparaison avec do majeur m.35 (65280) par `dominant_relation` donne une arrivée compatible en do majeur, mouvement réel du grave 0. Les quatre comparaisons contiguës m.33→34 et deux m.34→35 restent accessibles, sans préférence arbitraire.
- M.26 et 30 demeurent non résolues : la répétition G–C–D–F ne donne pas de gabarit exact ou de passage/retour prouvé. Les lectures décalées de H26.f restent valides à leur échelle. Ne pas élargir artificiellement le vocabulaire pour effacer les abstentions.

### Rameau

Passage 3 : broderie 72–74–72 à 7680–8448, noyau diminué, et deux passages sur les fenêtres 10752–11328 et 34944–35712. Passage 23 : au span 17664–18432 le mouvement 67–69–70 est compatible avec deux noyaux (mi diminué et do7); à 29184–29952 la broderie 71–69–71 est compatible avec si diminué et sol7. La même relation de ligne ne fixe donc pas l'harmonie.

Passage 16 : sur 11136–12244, grave mi52, lecture de do♯ mineur [1,4,8] avec broderie et passage à deux notes intérieures sur la ligne track:1:channel:1 :
- do♯61, 11136–11712, `track:1:event:100`;
- ré62, 11712–11904, `track:1:event:102`;
- do♯61, 11904–12096, `track:1:event:104`;
- si59, 12096–12192, `track:1:event:106`;
- la57, 12192–12240, `track:1:event:108`;
- sol♯56, 12240–12244, `track:1:event:110`.

La durée terminale très brève est celle du MIDI, pas un appui perceptif certifié. Les lectures la majeur, do♯ mineur 7, mi avec sixte et la maj7 restent concurrentes selon leurs coupes et leurs notes de noyau; la présence d'une trajectoire à plusieurs notes n'impose pas do♯ mineur. Ceci établit une réduction candidate à plus de trois événements, pas une réduction schenkerienne.

## Clôture bornée

H26.g clos dans le périmètre des appuis non répétés sur grave enregistré stable, coupes aux limites de surface, noyaux exacts, notes étrangères explicables par passages et excursions conjointes bornées, superpositions sur grave indépendant, comparaisons contiguës et abstentions. Une résolution 6/4 sur lignes après excursion non conjointe, retards/appoggiatures et autres dissonances stylistiquement motivées demandent les relations spécialisées H18 et le contrepoint. Les chemins franchissant un changement de grave, de registre ou une ambiguïté de ligne ne sont pas promus par ce noyau. H26.h/i, hiérarchie formelle, parcours natifs complets et CLI globale restent ouverts. Pas d'écoute ni de validation musicologique indépendante; le terminal ne résout pas GitHub, donc seuls les mécanismes ciblés et lecteurs indiqués ont été exécutés. Les huit entrées sont préexistantes, et les modules communs sont préservés.
