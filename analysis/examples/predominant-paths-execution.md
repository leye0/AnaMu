# Préparations de dominante — parcours du 2 décembre 2026

## Périmètre et provenance

Branche agent/harmonie, base main 1edad2685d806afa000425866593032c7aa96ee6.
Noyau predominant_relations.py, blob Git 183420a35e54ddbc13942e9a21e5e70d6187340c, vérifié après publication. Les trois MIDI ci-dessous ont été récupérés via le connecteur GitHub, décodés et leurs SHA de blob Git recalculés. Exécution Python locale avec mido sur leurs tranches de touches actives, sans lire les marqueurs harmoniques ; seuls les extraits nécessaires des primitives existantes ont été reproduits localement. Les événements de note proviennent des fichiers originaux ; aucune voix n'est reconstituée. Le checkout complet n'était pas accessible (DNS GitHub indisponible dans le terminal). Le raccordement à tonal_context est publié, mais la CLI et la compilation intégrale du référentiel n'ont pas été exécutées. Aucune suite de tests, aucun nouveau morceau, aucune modification de cours ou de CI.

## Matière mobilisée

- McGill MUTH-151, Apprentissage 1 — Sixte napolitaine en mode mineur : distinguer fondamentale et basse, i–N6–V7–i ; apprentissages 2 et 3 pour les centres et renversements.
- UdeM MTE-1221, Axe approfondi 1 — Sixte napolitaine : orthographe et préparation d'une dominante ; Axe approfondi 2 — Sixte augmentée : résolution contrariée à vérifier par les voix ; cas Lang de la double fonction iv7/ii7 et apprentissage de tonicisation.
- Berklee HR-211, Q2 — Emprunt au mineur sous-dominant et contraste de couleur : distinguer mode de la préparation et mode de la destination. Pas de transfert de syllabus.

Les fiches documentent des matières attestées et des procédures AnaMu, non les syllabus complets. Les espèces italienne et française sont représentées comme collections compatibles, non comme graphies reconnues.

## Résultats calculés

| Entrée et empreinte de blob | Attaques | Résultat |
| --- | ---: | --- |
| docs/courses/mcgill/MUTH-151/exemple.mid — 01d28b82458c73425e26d8c29ee2522f8824df67 | 26 | 1920–3840 : [53,61,65,68], ré♭ majeur/fa, premier renversement; G7 [43,55,59,62,65] puis do mineur. Do mineur précède aussi la préparation. |
| même étude McGill | | 5760–7680 : do mineur comme arrivée de G7 puis lecture iv du mineur naturel de sol avant D7–G majeur; la lecture de sol est locale, pas une modulation confirmée. |
| docs/courses/udem/MTE-1221/exemple.mid — 45f22342b20c93dd2457405fbd46eeb3155863fe | 22 | 3840–5760 : ré mineur, cible locale de A7, puis ii de do majeur préparant G7–C. Les deux fonctions sont conservées dans le même résultat. |
| docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid — 17700a57c7d95f4dfb825c63042113fa8970d928 | 64 | 1920–3840 et 19200–21120 : fa mineur comme iv de do mineur puis G7 et i ; mouvements par lignes sources +2, −1, 0, −1 demi-tons. Les deux variantes ne sont pas artificiellement identifiées comme italiennes ou françaises. |

112 attaques, cinq candidats produits (une napolitaine, quatre préparations diatoniques), dont deux fonctions charnières avec arrivée antérieure dans un autre centre. Dans les deux premiers MIDI, plusieurs notes partagent une piste/un canal : les mouvements de voix sont donc inconnus et restent null, non une absence de résolution. L'étude chromatique contient une sixte allemande, qui reste du ressort du mécanisme chromatic_relations existant.

## Portée opérationnelle et limites

Le noyau distingue la position de la basse, les degrés et modes compatibles, la dominante suivante (triade ou septième), les appuis précédents/suivants, les arrivées d'un autre centre et la route directe ou via une collection de sixte et quarte. Pour cette dernière, une éventuelle résolution de lignes est évaluée par voice_leading.six_four_relations ; une collection seule n'établit pas sa fonction cadentielle. Les variantes italienne/française évaluent séparément les deux mouvements de demi-ton opposés lorsque la correspondance de lignes existe. Elles ne sont pas encore validées sur un exemple positif ; même limite pour la nouvelle route via 6/4. Les formes ii7, ii diminué, ii demi-diminué, IV7 et autres variantes exactes de ii/IV sont représentées par diatonic_roles, mais non toutes observées dans ce parcours.

Limites : seules les tranches contiguës immédiates (éventuellement une tranche 6/4 intermédiaire) sont considérées. Pas de réduction, de reconstruction de voix ou d'inférence d'orthographe. Les références tonales sont locales, les préparations diatoniques nécessitent un appui tonique adjacent ; aucune fonction exclusive ni perception ou modulation certifiée. Une réalisation future peut fournir les mêmes collections et lignes pour évaluer les mêmes relations, sans implémentation de composition distincte.

Prochaine étape : trouver des exemples positifs des variantes italienne et française et des routes indirectes dans les sources existantes, puis élargir aux chaînes de dominantes et résolutions mineures, en distinguant les preuves notées et MIDI. Ne pas considérer les familles non exécutées comme validées.
