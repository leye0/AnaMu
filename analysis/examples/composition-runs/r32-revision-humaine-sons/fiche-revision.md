# Fiche de révision humaine — realisation-67a20ae7709c924d

- Statut : **en_attente** (en_attente = aucune écoute humaine encore enregistrée ; accepte_humain = chaque pièce acceptée par un humain distinct du préparateur)
- Préparée par l'agent le 2026-12-21T12:56:39Z (agent-preparateur-r32) — l'agent ne signe pas.
- Paquet : `paquet-ecoute.json` (sha256 `54671ca0a56fc7b4…`), fiche sha256 `664b8d25e23c62a9…`

## Pièces à écouter
- `flute_1.wav` — flute_1 (stem), sha256 `76d0bac8ac5c0116…`
- `alto_1.wav` — alto_1 (stem), sha256 `212ccbf023e055f8…`
- `cello_1.wav` — cello_1 (stem), sha256 `ed89e1a55edb7a30…`
- `mix.wav` — mix (mix), sha256 `d1eab4679f2ee067…`

## Verdicts (à signer par un humain)
- (aucun verdict encore)

Verdicts possibles par pièce : `ecoute` (écouté, pas d'avis), `accepte`, `a_reviser`, `rejete`.
Un rendu n'est accepté que si la pièce mix *et* chaque stem portent `accepte`
signé par un humain distinct du préparateur, avec la date d'écoute.

## Chaîne d'audit
- 2026-12-21T12:56:39Z — fiche_preparee par agent-preparateur-r32 : paquet d'ecoute prepare ; aucun verdict pre-rempli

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
