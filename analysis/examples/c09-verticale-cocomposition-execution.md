# C09 — Verticale de cocomposition réelle (import, verrou, proposition, évaluation, adoption)

## Savoir mobilisé

Une seule connaissance musicale, deux usages : les mêmes opérateurs
d'harmonisation et de conduite des voix servent à analyser le passage
source et à proposer une réalisation sous mélodie verrouillée ; les
mêmes évaluateurs comparent les variantes ; le même port d'intention
harmonique évalue l'arrivée cadentielle observée. Aucun scénario de
référence placeholder n'est accepté comme preuve : le parcours
n'exécute que des opérations réelles livrées, depuis un client Python
indépendant (`AnaMuClient`, catalogue de production uniquement).

## Passage réel

- Source : `corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid`
  (SHA-256 `67c4d8cb…c24`, conforme au manifeste opéra
  `mutopia-249-MF4-ArieScore-1` : Mozart, Die Zauberflöte n°4
  « O zittre nicht », MIDI de partition, licence de l'édition
  Chrysander déclarée dans le corpus).
- Passage verrouillé : cinq attaques de la piste vocale (track 8,
  `vocal_tracks_zero_based=[8]` au manifeste) —
  `track:8:event:11/13/15/17/19`, hauteurs 70, 70, 70, 69, 67,
  départs rationnels 5, 6, 15/2, 8, 17/2 noires sur l'horloge du
  document. Identités source, canal et dates exactes sont conservés ;
  graphie et voix restent inconnues (projection du bridge, jamais
  inférées du canal).
- Observation portée par le moteur historique sur ce même fichier
  (profil `gm1`) : arrivée cadentielle candidate à [3072, 3264) ticks
  (`candidate_tonic_pc=7`, dominante septième, mode mineur,
  relation `imperfect_authentic_criteria_compatible`). C'est cette
  lecture — et non une clé certifiée — qui fonde l'intention
  harmonique explicite du parcours.

## Parcours exécuté

Script : `analysis/validation/c09_vertical_native.py` (lecture seule
sur le corpus ; projet SQLite temporaire supprimé en fin de parcours).
Chaque étape émet une ligne JSON ; le statut final
`verticale_complete` n'est émis que si les dix faits ci-dessous sont
effectivement observés.

1. **Import** — `import_and_analyse` : empreinte source vérifiée,
   `document_id=midi-<sha256>`, 897 événements, pertes déclarées
   (graphie, voix, tempos/mesures non représentables sans TimeMap).
2. **Verrou** — projet + intention déclarée, puis `Lock` explicite
   (modify/delete/move) sur les cinq identités verrouillées.
3. **Proposition** — `harmonization_document_proposals` en si bémol
   majeur déclaré (I–I–I–V–IV) : 4 propositions SATB réelles, toutes
   `ok`, soprano à l'identique [70, 70, 70, 69, 67], document de base
   inchangé.
4. **Comparaison** — `compare_harmonization_variants` sur les deux
   premières variantes, même passage et même tonalité : une seule
   différence, de catégorie **préférence** (alto du dernier pas,
   63 vs 67, sans violation ni avertissement) ; aucun classement.
5. **Évaluation d'intention** — via `AnaMuClient` (zéro placeholder
   dans le catalogue de production) : contrainte `require` sur
   [3072, 3264) → `supported`, témoin exact observé.
6. **Adoption** — `adopter_proposition_documentaire` (diff→patch→
   `verifier_verrous`, 15 événements produits) : nouvelle tête de
   projet, mélodie verrouillée identique à l'import, origine tracée
   dans la révision.
7. **Idempotence** — répétition de l'adoption : même révision
   retournée, aucune seconde adoption (4 révisions au total).
8. **Contre-cas révision obsolète** — adoption de la variante 1 sur
   l'ancienne tête : `RevisionConflict` explicite
   (attendue `r-…` ≠ courante `r-…`), rien n'est adopté.
9. **Contre-cas mélodie modifiée** — proposition dont la première
   note verrouillée est transposée : `LockViolation`
   (`locked_event_modified`), rien n'est adopté.
10. **Contre-cas intention modifiée** — même contrainte en `avoid` :
    réévaluation → `avoidance_conflict` (conflit conditionnel sur
    témoin exact, jamais une impossibilité), aucune adoption
    silencieuse.

## Limites

- La tonalité si bémol majeur des accords déclarés est une intention
  explicite du parcours, pas une clé certifiée de l'œuvre ; la lecture
  cadentielle observée du moteur vise une arrivée en sol mineur et est
  conservée séparément, sans fusion.
- Les événements alto/ténor/basse produits sont des réalisations SATB
  du moteur sous soprano verrouillée : ni jouabilité instrumentale,
  ni style, ni valeur esthétique ne sont certifiés.
- Voix et graphie des événements source : inconnues. L'analyse
  historique de la source ne couvre pas les éditions ultérieures du
  document (déclaré par la projection du bridge).
- La comparaison ne désigne ni score ni gagnant ; l'adoption retient
  la variante 0 par décision explicite du parcours.
- Exécution GitHub Actions dédiée :
  `.github/workflows/c09-vertical-execution.yml` (lecture seule, sans
  secrets) sur le commit de la branche ; le run doit être relu dans
  ses journaux — un job vert ne certifie rien à lui seul.
