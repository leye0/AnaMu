Voici l'analyse musicale complète fondée exclusivement sur les éléments factuels, datés et bornés du paquet culturel fourni.

---

### 1. Identification
* **Durée encodée :** `00:00.0–04:40.3` (`ticks 0–221505`), avec une résolution de 480 ticks par noire.
* **Tempos écrits :** 96.0 BPM et 99.0 BPM, régis par la carte de tempo déclarée au fichier (`declared_tempo_map`).
* **Métriques déclarées :** `1/4`, `2/4` et `4/4` (avec 105 mesures explicites en `4/4` relevées dans le calcul du trait rythmique).
* **Caractère borné aux faits :** Séquence MIDI multi-pistes (14 pistes actives répertoriées) dépourvue d'événements de paroles (`evenements_paroles_lus: 0`). Sur le plan rythmique, les mesures en `4/4` présentent un backbeat de caisse claire mesuré sur les temps 2 et 4 (ratio de 0,9053 sur les mesures avec batterie déclarée au canal 9). *Limite nommée :* le genre musical, l'intention du compositeur, l'émotion et le caractère perçu à l'écoute ne sont pas inférés par le moteur.

---

### 2. Structure section par section
L'organisation formelle repose sur la distribution des couches (notées `[piste, canal]`), les cycles harmoniques, les zones de préparation et les hypothèses de sections récurrentes (lesquelles demeurent à l'état d'hypothèses concurrentes sans validation perceptive ni paroles : `competing_hypotheses_no_lyrics_or_perceptual_validation`).

* **`00:00.0–00:22.4` (`ticks 0–17280`) — Ouverture à métrique changeante :**
  * `00:00.0–00:01.2` (`ticks 0–960`, `2/4`) : Silence initial (0 couche active, 0,0 attaque/noire).
  * `00:01.2–00:21.8` (`ticks 960–16800`) : Activité restreinte aux couches `[1, 0]` et `[14, 12]`, alternant `2/4` (`00:01.2–00:11.2`), `1/4` (`00:11.2–00:11.8`) et `2/4` (`00:11.8–00:21.8`). Deux axes formels indépendants (`form.independent_returns`, statut `encoded_event_observation`) bornent `00:00.0–00:11.2` et `00:11.8–00:21.8`.
  * `00:21.8–00:22.4` (`ticks 16800–17280`, `1/4`) : Charnière avec sortie de `[14, 12]` et entrées de `[2, 1]` et `[13, 11]`.
* **`00:22.4–01:01.2` (`ticks 17280–48000`) — Première grande région en `4/4` :**
  * Stabilisation en `4/4` dès `00:22.4`. Accumulation progressive : entrée de `[6, 5]` (`00:22.4`), relais de `[13, 11]` par le canal percussif `[9, 9]` (`00:27.3–00:29.7`), ajout de `[7, 6]`, `[8, 7]` et `[14, 12]` (`00:29.7–00:32.1`), puis entrée de `[3, 2]` et retrait de `[1, 0]` et `[14, 12]` (`00:32.1–00:41.8`).
  * De `00:41.8` à `01:01.2` (`ticks 32640–48000`), alternance régulière par paliers d'environ 2,4 secondes où la couche `[2, 1]` entre et sort au-dessus du socle maintenu `[3, 2]`, `[6, 5]`, `[8, 7]`, `[9, 9]`, ponctuée par `[14, 12]` à `00:58.8–01:01.2`. Cette zone est sous-tendue par les cycles de quintes sans tierce sur `[6, 5]` (`00:22.4–01:01.8`).
* **`01:01.2–01:10.9` (`ticks 48000–55680`) — Première zone de préparation (pré-refrain candidat) :**
  * Retrait de `[6, 5]` et `[14, 12]` à `01:01.2`, entrée de `[4, 3]` à `01:03.7–01:08.5`, puis réapparition de `[14, 12]` à `01:08.5–01:10.9`. *Alternative formelle :* peut également être lue comme la fin de la section précédente.
* **`01:10.9–01:49.7` (`ticks 55680–86400`) — Première occurrence de la section récurrente principale (famille 0 : refrain, section instrumentale récurrente ou couplet récurrent candidats) :**
  * Entrées simultanées de `[1, 0]`, `[5, 4]`, `[6, 5]`, `[7, 6]` (8 couches actives au total avec `[2, 1]`, `[3, 2]`, `[8, 7]`, `[9, 9]`) et retrait de `[4, 3]` et `[14, 12]`. Exécution de 8 répétitions du cycle harmonique de 4 accords sur `[5, 4]` et `[6, 5]`. Courtes respirations de `[3, 2]` à `01:32.7–01:35.2` et `01:42.4–01:44.9`.
* **`01:49.7–02:18.8` (`ticks 86400–109440`) — Première région intermédiaire :**
  * `01:49.7–01:54.6` : Chute d'effectif (sorties de `[1, 0]`, `[3, 2]`, `[5, 4]`, `[6, 5]`, `[7, 6]` ; entrée de `[13, 11]` avec `[2, 1]`, `[8, 7]`, `[9, 9]`), suivie d'une transition (`01:54.6–01:59.4`).
  * `01:59.4–02:18.8` : Reprise du dispositif d'alternance d'entrées/sorties de `[2, 1]` sur le socle `[3, 2]`, `[6, 5]`, `[8, 7]`, `[9, 9]` et retour du cycle de quintes sur `[6, 5]` (`01:59.7–02:19.1`).
* **`02:18.8–02:28.5` (`ticks 109440–117120`) — Deuxième zone de préparation :**
  * Même cinématique d'effectif que la première préparation : retrait de `[6, 5]` et `[14, 12]` (`02:18.8`), entrée de `[4, 3]` (`02:21.2`), ajout de `[14, 12]` (`02:26.1–02:28.5`).
* **`02:28.5–03:07.3` (`ticks 117120–147840`) — Deuxième occurrence de la section récurrente principale (famille 0) :**
  * Retour des 8 mêmes couches actives et des 8 répétitions du cycle harmonique principal. Retraits ponctuels de `[3, 2]` (`02:50.3–02:52.7` et `03:00.0–03:02.4`), et ajout de `[14, 12]` en clôture (`03:04.9–03:07.3`, portant l'effectif à 9 couches).
* **`03:07.3–03:47.3` (`ticks 147840–179520`) — Deuxième région intermédiaire (pont probable ou transition/couplet réorchestré) :**
  * `03:07.3–03:17.0` (`ticks 147840–155520`) : Rupture franche (7 couches sortent ; entrée isolée de `[12, 10]` accompagnée de `[8, 7]` et `[9, 9]`).
  * `03:17.0–03:46.1` (`ticks 155520–178560`) : Sortie de `[12, 10]` et entrée inédite de `[10, 8]` et `[11, 8]` (`03:17.0`), rejointes par paliers par `[6, 5]` (`03:26.7`), `[4, 3]` et `[7, 6]` avec retrait temporaire de `[8, 7]` (`03:34.0`), puis `[2, 1]` et `[8, 7]` (`03:36.4–03:43.7`), avant un léger repli (`03:43.7–03:46.1`).
  * `03:46.1–03:47.3` (`ticks 178560–179520`, `2/4`) : Mesure de coupure en `2/4` où seul le canal `[9, 9]` demeure actif.
* **`03:47.3–03:57.0` (`ticks 179520–187200`) — Troisième zone de préparation :**
  * Retour en `4/4` avec `[2, 1]`, `[3, 2]`, `[8, 7]`, `[9, 9]` (`03:47.3`), puis entrée de `[4, 3]` (`03:49.7`) et de `[14, 12]` (`03:54.6–03:57.0`).
* **`03:57.0–04:35.8` (`ticks 187200–217920`) — Troisième occurrence de la section récurrente principale (famille 0) :**
  * Ultime retour des 8 couches et des 8 répétitions du cycle harmonique, avec retraits brefs de `[3, 2]` (`04:18.8–04:21.2`, `04:28.5–04:30.9`) et ajout final de `[14, 12]` (`04:33.4–04:35.8`).
* **`04:35.8–04:40.3` (`ticks 217920–221505`) — Conclusion / Outro probable :**
  * Extinction simultanée de 8 couches (`[1, 0]`, `[2, 1]`, `[5, 4]`, `[6, 5]`, `[7, 6]`, `[8, 7]`, `[9, 9]`, `[14, 12]`), ne laissant que la seule couche `[3, 2]` achever le fichier par dépouillement.
* **Axes formels et récurrences globales :** Le moteur relève des récurrences exactes maximales traversant presque toute la pièce (ex. `00:01.25–04:35.7` / `ticks 960–217890` ; `00:32.1–04:40.3` / `ticks 24960–221505`) ainsi que des candidats d'échanges d'ancrage de registre (`orchestration.register_anchor_exchange`, statut `conditional_structural_candidates`) sur `00:22.4–00:41.8` et `01:10.9–03:07.3` (`70.9s–187.3s`).

---

### 3. Mélodie / lignes
Sept lignes monophoniques sont extraites, complétées par des motifs récurrents datés sur d'autres pistes. *Limite nommée (trou culturel `orchestration.register`) :* le registre MIDI décrit uniquement les hauteurs encodées ; la tessiture jouable, la transposition écrite et l'adéquation instrumentale ne disposent d'aucun détecteur et ne sont pas évaluées.

* **Profils des lignes monophoniques :**
  * **`track:1:channel:0` :** Registre `Fa♯/Sol♭4–Sol5` (ambitus : 13 demi-tons). 444 intervalles (72 notes répétées, 208 mouvements conjoints de 1–2 demi-tons, 164 sauts larges). Atteint son extrême aigu (`Sol5`) régulièrement dès l'ouverture et dans chaque section récurrente : `00:05.0`, `00:15.6`, `00:26.1`, `01:14.6`, `01:24.3`, `01:34.0`, `01:43.7`, `02:32.1`, `02:41.8`, `02:51.5`, `03:01.2`, `04:00.6`, `04:10.3`, `04:20.0`, `04:29.7`.
  * **`track:2:channel:1` :** Registre `La4–Si5` (ambitus : 14 demi-tons), ligne la plus active en nombre d'intervalles (613 : 162 répétitions, 230 mouvements conjoints, 221 sauts larges). Son extrême aigu (`Si5`) est concentré tardivement dans la deuxième région intermédiaire (`03:36.4` à `03:43.5`, 19 occurrences) et lors du dernier retour (`04:07.9–04:08.2`, `04:25.0–04:26.7`), où le discours interprétatif note un gain vers l'aigu sans densification du dessin dès `03:57`.
  * **`track:4:channel:3` :** Registre médium resserré `Si3–Sol4` (ambitus : 8 demi-tons, 53 intervalles dont 29 conjoints, 19 sauts, 5 répétitions). Extrême aigu entre `03:35.5` et `03:38.2`.
  * **`track:12:channel:10` :** Brève intervention dans le registre `Fa♯/Sol♭4–Ré5` (ambitus : 8 demi-tons, 20 intervalles majoritairement conjoints : 13 conjoints, 6 répétitions, 1 saut large), culminant à `03:08.9` et `03:09.1`.
  * **`track:13:channel:11` :** Registre `Ré4–La4` (ambitus : 7 demi-tons, 13 intervalles dominés par 11 notes répétées, 1 conjoint, 1 saut), extrême aigu à `00:22.1`.
  * **`track:7:channel:6` (registre grave) :** `Fa♯/Sol♭1–Si2` (ambitus : 17 demi-tons, 508 intervalles : 198 répétitions, 103 conjoints, 207 sauts larges). Extrême aigu à `03:36.4`, `03:37.4`, `03:41.2`, `03:42.3`.
  * **`track:8:channel:7` (registre très grave) :** `Si0–Si2` (ambitus : 24 demi-tons, soit deux octaves ; 195 intervalles très disjoints : 153 sauts larges, 40 conjoints, 2 répétitions). Extrême aigu à `03:26.7`, `03:27.7`, `03:28.7`, `03:43.7`.
* **Motifs récurrents datés (fenêtres de 32 attaques) et gestes locaux :**
  * *Sur `track:1:channel:0` :* Un motif initial (`Fa♯/Sol♭4, Fa♯/Sol♭5, Ré5, Ré5, Mi5...`) est exposé deux fois dans l'ouverture (`00:02.2`, `00:12.8`). Un motif apparenté commençant sur l'extrême aigu (`Sol5, Sol4, Sol4, Fa♯/Sol♭4, La♯/Si♭4, Do♯/Ré♭5, Mi5...`) structure les trois retours principaux à `01:14.6`, `01:24.3`, `01:34.0`, puis `02:32.1`, `02:41.8`, `02:51.5`, et `04:00.6`, `04:10.3`, `04:20.0`. Par ailleurs, le discours interprétatif relève une cellule conjointe descendante `Mi–Ré–Do♯` reliant les sons de l'accord à `01:13.7–01:14.3`, `02:31.2–02:31.8` et `03:59.7–04:00.3`.
  * *Sur `track:3:channel:2` :* Un motif caractéristique de préparation insistant 12 fois sur `Fa♯/Sol♭3` avant de bondir vers `Sol4, Sol4, Fa♯/Sol♭4, Ré4...` apparaît exactement dans les trois zones de préparation à `01:05.5`, `02:23.0` et `03:51.5`.
  * *Sur `track:7:channel:6` et `track:8:channel:7` :* `track:7:channel:6` déploie deux motifs graves complémentaires de 32 attaques (oscillant autour de `Ré2`, `La1`, `La2`, `Sol2`, `Fa♯/Sol♭2`, `Do♯/Ré♭2`) tout au long des sections récurrentes (12 occurrences dès `01:12.0`, `02:29.6`, `03:58.0` pour le premier ; 9 occurrences dès `01:20.5`, `02:38.0`, `04:06.5` pour le second). Simultanément, `track:8:channel:7` scande l'ostinato cyclique strict `Sol1–Ré1–La1–Fa♯/Sol♭1` (répété 8 fois par fenêtre de 32 attaques) à `01:10.9`, `02:28.5` et `03:57.0`.
  * *Sur `track:10:channel:8` :* Dans le registre suraigu (`La♯/Si♭5` à `Si6`), deux motifs d'arpèges/brisures de 32 attaques apparaissent exclusivement durant la deuxième région intermédiaire, à `03:17.0` et `03:26.7` pour le premier (`Si6, Ré6, Fa♯/Sol♭6, La6...`), puis `03:34.0` pour le second (`Fa♯/Sol♭6, La♯/Si♭5, Do♯/Ré♭6, Mi6...`).

---

### 4. Harmonie
L'analyse harmonique repose sur les collections de touches enfoncées (`key-down collections`) et l'appui des basses persistantes en classes de hauteurs (`Fa♯/Sol♭`: 749, `Ré`: 547, `Si`: 364, `La`: 358, `Sol`: 345, `Mi`: 207). *Limite nommée :* l'orthographe enharmonique et l'armure ne sont pas reconstruites.

* **Cycle harmonique principal — Famille 0 (`source [5, 4]`) :**
  * **Localisation et occurrences :** `01:10.9–01:49.7` (`ticks 55680–86400`), `02:28.5–03:07.3` (`ticks 117120–147840`) et `03:57.0–04:35.8` (`ticks 187200–217920`), à raison de **8 répétitions par bloc**.
  * **Séquence d'accords :** `Sol majeur – Ré majeur – La majeur – Fa♯/Sol♭ mineur` (doublée simultanément en quintes sans tierce sur `[6, 5]` : Famille 3, `Sol5 – Ré5 – La5 – Fa♯/Sol♭5`, 8 répétitions sur les mêmes blocs).
  * **Centre tranché dans le paquet (compatibilité diatonique conditionnelle, non tonalité établie) :** **Ré majeur** (`tonique_pc: 2`, soutenu par un appui de basse persistante de 547), produisant la marche de degrés **`IV – I – V – iii`** :
    * `Sol majeur` (`IV`) : accord du centre, fonction locale non tranchée.
    * `Ré majeur` (`I`) : tonique (arrivée possible, mais **pas une cadence prouvée**).
    * `La majeur` (`V`) : dominante (préparation potentielle de cadence).
    * `Fa♯/Sol♭ mineur` (`iii`) : accord du centre, fonction locale non tranchée.
  * **Centre concurrent publié (alternative maintenue) :** **Si mineur naturel** (`tonique_pc: 11`, appui de basse persistante de 364, également basé sur la compatibilité diatonique conditionnelle), sous lequel la même boucle se lit **`bVI – bIII – bVII – v`** (noté `VI – III – bVII – v` dans `inference_fonctionnelle`). Conformément aux règles du moteur, cette alternative diatonique reste ouverte au-delà du choix opératoire reposant sur le score d'appui grave.
* **Cycles de quintes sans tierce — Familles 1, 2 et 3 (`source [6, 5]`, statut `indetermine`) :**
  * **Famille 1 :** Pattern `Si quinte sans tierce – Ré quinte sans tierce – Fa♯/Sol♭ quinte sans tierce`, répété 4 fois par bloc à `00:22.4–00:41.8` (`ticks 17280–32640`), `00:42.1–01:01.5` (`ticks 32880–48240`) et `01:59.7–02:19.1` (`ticks 94320–109680`).
  * **Famille 2 :** Macro-cycle regroupant 4 fois le ternaire précédent (12 accords : `[Si5 – Ré5 – Fa♯/Sol♭5] × 4`), répété 2 fois sur `00:22.4–01:01.8` (`ticks 17280–48480`).
  * **Famille 3 :** Pattern `Sol5 – Ré5 – La5 – Fa♯/Sol♭5` (cf. ci-dessus, `01:10.9–01:49.7`, `02:28.5–03:07.3`, `03:57.0–04:35.8`).
  * *Motif d'indétermination :* Aucun centre conditionnel ni degré romain n'est émis pour ces trois cycles car des quintes ouvertes sans tierce ne permettent pas d'établir une modalité majeure/mineure sans inventer la tierce manquante.

---

### 5. Rythme et groove
Le groove est analysé sur 71 régions et 3 comparaisons préparation/retour, à partir des événements déclarés sur la piste 9 / canal 9 (`[9, 9]`). *Limite nommée :* l'affectation au canal 9 ne prouve pas acoustiquement la présence d'une batterie effective.

* **Backbeat mesuré (Trait L1 `rythme.backbeat_caisse_claire`, statut `present`) :**
  * Sur 105 mesures explicites en `4/4`, 95 contiennent de la batterie déclarée au canal 9 (fenêtres éligibles) et **86 présentent un backbeat de caisse claire sur les temps 2 et 4** (touches candidates 38/40), soit un **ratio de 0,9053** (supérieur au seuil de 0,5, avec une médiane de 2 frappes GM38 par mesure).
  * Ce backbeat couvre l'empan global `00:32.1–04:35.8` (`ticks 24960–217920`), avec quelques interruptions notables visibles dans la liste des spans validés : pas de mesure backbeat validée entre `00:39.4` et `00:41.8`, entre `01:08.5` et `01:10.9`, entre `01:57.0` et `01:59.4`, entre `02:26.1` et `02:28.5` (fins de préparations), ni durant la première moitié de la région intermédiaire de `03:07.3` à `03:26.7` (`187.3s–206.7s`), ni lors de la coupure en `2/4` (`03:46.1–03:47.3`) et de la fin de la troisième préparation (`03:54.6–03:57.0`).
* **Inventaire des surfaces nominales GM1 déclarées sur `[9, 9]` :**
  * **Socle principal (introduit entre `00:27.6` et `00:32.1`) :**
    * Touche 38 (`acoustic snare`) : 181 attaques, première attaque à `00:27.6`.
    * Touche 36 (`bass drum 1`) : 530 attaques, première attaque à `00:30.9` (le discours interprétatif note que la grosse caisse devient plus présente lors des reprises suivant les préparations).
    * Touche 41 (`low floor tom`) : 14 attaques, première attaque à `00:30.9`.
    * Touche 55 (`splash cymbal`) : 208 attaques, première attaque à `00:32.1`.
    * Touche 57 (`crash cymbal 2`) : 27 attaques, première attaque à `00:32.1`.
  * **Surfaces introduites tardivement dans la deuxième région intermédiaire (`03:07.9–03:27.3`) :**
    * Dès `03:07.9` : Touche 39 (`hand clap`, 50 attaques) et touche 85 (`hors carte GM1 déclarée`, 20 attaques).
    * Dès `03:17.0` : Touche 82 (`hors carte GM1 déclarée`, 116 attaques), touche 56 (`cowbell`, 44 attaques) et touche 49 (`crash cymbal 1`, 2 attaques).
    * Entre `03:26.1` et `03:27.3` : Touche 45 (`low tom`, 4 attaques dès `03:26.1`), touche 43 (`high floor tom`, 3 attaques dès `03:26.4`) et touche 40 (`electric snare`, 19 attaques dès `03:27.3`).
* **Emploi du charleston :** **0 attaque** relevée sur l'ensemble des touches nominales de charleston GM1 — touches 42, 44 et 46 (`note_attack_count: 0`). La subdivision aiguë du canal 9 repose donc dans l'encodage sur d'autres numéros de touches (tels que la touche 55 dès `00:32.1` ou la touche 82 hors carte GM1 dès `03:17.0`).

---

### 6. Orchestration du rendu MIDI
L'orchestration ci-dessous recense strictement les **programmes GM déclarés** (numéros 0-based et noms GM1 correspondants), sans préjuger du rendu acoustique réel.

* **Piste 1 / Canal 0 :** Programme GM déclaré `40` (*Violin*) — 445 dates d'attaque distinctes, plage MIDI `66–79`.
* **Piste 2 / Canal 1 :** Programme GM déclaré `79` (*Ocarina*) — 614 dates d'attaque distinctes, plage MIDI `69–83`.
* **Piste 3 / Canal 2 :** Programme GM déclaré `65` (*Alto Sax*) — 453 dates d'attaque distinctes, plage MIDI `54–69`.
* **Piste 4 / Canal 3 :** Programme GM déclaré `52` (*Choir Aahs*) — 54 dates d'attaque distinctes, plage MIDI `59–67`.
* **Piste 5 / Canal 4 :** Programme GM déclaré `62` (*Synth Brass 1*) — 96 dates d'attaque distinctes, plage MIDI `64–76` (support du cycle d'accords complets).
* **Piste 6 / Canal 5 :** Programmes GM déclarés `51` (*SynthString 2*) et `81` (*Lead 2 (sawtooth)*) — 211 dates d'attaque distinctes, plage MIDI `38–62` (support des cycles de quintes sans tierce).
* **Piste 7 / Canal 6 :** Programme GM déclaré `35` (*Fretless Bass*) — 509 dates d'attaque distinctes, plage MIDI `30–47`.
* **Piste 8 / Canal 7 :** Programme GM déclaré `35` (*Fretless Bass*) — 196 dates d'attaque distinctes, plage MIDI `23–47`.
* **Piste 9 / Canal 9 :** Programmes GM déclarés `0` (*Acoustic Grand Piano*) et `16` (*Drawbar Organ*) sur le canal réservé aux percussions GM1 — 854 dates d'attaque distinctes, `plage_hauteur: null` (touches traitées comme surfaces percussives nominales).
* **Piste 10 / Canal 8 :** Programme GM déclaré `0` (*Acoustic Grand Piano*) — 94 dates d'attaque distinctes, plage MIDI aiguë `69–95`.
* **Piste 11 / Canal 8 :** Programme GM déclaré `0` (*Acoustic Grand Piano*) — 94 dates d'attaque distinctes, plage MIDI médium-grave `42–71`.
* **Piste 12 / Canal 10 :** Programme GM déclaré `24` (*Acoustic Guitar (nylon)*) — 21 dates d'attaque distinctes, plage MIDI `66–74`.
* **Piste 13 / Canal 11 :** Programme GM déclaré `118` (*Synth Drum*) — 14 dates d'attaque distinctes, plage MIDI `62–69`.
* **Piste 14 / Canal 12 :** Programmes GM déclarés `119` (*Synth Tom*) et `122` (*FX 7 (echoes)*) — 17 dates d'attaque distinctes, plage MIDI `62–67`.

**Artefacts et particularités d'encodage observés :**
1. **Partage de canal MIDI :** Les pistes 10 et 11 partagent toutes deux le `canal_zero_based: 8` avec le même programme déclaré `0` (*Acoustic Grand Piano*) et exactement le même nombre de dates d'attaque (94), réparties en deux registres complémentaires (`69–95` et `42–71`), fonctionnant comme une écriture à deux portées/mains séparées sur un canal unique entre `03:17.0` et `03:46.1`.
2. **Dédoublement de programme grave :** Les pistes 7 (canal 6) et 8 (canal 7) déclarent toutes deux le programme `35` (*Fretless Bass*) sur des plages chevauchantes (`30–47` et `23–47`), superposant un motif mélodico-rythmique mobile (piste 7) et un appui fondamental plus grave et disjoint (piste 8).
3. **Changements de programmes internes et commandes sur canal 9 :** Les pistes 6 (`51, 81`) et 14 (`119, 122`) déclarent chacune deux programmes successifs ou combinés ; la piste 9 (canal 9) contient des messages de changement de programme (`0, 16`) typiques d'artefacts ou de sélections de kits sur canal percussif, ainsi que deux touches hors standard GM1 (`82` et `85`).

---

### 7. Dynamique, texture et climax
*Règle de prudence :* Les chiffres ci-dessous mesurent uniquement la **densité temporelle d'attaques par noire écrite** et le **nombre de couches pistes/canaux actives**. En l'absence de données de vélocité détaillées, de contrôleurs de volume/expression ou de mesure audio dans le paquet, ils ne prouvent ni un volume sonore réel ni un climax acoustique perçu ; toute lecture dynamique demeure conditionnelle.

* **Trajectoire de la densité encodée :**
  * **Étiage initial (`00:00.0–00:22.4`) :** De `0.0` attaque/noire (`00:00.0–00:01.2`) à `2.31` attaques/noire sur 2 couches (`00:01.2–00:21.8`, avec un creux à `1.0` lors de la mesure à `1/4` de `00:11.2–00:11.8`), puis `4.0` sur 3 couches à `00:21.8–00:22.4`.
  * **Premier plateau modéré (`00:22.4–01:01.2`) :** Montée à `7.125` attaques/noire (`00:22.4–00:27.3`), pic local à `12.75` sur 6 couches (`00:32.1–00:41.8`), puis stabilisation entre `6.5` et `8.25` attaques/noire (4 à 6 couches) de `00:41.8` à `01:01.2`.
  * **Creux systématiques des trois préparations :** Chaque zone de préparation abaisse la densité à **`5.5` puis `6.0` attaques/noire** (4 à 6 couches) : `01:01.2–01:10.9`, `02:18.8–02:28.5` et `03:47.3–03:57.0`. Conditionnellement au rendu, ce retrait partiel pourrait créer un effet de suspension mettant en relief l'entrée massive qui suit.
  * **Plateaux denses des trois sections récurrentes principales :** Lors des trois retours de la famille 0 (`01:10.9–01:49.7`, `02:28.5–03:07.3`, `03:57.0–04:35.8`), l'effectif monte à **8 couches** (et ponctuellement **9 couches**, maximum d'effectif simultané de la pièce, lors des fins de sections `03:04.9–03:07.3` et `04:33.4–04:35.8`). La densité s'établit à `14.47–14.56` attaques/noire, fléchit brièvement à `11.5` lors des retraits de `[3, 2]`, et remonte à `15.25–15.625`, atteignant `17.5` attaques/noire en fin de deuxième et troisième retours (`03:02.4–03:04.9` et `04:30.9–04:33.4`).
  * **Contraste extrême et culmination d'attaques dans la deuxième région intermédiaire (`03:07.3–03:47.3`) :**
    * Après un premier creux dans la première région intermédiaire (`2.875` attaques/noire à `01:49.7–01:54.6`), la coupure de `03:07.3–03:17.0` abaisse également la densité à `3.4375` attaques/noire sur 3 couches.
    * S'ensuit une escalade continue : `13.125` (`03:17.0–03:26.7`, 4 couches), `16.58` (`03:26.7–03:34.0`, 5 couches), `18.75` (`03:34.0–03:36.4`, 6 couches), jusqu'au **pic absolu de densité d'attaques encodées de toute la pièce : `23.17` attaques/noire** (8 couches actives) sur **`03:36.4–03:43.7` (`ticks 170880–176640`)**, suivi de `20.0` (`03:43.7–03:46.1`). *Conditionnellement* au mixage des vélocités et des timbres, ce passage — où coïncident également les extrêmes aigus de `track:2:channel:1` (`Si5`), `track:4:channel:3` (`Sol4`) et `track:7:channel:6` (`Si2`) — constituerait un candidat majeur au climax d'activité de l'arrangement, immédiatement brisé par la mesure en `2/4` à 1 seule couche (`3.0` attaques/noire à `03:46.1–03:47.3`).
  * **Extinction terminale (`04:35.8–04:40.3`) :** Chute abrupte de `14.5` à **`0.40` attaque/noire** sur l'unique couche `[3, 2]`.

---

### 8. Paroles
* **Fait du fichier :** `evenements_paroles_lus: 0`, `phrases_horodatees: []`. Aucun événement texte de paroles n'est présent dans le fichier MIDI.
* **Conséquence analytique et limite nommée :** En l'absence totale de paroles horodatées, **aucune piste ni aucun canal déclaré (y compris les programmes *Alto Sax*, *Ocarina*, *Violin* ou *Choir Aahs*) ne peut se voir attribuer un rôle de voix chantée**. Par ailleurs, le concept `vocal.text_alignment` (*Paroles et alignement vocal*) est répertorié comme trou culturel non implémenté (`documented_not_implemented`).

---

### 9. Synthèse critique
À partir des seules relations encodées dans le paquet, l'écriture MIDI manifeste plusieurs caractéristiques structurelles nettes ainsi que des limites inhérentes au support :

* **Forces d'organisation déductibles des faits :**
  * **Architecture périodique et économie des moyens :** La pièce articule trois retours massifs rigoureusement homologues (`01:10.9`, `02:28.5`, `03:57.0`), chacun préparé par un sas de 9,7 secondes (`01:01.2`, `02:18.8`, `03:47.3`) présentant la même cinématique de retrait d'accompagnement, le même motif d'insistance sur `Fa♯/Sol♭3` (`track:3:channel:2`) et l'entrée de `[4, 3]`.
  * **Complémentarité des strates graves et harmoniques :** Lors des sections récurrentes, l'harmonie sur `[5, 4]` (`Sol – Ré – La – Fa♯m`) est verrouillée simultanément par des quintes sans tierce sur `[6, 5]`, un ostinato fondamental strict sur `[8, 7]` (`Sol1–Ré1–La1–Fa♯1`) et deux dessins mélodico-rythmiques plus mobiles sur `[7, 6]`.
  * **Renouvellement formel et dramaturgie de la densité :** Le fichier évite la simple répétition mécanique grâce à une ouverture asymétrique (`2/4` et `1/4`), un épisode contrastant marqué dès `03:07.3` introduisant des timbres GM et registres inédits (`[12, 10]`, puis `[10, 8]`/`[11, 8]` jusqu'au `Si6` et de nouvelles surfaces au canal 9) menant au pic de densité de `03:36.4–03:43.7`, une variation de registre aigu sur `[2, 1]` lors du retour de `03:57.0`, et une conclusion à contre-pied par effacement brusque à `04:35.8`.
* **Limites intrinsèques déductibles des faits :**
  * **Ambiguïté fonctionnelle et formelle :** Les cycles de `[6, 5]` entre `00:22.4` et `01:01.8` puis `01:59.7–02:19.1` omettent la tierce, laissant le mode indéterminé ; le cycle principal lui-même demeure partagé entre deux lectures diatoniques concurrentes (`Ré majeur` vs `Si mineur naturel`) sans cadence prouvée. De même, sans texte chanté, la distinction entre couplet, pré-refrain, refrain, pont ou thème instrumental reste indécidable avec certitude.
  * **Dépendance au synthétiseur cible :** La présence de touches percussives hors carte GM1 (`82`, `85`), de doubles programmes par piste et de deux basses fretless simultanées rend l'équilibre sonore réel fortement dépendant du module de rendu utilisé.

---

### 10. Niveau de certitude
Conformément aux statuts et portées d'exécution du paquet (`complete_piece_analysis: false`, `verification_independante: false`) :

* **Certain (statut `encoded_event_observation` et faits bruts du fichier) :**
  * Durée (`00:00.0–04:40.3`, `221505` ticks), tempos écrits (`96.0`, `99.0` BPM), signatures (`1/4`, `2/4`, `4/4`), absence de paroles (`0` événement lu).
  * Inventaire des 14 pistes/canaux, programmes GM déclarés, plages de hauteurs MIDI, densités d'attaques par noire écrite pour les 60 passages de texture, ambitus et extrêmes datés des 7 lignes monophoniques, récurrences exactes/maximales de motifs.
  * Décompte des frappes par touche au canal 9 (dont l'absence totale des touches charleston 42/44/46) et présence mesurée du trait L1 `rythme.backbeat_caisse_claire` sur 86/95 mesures éligibles (ratio `0.9053`).
* **Probable / Conditionnel (statuts `conditional_structural_candidates`, `conditional_diatonic_compatibility_not_established_key`, `competing_hypotheses_no_lyrics_or_perceptual_validation`, `AnaMu_contextual_interpretation_not_listening_validation`) :**
  * Qualification fonctionnelle des sections (refrains à `01:10.9`, `02:28.5`, `03:57.0` ; pré-refrains à `01:01.2`, `02:18.8`, `03:47.3` ; pont à `03:07.3` ; outro à `04:35.8`) et candidats d'échange d'ancrage de registre.
  * Centre harmonique tranché en `Ré majeur` (`IV–I–V–iii`) sur la famille 0 par appui de basse persistante, face à l'alternative concurrente maintenue en `Si mineur naturel` (`bVI–bIII–bVII–v`), sans qu'aucune arrivée sur `I` ne constitue une cadence prouvée.
  * Interprétation perceptive des pics et chutes de densité d'attaques en termes de climax ou de mise en relief dynamique.
* **Hors-périmètre, limites du moteur et trous culturels (rendus tels quels depuis le paquet) :**
  * **Limites générales du moteur :** Collections de touches actives seulement, non tenue acoustique ni accords perçus (`key-down collections, not acoustic sustain or perceived chords`) ; noms enharmoniques d'affichage et non orthographe de partition récupérée (`enharmonic names are display alternatives, not recovered score spelling`) ; la note active la plus grave n'est pas une voix de basse identifiée et les alternatives de fondamentale sont conservées (`lowest active key is not an identified bass voice; root alternatives are retained`) ; les quintes à vide n'établissent pas de tierce majeure/mineure (`open fifths do not establish a major/minor third`) ; un noyau complet dans une collection plus large reste un candidat, les autres notes gardant une fonction non assignée ; les retours n'établissent ni couplet, ni refrain, ni pont, ni tonique, ni cadence ; les identifiants d'événements conservent la convention explicite FIFO du lecteur ; le genre, l'identité vocale, l'émotion et l'intention du compositeur ne sont pas inférés ; l'analyse est une lecture de relations MIDI et non une audition audio.
  * **Trous culturels (`documented_not_implemented` — aucun détecteur) :**
    1. `orchestration.register` (*Registre encodé et tessiture jouable*, bloc `melodie`, requiert `midi, score, context`).
    2. `vocal.text_alignment` (*Paroles et alignement vocal*, bloc `paroles`, requiert `midi, lyrics, score, context`).
  * **Portée d'exécution (`deferred_detectors` — non demandés dans cette passe `reading`, ce qui ne vaut pas absence) :** `motif_development_context`, `motif_direct_transposition_context`, `motif_metric_context`, `score_motif_context`, `audio_rhythm_context`, `spectral_voicing_context`, `spectral_pitch_context`, `audio_gate_context`, `audio_pair_context`, `audio_midi_clock_context`, `audio_signal_context`, `score_notation_context`, `performance_setup_context`, `jazz_voicing_context`, `pitch_collection_context`, `pitch_paired_context`, `score_entry_context`, `score_counterpoint_context`, `contextual_six_four`, `chromatic_context`, `contrapuntal_context`, `cross_line_melodic`, `pulse_context`, `clock_context`, `memory_context`, `relational_memory_context` (ainsi que des requêtes partielles sur `motif_family_context` et `rhythmic_context`).