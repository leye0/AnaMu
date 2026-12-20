# Continuité écrite commune à MusicXML et **kern — trois fins de fugues de Bach

## Périmètre et matière

MUTH-202 (« Quatre phases d'un retard Renaissance ») et MUTH-204 (« Retenir une note n'est pas la réattaquer »), CM-211 (conduite des voix), CM-343 (activité et repos locaux) : une nouvelle verticale, une nouvelle tête de note liée ou une barre ne prouvent pas une nouvelle attaque. Le repos d'une voix n'est pas un silence de toute la texture. Une ligne qui n'existe pas encore n'a pas de repos implicite.

Le lecteur kern conserve maintenant les segments écrits et les repos dans written_events, avec lignes/colonnes source, chaînes de liaison et adresses de spine. L'inventaire spines (attaques fusionnées, accords-barrières) garde sa structure et ses identifiants historiques. Les membres d'accords ont chacun un identifiant de segment, sans affectation à des voix implicites. Les liaisons uniformes d'accord utilisent la même identité écrite que le lecteur existant ; les liaisons mixtes restent refusées. Les points n'ouvrent pas de nouvel événement. Une branche sic reste la lecture retenue. La dernière scission explicitement supportée fournit une date d'introduction de la ligne supplémentaire ; avant elle, outside_line_scope ne compte pas comme repos ni donnée manquante. Le noyau written_continuity est réutilisé sans duplication. La sortie score-entries expose cette représentation en plus des analyses existantes ; le champ MusicXML reste compatible.

## Exécution musicale

Les partitions externes étaient déjà référencées par les analyses de fugues du dépôt, non redistribuées. Le connecteur GitHub a fourni les données ; trois fins de fugue autonomes sans liaison entrante ont été reprises intégralement (barres et terminaison comprises) en ajoutant uniquement un en-tête de spines. L'identité du corps extrait a été contrôlée par longueur et FNV-1a 32 bits, pas par empreinte cryptographique du fichier complet. Les coordonnées de ticks et lignes du parcours local sont relatives aux extraits, non à l'œuvre complète.

| Partition | Mesures | Lignes source originales | Octets / FNV-1a | Segments pitchés / repos | Attaques / continuations | Tranches |
|---|---|---|---|---|---|---:|
| [BWV 846](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn) | 23–27 | 383–457 | 1019 / 5ddac181 | 136 / 2 | 124 / 12 | 68 |
| [BWV 848](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f03.krn) | 54–55 | 891–918 | 428 / 6ace4869 | 52 / 4 | 51 / 1 | 21 |
| [BWV 855](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f10.krn) | 39–42 | 509–556 | 420 / c02fe52c | 67 / 9 | 67 / 0 | 42 |

Le lecteur kern original (blob 37fbe536d969930ddc441c0cbe50a11df5195d29), son calcul des durées (9bac3b5fecae28cd817a266a403b993e6c930a48) et le noyau de continuité (daa15e342e75a6d715f08fafda17b3a8a9ab6) ont été reconstitués localement avec empreintes Git. Les versions modifiées réellement exécutées : kern_io.py aad4249afc8b51270dc778b2018463306f1f6054 ; written_continuity.py 024007e24647317408fb083051a7960bb58a9180. Parcours direct read_kern puis kern_written_continuity ; le score-entries complet n'a pas été exécuté. Pas de tests ni de CI.

PPQ 480 dans les trois parcours.

- BWV 846 : à la m.24 le do grave (touche 48) attaque au tick 1920 ; ses segments de m.25, 26 et 27 commencent à 3840, 5760 et 7680 sans nouvelle attaque, une même chaîne jusqu'à 9600. Il dure donc 16 noires écrites pendant l'évolution du dessus. À la fin de m.27, deux membres simultanés de l'accord de la troisième spine restent distincts. 240 ticks avec repos local, aucun repos collectif. Une continuité de basse n'est pas à elle seule une preuve de fonction pédale.
- BWV 848 : la quatrième spine n'est introduite qu'au tick 1920, début de m.55 ; m.54 reste outside_line_scope pour cette adresse, non un silence ajouté. La ligne nouvelle porte notamment des coattaques de deux notes. La liaison de ré dièse dans la deuxième spine est préservée ; 1320 ticks de repos local, aucun collectif.
- BWV 855 : les deux lignes cessent leur dernière activité au tick 4560. Les trois silences explicites successifs par ligne couvrent 1200 ticks (2,5 noires) jusqu'à 5760. C'est un repos noté collectif, pas un diagnostic d'extinction acoustique ou de clôture stylistique.

Total : 255 segments pitchés, 15 repos, 242 attaques, 13 continuations et 131 tranches sur trois extraits. Les durées de repos, de matière et hors scope ne sont pas confondues.

## Limites

L'exécution couvre les liaisons monophoniques (dont la tenue inter-mesures), accords non liés, repos et une scission terminale réelle. Les accords liés uniformément et les combinaisons de données MusicXML manquantes ou mixtes restent sans témoin positif dans ces extraits. Les reprises, scissions/échanges arbitraires et liaisons mixtes restent hors lecteur. L'occupation écrite n'est ni une voix perceptive, ni une durée acoustique. Le blocage DNS persiste pour le clone ; la CLI complète et les interactions de tous les détecteurs restent non exécutées.
