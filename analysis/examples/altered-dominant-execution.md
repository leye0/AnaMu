# Dominantes altérées : voicing et ligne mélodique

Base 6fe9129bb19afd12f6cd3375ec65404e2a677398. Exécution locale du module altered_dominant.py (blob e5d60dd7749257da685263471379a84a1b25334a), de harmonic_paths.py intégral (ea70f616ecb4034e3e7b306d47a1eb95ff266150) et melodic_harmony.py intégral (33c4c865c56f6f0bfcd41b120f9425d65cc73e90). Mêmes adaptateurs locaux des primitives chord_candidates/QUALITIES/SCALES et diminished_relations que les rapports antérieurs, non les modules entiers. Lecture mido FIFO, source-lines reproduit le contrat sur ces fichiers; fichiers vérifiés par git hash-object. JSON strict. Pas de parcours analyse complet ni suite de tests, CI ou génération.

Les huit fichiers et 458 attaques sont les mêmes que dans minor-collection-context-execution.md. Deux observations positives distinctes; six fichiers sans observation pour ce contrat. Aucun taux de généralisation.

## HR-114 : b9 mélodique

docs/courses/berklee/HR-114/exemple.mid (eeb3fdb800e61bf4d3512419db0eefe60c7a36b9), fond la7 [45,57,61,64,67] stable 3840–5664. La classe de si bémol MIDI 70 (1 au-dessus de la) n'est pas dans le fond et est une extension modélisée; la quinte naturelle et tierce majeure restent présentes. La prochaine note effective de la même ligne track:0:channel:2, track:0:event:38, est la (69) à 4800, mouvement -1 demi-ton et silence de 67 ticks après la note précédente. La classe 0 appartient au noyau du même accompagnement. La seule collection compatible avec tout le fond et les notes admissibles de cette fenêtre parmi les hypothèses conservées est octatonic_half_whole. Ce n'est ni une prescription de gamme ni une preuve d'intention; la b9 est une graphie compatible.

## HR-213 : b5 / #11 intégrée au voicing

docs/courses/berklee/HR-213/exemple.mid (3d8f53e6a5205a34146cbeb06063894123bdc506), à 7680 [37,61,65,67,71], fondamentale candidate ré bémol (1), classe relative 6 (sol MIDI 67, track:0:event:46). La quinte naturelle relative 7 est absente, la tierce majeure présente. Le rapport conserve les hypothèses b5 et #11, ne déduit pas la graphie. À 9600, do maj7, relation de fondamentale tritone_substitute_root. La note sol du clavier est dans la partition polyphonique track:0:channel:0; endpoint individuel non assignable, donc null. La destination n'implique pas la résolution de toutes les tensions.

## Portée

Aucune extension identifiée n'est une obligation absolue. La classe 3 ou 8 relative ne prouve pas #9 ou #5 plutôt que leur équivalent enharmonique. Les coattaques et les notes sur fond stable ne sont pas une segmentation exhaustive. Un endpoint singleton peut sauter des événements non qualifiants; seuls les mouvements de la ligne dans une même fenêtre stable sont réellement adjacents. Six exemples négatifs n'établissent pas l'absence de tension hors des conditions du contrat.

Une étude séparée de triade augmentée (MUTH-251/exemple.mid) n'a pas été utilisée : les deux contenus base64 récupérés étaient identiques, mais leur blob local 80dec6d7da13057d861100fe1016b66dd358c823 ne correspondait pas au blob annoncé eeba8bf3a0337b88424b4014a722d202befcf760. Il faut récupérer un témoin vérifiable avant de présenter une nouvelle capacité d'analyse des triades augmentées comme démontrée.
