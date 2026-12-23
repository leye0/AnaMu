# Réduire le coût du CLI sans réduire son analyse

Exécutions musicales réelles du 23 décembre 2026, sur a07 puis a19, une
œuvre à la fois. Aucun détecteur supprimé, aucun budget de recherche réduit,
aucune suite de tests créée ou exécutée. L'objectif de dix secondes reste
un objectif, pas un résultat acquis.

## Changements opérationnels

- **Identité des voix candidates** : une seule résolution de l'appariement
  optimal, puis potentiels et composantes fortement connexes dans le graphe
  résiduel de coût réduit nul. Les arêtes possibles et obligatoires sont
  retrouvées sans résoudre à nouveau l'appariement pour chaque arête.
  Cardinalité, coût, représentant et alternatives gardent leur ordre et leur
  sens. Sur a07, le contexte complet est identique : 5 294 couvertures
  conditionnelles, 236 géométries distinctes ; 11,879 s contre 0,615 s pour
  cette opération isolée.
- **Grilles et subdivisions** : cache borné de géométries rationnelles
  immuables, réemploi des cibles à une même date et suppression de conversions
  rationnelles aller-retour. Aucun arrondi ni suppression de cible équidistante.
  Les 4 295 observations rythmiques d'a07 sont identiques avant/après.
- **Collections et voicings** : caches bornés sur les classes de hauteur,
  avec copies distinctes des candidats auxquels les appelants ajoutent les
  événements du passage. Les identités de notes ne sont pas mises en cache.
- **Instrumentation** : `--profile-detectors` mesure les temps et compte les
  observations sans sérialiser toutes les preuves. `serialized_bytes=null`
  signifie « non mesuré ». `--profile-detector-sizes` réactive explicitement
  les tailles canoniques coûteuses et implique le profilage. L'API directe
  `run_detectors_profiled` conserve son ancien mode temps + tailles.
- **Empreintes** : l'extra `performance` apporte `orjson`. Seuls les blocs
  dont l'encodage est compatible passent par le chemin natif ; flottants,
  clés non textuelles et types non pris en charge gardent le chemin historique.
  Les grands entiers non représentables par l'encodeur natif y reviennent
  également. Le chemin sans `orjson` reste disponible.

Installation de l'accélérateur facultatif, depuis la racine :

```sh
python -m pip install -e './analysis[performance]'
```

## Qualité et mesures

Sur a07, la première comparaison avec échantillonnage externe des deux côtés
passe de **70,7287 s à 56,0021 s**. La lecture entière et les états des
détecteurs sont identiques, hors empreintes du code.

Avec tous les changements et l'instrumentation légère, le CLI complet au
format lecture prend **52,1929 s**, pic mémoire **920 109 056 octets**.
La lecture entière reste identique à la référence, hors empreintes et
instrumentation. Ce dernier parcours n'utilise pas l'échantillonneur externe.

L'audit de l'export JSON compare **12 730 blocs natifs, 394 626 711 octets**,
octet pour octet à l'encodage historique pendant le vrai parcours du CLI.
Tous coïncident. La comparaison du rapport décodé conserve les **11 559 traits**,
leurs portées, paramètres, interprétations et lecture musicale ; seules les
empreintes du code/source et l'instrumentation diffèrent. L'audit prend
92,2514 s, dont 22,6862 s pour recalculer l'ancien encodage : ce parcours de
comparaison n'est pas le chronométrage de production.

Les mesures de production JSON et les vérifications complémentaires sur a19
sont dans [le relevé d'exécution](cli-performance-execution.json). Les
résultats de production sont :

| Parcours | Temps mural | Pic RAM, octets | Instrumentation |
|---|---:|---:|---|
| a07, lecture | 52,1929 s | 920 109 056 | temps + comptes |
| a07, JSON | 71,4627 s | 1 166 123 008 | temps + comptes |
| a19, lecture | 89,3111 s | 1 237 663 744 | temps + tailles complètes, volontairement coûteux |

Le JSON a07 fait 24 497 003 octets. Le contexte complet des voix possibles
d'a19 est aussi identique, avec 756 couvertures conditionnelles et
243 géométries : 14,158 s avant, 0,290 s après. La lecture a19 est identique
à la référence complète antérieure après réapplication de la correction
contextuelle déjà livrée ; le mode tailles explicite y est exécuté et expose
584 558 500 octets canoniques d'observations.

Les empreintes de rapport et préfixes d'identifiants sont normalisés dans
les comparaisons de rapports : le codec existant y inclut aussi les
métadonnées de chronométrage. L'égalité octet pour octet est établie pour
chaque bloc natif d'une même entrée, pas entre deux métadonnées temporelles
différentes.

Les
commandes restent sous les plafonds habituels de 300 s, 2 Gio et 25 Mio,
avec le superviseur local ; il ne s'agit pas de limites imposées par le noyau.

Les comparaisons ciblées dans un même processus établissent l'égalité des
résultats ; leurs temps peuvent profiter de caches chauds. Les temps du CLI
proviennent de processus séparés. Les durées sont des observations locales,
pas une garantie sur tous les fichiers a01–a57 ou toutes les machines.

## Ressources externes effectivement consultées

- [py-spy](https://github.com/benfred/py-spy) : échantillonnage externe du vrai
  processus et de ses enfants, 50 Hz, sans collecte des variables locales.
- [Documentation Python sur le profilage](https://docs.python.org/3/library/profile.html) :
  distinguer diagnostic instrumenté et chronométrage de production.
- [Khuller, CMSC 651, §25.2, reduced-cost optimality](https://www.cs.umd.edu/users/samir/2012lecnotes.pdf) :
  condition d'optimalité par potentiels et cycles résiduels. La différence de
  deux flots de même cardinalité se décompose en cycles ; un changement
  optimal utilise des cycles de coût nul. Les composantes de coût réduit nul
  donnent ainsi les alternatives, sans seuil numérique.
- [Documentation orjson](https://github.com/ijl/orjson) : encodage natif,
  tri des clés, différences avec `json` et limites de types. La compatibilité
  est contrôlée sur les octets du véritable rapport, sans remplacer les SHA-256.
