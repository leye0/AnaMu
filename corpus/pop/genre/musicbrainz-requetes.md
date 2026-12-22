# 101.1 — Requêtes MusicBrainz normalisées du catalogue pop (génération)

Date de génération : 22 décembre 2026. Script générateur :
`corpus/pop/tools/normalisation_musicbrainz.py`. Sortie :
`corpus/pop/genre/musicbrainz-requetes.json` (1331 lignes, triées par
`chanson_id`, UTF-8, indentation 2). Aucun appel réseau, aucun résultat
MusicBrainz, aucun genre attribué dans ce lot : seules les requêtes
candidates des stratégies ISRC puis titre+artiste (`new_chantiers.md` §2.3)
sont générées, pour le pilote 101.2 et l'appariement 101.3.

## Entrées lues (lecture seule)

- `corpus/pop/manifest.json` : `summary.distinct_song_identities_acquired`
  = `1331` (total attendu, revérifié par le script) et `entry_shards`
  (27 shards, sha256 de chaque shard revérifié avant lecture).
- Les shards `corpus/pop/entries/000.json.gz` … `026.json.gz` listés par le
  manifeste (50 entrées × 26 + 31 = 1331). Champs lus par entrée : `id`,
  `work_key`, `title`, `artist` ; recherche récursive d'un champ ISRC sur
  l'entrée entière (clé contenant « isrc », casse libre).

## Règles de normalisation appliquées (déterministes, dans cet ordre)

1. **Texte** : caractères invisibles de catégorie Unicode `Cf` supprimés
   (ex. U+200B initial de « the lakes »), apostrophes typographiques
   (’ ‘ ` ´ ʼ) ramenées à `'`, trim, espaces multiples réduits à une espace.
   Forme normalisée : décomposition NFKD sans marques combinantes
   (accents retirés), minuscules.
2. **Titre** : retrait itératif des groupes finaux entre parenthèses ou
   crochets classés suffixe de version — « taylor's version » (et équivalents
   commençant par « taylor »), « remaster… », ou commençant par live /
   acoustic / radio edit / extended version / demo / instrumental — ou
   marqueur featuring dans le groupe. Les autres groupes finaux sont des
   sous-titres porteurs du titre et sont conservés (« Habits (Stay High) »
   reste entier normalisé). Un marqueur feat./ft./featuring en ligne dans le
   titre coupe le titre principal ; la suite est consignée dans
   `artistes_featuring` quand elle est séparable. Les suffixes hors
   parenthèses (« - remastered », « Radio Edit » nu) ne sont pas retirés.
   Segments retirés consignés dans `suffixes_retires`.
3. **Artiste** : le marqueur featuring (`featuring`, `feat.`, `ft.`,
   `feat`, `ft`, suivi d'une espace ou d'une fin de chaîne pour éviter les
   faux positifs comme « Left ») sépare l'artiste principal
   (`artiste_principal_normalise`, texte avant le marqueur) des artistes
   featuring (texte après, séparé sur `&`, `+`, `,` puis `and`, chaque nom
   normalisé, dédupliqué). Le `&` et le ` x ` sont **conservés** dans
   l'artiste principal quand ils précèdent le marqueur (cocrédit, ex.
   « David Guetta & Bebe Rexha ») ; la ligne porte alors le motif
   `artiste_featuring_non_separe`. La chaîne d'origine complète reste
   intacte dans `artiste_original`.
4. **ISRC** : recherche récursive d'une clé contenant « isrc » ; valeur non
   vide retenue avec son chemin JSON en provenance. Absent : `isrc` = null
   et motif `isrc_absent_source` porté — aucun ISRC inventé.

## Requêtes émises par ligne

- `strategie: "isrc"` si un ISRC est présent : `isrc:<code>` (0 ligne ici).
- `strategie: "titre_artiste"` : `recording:"<titre normalise>" AND
  artist:"<artiste principal normalise>"` (phrases Lucene, `\` et `"` échappés).
- Variante sans featuring, émise seulement si un featuring a été retiré du
  titre ou de l'artiste : même forme avec le titre avant retrait du
  featuring en ligne et le crédit artiste complet normalisé, marqueur inclus.

Chaque ligne porte aussi `titre_original` et `artiste_original` intacts,
`champs_absents` (motifs fermés) et `provenance` (manifeste, shard lu,
champs lus, règle de recherche ISRC et chemin trouvé ou null).

## Comptages (partition fermée, somme vérifiée par le script)

| Compte | Valeur |
|---|---|
| Lignes produites / ids uniques / total manifeste | 1331 / 1331 / 1331 |
| Shards lus | 27 (`entries/000` … `026`, sha256 revérifiés) |
| Lignes avec ISRC trouvé | 0 |
| `champs_absents.isrc_absent_source` | 1331 |
| Lignes avec featuring retiré de l'artiste ou du titre | 161 |
| Lignes avec suffixe de version retiré du titre | 7 (tous « (Taylor's Version) ») |
| `champs_absents.artiste_featuring_non_separe` (cocrédit `&`/` x `/« with » sans marqueur) | 62 |
| Lignes sans aucun motif autre que `isrc_absent_source` | 1269 |
| Requêtes totales émises | 1492 (1170 lignes × 1, 161 lignes × 2) |
| Sha256 de `musicbrainz-requetes.json` | `47b6a2eff5fc9f8d0fd14bfe07644f6ea70ac012378780e61652e0bd041cf480` |

## Rejeu (reproductibilité)

Commande de régénération exacte (depuis la racine du dépôt, sans réseau) :

```
python3 corpus/pop/tools/normalisation_musicbrainz.py
```

Rejeu de contrôle effectué : régénération vers `.tmp-vague1/rejeu.json`
(`--out .tmp-vague1/rejeu.json`), comparaison octet à octet (`cmp`, sha256
identique `47b6a2ef…`) — fichier identique à l'octet près, temporaire purgé.

## Limites connues (restes nommés, non résolus dans ce lot)

- **Aucun ISRC dans le catalogue** : la stratégie ISRC de §2.3 est générée
  mais jamais alimentée (0/1331) ; l'appariement reposera sur titre+artiste.
- **Noms d'artiste ambigus conservés tels quels** : cocrédits sans marqueur
  featuring (`&`, ` x `, « with » — 62 lignes marquées
  `artiste_featuring_non_separe`) et noms de scène normalisés en aveugle
  (ex. « T.I. » → `t.i.`, « P!nk » → `p!nk`) : la résolution d'identité
  artiste relève de l'appariement 101.2/101.3, pas de ce lot.
- **Versions de titre hors parenthèses non retirées** : suffixes nus en fin
  de titre (« Grenade - Acoustic », « … Radio Edit », « … - remastered »)
  et sous-titres parenthétiques porteurs (« Habits (Stay High) »,
  « Montero (Call Me By Your Name) ») restent dans `titre_normalise` ;
  seuls les suffixes de version entre parenthèses sont retirés (7 lignes).
  Les variantes regroupées du catalogue (21 lignes `grouped_catalogue_variants`,
  ex. versions Taylor/acoustique/live) ne sont pas éclatées ici : une ligne
  par identité du catalogue, conformément au périmètre 101.1.
- **Homonymes et covers non départageables à la génération** : aucune
  requête ne prétend lever l'ambiguïté titre+artiste ; c'est l'objet des
  statuts d'appariement de §2.3 (101.2/101.3).
- Aucun genre attribué, aucune résolution taxonomique dans ce lot.
