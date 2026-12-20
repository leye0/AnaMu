# Exécution musicale sur GitHub Actions

Ce parcours commun ne remplace ni la CI documentaire ni l'examen musical des résultats. Il exécute la CLI réelle sur le checkout de la branche, avec les dépendances déclarées dans analysis/pyproject.toml. Aucun test, aucun morceau généré, aucun changement des corpus.

## Utilisation par les agents

1. Intégrer le workflow commun dans sa branche (une fois disponible sur main, synchroniser main).
2. Pour une branche agent/mon-domaine, créer ou actualiser analysis/validation/requests/mon-domaine.json. Pour un nom à plusieurs segments, remplacer les barres après agent/ par deux tirets. Le workflow se déclenche lors d'un push modifiant un fichier sous analysis/validation/ ou le workflow lui-même. Un push de code seul ne lance pas de parcours ; modifier la demande (par exemple sa description) dans le même commit pour relancer.
3. La demande contient purpose et cases. Chaque case contient un id unique, args (arguments de la CLI à partir de la sous-commande), et éventuellement report_fields (chemins JSON séparés par des points, pour rendre les observations compactes visibles dans les logs). Voir requests/baseline.json. Ne pas fournir --repo ni --out, qui sont gérés par le runner. Pas de commandes shell dans les demandes. Les chemins d'entrées sont relatifs à la racine du dépôt. Les corpus externes non présents dans le checkout nécessitent une acquisition explicite et autorisée séparément.
4. Sans demande de branche, le parcours baseline compare les deux études OMPRD-386 aux MIDI kit seul et complets, puis exécute l'analyse générale avec la partition MTE-1221. Un déclenchement manuel, lorsque le workflow est présent sur la branche par défaut, peut sélectionner une demande par son nom.
5. Lire le run associé au commit (événement push), puis les journaux et les artefacts anamu-musical-*. execution.json donne le commit, la demande, son empreinte, les commandes, états de sortie, empreintes des rapports et observations sélectionnées. Chaque sous-dossier contient le rapport complet et son journal. Une valeur de champ nulle peut signifier que le champ n'existe pas dans cette version.
6. Examiner les résultats musicaux ; un job vert ne certifie rien sur leur justesse. Les erreurs d'une étude ne bloquent pas l'exécution des autres. Si la récupération du run ou de ses artefacts est indisponible, ne pas prétendre avoir exécuté ou validé.

Exécution locale équivalente depuis la racine : installer `python -m pip install -e './analysis[audio]'`, puis `python analysis/validation/run.py`. Les fichiers de sortie locaux vont dans analysis/.cache/anamu-musical/ (utiliser une destination RUNNER_TEMP différente pour un nouveau parcours).

Permissions GitHub en lecture seule, délai de 20 minutes, 180 secondes par passage, artefacts conservés 14 jours. Le workflow ne fusionne ni ne publie rien. Ne pas ajouter de secrets ni de corpus aux sorties. Les requêtes sont des instructions d'exécution ponctuelles, pas un registre de connaissances ni une suite de tests.
