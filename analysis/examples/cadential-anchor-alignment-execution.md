# Arrivées fondamentales-tierces et convergence des deux voies — 2 décembre 2026

## Problème et opération

Les cinq arrivées de [OLART-234](cadential-trajectory-execution.md) existaient déjà dans le calcul des configurations cadentielles sur touches actives, mais étaient absentes de la voie fonctionnelle de [formules et marches](harmonic-syntax-execution.md). Il ne manquait pas des attaques : les arrivées contiennent uniquement fondamentale et tierce, la quinte étant absente. CM-212 décrit aussi la différence entre retour rapide et nouvelle région soutenue, sans exiger de triade complète.

La passerelle `arrival_bridge.py` (`7fcd091d9d3285810059c3fca14aa762f963b2f4`) rapproche les configurations de `cadential_arrivals` et les ancrages de `harmonic_paths`. Même date, même ensemble d'identifiants actifs, mêmes classes et même touche la plus grave. Seule une destination fondamentale-tierce de V–I déjà étayée, avec source et destination en position fondamentale et coattaques concordantes, peut rejoindre les ancrages des unités. Les autres lectures et écarts restent observables; la concordance n'est pas une preuve indépendante. Les ancrages d'origine, chemins jazz et détecteurs cadentiels ne changent pas.

Le noyau `functional_units.py` (`ef063e7a426167575df65fdfbb127a0bad13eeb2`) conserve l'évidence d'alignement et un degré I incomplet, `unobserved_fifth_pc`, jamais un événement ajouté. `harmonic_syntax.py` (`24ed42127ab0f8faedfd9b633d40f576c003a030`) reçoit les mêmes unités; un ancrage à deux classes ne devient pas un modèle de marche plurisonore. Les nouvelles références d'indices sont relatives à la liste d'ancrages enrichie, non à celle des chemins jazz ordinaires.

## Exécution musicale ciblée

Python/mido, dix MIDI pédagogiques existants, SHA Git recalculés tous conformes. 624 attaques, 211 tranches actives; 137 ancrages ordinaires, 10 promotions et 26 arrivées authentiques-compatibles comparées. Les blobs du noyau cadentiel (`7b8d4c01db93429fbed205b5ee855c97d55bae18`) et des trois modules modifiés ou ajoutés ont été vérifiés intégralement. Adaptateur local reproduisant les tranches actives et le regroupement des coattaques (sans enrichissement jazz), extraits nécessaires des autres primitives reproduits. Exécution du parcours passerelle → unités → formules sur les vrais MIDI; sérialisation JSON. Pas de CLI intégrale, pas de suite de tests ni nouvelle composition. DNS GitHub indisponible au terminal.

| Fichier (docs/courses/) | SHA Git | Attaques | Promotions | Unités avant → après | Formules avant → après |
|---|---|---:|---:|---:|---:|
| berklee/CM-211/six-quartes-trois-fonctions.mid | 903eba91fc5867c8d6389a128cdbb040e8fef521 | 108 | 0 | 7 → 7 | 12 → 12 |
| mcgill/MUTH-251/exemple.mid | eeba8bf3a0337b88424b4014a722d202befcf760 | 22 | 0 | 1 → 1 | 0 → 0 |
| berklee/HR-214/exemple.mid | ba02e2c01adf996765433944420a868f5a756d28 | 64 | 0 | 0 → 0 | 0 → 0 |
| udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid | 17700a57c7d95f4dfb825c63042113fa8970d928 | 64 | 1 | 4 → 5 | 8 → 8 |
| berklee-online/OLART-234/cadencer-sans-conclure.mid | 87448c2edcdd58508b2e5c509a8155a259decf68 | 108 | 5 | 1 → 5 | 2 → 13 |
| berklee/CM-212/tonicisation-ou-region-en-sol.mid | 6303dfee2f152a3158213ff471cd490a168e9e7e | 132 | 4 | 5 → 9 | 14 → 21 |
| berklee/CM-227/exemple.mid | bacd38e1defbafc97003df379972b9c52ec7538b | 17 | 0 | 1 → 1 | 2 → 2 |
| mcgill/MUTH-251/diminue-ornement-ou-dominante.mid | 8f41d6c7c4aed04d3ac0dcbb8084ada742d68752 | 64 | 0 | 2 → 2 | 3 → 3 |
| berklee/CM-212/exemple.mid | b2101b340652b80c0295bfd536bc4f6dc66af07a | 15 | 0 | 2 → 2 | 3 → 3 |
| berklee/HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30 | 0 | 1 → 1 | 1 → 1 |
| Total | | 624 | 10 | 24 → 33 | 45 → 63 |

Avant = voie ordinaire à trois classes, après = même noyau avec les seules promotions étayées. Rapprochements de formules 18 → 33; aucune marche plurisonore dans ce lot. Les comptes sont des lectures, non des vérités indépendantes. Les fichiers déjà analysés ne constituent pas de nouvelles preuves indépendantes.

- OLART-234 : cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, 19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur). Les cinq unités ont maintenant une arrivée réelle, l'ancienne unité ouverte était due au seuil. Les formules IV–V–I et II–V–I avec substitution IV pour II sont distinguées; les approches successives en ré et do mineurs sont comparables sans inventer la quinte.
- CM-212 comparatif : première arrivée incomplète G à 11520, puis retour C à 14400. Dans la seconde variante, trois arrivées G aux ticks 44160, 51840, 61440; des unités II–V–I et I–VI–IV–II–V–I candidates (sous-formules disponibles) réutilisent les arrivées précédentes comme appuis. Ne pas appeler automatiquement toute arrivée en sol modulation.
- MTE-1221 : arrivée D♭ sans quinte à 26880 après A♭7 ; aucune nouvelle formule de trois degrés n'est inventée à partir de la paire. Les lectures allemandes et autres destinations restent distinctes.
- HR-214 : aucune promotion dans le passage modal; HR-213 : les arrivées jazz sur septièmes de tonique ne relèvent pas de cette voie cadentielle stricte et le mécanisme ii–V–I enrichi reste inchangé. CM-211 : l'arrivée cadentielle-compatible en fa sur basse do est rapportée comme configuration, pas une promotion ni une nouvelle unité fonctionnelle en fa.

## Limites et suite

Les preuves par notes actives qui ne coïncident pas avec une coattaque complète, renversements, arrivées avec tensions enrichies et arbitraires dyades demeurent hors promotion. Les unités peuvent être imbriquées ou tronquées; aucun découpage intégral, degré certain, modulation ou clôture perceptive ne suit mécaniquement. Prochain travail : comparer les confirmations successives dans les segments réels, intégrer les pivots et les ruptures temporelles, puis confronter une œuvre complète.
