# Fiche de révision humaine — realisation-3be95b40fa1a6025

- Statut : **en_attente** (en_attente = aucune écoute humaine encore enregistrée ; accepte_humain = chaque pièce acceptée par un humain distinct du préparateur)
- Préparée par l'agent le 2026-12-21T13:05:25Z (agent-compose) — l'agent ne signe pas.
- Paquet : `paquet-ecoute.json` (sha256 `79be3815a2c12b63…`), fiche sha256 `d7b42e219c264b7b…`

## Pièces à écouter
- `voice_alto_1.wav` — voice_alto (stem), sha256 `c35d3f356c6d962f…`
- `voice_bass_1.wav` — voice_bass (stem), sha256 `2d232b374dd44dfd…`
- `voice_soprano_1.wav` — voice_soprano (stem), sha256 `9c5d654d0d8548ba…`
- `voice_tenor_1.wav` — voice_tenor (stem), sha256 `cd7a95c7436364e9…`
- `mix.wav` — mix (mix), sha256 `35fbab2e14af6ac3…`

## Verdicts (à signer par un humain)
- (aucun verdict encore)

Verdicts possibles par pièce : `ecoute` (écouté, pas d'avis), `accepte`, `a_reviser`, `rejete`.
Un rendu n'est accepté que si la pièce mix *et* chaque stem portent `accepte`
signé par un humain distinct du préparateur, avec la date d'écoute.

## Chaîne d'audit
- 2026-12-21T13:05:25Z — fiche_preparee par agent-compose : paquet d'ecoute prepare ; aucun verdict pre-rempli

## Signer cette fiche (protocole humain, hors JSON)
Ouvrez `ecoute.html` dans ce dossier (page autonome, aucun réseau) : écoutez
chaque pièce, choisissez un verdict, exportez le fichier `SIGNATURE.md`
rempli — ou remplissez `SIGNATURE.md` à la main. Remettez le fichier à
l'opérateur qui lance `import_humaine_signature(run_dir, reponse_path)` — ou
appelez directement `record_human_verdict`. L'agent ne remplit jamais ces
fichiers à votre place ; une signature importée sans identité distincte du
préparateur est refusée, comme un verdict direct.

## Limites
- fiche de revision = artefact date dans le dossier de run ; pas un score automatique : les mesures audio/decarts joints sont des aides a l'ecoute, jamais un verdict
- l'agent prepare et mesure ; seul un humain identifie (distinct du preparateur) signe ecoute/accepte/a_reviser/rejete et redige les commentaires
- un verdict negatif motive au plus une revision bornee proposee, enregistree dans la chaine d'audit ; aucune revision n'est appliquee automatiquement
- l'acceptation d'un rendu exige le verdict humain 'accepte' (adopt_after_human_review) ; l'adoption symbolique (adopt_realisation) ne vaut pas acceptation sonore
