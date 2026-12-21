# Fiche de révision humaine — realisation-1fcf220c74f9a276

- Statut : **en_attente** (en_attente = aucune écoute humaine encore enregistrée ; accepte_humain = chaque pièce acceptée par un humain distinct du préparateur)
- Préparée par l'agent le 2026-12-21T13:05:21Z (agent-compose) — l'agent ne signe pas.
- Paquet : `paquet-ecoute.json` (sha256 `95dde7818593cd86…`), fiche sha256 `9520f71259b8c8e7…`

## Pièces à écouter
- `voice_soprano_1.wav` — voice_soprano (stem), sha256 `91a8be81b2f0b9e7…`
- `voice_alto_1.wav` — voice_alto (stem), sha256 `4e30247cb8a406bb…`
- `voice_tenor_1.wav` — voice_tenor (stem), sha256 `167cdb241ff993a7…`
- `voice_bass_1.wav` — voice_bass (stem), sha256 `a340f2e7db31120c…`
- `mix.wav` — mix (mix), sha256 `3f119e82244299ac…`

## Verdicts (à signer par un humain)
- (aucun verdict encore)

Verdicts possibles par pièce : `ecoute` (écouté, pas d'avis), `accepte`, `a_reviser`, `rejete`.
Un rendu n'est accepté que si la pièce mix *et* chaque stem portent `accepte`
signé par un humain distinct du préparateur, avec la date d'écoute.

## Chaîne d'audit
- 2026-12-21T13:05:21Z — fiche_preparee par agent-compose : paquet d'ecoute prepare ; aucun verdict pre-rempli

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
