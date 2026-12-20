# Concurrence spectrale au cours des notes et retour du même matériau

## Exécution réelle

Deux fichiers MIDI intégraux, empreintes Git recalculées :
- AR-201/grille-voicing-jazz.mid : 5a549ee5fd57178a96ec76b8b88ae3b376b0535b ; SHA-256 ee72fc8dfefbfc8ce9ed649cce01587f8bed459c813c3dd6c6c81e44f4770e23 ; 136 attaques, toutes retenues.
- OCWPR-366/exemple.mid : 9747c4bc404c3adcf9c82325c0dd89aaf2cfd416 ; SHA-256 766176735d5da74c4c61b65be74e6c4e1ceee5c84bfd9e5aee0a0c7a7b6ee7de ; 120 attaques, toutes retenues.

Le réseau Git direct ne se résout pas. Les fichiers sources intégraux `midi_io.py` (7aa93f64995d5b80156998184184f7957531df99), `spectral_pitch.py` (bf1c05924969a1c20c694ba76333063cc7b58d3e), `layer_exposure.py` (95e2a7513181c623645be1d8251cf20d4a71cf39) et le parent `spectral_voicing.py` (46f19a8cc9e92dad3d3c366f24ce9124bbe3b4d3) ont été reconstruits localement puis vérifiés par git hash-object. Le nouveau `note_exposure.py` (30d0dbd74b811a7dc6f1ed6b69e68b6c52d205fa) et le fichier modifié `spectral_voicing.py` (7ce333f74fad70b4bb3a7defffb2e8b7f4ca2018) ont été exécutés ensemble via le véritable `read_midi(...,'gm1')` et `analyze_spectral_voicing`. Le seul adaptateur local knowledge fournit SHA-256 et refuse la compilation du corpus. Les deux MIDI ont 480 PPQ, aucun avertissement. Rapports JSON stricts de 9 931 466 et 4 693 067 octets. Aucune écoute, génération, suite de tests ou modification de CI. La compilation intégrale et le parcours général `analyse` ne sont pas exécutés.

Les configurations `note-phase-jazz.json` (339ab60ab953ea421186a2b6831eab46b6714b0a) et `note-phase-doubling.json` (2ca9e4cddf74b916de7a75cf09efe63cf9fbe47c) dérivent des configurations d'ensemble existantes (empreintes intégrales également vérifiées), avec quatre phases de gate et comparaisons A/B, A/retour lorsque disponible. Trois scénarios par entrée (full, quiet, H1), mêmes profils explicités dans layer-ensemble-execution.md. Le seuil de proximité est une unité ERB-rate. 492 profils de notes sur les six scénarios, dont 384 complets (128 notes cibles par scénario, plus 36 profils piano polyphoniques incomplets). Les mêmes événements cibles sont réévalués dans les scénarios ; ces nombres ne désignent pas 492 notes distinctes.

## Contrat de raisonnement

L'indice conjoint est repris des trames de layer_exposure ; une phase intègre les masses cibles et la somme pondérée par l'intersection des ticks. Les notes sont divisées en quatre intervalles de gate demi-ouverts à la résolution d'un tick, frontières au plancher. Les phases sans concurrence peuvent être mesurées à zéro ; les phases avec plusieurs notes cibles actives, bloquées, manquantes ou sans masse mesurable restent incomplètes. Chaque retrait marginal utilise la même masse et le même support de phase ; les identifiants concurrents et leur durée de coactivité sont conservés. Un score d'accord n'est jamais attribué à chacune de ses notes. Les moyennes par phase de section comptent les seules notes entièrement mesurées, à poids égal, pas les ticks ou la masse de toute la section. Les comptes hausse/baisse utilisent le dernier moins le premier quart avec tolérance numérique 1e-9, non un seuil perceptif ; ils n'impliquent pas une évolution monotone. Une comparaison appariée exige mêmes dates relatives, durées, hauteurs et vélocités, durées de spans identiques, aucune traversée de frontière ni signature dupliquée. L'invariance peut être refusée indépendamment de la disponibilité de mesures.

## Jazz : même matériau, concurrence temporelle et réaffectation

16 notes de sax par bloc, toutes appariées et mesurées sous les trois scénarios. L'indice par quart ci-dessous est la moyenne égale par note.

| Scénario / bloc | Quart 1 | Quart 2 | Quart 3 | Quart 4 |
|---|---:|---:|---:|---:|
| full A et B | 0,594430 | 0,597551 | 0,588100 | 0,459211 |
| quiet A | 0,131643 | 0,144399 | 0,137139 | 0,092186 |
| quiet B | 0,594430 | 0,594314 | 0,584359 | 0,453187 |
| H1 A | 0,282755 | 0,288822 | 0,285355 | 0,221844 |
| H1 B | 0,594430 | 0,595654 | 0,585756 | 0,455344 |

Full : les 64 indices appariés A/B sont exactement identiques. Quiet : différence maximale sur un quart apparié 0,665974 ; H1 : 0,402895. Les deux blocs présentent 14 diminutions dernier moins premier quart, une hausse et une stabilité dans chacun des trois scénarios. La conservation sous full dépasse donc la seule moyenne globale et ne signifie pas que le rôle des pupitres soit invariant.

Exemple local full : saxophone ré, touche 62, `track:2:event:8`, ticks [1680,1900), après un intervalle de -2 demi-tons et un silence de 260 ticks sur sa piste. Quatre quarts de 55 ticks ; indice conjoint 0,719769 / 0,719769 / 0,672009 / 0,053022. Retrait du piano : 0,525355 / 0,525355 / 0,477596 / 0 ; les événements piano track:3:event:2, :3 et :4 sont coactifs 55/55/50/0 ticks. Retrait de la basse : 0,030640 / 0,030640 / 0,045528 / 0,053022 ; la basse n'occupe que 15 ticks du dernier quart. Ce sont les changements de voisinage des couches écrites, pas une décroissance d'enveloppe du saxophone. Le retrait marginal n'est ni une part additive ni un effet acoustique prouvé.

Cible supplémentaire piano dans le même MIDI : 12 notes en A, 24 en B, zéro profil complet car les gates se superposent. La comparaison exacte A/B est refusée (matériau différent). Aucun score individuel de ces accords n'est inventé.

## Doublure : la note stable peut recevoir une concurrence croissante

Clarinette conservée à l'identique (16 notes par bloc), flûte de contour différent en B, retour A exact des deux lignes. Scénario full :

| Cible / bloc | Quart 1 | Quart 2 | Quart 3 | Quart 4 |
|---|---:|---:|---:|---:|
| Clarinette A et retour | 0,107873 | 0,085570 | 0,092934 | 0,076923 |
| Clarinette B | 0,203770 | 0,181474 | 0,188853 | 0,173319 |
| Flûte A et retour | 0,057570 | 0,055075 | 0,061014 | 0,056365 |
| Flûte B | 0,146893 | 0,144047 | 0,149236 | 0,144217 |

Les 16 notes de clarinette A/B sont strictement appariées, tandis que la comparaison stricte A/B de la flûte est refusée ; A/retour est exact pour les deux lignes sous les trois scénarios, toutes les différences de phase égales à zéro. La variation moyenne A/B de la clarinette sous full est environ +0,096 par phase ; quiet la réduit à environ +0,00365 et H1 à +0,022. Les 16 notes de clarinette par bloc comptent 7 diminutions, une hausse et huit stables dans chaque scénario.

Clarinette fa 65, track:1:event:38, [8400,9030) en B : indice 0,147451 / 0,232291 / 0,338754 / 0,338754. Le retrait de la flûte reste proche de 0,136, alors que celui du violoncelle passe de 0,011361 à 0,202664 ; les événements track:3:event:18 puis :20 changent en cours de gate. Le mouvement de la concurrence ne se réduit donc pas à l'autre ligne doublée, ni à une modification de hauteur de la note cible.

## Analyse et composition

Les mêmes relations évaluent la protection temporelle d'une cible explicitement choisie, le décalage des soutiens, la durée de leur chevauchement et les changements d'affectation sur un retour exact. Les preuves écrites, les hypothèses spectrales et les éventuelles observations d'écoute demeurent distinctes. Les scénarios emploient des profils constants sur chaque gate : pas d'enveloppe temporelle, d'attaque acoustique, de phase sonore, de résonance, de ségrégation auditive ou de seuil de masquage réel. Aucun choix automatique de premier plan. Le contour et les intervalles de source ne prouvent pas la segmentation de phrases ; des transformations thématiques non exactes restent à traiter par les mécanismes motiviques existants.

Reproduction depuis un checkout complet, via la commande existante spectral-voicing et les configurations publiées (les exécutions décrites utilisent directement sa fonction de calcul, pas la CLI entière).
