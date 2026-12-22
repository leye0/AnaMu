# Lecture musicale intégrée — a07 et a19

Exécution locale du 22 décembre 2026. Les seules entrées musicales de cette
livraison sont `corpus/pop/llm-analysis-blind50/a07.mid` et `a19.mid`, complets.
Les analyses Gemini correspondantes servent à poser les questions ; leurs
affirmations ne sont pas une vérité de référence.

## Ce qui devient exploitable

`analyse-piece --midi-profile gm1 --format lecture` exécute les mêmes
41 détecteurs que les formats existants, puis écrit `lecture.json` et
`lecture.md`. Ce parcours ne passe pas par les anciens scripts traits50.

La lecture relie aux dates et aux événements sources : collections nommées
par couche déclarée, grave observé et alternatives ; retours de suites de
collections sur la grille écrite ; entrées et sorties de couches ; registres
et intervalles des lignes monophoniques ; exemples des familles motiviques
déjà calculées ; preuves de backbeat existantes ; densité et changements
d'effectif. Les programmes restent des déclarations et les adresses MIDI
ne deviennent pas automatiquement des voix chantées.

Les primitives de reconnaissance et de dénomination sont communes dans
`sonority_readings.py`. Elles évaluent également les touches d'un voicing
proposé, sans recopier une théorie destinée à la composition. L'alias
`detectors.CHORD_TEMPLATES` reste compatible avec ses consommateurs.

## Confrontation musicale

**a07.** Les 140 avertissements de chevauchement du lecteur initial concernent
tous des doublons avec mêmes touche, début et fin. Les événements restent
intacts ; le lecteur les distingue désormais des véritables chevauchements
dont les durées diffèrent. Ce défaut de contrat bloquait l'harmonie et les
motifs d'un arrangement pop ordinaire.

- La ligne `track:2:channel:2` est maintenant disponible : La3–Do♯6,
  avec des occurrences de Do♯6 vers 4:45,9 et 5:00,7. Gemini situe également
  la culmination aiguë dans ces passages. L'ambitus global inclut le riff
  instrumental ; il ne devient pas une tessiture de chanteur.
- Le retour Ré majeur–Mi majeur est localisé vers 1:54,5, 3:08,3 et 4:07,4,
  dans la couche déclarée piste 1/canal 2 (numérotation humaine des canaux).
  Ces repères sont proches des changements de pôle décrits par Gemini.
- Le retrait de basse/batterie vers 3:37,8 et leur retour dans le passage
  ouvert vers 4:07,4 sont visibles dans le parcours des couches. Les dates
  sont celles de la grille MIDI, pas un alignement certifié avec le WAV.
- Plusieurs collections de l'autre couche de guitare restent inclassées,
  et des quintes sans tierce ne sont pas complétées arbitrairement en
  accords majeurs. La grille B–F♯–E décrite par Gemini n'est donc pas
  encore restituée comme trajectoire harmonique argumentée.

**a19.** Les expansions d'effectif vers 1:10,9 et 2:28,5 et la soustraction
finale à 4:35,8 se rapprochent des refrains et de la coda de Gemini. À la
fin, la seule couche encore active est piste 3/canal 3. Les noms Si mineur,
Sol majeur, Ré majeur, La majeur, Fa♯ majeur/mineur sont disponibles dans
des collections localisées ; ils ne suffisent pas encore à reconstruire
la progression par section. Le tempo écrit (96/99 à la noire) diffère du
tempo estimé par Gemini : cette confrontation ne tranche pas à elle seule
la pulsation entendue.

## Coût et corrections

Mesures avec `--profile-detectors`, un seul run lourd à la fois, plafond
300 s, mémoire estimée maximale 2 Gio, enveloppe RAM/CPU conservée.
Le mécanisme local est le superviseur, sans enforcement noyau déclaré.

| Entrée / format | Temps mural | Pic RAM, octets | Rapport JSON, octets | Issue |
|---|---:|---:|---:|---|
| a07 / lecture | 90,775 s | 940 847 104 | 1 506 585 | succès |
| a19 / lecture | 109,1129 s | 1 231 015 936 | 2 317 566 | succès |
| a07 / json historique léger | 124,2888 s | 1 115 717 632 | 22 858 058 | succès |

Le parcours initial d'a07 (44,699 s) bloquait les mécanismes musicaux :
ce n'est pas une référence de vitesse comparable au parcours débloqué.
Après déblocage, la première restitution JSON a dépassé 2 Gio ; la
restitution corrigée ci-dessus garde toutes ses 11 282 observations/traits.

Optimisations : reprise des budgets et résultats partiels motiviques déjà
locaux ; cache borné des affectations identiques de voix implicites, avec
événements propres à chaque occurrence ; cache des lectures de classes ;
suppression d'une projection légère inutilisée ; empreinte canonique
calculée par sous-documents ; arrêt des conversions de preuves qui étaient
immédiatement jetées par le format léger.

Sur huit fenêtres réelles de 17 notes de guitare d'a07, les résultats complets
du calcul d'affectation sont identiques avant/après cache : 0,421 s dans
l'ancien calcul, 0,430 s à froid et 0,00058 s à chaud. Ce relevé local ne
mesure pas une accélération générale du CLI. L'ancienne et la nouvelle
empreinte canonique coïncident sur la lecture réelle d'a07. Aucune suite de
tests n'a été créée ou exécutée ; les vérifications portent sur les parcours
musicaux, les sorties relues et la compilation Python des modules modifiés.

## Rejouer

Depuis la racine contenant les MIDI privés autorisés :

```bash
mkdir -p analysis/.cache/cli-reading/tmp
export TMPDIR="$PWD/analysis/.cache/cli-reading/tmp"
export ANAMU_RUN_ROOT="$TMPDIR"
export PYTHONPATH="$PWD/analysis"
.venv/bin/python -m anamu_analysis analyse-piece \
  corpus/pop/llm-analysis-blind50/a07.mid --midi-profile gm1 \
  --format lecture --progress --profile-detectors \
  --resource-caps-mode supervisor \
  --heavy-lock-dir "$PWD/analysis/.cache/heavy-lock" \
  --out "$PWD/analysis/.cache/cli-reading/a07"
```

Remplacer uniquement a07 par a19 pour le second parcours. Dans le worktree
de livraison, le chemin MIDI pointait vers le corpus original en lecture
seule. Les rapports complets ne sont pas committés ; le relevé compact est
dans [cli-musical-reading-execution.json](cli-musical-reading-execution.json).

## Ce qui reste à comprendre

Les dix rubriques de la lecture ne certifient pas les dix compétences de
Gemini. Il reste notamment : réduction harmonique avec notes étrangères et
arpèges, interprétation des degrés/cadences/centres, frontières et fonctions
de sections, ligne de chant, hiérarchie des motifs et phrasé, niveaux de
pulsation et groove, tension et climax fondés sur plusieurs paramètres,
jugement critique, propriétés sonores et contexte.

Les recherches motiviques bornées d'a07 et a19 restent partielles et le
signalent ; leur inventaire n'est pas exhaustif. Les repères d'activité
peuvent sursegmenter une phrase à cause d'une intervention courte : ils ne
doivent pas devenir une forme par simple renommage. La suite doit mobiliser
les réductions et raisonnements existants avant d'ajouter des mécanismes.
Cette livraison ne mesure pas l'exhaustivité de la matière universitaire.
