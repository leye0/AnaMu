# Groove local et palette de percussion — a19 puis a07

Gemini décrit des changements d'accompagnement par section. Le CLI
exposait surtout des backbeats globaux : il fournit maintenant les surfaces
de percussion par région, leurs attaques, espacements littéraux et vélocités,
ainsi que les comparaisons préparation–retour. Ces informations sont dans
la lecture JSON et sa section française « Rythme et pulsation ».

## Ce qu'a19 permet réellement d'expliquer

Les trois préparations de quatre mesures, déjà localisées, ont les mêmes
contrastes de percussion avec les retours qui suivent :

| Axe | Préparation | Retour |
|---|---:|---:|
| Grosse caisse nominale GM36, attaques par noire écrite | 0,8125 | 1,75 |
| Caisse claire nominale GM38, attaques par noire écrite | 0,5 | 0,5 |
| Splash GM55 | Absente | Une attaque par noire écrite en moyenne |
| Tom grave GM41 | Présent | Absent |
| Crash GM57, attaques par noire écrite | 0,0625 | 0,0625 |

Il y a donc densification de grosse caisse et changement de palette sans
augmentation du taux moyen de caisse claire. Les nombres sont normalisés
par la durée écrite : le retour est plus long que sa préparation. Ils
n'établissent ni changement de volume, ni position métrique à eux seuls.
Le backbeat existant reste disponible avec ses dates et ses alternatives.

Dans la région intermédiaire de 187,291 à 227,291 s apparaissent pour la
première fois le clap GM39 à **187,897 s**, le cowbell GM56 et la crash GM49
à **196,988 s**, puis d'autres toms et une caisse GM40. Les premiers et
derniers événements sont localisés par surface et adresse source. Les
touches **82 et 85**, elles aussi présentes ici, sont conservées avec un
nom inconnu sous la carte GM1 déclarée : aucune carte GM2, GS ou de module
de batterie n'est choisie silencieusement.

Gemini parle de charleston fermé/ouvert, ride et percussions latines. Sur
ce MIDI, il n'y a **aucune attaque GM42, GM44 ou GM46**, ni GM51/59. GM55
est nominalement une splash. Les commandes ne prouvent donc pas cette
identification acoustique ; les touches 82/85 et le lecteur peuvent réclamer
une autre preuve de mappage. Le CLI livre les commandes observées plutôt
que d'adopter la description sonore comme vérité. Un cowbell ne suffit
pas à attribuer un style ou une tradition.

Sur a07, le même parcours trouve bien **351 GM42**, **24 GM46** et
**670 GM59** : il distingue le charleston nominal et la ride de la splash
d'a19, sans règle particulière au titre de la pièce.

## Matière académique et réemploi

- [OPERC-160, OP-2 et HH-1](../../docs/courses/berklee-online/OPERC-160.md) : distinguer les commandes nominales de charleston, leur articulation et leur destination dans la phrase ; garder le geste et l'extinction acoustique séparés.
- [AR-111, Q2](../../docs/courses/berklee/AR-111.md) : comparer stabilité des appuis, changements de l'accompagnement et transitions.

La nomenclature est celle de l'unique `anamu.midi_programs.GM_PERCUSSION_KEYS`,
réutilisée pour l'export compositionnel ; son empreinte figure dans la
lecture. Les fonctions `percussion_surface_profile` et
`compare_percussion_surfaces` du module de relations existant acceptent des
réalisations fournies. Elles peuvent évaluer le maintien d'une caisse ou
une substitution de surface dans un arrangement proposé, avec les mêmes
identités et taux que l'analyse. L'adaptateur `groove_reading` choisit les
régions déjà présentes : retours étayés, préparations, passages d'activité
et régions intermédiaires. Il ne crée pas une nouvelle segmentation.

Les propositions AnaMu des fiches ne sont pas présentées comme des règles
automatiques attestées dans le syllabus. Espacement inter-attaques,
subdivision perçue, syncope, geste et authenticité stylistique restent des
questions différentes. Cette livraison fournit la palette locale et ses
changements ; elle ne clôt pas l'analyse du groove.

## Exécutions et inspection

Commandes MIDI réelles, a19 puis a07 séparément, avec le profil `gm1`, les
limites de production et la commande `analyse-piece` par défaut. Même
configuration de `TMPDIR`, `ANAMU_RUN_ROOT` et `PYTHONPATH` que le
[parcours des préparations](section-preparations-execution.md), sorties
dans `analysis/.cache/regional-groove/`.

| MIDI | Processus borné | Pic mémoire | Régions distinctes | Attaques de percussion dans l'œuvre |
|---|---:|---:|---:|---:|
| a19 | 8,3482 s | 193 744 896 octets | 71 | 1 218 |
| a07 | 6,6264 s | 171 151 360 octets | 36 | 1 810 |

Les 3 533 / 4 225 références régionales sont examinées dans les notes
sources, chaque région couvrant exactement ses attaques de percussion,
une fois par événement. Les histogrammes d'espacements et les densités
correspondent aux événements ; les champs musicaux antérieurs restent
identiques après exclusion des nouveaux champs et références. Les modules
modifiés sont analysés syntaxiquement et les titres de sources vérifiés
dans les fiches. Aucune suite de tests créée ou exécutée.

Les fenêtres régionales peuvent se recouvrir : les références ne comptent
pas autant de nouvelles notes dans la pièce. Les durées mesurées ne
garantissent pas dix secondes sur tout a01–a57. L'audio, le choix de kit et
les gestes humains ne sont pas validés par ces parcours MIDI.

[Relevé localisé et empreintes](regional-groove-execution.json).
