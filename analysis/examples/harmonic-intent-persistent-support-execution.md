# H23 — Évaluation d'une intention d'appui persistant (grave et intérieur)

## Savoir mobilisé

Le chantier 23 (HR-214 Q3, OLART-234, MUTH-528, MUTH-251) distingue une hauteur
enregistrée qui persiste — tenue ou réattaques contiguës, même piste/canal et
même hauteur absolue — pendant que les autres notes changent de collection, de
la fonction harmonique de pédale, qui n'est pas établie par cette seule
persistance. La tâche précédente a ajouté l'observation
`persistent_interior_support` à côté de `persistent_bass_support` inchangé
(commit `c65dcc86`) : même partition source, au moins deux collections des
autres notes, rangs relatifs par phase, aucune fonction de pédale. Cette tâche
ajoute le versant bidirectionnel : évaluer une réalisation MIDI proposée selon
une intention explicite d'appui persistant, sans générer ni prescrire de
fonction.

## Opération livrée

`harmonic_intent.py` gagne le type `persistent_support`, alimenté par les deux
kinds existants (`persistent_bass_support`, `persistent_interior_support`,
détecteur `contrapuntal_context`). L'extraction normalise uniquement les champs
que le prédicat `match` peut nommer, déjà observés :

- `support_midi_key` : `bass_midi_key` (grave) ou `support_midi_key`
  (intérieur) ;
- `support_type` : `one_key_event` / `contiguous_reattacks`, partagé ;
- `support_event_count` : `bass_event_count` / `support_event_count` ;
- `source_track` / `source_channel` : partition source ;
- `register_role` : rang relatif uniforme seulement. Le grave est la touche
  la plus grave unique, donc `bass` par construction ; l'intérieur conserve
  son rang par phase (`bass`/`inner`/`upper`/`shared_extreme`), réduit au rang
  unique s'il est constant sur le span, sinon `null` (lecture mixte, jamais
  forcée) ;
- `other_collection_count` : nombre de collections distinctes des autres notes
  (supérieures pour le grave, dénombrées par le détecteur pour l'intérieur).

Le span de contrainte reste exact, comme pour les familles actuelles : seules
les observations dont le `span_ticks` est identique sont témoins ou lectures
concurrentes. Les statuts sont réutilisés tels quels (`supported`,
`not_demonstrated`, `blocked_input_or_detector`, `avoidance_conflict`,
`not_observed_not_proven_absent`) ; aucun score esthétique, aucune règle
nouvelle. `allow_structural_substitution` reste réservé aux formules. Le
témoin référence l'observation d'origine (`observation_index`, corps
`observation:0004xx` dans le rapport complet) ; les lectures concurrentes du
même span restent dans `other_readings` avec leur rang mixte éventuel en
`null`. Aucune fonction de pédale n'est certifiée : la lecture normalisée ne
porte aucun champ de fonction et les limites du rapport restent « absence ≠
impossibilité musicale » et « aucune fonction certifiée ».

Le pont `application_bridge.harmonic_evidence` transmet désormais les deux
kinds persistants au port `harmony.evaluate_harmonic_intent`, et le schéma
publié de ce port (`ports.py`) décrit le nouveau kind et ses champs bornés
(clé 0–127, compte ≥ 1, collections ≥ 2, rôles fermés). Sans ce passage, le
port ne verrait jamais ces observations.

## Exécutions musicales réelles

Commandes (exécution locale du moteur de la branche, fichiers existants en
lecture seule ; `PYTHONPATH=analysis` explicite pour ne pas dépendre de
l'installation éditable du poste) :

```sh
python -m anamu_analysis --repo . analyse docs/courses/berklee/HR-214/exemple.mid \
  --midi-profile gm1 \
  --harmonic-intent analysis/validation/intents/h23-persistent-support.json \
  --out /tmp/opencode/h23-hr214-intent
python -m anamu_analysis --repo . analyse docs/courses/berklee/HR-214/exemple.mid \
  --midi-profile unknown \
  --harmonic-intent analysis/validation/intents/h23-persistent-support.json \
  --out /tmp/opencode/h23-hr214-unknown
python -m anamu_analysis --repo . analyse docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid \
  --midi-profile gm1 \
  --harmonic-intent /tmp/opencode/h23-cm211-intent.json \
  --out /tmp/opencode/h23-cm211-intent
```

Entrées : HR-214 `54a0c786…` (64 attaques, fin 15278 ticks, PPQ 480) et CM-211
`e0aaf3e0…` (108 attaques, fin 49920). Le rapport complet HR-214 contient 8
appuis graves et 32 appuis intérieurs `contrapuntal_context` exécuté ; CM-211
en contient 2 et 19. Les résultats ci-dessous sont lus dans
`harmonic_intent` du rapport JSON, pas déduits d'un code de retour.

### HR-214 (profil gm1) — six contraintes, `h23-persistent-support.json`

| Span (ticks) | Intention | Résultat |
|---|---|---|
| 0–1838 | `support_midi_key=38`, `one_key_event`, rôle `bass` | supported — témoin `observation:000432` (`persistent_bass_support`, piste 0/canal 1, 5 collections supérieures) |
| 0–1819 | `support_midi_key=62`, `one_key_event`, rôle `inner`, piste 0/canal 0 | supported — témoin `observation:000433` (`persistent_interior_support`, 4 collections) |
| 0–1838 | `support_midi_key=39` (discordant) | not_demonstrated — l'appui 38 reste en `other_readings`, jamais présenté comme impossible |
| 0–1838 | touche 38 en `contiguous_reattacks` (type discordant) | not_demonstrated — même lecture concurrente exposée |
| 0–1819 | éviter la touche 72 | avoidance_conflict — `observation:000435` correspond ; les touches 62 et 67 restent en lectures concurrentes |
| 0–1819 | éviter la touche 99 (absente) | not_observed_not_proven_absent |

Le span 0–1819 expose trois lectures concurrentes (62 `inner`, 67 `inner`, 72
rang mixte `inner`/`upper` réduit à `null`) : la contrainte satisfaite sur la
touche 62 ne masque ni les autres hauteurs persistantes ni le rang non uniforme
de la touche 72. Aucun témoin ne porte de fonction de pédale ; le rendu
Markdown continue d'écrire « Fonction de pédale non établie » pour les appuis
observés.

### HR-214 (profil unknown) — profil bloqué

Les six mêmes contraintes rendent `blocked_input_or_detector` :
`contrapuntal_context` est `blocked` (« pitched/percussive channel semantics
not declared »), comme les familles existantes. Ce n'est ni une absence de
pédale ni une réfutation.

### CM-211 (profil gm1) — contrôle de réattaques

| Span (ticks) | Intention | Résultat |
|---|---|---|
| 11520–13440 | touche 43, `contiguous_reattacks`, compte 2, rôle `bass` | supported — `observation:000610` (`persistent_bass_support`, piste 1/canal 0) |
| 1920–5760 | touche 57, `contiguous_reattacks`, rôle `inner`, piste 2/canal 1, 2 collections | supported — `observation:000613` (`persistent_interior_support`) |
| 11520–13440 | touche 43 en `one_key_event` (type discordant) | not_demonstrated |

## Limites

- Le span est exact : un appui qui couvre la portée demandée sans coïncider
  avec elle n'est pas un témoin. C'est le contrat des familles actuelles,
  conservé tel quel.
- Un rang mixte (`inner` puis `upper` sur le span) vaut `null` : exiger
  `register_role=inner` sur ce span rend `not_demonstrated` avec la lecture
  exposée, pas un rang forcé.
- `other_collection_count` du grave est recalculé depuis les sonorités
  supérieures observées (collections non vides distinctes) ; celui de
  l'intérieur est le compte du détecteur. Les deux comptent des collections
  de classes de hauteurs, pas des accords.
- Aucune génération : l'évaluateur juge une réalisation fournie. Aucun score,
  aucune fonction de pédale, aucune voix réelle certifiée. Les rapports
  complets intermédiaires (21 Mo) ne sont pas versionnés ; seuls le code, la
  spécification d'intention et ce compte rendu le sont.
