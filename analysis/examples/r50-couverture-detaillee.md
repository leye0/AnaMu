# r50 — Couverture détaillée des 346 lacunes (424 documents / 419 identités)

Registre étendu : `analysis/knowledge/course-concepts-coverage.json` (schéma v2, `extends_schema_version: 1` ; l'ancienne v1 reste lisible, champs r49 conservés inchangés). Garde-fou : `analysis/validation/r50_couverture_guard.py` (`timeout 300 python3 analysis/validation/r50_couverture_guard.py`, et `--countercase`).

## Méthode (bornée, déterministe, sans invention)

Pour chacun des 346 documents `lacune_nommee` de la carte r49 (309 `lacune_non_reconciliee`, 19 `lacune_documentaire_sans_apprentissage_atteste`, 18 `lacune_sans_concept_mobilisable_etabli`), extraction limitée aux headings de sa propre fiche sous `docs/courses/` (aucun scan récursif hors ce périmètre nommé au registre) :
- headings commençant par `Apprentissage` / `Domaine` / `Notions enseignées` (313 documents) : cités exacts dans `detail_r50.headings_cites`, catégories du gabarit (`MIDI_DIRECT`, `MIDI_PROXY`, `AUDIO_REQUIRED`, `CONTEXT_REQUIRED`, `NOT_MUSIC_ALGORITHM`, `UNKNOWN`) relevées dans la fiche entière (blocs d'apprentissage + verdicts en aval qui les classent) ;
- à défaut, questions vérifiables `Q… —` (7 documents, berklee-online) : citées de même, sans heading d'apprentissage affirmé ;
- à défaut, lacune documentaire précise (26 documents) : sections présentes citées, catégories relevées (ou « aucune »), aucun apprentissage mobilisable inventé.

Chaque document porte `detail_r50 = {motif_class, motif_precis (code+institution+headings+catégories+ancien motif), headings_cites, categories_gabarit_dans_blocs_cites, categories_gabarit_fiche, nature_headings_cites, source_kind: r50_bounded_heading_extraction, semantic_integration_affirmee: false}`. Aucun concept nouveau sans fragment cité ; aucune intégration sémantique affirmée par la seule carte. Les 78 `concept_atteste` r49 et les 8 familles de choix (`PIxx-111/112/211/212`, `ILxx`, `ENxx`, `LMAS-xxx`, `AMAS-xxx`) restent inchangés : familles nommées comme familles, jamais des cours.

## Comptes par motif précis (total 346)

| Motif précis r50 | Documents |
|---|---|
| `apprentissage_present_midi_direct_ou_proxy_sans_concept_mobilisable` | 284 |
| `documentaire_sans_apprentissage_atteste` | 26 |
| `apprentissage_present_hors_midi_audio_et_contexte_requis` | 12 |
| `apprentissage_present_hors_algorithme_musical` | 11 |
| `questions_verifiables_midi_sans_heading_apprentissage_ni_concept` | 6 |
| `apprentissage_present_contexte_requis_sans_midi_declare` | 4 |
| `apprentissage_present_categorie_gabarit_non_declaree_en_bloc` | 1 |
| `apprentissage_present_hors_midi_audio_requis` | 1 |
| `questions_verifiables_hors_midi_sans_heading_apprentissage` | 1 |

Matériau de départ (motifs r49) → précision r50 : 309 `lacune_non_reconciliee` + 19/18 anciens motifs documentaires sont remplacés, par document, par l'un des motifs ci-dessus fondé sur ses headings exacts (528 couples path+heading cités au total pour les lacunes précisées). UdeM concentre 175 des 346 lacunes.

## Comptes par institution et par motif

| Institution | apprentissage_present_categorie_gabarit_non_declaree_en_bloc | apprentissage_present_contexte_requis_sans_midi_declare | apprentissage_present_hors_algorithme_musical | apprentissage_present_hors_midi_audio_et_contexte_requis | apprentissage_present_hors_midi_audio_requis | apprentissage_present_midi_direct_ou_proxy_sans_concept_mobilisable | documentaire_sans_apprentissage_atteste | questions_verifiables_hors_midi_sans_heading_apprentissage | questions_verifiables_midi_sans_heading_apprentissage_ni_concept |
| berklee | 0 | 2 | 3 | 1 | 0 | 92 | 1 | 0 | 0 |
| berklee-online | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 6 |
| mcgill | 0 | 0 | 1 | 0 | 0 | 41 | 6 | 0 | 0 |
| mit | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| udem | 0 | 2 | 7 | 11 | 1 | 151 | 3 | 0 | 0 |
| udem-supplementary | 1 | 0 | 0 | 0 | 0 | 0 | 16 | 0 | 0 |

Avant précision (motifs r49) : berklee/lacune_documentaire_sans_apprentissage_atteste=1; berklee/lacune_non_reconciliee=98; berklee-online/lacune_documentaire_sans_apprentissage_atteste=4; berklee-online/lacune_non_reconciliee=3; mcgill/lacune_documentaire_sans_apprentissage_atteste=6; mcgill/lacune_non_reconciliee=40; mcgill/lacune_sans_concept_mobilisable_etabli=2; udem/lacune_documentaire_sans_apprentissage_atteste=7; udem/lacune_non_reconciliee=168; udem-supplementary/lacune_documentaire_sans_apprentissage_atteste=1; udem-supplementary/lacune_sans_concept_mobilisable_etabli=16. `mit` : 0 lacune (3/3 concept_atteste). Totaux registre : 424 documents, 419 identités, 78 concept_atteste, 346 lacune_nommee précisée, 0 sans couverture, 0 sans détail.

## Contrôles

- `timeout 300 python3 analysis/validation/r50_couverture_guard.py` → vert si chaque lacune porte un détail individualisé avec heading exact vérifié dans la fiche, catégories du gabarit présentes dans la fiche, motif ≥80 caractères mentionnant code+institution, aucune intégration sémantique affirmée, familles inchangées, comptes fermés.
- `--countercase` → rouge nommé attendu sur heading inventé (`HEADING_DETAIL_INTROUVABLE`), famille déclinée en cours (`FAMILLE_DECLINEE_EN_COURS`), ligne supprimée (`DOCUMENTS_COUNT`), motif générique sans heading (`DETAIL_SANS_HEADING_CITE`).
- Garde r49 rejoué : `timeout 300 python3 analysis/validation/r49_couverture_guard.py` reste vert (statuts/attestations r49 inchangés).
