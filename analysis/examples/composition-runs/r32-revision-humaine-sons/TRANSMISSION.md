# Transmission — signature humaine reportée (tâche opérationnelle distincte)

- Fiche : `fiche-revision.json` (fiche_sha256 `664b8d25e23c62a9bd65acadf57c670c26ec0fff9f9e95a6e2125ff38054f06b`), statut `en_attente`
- Préparée par l'agent le 2026-12-21T12:56:39Z (agent-preparateur-r32) — aucune écoute ni signature de l'agent.
- Ce document ne déclare **pas** le rendu accepté : tant que les verdicts sont
  vides, le statut reste `en_attente`, distinctement non accepté.

## Entrées requises du futur signataire humain
1. Ouvrir `ecoute.html` dans ce dossier et écouter chaque WAV livré :
- `flute_1.wav`
- `alto_1.wav`
- `cello_1.wav`
- `mix.wav`
2. Remplir `SIGNATURE.md` (identité humaine distincte du préparateur,
   date d'écoute, un verdict par pièce, commentaire libre/par instrument si négatif).
3. Remettre le fichier rempli à l'opérateur : `import_humaine_signature(run_dir, reponse_path)`
   (refus attestés : préparateur, identité d'agent, sha de fiche périmé, verdict sans motif).

## Après un verdict négatif (`a_reviser`/`rejete`)
Le verdict motivé est enregistré dans la chaîne d'audit ; au plus **une**
révision bornée est proposée (prompt/plan/paramètres via `propose_revision`,
verrous Intent inchangés), suivie d'un nouveau rendu et d'une nouvelle
révision humaine. Aucune application automatique.

## Signification de la clôture du chantier de préparation
« Mécanisme prêt et signature transférée » uniquement — jamais « rendu accepté ».
