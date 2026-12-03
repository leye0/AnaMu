# C08 — Rôles ornementaux, partenaires mobiles et lectures concurrentes

## Matière et mécanisme

OCOMP-250 leçon 3 (notes de passage, voisines, retards, anticipations, appoggiatures et échappées), sections « Retard et appoggiature sur une même dissonance » et « Même quarte dissonante, autre cause »; MTE-1111 (contrepoint fleuri), MUTH-204 (retenir ou réattaquer), MUTH-202 (limites du transfert historique). Voir [contrepoint écrit](notated-counterpoint-execution.md), [quatrième espèce](fourth-species-execution.md) et [contrepoint fleuri](florid-counterpoint-closure.md). Le syllabus public atteste les familles, pas les barèmes privés.

ornament_episodes.py utilise les états de paires contigus et la géométrie conjointe commune de C07. Les deux voix sont examinées comme patients possibles. La préparation et la résolution doivent être consonantes selon le modèle sélectionné; la note étudiée doit rester identifiable sur toute la dissonance. Une attaque dissonante est distinguée d'une tenue, puis ses mouvements et ceux du partenaire sont conservés. La graphie écrite contrôle les pas, les sauts et les retours, sans remplacer les hauteurs. Aucune interpolation à travers les lacunes ni promotion des quartes supérieures ou mixtes non classées. Le noyau ne détermine pas la fonction harmonique globale.

- Passage et broderie : deux mouvements conjoints, même sens ou retour à la même hauteur et graphie.
- Appoggiature : saut d'approche suivi d'un pas opposé; échappée : pas suivi d'un saut opposé. Ces modèles typiques ne couvrent pas toutes les pratiques historiques.
- Anticipation : attaque par pas, dissonance devenue consonante lors du mouvement du partenaire, hauteur conservée. L'identité distingue maintien et réattaque.
- Retard descendant, retard ascendant et préparation réattaquée : preuves distinctes de la continuité de la note et des mouvements.
- L'identité et la hauteur du partenaire pendant l'épisode et à la résolution sont indépendantes. Un partenaire mobile n'exclut pas une hypothèse; la relation reste conditionnelle.
- Accent typique compatible/incompatible/inconnu et différence de rang métrique encodé par rapport aux états encadrants sont des axes séparés de la géométrie. Une battue n'est pas automatiquement un accent perceptif. Passage et broderie peuvent être accentués ou non. Une hypothèse géométrique n'est pas effacée si son accent typique n'est pas soutenu.

Le réseau regroupe les relations par ID de note et conserve les rôles simultanés ou successifs, ainsi que les liens entre une résolution et un prochain ornement. Une paire peut admettre deux patients candidats. Aucun gagnant n'est sélectionné sans preuve supplémentaire. Les champs et catégories historiques de C06/C09 restent disponibles; ce nouveau profil complète ces preuves, sans en modifier les conclusions. La géométrie de passage/broderie est aussi réutilisée par le chemin écrit antérieur.

Raccords : score_counterpoint_context enrichit ses épisodes existants et leur réseau; score-counterpoint et score-entries fournissent les origines métriques écrites déjà utilisées en C05–C07. contrapuntal_context ajoute un profil MIDI par segment, avec épisodes indéterminés inclus. Le profil MIDI ne suppose pas de graphie, de tactus ni de basse réelle pour chaque paire. Les anciens profils de suspension et d'ornement à trois tranches restent des observations de périmètres différents, non des décomptes à additionner.

## Exécution musicale réelle

Module Python exact exécuté localement, compilation syntaxique et empreinte Git vérifiée : ee556e2506dd052be0e9780a75118fb0bdce188e. Adaptateur local de paires contiguës avec copies des primitives step, stepwise_ornament_role et grid_position, et reproduction du classement des intervalles écrits (y compris quartes contre basse, supérieures ou de contexte mixte). Les raccords natifs n'ont pas été exécutés : le clone et l'accès raw GitHub sont indisponibles depuis le conteneur (DNS). Aucun test logiciel, CI ou corpus modifié.

### Partition existante

[Obrecht, Mille quingentis](https://github.com/josquin-research-project/jrp-scores/blob/main/Obr/Obr2018-Mille_quingentis__Requiem.krn), blob 3aaa63b9544f0adbe9eb04b8f48636fba765d0c8. Audit des horloges du fichier via connecteur, concordance aux barres; neuf fenêtres transcrites en événements avec leurs rangées source, hauteurs et graphies, 480 PPQ. Toutes les parties présentes sont comparées, avec contexte de basse sur la fenêtre, et les événements liés sont fusionnés. Les 125 événements source comprennent les notes commencées avant une fenêtre et toujours présentes à son ouverture. Les fenêtres sont sélectionnées pour diversité musicale, non pour estimer un rappel global.

| Fenêtre | Événements | Épisodes dissonants | Lectures candidates |
| --- | ---: | ---: | ---: |
| m.7, 34560–40320 | 16 | 7 | 9 |
| m.16, 86400–92160 | 20 | 12 | 12 |
| m.22, 120960–126720 | 13 | 9 | 9 |
| m.30, 167040–172800 | 8 | 2 | 2 |
| m.31, 172800–178560 | 12 | 2 | 4 |
| m.36–37, 205440–213120 | 14 | 3 | 5 |
| m.40, 224640–230400 | 16 | 6 | 5 |
| m.63, 357120–362880 | 18 | 10 | 8 |
| m.131, 629760–633600 | 8 | 4 | 5 |
| Total | 125 | 55 | 59 |

37 épisodes avec une lecture, 11 avec deux patients possibles, 7 indéterminés. 40 notes patients distinctes, 16 notes à relations multiples, 11 liens résolution→ornement. Répartition des 59 relations : 25 passages, 9 broderies, 2 appoggiatures, 1 échappée, 7 anticipations tenues, 2 anticipations réattaquées, 11 retards descendants, 2 ascendants. Les comptes ne sont ni des ornements indépendants ni des étiquettes musicologiques validées par un expert.

| Cas localisé | Parties patient/partenaire | Intervalles signés | Mouvements du patient | Conclusion |
| --- | --- | --- | --- | --- |
| m.7, ligne 70, 37920–38400 | 1/2 | -4,-2,0 | +2,+2 | Passage inférieur, partenaire stable, arrivée à l'unisson |
| m.16, ligne 128, 89760–90240 | 1/2 | -3,-5,-3 | -2,+2 | Broderie inférieure |
| m.22, ligne 174, 123840–124800 | 1/2 | -3,-2,-7 | +1,-5 | Échappée mi–fa–do, partenaire sol stable, position faible encodée |
| m.22, ligne 173, 123360–123840 | 4/1 | 15,13,12 | -2,0 | Anticipation fa réattaquée en ligne 174, partenaire mi→fa; concurrente : retard ascendant de la partie 1 |
| m.30, ligne 232, 169920–170880 | 1/2 | -3,-5,-9 | -2,-2 | Passage inférieur, partenaire fa→sol à la résolution; concurrente : retard ascendant de la partie 2 |
| m.31, ligne 239, 176640–177600 | 2/1 | 3,1,3 | -2,0 | Anticipation fa tenue; même rencontre compatible avec retard descendant de la basse (ligne 238). Accent typique de l'anticipation non soutenu. |
| m.40, ligne 302, 226560–227520 | 1/4 | -15,-18,-17,-16 | -3,+1 | Appoggiature ré–si–do, deux phases dissonantes, partenaire change fa→mi pendant la tenue; battue encodée |
| m.63, ligne 472, 360480–360960 | 3/1 | 12,10,15 | -2,+2 | Broderie ré–do–ré, partenaire ré→si à la résolution |
| m.131, ligne 833, 630720–632640 | 4/1 | 12,17,16 | +5,-1 | Appoggiature mi–la–sol dièse, partenaire stable, accent typique non soutenu |

Dans ce dernier cas, la même note la (spine:4:row:833) est aussi un retard contre la partie 3 à 631680–632640, intervalles 9,10,9 et résolution -1. Le réseau conserve les deux rôles et deux partenaires. Dans m.31, le profil oppose l'accent typique du retard et celui de l'anticipation, sans décider d'autorité de la voix structurelle. Les changements et relations sont établis sur les données, pas sur une réduction des notes.

### MIDI pédagogique contrasté

OCOMP-250/retard-appoggiature.mid, blob Git e6955a21c7dee51582470efc1f41e172a250270f, vérifié sur les octets décodés du connecteur. 15 attaques via mido, trois parties par canal, 4/4 et 480 PPQ. Quatre épisodes de paire, six lectures : deux retards, deux appoggiatures et deux anticipations tenues concurrentes. Aux ticks 1920–2400 et 5760–6240, le même fa du dessus forme une quarte composée avec do et descend à mi. Le premier fa (canal 2, attaque 480) est tenu; le second (attaque 5760) est attaqué après saut de la note précédente. Les deux relations avec la basse sont distinctes et leurs accents encodés compatibles. Les relations supplémentaires avec la voix intérieure ne sont pas deux retards/appoggiatures indépendants. Aucune inférence de liaison écrite depuis MIDI.

## Clôture et réemploi

C08 couvre le noyau opérationnel des familles demandées, dans les deux registres, avec partenaires mobiles, phases multiples, accents déclarés et lectures concurrentes. Les formes non typiques (échappées/appoggiatures sans opposition, anticipations approchées par saut, ornements multiples dans un même épisode avec changement de patient), les réductions harmoniques/historiques et la perception d'accent restent des extensions ou questions de contexte. Le profil préserve les cas indéterminés au lieu de forcer un rôle. Les opérations partagées peuvent évaluer des réalisations proposées ultérieurement sans second moteur de théorie; aucune génération de production. Le parcours CLI intégral reste à exécuter.
