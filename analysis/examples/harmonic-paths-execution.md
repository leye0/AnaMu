# Trajectoires harmoniques enrichies — cinq études Berklee

Domaine 1, branche agent/harmonie-trajectoires, base 1edad2685d806afa000425866593032c7aa96ee6. Le nouveau module harmonic_paths.py (blob local c132955a4bc1e6a32612f90a4a4a2f9d980e9da3) a été exécuté en Python. Les MIDI intégraux ont été récupérés via le connecteur et vérifiés par git hash-object. Lecture mido locale, appariement FIFO et identifiants piste/événement. Les tables QUALITIES, SCALES et la fonction chord_candidates de jazz_voicings.py (ed0bc0b4ac1c064c9dfcbd3182fd5c606fdb08b4) ont été reprises dans un adaptateur local avec fonctions de classes/transposition. Le module complet jazz_voicings.py et le parcours général analyse ne sont pas exécutés (clonage DNS impossible); le raccord publié importe le module existant. Sorties JSON strictes (94110 octets). Aucun test de suite, CI ni génération.

| Entrée (docs/courses/berklee/) | Blob Git | Attaques | Ancrages | Arêtes | ii associés | Chaînes |
|---|---|---:|---:|---:|---:|---:|
| HR-112/exemple.mid | d4f4ce1055ef66ef67c9257e08d7284de273464b | 35 | 7 | 3 | 2 | 0 |
| HR-114/exemple.mid | eeb3fdb800e61bf4d3512419db0eefe60c7a36b9 | 46 | 7 | 2 | 0 | 0 |
| HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30 | 6 | 2 | 2 | 0 |
| HR-215/exemple.mid | e7228ce4e0f16bda129b444e26fa2105b7d28846 | 46 | 6 | 0 | 0 | 0 |
| HR-216/exemple.mid | 3355aaf3d7b24531202f8d05b1988cf91d254c84 | 45 | 9 | 6 | 0 | 2 |

202 attaques, 35 ancrages, 13 arêtes, 4 chemins de ii et 2 chaînes. Catégories recouvrantes, pas 19 progressions indépendantes. Ancrages espacés de 1920 ticks (PPQ 480), aucune note tenue antérieure à leur date dans ces études. Pas de preuve de segmentation générale.

## Résultats musicaux

HR-112 : rém7–sol7–domaj7 à 0/1920/3840; la7–rém7–sol7–domaj7 à 5760/7680/9600/11520. La7→rém7 est préparation entrante du second ii; rém7 est destination locale puis préparation de sol7. V/ii est une lecture contextuelle plausible, pas un verdict tonal ni une résolution de voix attestée.

HR-213 : chemin ordinaire 0–3840, chemin substitué 5760–9600. À 7680 [37,61,65,67,71], ré bémol7 candidat, extension relative 6, quinte relative 7 absente. Sol7 et ré bémol7 partagent fa (5) et si/do bémol (11), sans graphie #11 ni mouvement de voix imposé.

HR-216 : mi7→la7→ré7→sol7→domaj7, 0–7680, quatre dominantes; ré7→sol7→domaj7, 11520–15360, deux dominantes. Famaj7 à 9600 n'est pas déclaré ii. Aucun suffixe redondant, aucune modulation attribuée à chaque dominante.

HR-114 : la7→rém aux ticks 3840→5760 et 9600→11520. Deux destinations mineures triadiques; solm et si bémol majeur non déclarés ii. Les ii triadiques et préparations iv ne sont pas couverts ici.

HR-215 : à 1920 et 7680 [35,59,62,65,68,71], collection totalement diminuée. Aucun chemin de dominante/ii attribué. Un raccord des lectures symétriques diminuées avec les destinations enrichies reste nécessaire; aucune absence de fonction diminuée n'est conclue.

## Portée

Groupes qualifiants consécutifs, horizon de quatre noires, trois classes de hauteurs au moins, fondamentale candidate au grave nouvellement attaqué. Les notes maintenues, sonorités actives et groupes intermédiaires sont conservés séparément. Les présences de classes de destination ne sont pas des résolutions contrapuntiques. Les arpèges, renversements, accords sans fondamentale, dominantes longues et notes mélodiques ajoutées peuvent empêcher une lecture. Les lectures d'accord ne sont pas des fonctions uniques. Les mêmes opérateurs pourront évaluer un chemin proposé en composition, sans générateur. Le travail voisin sur les préparations chromatiques dans agent/harmonie est conservé à part, à coordonner avant fusion.
