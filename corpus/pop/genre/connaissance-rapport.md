# Annotations connaissance du modèle — consolidation des 1331 chansons pop

Date : 2026-12-22. Méthode : connaissance du modèle, aucun réseau, aucune écoute,
aucune vérification indépendante (`verification_independante=false` partout).
Couche additive : les annotations r57, l'étiquette source et la taxonomie sont inchangées.
Régénération : `python3 corpus/pop/tools/consolider_connaissance.py`.

## Seaux (partition fermée des 1331)

- **A_premier_coup : 360** — chanson précise reconnue, genre+sous-genre du premier coup.
- **B_hesitant : 928** — reconnue ou artiste au style certain, mais hésitation consignée avec alternatives.
- **C_recherche : 43** — chanson non reconnue, genre null avec motif fermé.
- Total vérifié : 1331 (ids = catalogue, ordre des entry_shards).
- Dans le lot de 100 : 100 chansons.

## Familles du seau A

- pop : 220
- rap_hiphop : 67
- rb_soul : 20
- country : 16
- rock : 12
- dance_electronique : 12
- folk : 5
- latin : 3
- ecran_musical : 2
- jazz : 2
- metal : 1

## Confrontation à la couverture r57 (par seau)

### A_premier_coup

- accord_famille_desaccord_sous_genre : 65
- accord_genre_et_sous_genre : 49
- desaccord_famille : 57
- r57_inconnu_connaissance_documentee : 189

### B_hesitant

- accord_famille_desaccord_sous_genre : 138
- accord_genre_et_sous_genre : 109
- accord_via_alternative : 61
- desaccord_famille : 134
- r57_inconnu_connaissance_documentee : 486

### C_recherche

- connaissance_inconnue : 43

## Recherche graduée ensuite

- **TIER2 (fait, ce rapport)** : confrontation systématique à r57. Les désaccords ne sont pas résolus.
- **TIER2b** : les B dont une alternative correspond à r57 (`accord_via_alternative`) — départage par MusicBrainz correctement cadencé ou contrôle humain.
- **TIER3** : MusicBrainz sur les B/C restants avec pacing strict (≥1,1 s entre requêtes, backoff long sur 503, cache privé du pilote vague 2 réutilisé).
- **TIER4** : échantillon de contrôle relu humainement, comme déjà exigé par le chantier 57.

La file ordonnée (lot100 d'abord) est dans `file-recherche.json` : 971 items.

## Limites

- La connaissance du modèle reconnaît surtout les titres célèbres ; les chansons précises moins connues sont en B (style d'artiste) ou C, jamais en A.
- Le seau B est large : il contient autant des frontières réelles de taxonomie (pop/dance, pop_rb/rb_contemporain, pop_rock/rock_pop) que des chansons non reconnues d'artistes au style homogène — la note de chaque annotation le dit.
- Aucune de ces annotations ne vaut vérification indépendante ; elles ne doivent pas être citées comme « genre vérifié ».
