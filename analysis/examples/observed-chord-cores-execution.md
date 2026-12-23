# Noyau d'accord et autres notes observées — a07/a19

Troisième verticale du 22 décembre 2026, après le lecteur/rapport et les
niveaux de pulsation. Entrées : les seuls MIDI complets a07 et a19. Les
rapports Gemini servent à confronter les descriptions, sans imposer leurs
accords au moteur.

## Problème musical et réemploi du noyau commun

La reconnaissance par égalité de collections échouait devant une triade
accompagnée d'autres notes. Cela laissait une grande partie de la guitare
d'a07 sans nom, malgré un noyau harmonique entièrement présent.

Le CLI appelle maintenant `anamu.sonority.incomplete.analyze_completeness`
avec le vocabulaire partagé `anamu.sonority.qualities.SPECS`. Il conserve
chaque noyau **entièrement observé**, ses autres classes, les classes hors
gabarit et le rapport du grave enregistré à la racine candidate. Aucun score
du lecteur de fondamentales n'est employé pour élire une lecture. Les
modèles stricts historiques sont eux aussi dérivés de `SPECS`, avec leurs
noms, ordre et intervalles préservés.

Le même opérateur de complétude évalue donc un voicing proposé ou une
sonorité d'œuvre. Les notes supplémentaires ne sont pas effacées et ne
deviennent pas automatiquement broderies, retards ou appoggiatures. Les
définitions académiques et leurs références restent celles des concepts
existants de sonorité et de basse, notamment MUTH-251 et OCOMP-367. La
distinction sonorité/fonction reste entière.

## Résultat dans les morceaux

**a07, guitare piste 1/canal 0 (indexation source).**

- Vers **12,923–15,923 s**, fa♯–la–do♯ est complet, accompagné d'un si :
  noyau **Fa♯ mineur**, autre classe Si, fonction de cette autre note encore
  à interpréter. Le moteur ne transforme pas le la naturel en la♯ pour
  reproduire le Fa♯ majeur de Gemini.
- Vers **15,923 s**, mi–sol♯–si est complet avec fa♯ et la : noyau **Mi
  majeur**, autres classes Fa♯ et La. Les états successifs et leurs notes
  sont localisés, sans les agréger arbitrairement en accord simultané.
- Ces noyaux sont désormais lisibles dans **99 passages** de cette couche
  dont la collection complète n'avait pas de nom strict. Les premiers et
  derniers témoins de chaque noyau sont présentés ; le JSON conserve tous
  les passages.
- Le Si–Fa♯ sans tierce de l'ouverture reste une quinte sans tierce : aucun
  choix automatique entre Si majeur et Si mineur.

**a19.** Deux passages de la couche piste 6/canal 5 reçoivent des noyaux
supplémentaires ; les candidats compatibles Fa♯ majeur, La majeur et Sol
diminué restent concurrents. La présence d'un noyau diminué à l'intérieur
d'une collection plus large ne certifie pas un accord de passage diminué.
La plupart des autres noms étaient déjà disponibles en lecture stricte.

Par mesure, les témoins de noyaux sont maintenant accompagnés de leur durée
de présence simultanée et de la durée de présence de chaque classe du noyau.
Les références d'observation sont restreintes à l'intersection temporelle
avec la mesure. Aucune de ces mesures ne devient un score universel de
fonction harmonique.

## Exécution et portée

Les parcours `analyse-piece --midi-profile gm1 --format lecture
--profile-detectors --progress` réussissent sous les mêmes limites de
production et le superviseur local, un seul run lourd à la fois :

| Entrée | Temps mural | Pic RAM, octets | Lecture JSON, octets |
|---|---:|---:|---:|
| a07 | 91,9973 s | 940 982 272 | 1 943 631 |
| a19 | 108,9707 s | 1 260 716 032 | 2 857 407 |

Les onze modèles stricts historiques sont identiques après convergence ;
les lectures strictes coïncident sur les **1 245 tranches réelles d'a07**.
Les nouvelles informations sont additives. Compilation Python effectuée ;
aucune suite de tests créée ou exécutée. Le relevé complémentaire du format
JSON historique réussit aussi sur a07 : 126,0468 s,
1 179 934 720 octets de RAM et 23 827 132 octets de JSON,
sous 2 Gio et 25 Mio (détails dans le fichier d'exécution ci-dessous).

Relevé et empreintes du noyau partagé :
[observed-chord-cores-execution.json](observed-chord-cores-execution.json).

La lecture porte explicitement `complete_piece_analysis=false` et
`verification_independante=false`. La livraison ne certifie ni grille
fonctionnelle complète, ni fonctions de sections, ni notes étrangères
contextuellement démontrées, ni couverture exhaustive des cours/Gemini.
La prochaine interprétation doit relier ces noyaux, les basses, leurs
durées, les mouvements et les retours ; elle ne doit pas remplacer les
notes restantes par une étiquette décorative.
