# Mineur variable et relations de tierces — parcours du 2 décembre 2026

## Exécution et provenance

Noyau `tonal_mode_relations.py`, blob Git local et publié `f4b3d7ede661687fecdaccd82a2c56b790fdfea1`. Exécution Python locale avec mido sur quatre fichiers existants, 122 attaques et 26 ancrages d'attaques simultanées, sans interpréter les marqueurs textuels. Empreintes de blobs Git recalculées et toutes conformes. Pour ce parcours isolé, la construction des ancrages de `harmonic_paths` a été reproduite sans son enrichissement par les candidats jazz ; le noyau exécuté reçoit les mêmes champs d'événements. Les extraits de `tonal_context` et `tonal_relations` nécessaires ont été reproduits localement, avec la même extension de collections que dans le dépôt. Le terminal ne résout pas GitHub : aucune exécution de la CLI intégrale ou compilation exhaustive du référentiel. Aucune suite de tests ni nouveau morceau.

## Résultats réellement produits

| Fichier, SHA vérifié | Attaques | Ancrages | Relations |
|---|---:|---:|---|
| `docs/courses/berklee/HR-114/exemple.mid` — `eeb3fdb800e61bf4d3512419db0eefe60c7a36b9` | 46 | 7 | 3 |
| `docs/courses/udem/MTE-12042/exemple.mid` — `d9cfd98c3c532c0c672595f4e83b04bab724ce50` | 35 | 8 | 1 |
| `docs/courses/berklee/CM-212/exemple.mid` — `b2101b340652b80c0295bfd536bc4f6dc66af07a` | 15 | 5 | 2 |
| `docs/courses/mcgill/MUTH-151/exemple.mid` — `01d28b82458c73425e26d8c29ee2522f8824df67` | 26 | 6 | 1 |

- **HR-114** : deux contextes candidats de ré mineur, ancrages de tonique 0–5760 et 5760–11520. Sol mineur (1920) et si♭ majeur (7680) appartiennent au mineur naturel et harmonique, avec sixte basse ; A7 (3840, 9600) appartient au mineur harmonique et mélodique ascendant, avec sensible do♯. A7 est aussi compatible avec le V de ré majeur, ce qui ne rend pas la région majeure. L'arrivée Dm→B♭ conserve deux classes (ré, fa) et constitue i→VI, pas une médiante chromatique ni un emprunt obligatoire. La ligne mélodique intermédiaire n'est pas intégralement analysée par les seuls ancrages.
- **MTE-12042** : ancrages 7680–13440, C–Fm–G7–C. Fm, tick 9600, est compatible avec iv mineur parallèle et non IV majeur ; l'arrivée C→Fm, de forme triadique, est conservée comme faible lecture locale concurrente en fa, pas une modulation. Retour G7→C.
- **CM-212** : 0–3840, C–A♭–D–G–C. A♭ est compatible avec VI des variantes naturelle et harmonique du mineur parallèle ; la relation C→A♭ (0–960) conserve seulement do, donc médiante chromatique compatible. D majeur ne correspond à aucune des quatre collections tertiaires de do examinées, et D→G fournit une autre destination locale de forme triadique. G→C appuie le retour. Ni médiante ni dominante appliquée n'établit à elle seule un nouveau centre.
- **MUTH-151** : C mineur 0–5760. D♭/F (1920) ne correspond à aucune des quatre collections tertiaires de do examinées ; il est conservé sans forcer un emprunt ou une gamme. L'autre mécanisme de préparation fournit la lecture napolitaine. G7, tick 3840, est compatible avec le V du mineur harmonique ou mélodique ascendant, ainsi qu'avec celui du majeur. C mineur suit.

Les sept relations ont été sérialisées en JSON. Pas de déduction d'un centre global ni de tenue réelle des classes communes. Les preuves par coattaques et par touches actives sont comparées séparément, avec les identifiants des notes tenues et les indices des groupes d'attaques intermédiaires.

## Couverture et réemploi

Le lot mobilise HR-114 (dominante du mineur et VI), MUTH-151 (napolitaine), CM-212 (chromatisme, emprunt et dominante appliquée), MTE-12042 (iv emprunté), MUSP-140 (gammes mineures) et le relevé du modèle de Luce Beaudet (parcours par tierces et installation des centres). Les fiches distinguent matière attestée, application AnaMu et comparateurs. Les opérations de comparaison de degrés et de collections sont réutilisables sur des accords proposés ultérieurement en composition. Le référentiel de gammes est partagé avec le module jazz ; les recherches antérieures de phrase et séquence gardent leur espace majeur/mineur naturel.

La collection du mineur mélodique ascendant est représentée, mais aucun exemple positif distinctif avec sixte haussée en contexte mineur n'a été observé dans ce lot. La double médiante chromatique est une relation de collection représentée, non une capacité validée positivement. Pas de classification d'une région par sa seule relation de tierce. Les ancrages (jusqu'à quatre noires entre dates et huit arêtes par bracket) ne constituent pas une segmentation complète. Le noyau de comparaison n'élimine pas les notes étrangères ni ne reconstruit des voix.

Prochaine étape : confronter les variantes non illustrées et les véritables changements de régions à des partitions notées ; exploiter les fonctions d'interpolation, déviation et substitution du modèle Beaudet sans confondre unité harmonique et phrase.

## Convergence avec la contribution concurrente

Après l'exécution, main a livré `minor_context.py` et `harmony.minor_collection_context` : sa voie stricte coupe les fenêtres à une autre arrivée et admet les septièmes sans quinte. La voie ci-dessus est rattachée au même concept pour les fenêtres mineures et au concept existant d'emprunt pour les fenêtres majeures. Elle conserve les arrivées concurrentes, les triades et les deux vues d'observation. Les preuves ne sont pas indépendantes si elles proviennent des mêmes événements. Les deux voies utilisent désormais les mêmes définitions de gammes et `diatonic_roles_for_scale`, dont l'option de quinte omise est préservée. L'intégration combinée n'a pas été exécutée en CLI.
