# R32 — Choix du rendu sonore (chantier 41, décision avant implémentation)

Décision consignée le 21 décembre 2026, avant toute implémentation du chantier 41
(interface produit de génération musicale guidée par prompt). Fichiers de référence
de la tâche : `analysis/anamu/rendering.py` (à créer par cette décision),
`analysis/pyproject.toml` (extra `audio` = `numpy>=1.26`, déjà présent, inchangé
dans sa nature optionnelle).

## Voies comparées

- **(a) Synthèse algorithmique locale** : numpy, oscillateurs + enveloppes ADSR +
  harmoniques par famille. Existant réutilisé :
  `analysis/anamu_analysis/realization/synth.py` (`render_note`, `adsr`,
  `oscillator`), `audio.py` (mixage/soft-clip/WAV PCM16 stdlib),
  `render.py` (document → buffer, rapport de provenance, limites déclarées).
- **(b) FluidSynth + SoundFont** : moteur externe `fluidsynth` + banque `.sf2`,
  rendu offline du MIDI (`-ni -F wav -r 44100 banque.sf2 fichier.mid`).

Aucune banque non licenciée n'a été téléchargée ni utilisée. La seule banque
examinée est celle ci-dessous, extraite localement par `apt-get download`
(paquets Ubuntu noble, extraction `dpkg-deb -x` sous `$TMPDIR`, aucune
installation système, aucun sudo) — exécutable seulement pour la comparaison.

## Licences exactes des ressources retenues / écartées

| Ressource | Licence exacte (preuve lue) | Statut |
|---|---|---|
| numpy (voie a) | `License-Expression: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` (métadonnées du paquet installé, numpy 2.5.5) ; dépendance déclarée `numpy>=1.26` en extra `audio` | **Retenue** (code, pas de ressource audio) |
| FluidSynth 2.3.4 (`libfluidsynth3`, paquet `fluidsynth` 2.3.4-1build3) | `License: LGPL-2.1+` pour `Files: *` (en-tête du fichier `copyright` Debian du paquet) ; exceptions mineures documentées dans le même fichier (LGPL-2+ pour quelques fichiers, domaine public pour `doc/examples/*`, CC-BY-SA-3.0 pour un fichier de doc) | Licence vérifiée, mais **non retenue comme dépendance par défaut** (voir décision) |
| FluidR3_GM.sf2 (paquet `fluid-soundfont-gm` 3.1-5.3) | MIT : champ INFO interne `ICMT = "Licensed under the MIT License."`, `ICOP = "Frank Wen 2000-2002, 2008; Toby Smithe 2008"` ; confirmé par le `copyright` Debian citant le README (« I hereby release Fluid under the MIT license ») | Licence vérifiée, **non retenue comme ressource embarquée par défaut** (142 Mo, téléchargement système requis) |
| Toute autre banque SoundFont / sample non présent localement | Licence non vérifiée | **Écartée** — aucune ressource de ce type n'est référencée par le code ni la documentation |

## Écoute comparative documentée (même réalisation, deux voies)

Protocole borné exécuté le 21 décembre 2026 (script jetable sous `$TMPDIR/r32-rendu/`,
non déposé ; mesures ci-dessous, pas de jugement perceptif généralisé déduit des
seules mesures) :

- **Même réalisation d'essai** construite pour les 4 familles demandées
  (piano GM0 : C4-E4-G4-C5 ; cordes synthétiques GM40 : accord C3-E3-G3 tenu ;
  cuivres GM61 : C4-F4-A4-C5 ; percussions canal 9 : caisse/grosse/flbal),
  100 BPM effectif du rendu (spq 0,5 s), 44100 Hz stéréo.
- **Pièce réelle du dépôt** en plus : `analysis/examples/composition-generation/libre.mid`
  rendue par la voie (b) (18,4 s, pic 0,047, centroïde ≈1875 Hz) — preuve que la
  voie (b) rend un MIDI réel du projet, pas seulement la réalisation d'essai.

Mesures descriptives obtenues (même fenêtre, voies appariées) :

| Critère audible/mesurable | (a) numpy local | (b) FluidSynth + FluidR3 |
|---|---|---|
| Pic / niveau | 0,825 (soft-clip + normalisation déclarées) | 0,099 (niveau de sortie brut du moteur, aucune normalisation appliquée) |
| Centroïde spectral | ≈6744 Hz | ≈2504 Hz |
| Énergie 2–8 kHz (fenêtre 0,2–0,4 s) | 4,7 (moy. spectrale) | 0,5 |
| Énergie 0–500 Hz (même fenêtre) | 32,8 | 3,9 |
| Decay piano (RMS 0–0,1 s → 0,4–0,5 s) | 0,185 → 0,169 (quasi plat : oscillateur entretenu) | 0,019 → 0,017 (aussi entretenu sur cette fenêtre, niveau ~10× plus faible) |
| Percussions | bruit seedé fixe (`pitch*7+vel`) + décroissance exponentielle 30 ms — **inventé**, pas un son de caisse | échantillons GM réels de la banque (canal 9) |
| Timbre par famille | **un oscillateur par note** : piano/cordes/cuivres ne diffèrent que par forme d'onde + ADSR déclarés ; limites déjà écrites dans `render.py` (« aucun instrument réel, aucune fidélité instrumentale revendiquée ») | piano, cordes, cuivres, percussions **distincts par échantillons**, avec attaque/résonance propres à chaque programme GM |
| Voix / pédale / bend | absents (déclarés) | présents selon la banque et le MIDI |

Lecture : la voie (b) est **audiblement plus plaisante et plus fidèle par famille**
(piano vs cordes vs cuivres vs percussions y sont de vrais timbres distincts,
decay et bruit de percussion réels), alors que la voie (a) reste un oscillateur
unique entretenu — ses harmoniques/ADSR varient le caractère sans créer
d'identité instrumentale. La voie (a) gagne sur la portabilité et le déterminisme
d'installation (voir ci-dessous), pas sur la qualité d'écoute.

## Critères transverses

| Critère | (a) numpy local | (b) FluidSynth + SoundFont |
|---|---|---|
| Licence | BSD/etc. vérifiée (métadonnées paquet) | LGPL-2.1+ (code) + MIT (FluidR3) vérifiées localement |
| Portabilité local/CI | **pip seul** (`numpy>=1.26`, déjà extra `audio`) ; aucun binaire système, aucune banque à télécharger | binaire système (`libfluidsynth3` + dépendances SDL/pipewire/pulse) **et** banque de 142 Mo à fournir ; absent de cet environnement (`fluidsynth` non installé, aucune `.sf2` dans `/usr/share/sounds`) |
| Déterminisme | total : mêmes entrées → même buffer (aléa percussif seedé fixe) | total sur la même machine/banque : 2 passes → SHA-256 identique (`821afb07c47a8bd0…`, 882732 octets) ; dépend de la version du moteur et de la banque |
| Coût | 0 (bibliothèque déjà déclarée) | 0 en licence, mais coût d'installation/CI (binaire + 142 Mo de banque) |
| Fidélité par famille | faible (1 oscillateur) | bonne (échantillons GM par programme) |

## Décision

**Voie par défaut du chantier 41 : (a) synthèse algorithmique locale sous numpy**
(réutilisant `realization/synth.py` + `audio.py` + `render.py`), exposée via
`analysis/anamu/rendering.py` comme **extra optionnel** : le noyau symbolique
(composition, analyse, exports MIDI/MusicXML) fonctionne sans numpy — vérifié le
21 décembre 2026 en bloquant l'import numpy, `anamu.composition_generation` et
`anamu.integration.adaptateurs` s'importent sans lui.

**Voie (b)cartographiée mais non retenue par défaut** : FluidSynth (LGPL-2.1+) +
FluidR3_GM.sf2 (MIT) forment l'amélioration d'écoute la plus plaisante dès qu'une
installation système et la banque sont disponibles ; elle reste une **option
future explicite** (branche « rendu qualité » derrière un extra séparé et une
banque fournie/vérifiée), jamais une dépendance du noyau ni un téléchargement
implicite de samples. Raison du non-choix par défaut : portabilité CI/local
(binaire système + 142 Mo absents de l'environnement de référence) — et non la
qualité, où (b) est supérieure.

Conséquence immédiate bornée de cette décision : création de
`analysis/anamu/rendering.py`, façade mince et paresseuse (import numpy différé,
échec explicite et signalé si l'extra est absent) qui délègue à
`anamu_analysis.realization` sans dupliquer la théorie ni les limites déjà
déclarées. Aucune banque `.sf2` n'est vendored ni référencée en dur.
`analysis/pyproject.toml` : l'extra `audio = ["numpy>=1.26"]` suffit ; aucun ajout
de dépendance FluidSynth (pas un paquet pip de ce dépôt).

## Limites de cette décision

- Comparaison menée par un agent, mesures descriptives + lecture des sorties ;
  **aucune écoute humaine indépendante** n'a été réalisée dans cette tâche.
  Une relecture d'écoute humaine des deux WAV reste souhaitable avant de
  promouvoir la voie (b) en option produit.
- La réalisation d'essai est courte (4 familles, 5 s) ; `libre.mid` réel n'a été
  rendu que par la voie (b) (la voie (a) le rend via `render_document`, déjà
  validé par le chantier 6 / r32 réalisation symbolique).
- Les chiffres spectraux ci-dessus comparent des fenêtres appariées mais des
  niveaux de sortie différents (0,825 vs 0,099) : ils décrivent les fichiers
  produits tels quels, pas une égalisation perceptive.
