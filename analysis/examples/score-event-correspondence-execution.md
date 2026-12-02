# Correspondances exactes partition–MIDI : evidence et limites

Base examinée : 4a6dc93aee6fd5fb655086711d6cda56ba8d0793. Domaine représentation, sans changer le lecteur, les détecteurs ou les anciens compteurs du rapport.

## Sources pédagogiques et contrat

- MTE-1221 : « meme-touche-fa-diese-sol-bemol » : la touche MIDI ne suffit pas à décider entre les graphies enharmoniques et leurs fonctions.
- CM-343 : « Peaux en relais » : le montage proposé à trois exécutants et le MIDI ne codent pas la même notion de durée.
- Un groupe est défini par (type pitched/unpitched, onset rationnel en noires, touche MIDI nominale). Les identifiants des deux sources restent distincts. Un singleton est une correspondance de coordonnées, jamais une preuve de voix, d'identité ou de geste.
- Une cardinalité de n contre m autorise au plus min(n,m) paires et laisse au moins n-min(n,m) et m-min(n,m) attaques non appariées. Aucune permutation arbitraire n'est sélectionnée.
- Lorsque les gates MIDI sont fiables et les durées connues, les sous-groupes de durée exacte permettent de calculer le maximum de paires de durée égale, et la borne minimale de désaccords parmi les appariements de cardinalité maximale. Sinon les preuves de durée restent nulles. Une durée écrite n'est pas une durée acoustique.

## Exécution sur les sources existantes

| Étude | Attaques écrites | Attaques MIDI | Paires maximales | Durées égales maximales | Désaccords minimaux |
|---|---:|---:|---:|---:|---:|
| MTE-1221 | 64 | 64 | 64 | 64 | 0 |
| CM-343 | 288 | 288 | 288 | 0 | 288 |

Sources exactes récupérées via le connecteur :

- docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml (blob 4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094)
- docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid (blob 17700a57c7d95f4dfb825c63042113fa8970d928)
- docs/courses/berklee/CM-343/partition-peaux-trois-interpretes.musicxml (blob 239c47e03e46dfe7de1ef46c763ad57cab7f3d19)
- docs/courses/berklee/CM-343/peaux-en-relais.mid (blob 1161aa80490d41bee0997a96032a3dc73cf59350)

Extraction des dates, touches, durées depuis les XML et les octets MIDI par un adaptateur ponctuel dans le connecteur (PPQ 480 des deux côtés, aucun chevauchement/orphelin constaté dans le décodage MIDI). Le module Python a ensuite été réellement exécuté sur les projections compactes reconstruites des coordonnées extraites, avec identifiants locaux de projection. Le parcours CLI complet n'a pas été exécuté : clonage réseau indisponible. Pas de suite de tests créée ou exécutée.

Pour CM-343, les 288 croches notées ont toutes 240 ticks. Les commandes MIDI durent 135 (64 congas), 100 (64 bongos), 63 (128 maracas), 90 (32 tambourins). Les attaques restent parfaitement concordantes. Exemple à t=0, touche 64 : 1/2 noire écrite, 9/32 noire MIDI. La différence ne contredit pas l'association temporelle.

## Limites et suite

Les deux couples ne contiennent que des groupes singleton ; les groupes ambigus, les événements orphelins et les liaisons n'ont pas encore de témoin musical dans cette exécution. Onze fichiers MusicXML examinés ne fournissent pas de liaison de prolongation ni de transposition instrumentale explicite. Pas de recalage temporel, de réconciliation des reprises, d'association de voix, de microtonalité, ni de correspondance audio. Le champ existant differences reste inchangé ; attack_groups et correspondence_summary exposent les preuves supplémentaires sans casser les consommateurs existants.
