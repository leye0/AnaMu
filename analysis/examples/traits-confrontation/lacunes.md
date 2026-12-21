# Lacunes explicites issues de la confrontation BWV 846

Liste alimentée par les écarts de [`confrontation-bwv846.md`](confrontation-bwv846.md).
Aucun palier AVANCEMENT n'est relevé sur la seule confrontation ; aucune de ces
lacunes n'est promue à un statut supérieur tant qu'un parcours musical réel ne la
démontre pas.

- **L1 — Harmonie fonctionnelle par mesure absente des traits (prélude P1–P3).**
  Le rapport par défaut ne porte ni collection harmonique nommée (I, ii⁴₂, V⁶₅),
  ni basse fonctionnelle, ni préparation vs prolongation (m. 2, basse do maintenue),
  ni arrivée/cadence (m. 3–4). Le détecteur répond `no_harmonic_evidence` avec
  0 date d'arrivée sur les deux pièces confrontées. Lacune moteur, pas seulement
  de représentation : les notes sont là, l'étiquette fonctionnelle n'est pas produite.

- **L2 — Entrées fuguées : sujet fourni a priori et comparaison inter-voix absents (fugue F2–F5).**
  Les traits de récurrence comparent chaque piste source à elle-même, sans
  transposition (`allow_transposition=false`), par fenêtres exactes (3 groupes
  pour `exact_recurrence`, paires maximales pour `maximal_recurrence_context`).
  Manquent pour retrouver les 22 entrées publiées : patron de sujet/réponse
  fourni, comparaison diatonique (7 variantes complètes), comparaison entre voix
  (réponse à la quinte de l'exposition), amorces et point de divergence (strette
  m. 14 : 10/14 ; m. 15 : 7/14 ; m. 20 : 3 alignées puis décalage). Les modules
  d'imitation des chantiers précédents (`imitative-answers`, `notated-entry-variants`)
  existent dans le dépôt mais ne sont pas produits par le rapport par défaut
  confronté ici — la lacune est dans le produit `analyse-piece` traits-seuls,
  pas dans l'absence totale de savoir dans le dépôt.

- **L3 — Voix nommées vs pistes sources.** Les traits parlent de pistes/canaux
  (`track`, `channel_zero_based`), jamais d'alto/ténor/soprano/basse au sens
  harmonique. Les faits publiés R2 sont énoncés par voix ; la confrontation doit
  donc traduire (piste 3 = alto d'après l'encodage à 4 spines) sans que le produit
  porte cette identité. `not_established` le déclare explicitement — lacune de
  couverture du produit, pas erreur silencieuse.

- **L4 — Statut formel non représenté.** Sur les deux pièces,
  `complete_piece_analysis=false`, échelles `note/phrase/section` non attestées :
  ni la forme du prélude (35 mesures d'arpège unique) ni celle de la fugue
  (exposition/épisodes/strettes) n'apparaissent comme traits structurés de plus
  haut niveau que les contextes rythmiques locaux.

- **L5 — K. 545 non confrontable en l'état.** L'encodage kern épinglé de l'analyse
  de forme sonate R3 est refusé par le lecteur kern natif restreint (spine tiers
  `**dynam`, ornementation `q`). La confrontation de forme sonate (retour du thème
  m. 42 en fa majeur vs rentrée du groupe secondaire m. 58–59 en do) reste à faire
  le jour où une entrée MIDI/MusicXML lisible de K. 545/I est disponible dans les
  entrées autorisées — elle n'a pas été fabriquée ici.

- **L6 — Ornementation et barrières d'accord.** La conversion temporaire
  kern→MIDI éclate la barrière d'accord finale du prélude (tick 65 280,
  3 touches [72, 67, 64]) en notes simultanées (549 attaques écrites = 546 notes
  de spines + 3 touches, conforme au compte publié H32) ; le produit livré ne
  distingue pas une attaque d'accord d'une coïncidence de deux voix. Les
  ornements (`q`) ne sont pas expandus. Ces limites sont héritées de l'entrée,
  elles sont déclarées plutôt que comblées.

Aucun de ces points ne relève un palier AVANCEMENT : la confrontation montre une
ressemblance réelle mais étroite (rythmique + récurrences exactes intra-piste),
et des absences structurantes (harmonie fonctionnelle, entrées fuguées inter-voix)
qui restent des lacunes explicites.
