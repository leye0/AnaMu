# H07 — résolutions locales, décalées, retour de pédale et interruptions sur témoins réels

Confrontation de `resolution.resolve_local` et `resolution.expected_targets`
(H07.c, H07.f) aux figures exactes de l'inventaire
(`h07-inventaire-figures-temoins.md` : 15 figures MIDI groupées 3, 1, 4, 2, 5
sur 273 tranches, 4 figures écrites en recouvrement sur 43 tranches), avec les
tranches voisines suivantes, sans assouplissement artificiel. Constats de
référence confrontés :
`analysis/examples/six-four-resolution-traces-execution.md` et
`six-four-closure-execution.md` sur `origin/main`.

**Résultat : 7 résolutions compatibles sur MIDI dont 1 décalée, 3 sur route
écrite dont un retour de pédale conservé, contre-cas interrompu de Rameau 12
maintenu non résolu.** Trois écarts réels du code ont été localisés et corrigés
dans `analysis/anamu/sixfour/resolution.py` — aucun autre changement.

## Écarts réels révélés par la confrontation (avant correction)

Exécution du code antérieur sur les fenêtres de figures des cinq MIDI et des
deux MusicXML (tranches aux frontières `witness_midi` / tranches écrites
`witness_musicxml`, `group_figures`, toutes les tranches suivantes fournies) :

1. **Graphie convention refusée (4 figures bloquées).** `resolve_local`
   exigeait la quarte et la sixte *écrites* (`ValueError` sinon). Sous graphie
   `convention` (hauteur MIDI nue), la convention diésée ne désigne pas de
   quarte/sixte écrite pour MTE-1221 à 9600 (sixte sonnante D♯4, notée
   « mi♭ » en partition), Rameau-35 à 3840–4224 et 11520–11904 (quarte
   sonnante A♯3, « si♭ ») et Rameau-35 à 13824 (sixte sonnante A♯4). Quatre
   figures sur quinze étaient inobservables et une résolution documentée
   (MTE-1221) perdue.
2. **Fausse résolution décalée du contre-cas Rameau 12 (4608–4992).** Le code
   antérieur parcourait toutes les tranches fournies sans s'arrêter au
   changement de grave et apercevait E4 (cible de quinte) à 5184 après le
   départ de la basse A3→B3 ; avec la borne de 5 tranches elle déclarait même
   une « décalée » à 4992/5088 par retour de F♯4. Le rapport de clôture exige
   au contraire : « Trajectoire interrompue, non résolution décalée
   confirmée », sixte F♯4→G4 à 4992 puis retour, basse changée à 5184 avant
   toute sixte→quinte.
3. **Faux positifs par cible lointaine / autre ligne.** CM-211 à 29760
   (figure de passage, basse D3→E3) était déclarée « interrompue » par une
   sixte→quinte aperçue 14 tranches plus loin (onset 76), et Rameau-35 à 5376 /
   13056 de même. La borne historique de huit tranches du noyau de trajectoire
   n'était pas appliquée par `resolve_local` et rien ne bornait le changement
   de basse.

Aucun de ces écarts n'appelait une relaxation stylistique : ils tenaient à la
graphie (convention vs source), à l'arrêt au changement de grave et à
l'abandon d'une voix qui quitte sa hauteur.

## Corrections bornées dans `resolution.py`

- **Arrêt au changement de basse.** Le parcours suit les tranches fournies en
  ordre et s'arrête à la première dont la basse enregistrée diffère de celle
  de la figure ; `bass_preserved` ne vaut que sur le parcours suivi. Une
  cible aperçue après un changement de grave ne résout plus rien.
- **Abandon de voix.** Une voix présente à la figure et absente dès une
  tranche suivie, sans avoir atteint sa cible, abandonne sa trajectoire :
  l'arrivée ultérieure d'une hauteur de cible (autre ligne, réattaque,
  retour) ne la résout plus. Trajectoire à une voix abandonnée ou à une seule
  voix résolue = `interrompue`.
- **Graphie convention (MIDI nu).** Sous `spelling_status != "source"`, la
  hauteur observée est le membre le plus bas au-dessus de la basse
  (`root_pitches` / `third_pitches` filtrés `midi > bass.midi`) et le pas est
  sonnant (1–2 demi-tons, `_moved_down_sounding`), la cible restant
  l'intervalle écrit tierce/quinte au-dessus de la basse — que la triade
  sonnante exacte impose. Aucun nombre diatonique n'est revendiqué ; le
  rapport le signale (« graphie convention (hauteur MIDI nue) : pas observé
  sonnant, aucun nombre diatonique revendiqué »). Sous graphie de source, le
  comportement historique est inchangé : quarte/sixte écrites requises
  (`ValueError` sinon), pas diatonique écrit.
- **`expected_targets` inchangée.** Tierce majeure (4 demi-tons, lettre +2)
  puis quinte juste (7 demi-tons, lettre +4) au-dessus de la basse ; en
  mineur la tierce est la sensible haussée, signalée en note comme fait de
  graphie (« sensible haussée attendue en tierce de la résolution (graphie,
  non imposée) »), jamais imposée à l'observation : les cibles sont comparées
  aux mouvements réellement notés.

Le parcours historique `python -m anamu.sixfour` est inchangé (voir
Validations) : les dix cas gardent les mêmes lectures et résolutions — les
deux corrections (arrêt au grave, abandon) ne mordent que sur les tranches
fournies au-delà du changement de basse ou de la disparition d'une voix, que
le parcours historique ne présente pas.

## Résolutions MIDI reproduites : 7 dont 1 décalée

Figures groupées de l'inventaire, tranches suivantes fournies, `previous` =
tranche immédiatement précédente (lecture du retour de pédale) :

| Témoin | Figure (ticks) | Basse | Issue observée |
|---|---|---|---|
| CM-211 | 11520 | G2 | simultanée à 12480 (C4→B3, E4→D4) |
| CM-211 | 29760 | D3 | non observée — basse D3→E3 dès 30720, aucune cible sur la même basse (figure de passage conservée) |
| CM-211 | 47040 | C3 | simultanée à 48000 (F4→E4, A3→G3) **avec retour de pédale concurrent conservé** (onset 100 = 48000, collection de la tranche précédente restaurée sur C3) |
| MTE-1221 | 9600 | G2 | simultanée à 11520 (C4→B3 diatonique ; sixte sonnante D♯4→D4, demi-ton) |
| Rameau 12 | 0–192 | A3 | simultanée à 384 (D4→C♯4, F♯4→E4) |
| Rameau 12 | 1536 | E3 | non observée — grave change dès la suivante, abstention |
| Rameau 12 | 4608–4800 | A3 | **interrompue** (voir contre-cas) |
| Rameau 12 | 6144 | A3 | simultanée à 6336 (D4→C♯4, F♯4→E4), grave doublé conservé |
| Rameau 3 | 17664 | A2 | **décalée** (voir ci-dessous) |
| Rameau 3 | 37056–37248 | C3 | non observée — basse C3→D3 dès 37248, figure non classée conservée |
| Rameau 35 | 3840–4224 | F3 | non observée — basse F3→G3 à 4416, aucune cible sur F3 |
| Rameau 35 | 5376 | G3 | interrompue — C4 quitte la collection dès 5568 (A♯3) sans tierce atteinte |
| Rameau 35 | 11520–11904 | F3 | non observée — basse F3→G3 à 12096 |
| Rameau 35 | 13056 | G3 | interrompue — C4 quitte la collection dès 13248 sans tierce atteinte |
| Rameau 35 | 13824 | D4 | simultanée à 14208 (G4→F♯4, A♯4→A4 sonnant) |

Total : **7 compatibles** (6 simultanées + 1 décalée), 3 interrompues
(Rameau 12 4608, Rameau 35 5376 et 13056 — dont le contre-cas documenté),
5 non observées, selon le décompte par figure groupée.

### Résolution décalée — Rameau 3, 17664 (grave tenu)

PPQ 384. Grave A2 (MIDI 45, événement `t4:c4:m45@17664`, fin 19200) tenu de
17664 au-delà de 19008. Sixte F5→E5 à **18432** (ligne `t2:c2`, réattaque) ;
quarte D5 maintenue (`t1:c1:m74@16896`), réattaquée à **18816**
(`t1:c1:m74@18816` — réattaque observée, non tenue), puis D5→C#5 à **19008**
(`t1:c1:m73@19008`). `resolve_local` produit `décalée`, dates distinctes
18432 / 19008 (écart 576 ticks = 1,5 noire, fractions 48 et 99/2), cibles
orthographiées C#3/E3 au-dessus de A2, `bass_preserved=True`. La réattaque de
D5 à 18816 ne devient pas une liaison ; à 19199 la tranche ne porte plus que
A2+E5, à 19200 le grave change (D3) — parcours arrêté là.

### Contre-cas interrompu — Rameau 12, 4608–4992

Basse A3. À 4992 les deux D4 descendent vers C#4 (quarte→tierce atteinte) ;
F#4 monte vers G4 à 4992 puis revient vers F#4 à 5088 (sixte jamais résolue,
hauteur de figure abandonnée dès 4992) ; la basse change à 5184 (B3) avant
toute sixte→quinte. Issue : **`interrompue`** — une seule voix à sa cible,
une voix abandonnée, parcours arrêté au changement de grave. Aucune
relaxation ne produit de positif : ni le retour de F#4 à 5088 (autre
événement, après abandon), ni E4 aperçu à 5184 (après changement de basse)
ne résolvent la sixte. Vérifié tranche par tranche (figure à 4608 et à 4800,
toutes deux `interrompue`).

## Route écrite : 3 résolutions dont un retour de pédale, 6 mouvements écrits

Graphies de source ; pas diatonique écrit exigé ; mode lu sur la collection
(`{0,5,8}` mineure, `{0,5,9}` majeure) pour la note de sensible.

| Partition | Figure (fractions) | Issue |
|---|---|---|
| CM-211 | 24 (G2) | simultanée à 26 |
| CM-211 | 62 (D3) | non observée — basse D3→E3 dès 64, figure de passage conservée telle quelle |
| CM-211 | 98 (C3) | simultanée à 100 **avec retour de pédale concurrent conservé** (`competing` non vide, note « lecture concurrente de retour de pédale conservée ») : ni la résolution locale ni le retour n'effacent l'autre |
| MTE-1221 | 20 (G2) | simultanée à 24, mode mineur : note de sensible haussée conservée (« graphie, non imposée ») |

Les six mouvements de voix descendants écrits d'un degré des trois
résolutions, vérifiés dans `voice_movements` (partition CM-211 : C4→B3
seconde mineure écrite, E4→D4 seconde majeure écrite ; F4→E4, A3→G3 ;
partition MTE-1221 : C4→B3, Eb4→D4 — la sixte mineure *écrite* Eb4, que la
convention MIDI désigne D#4) : deux mouvements par résolution (4→3 et 6→5),
tous écrits d'un degré descendant, concordant avec les cibles
`expected_targets` (tierce puis quinte au-dessus de la basse). Sur la route
MIDI correspondante, les mêmes hauteurs se lisent en convention (D#4 pour
Eb4) : le pas y est sonnant et aucun nombre diatonique n'est revendiqué —
les deux routes restent juxtaposées, jamais fusionnées en un fait de source
unique.

## Lectures concurrentes et statuts

- Retour de pédale : CM-211 (MIDI 47040 et partition 98) — résolution locale
  simultanée **et** `competing` de pédale simultanément présents dans le
  rapport ; le retour n'efface pas la résolution, la résolution n'efface pas
  le retour. Sur le parcours historique, le cas « de-pedale » garde le même
  comportement (simultanée + competing).
- `simultanée` : même onset d'atteinte pour les deux voix (CM-211 11520,
  MTE-1221 9600, Rameau 12 0–192 et 6144, Rameau 35 13824 ; partitions 24, 98,
  20). `décalée` : onsets distincts (Rameau 3). `interrompue` : une voix à sa
  cible seulement, ou une voix abandonnée (Rameau 12 4608, Rameau 35 5376 /
  13056). `non observée` : aucune cible sur la même basse dans les tranches
  fournies (CM-211 29760, Rameau 12 1536, Rameau 3 37056, Rameau 35
  3840–4224 / 11520–11904 ; partition 62). Le statut
  `retour de pédale` seul (aucune cible + restauration) n'apparaît sur aucun
  témoin : il reste disponible mais non forcé.

## Limites

- Le parcours suit les tranches fournies par l'appelant ; la borne de recherche
  (arrêt au changement de basse) est structurelle, le nombre de tranches
  fournies reste le choix de l'appelant — aucune excursion ornée n'est réduite
  (H18/H26 hors périmètre), aucune figure n'est fabriquée.
- Sous graphie convention, la hauteur observée est le membre le plus bas
  au-dessus de la basse : c'est ce que la collection sonnante exacte désigne,
  pas une graphie de source ; des doublures à l'octave dans le même membre ne
  sont pas distinguées ligne à ligne (les identités d'événements restent
  celles des tranches).
- Les cibles `expected_targets` en octave de la basse (B2 sous G2, C#3/E3 sous
  A2) sont des graphies de référence ; la cible observée est jugée en nombre
  simple au-dessus de la basse, pas à l'octave près.
- Aucune partition vérifiée pour Rameau 3/12/35 : aucune graphie de source ne
  leur est attribuée ; la sensible haussée y reste un fait signalé sur les
  cibles orthographiées, jamais une observation.

## Validations exécutées

- `python -m anamu.sixfour` (depuis `analysis/`) : parcours inchangé, 10 cas,
  7 figures exactes, lectures {cadentielle: 2, de passage: 1, de pédale: 1,
  arpégiante: 1}, résolutions du parcours identiques (cadentielles simultanées,
  décalée du cas historique, pédale avec concurrence conservée).
- Suite existante : `PYTHONPATH=analysis python3.12 -m pytest analysis/tests -q`
  → **142 passed**.
- Confrontation réexécutée localement (script ad hoc non conservé, sorties en
  `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h07res/`) :
  15 figures MIDI groupées → 7 compatibles (dont décalée Rameau-3 à
  18432/19008, grave MIDI 45 tenu 17664→19200), contre-cas Rameau-12 4608–4992
  `interrompue` aux tranches 4608 et 4800, 4 figures écrites → 3 compatibles
  dont retour de pédale CM-211@98 conservé, 6 mouvements descendants écrits
  d'un degré vérifiés un à un.
- Aucune nouvelle suite de tests ni workflow CI.
