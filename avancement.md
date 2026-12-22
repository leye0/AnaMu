# Avancement — chantiers 101/102 (fichier vivant, tenu par l'orchestrateur)

Mis à jour : 22 décembre 2026 (R3 terminée, 1285/1331 résolues — reste la relecture humaine).

## Décisions

- **MusicBrainz abandonné** (22 déc.) : pilote lot100 trop lent (14 min 28 s pour 90/100 chansons à cause des 503 en cascade sur les retries). Ne pas relancer. La recherche graduée passe par les sources internes du dépôt + réexamen de connaissance.
- Pas de promotion sans preuve : toutes les annotations « connaissance » sont `verification_independante=false`, non signées humainement.

## Fait et mergé sur `main`

- **Figeage** `c6a53469` + `new_chantiers.md` détaillé (655 lignes) `3115f147`, mergés `ecc02b2f`.
- **Vague 1** : 101.1 requêtes MusicBrainz normalisées (1331 lignes, rejeu identique) #1265 ; triage LLM 5 chansons/232 affirmations (40 soutenues MIDI, 41 audio-only, 19 connaissance externe, 132 invérifiables) #1266 ; schéma v0 du langage L0/L1/L2 #1267.
- **Vague 2 (102)** : 24 traits L1 définis et validés contre le schéma (24/24) #1275 ; calculs MIDI sur les 132 invérifiables du triage → 14 soutenues, **66 fausses confirmées**, 52 restantes #1276.
- **101 connaissance — les 1 331 chansons classées par le modèle** (tranches 1–6 mergées #1268–#1273, consolidation #1274) :
  - A premier coup : **360** · B hésitant : **928** · C recherche : **43** (partition fermée vérifiée contre le catalogue).
  - Confrontation r57 (Tier 2, dans `corpus/pop/genre/connaissance-rapport.md`) : sur les A, 49 accords genre+sous-genre, 189 cas où r57 était inconnu, 57 désaccords de famille, 65 désaccords de sous-genre.
  - File de recherche : 971 items B/C dans `corpus/pop/genre/file-recherche.json` (lot100 d'abord : 68 items).
- **Vague 2 (lot100)** : 100 chansons éditées en genre/sous-genre de connaissance (analyse en conversation, à consigner comme couche si utile).

## En cours — vague 3 : recherche graduée R2 sur les B/C

Pour chaque tranche, réexamen ciblé des seules chansons B/C avec, dans l'ordre : détail r57 par chanson (`couverture.json` : sources précises, désaccords conservés ; `sources.json` : suggestions d'inventaire MIDI, étiquettes source), métadonnées catalogue, projections v2 du lot100 quand la chanson y est, analyses LLM des 21 chansons de référence quand applicable, puis connaissance approfondie (discographie de l'artiste, album, époque, featuring). Sortie par chanson : résolu (genre+sous-genre, preuves citées) ou reste hésitant/inconnu avec motif — jamais de remplissage.

- [x] R2 tranche 1 (B/C = 172) — **160 résolues**, 12 hésitantes, 0 inconnue (#1277)
- [x] R2 tranche 2 (B/C = 149) — **134 résolues**, 13 hésitantes, 2 inconnues (#1278)
- [x] R2 tranche 3 (B/C = 152) — **123 résolues**, 28 hésitantes, 1 inconnue (#1279)
- [x] R2 tranches 4–6 (122 + 169 + 207 B/C) — **116 + 155 + 192 résolues** (#1280–#1282)
- [x] Consolidation R2 (#1283) : **1240/1331 résolues** (A 360 + R2 880), 79 hésitantes, 12 inconnues — détail dans `corpus/pop/genre/restes-apres-r2.json`
- [x] R3 sur les 91 restes — **45 résolues de plus** (dossiers focalisés, MIDI calculés pour 8/91 présents dans le lot privé) (#1284–#1285)
- [x] Consolidation R3 (#1286) : **1285/1331 résolues** (A 360 + R2 880 + R3 45), **46 restantes** nommées dans `corpus/pop/genre/restes-apres-r3.json` avec la prochaine étape qui trancherait par chanson
- [x] Échantillon de contrôle humain préparé : 30 chansons (10 par état A/R2/R3, tirage reproductible) dans `corpus/pop/genre/echantillon-controle-connaissance.json` — verdicts humains à consigner dans le fichier
- [ ] **R4 web** sur les 46 restes : recherche web par chanson (moteur de recherche, puis page Wikipedia de la chanson — genre en infobox — ou équivalent sourcé), convergence avec les preuves internes. 2 agents lancés (23 + 23).
- [ ] **Relecture humaine** : échantillon de 30 + restes éventuels après R4 web (écoute ciblée seulement si le web ne tranche pas)
- [ ] Promotion éventuelle en annotations signées après contrôle (chantier 57, étape verdicts)

## Restes connus

- Pilote MusicBrainz lot100 : 90/100 en cache privé (124 réponses), abandonné sans fichier de sortie — assumé, voir décision ci-dessus.
- 928 B : beaucoup d'hésitations sont des frontières de taxonomie (pop/dance, pop_rb/rb_contemporain, pop_rock/rock_pop) autant que des chansons non reconnues ; R2 sert à les trier.
- Aucune écoute humaine consignée pour les promotions 102 antérieures ; rien n'est promu « à l'écoute » ici non plus.
