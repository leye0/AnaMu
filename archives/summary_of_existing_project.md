# État du projet existant — 20 décembre 2026

AnaMu conserve son historique et son moteur de connaissances musicales. La consolidation a récupéré les travaux utiles des branches sans repartir d’un dépôt vide.

| Composant | État constaté |
|---|---|
| Moteur historique | `analysis/anamu_analysis/`, lecteurs MIDI/MusicXML/audio, concepts et observations conservés ; grilles locales, attributs datés et microtonalité intégrés. |
| Opérateurs récents | `analysis/anamu/` : harmonie, sonorités, tonalité, cadences, mineur, sixtes, diminuées, guides H13. Parcours existants exécutés ; représentation commune encore à harmoniser. |
| Objets et persistance | Modèles applicatifs, stockage mémoire et SQLite récupérés. Import de 64 notes réelles avec identités et temps exacts, puis relecture SQLite de 64 événements. |
| Intégration | `anamu_analysis.application_bridge` appelle le lecteur et l’analyseur historiques et alimente les lectures de sonorités récupérées ; les modifications ultérieures d’un document ne sont pas automatiquement réanalysées. |
| Génération et audio | Prototype conservé dans le tag d’archive ; MIDI 24 notes et rendu WAV exécutés avant archivage. Aucun rendu général de production revendiqué. |
| API | Façade Python partielle ; transport HTTP général absent. Les démonstrateurs C09 ne sont pas des opérations musicales complètes. |
| Corpus, cours, site | Sources existantes conservées en lecture seule pendant la consolidation ; aucun compteur de cours promu par les parcours. |

Le [bilan détaillé](analysis/recovery/README.md) donne la provenance et les exécutions. Le [suivi courant](AVANCEMENT.md) remplace les interprétations anciennes de l’avancement ; le [suivi historique](analysis/progress/HISTORIQUE.md) garde les acquis par domaine. Les neuf chantiers sont partiellement livrés ; aucun pourcentage global ni clôture G01–G11 n’est déduit des seuls exemples.

La suite consiste à combler les lacunes et relier les capacités présentes selon [goal.md](goal.md), sans refaire l’inventaire, la théorie musicale ou les fondations déjà disponibles.
