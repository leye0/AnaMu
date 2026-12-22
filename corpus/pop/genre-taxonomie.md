# Taxonomie genre et sous-genre du corpus pop — v1.0.0 (publiée)

**Version : `1.0.0`** · Publiée le 22 décembre 2026 · Chantier 57, tâche `r57-taxonomie-publiee`.

Cette taxonomie publie le **vocabulaire contrôlé** des étiquettes genre/sous-genre du corpus pop (1 331 identités de `CATALOGUE.md`). Sans taxonomie écrite, chaque annotateur inventerait ses genres : ici, « tel sous-genre pop » n'a de sens que si le sous-genre est défini par des **critères musicaux vérifiables**, pas par impression. Le fichier machine est [`genre-taxonomie.json`](genre-taxonomie.json) (13 familles, 69 sous-genres) ; le présent document en est la version lisible — chaque famille et chaque sous-genre ci-dessous reprend ses critères écrits, ses valeurs admises fermées et au moins un cas limite nommé avec la règle qui le tranche.

> **Aucune étiquette « vérifiée indépendamment » par défaut.** Les exemples-types cités sont des *exemples musicaux* repérés dans le catalogue committé (avec le tag « Genre source » d'origine quand il existe), pas des annotations. Une annotation ne naît que dans le schéma fermé (§ Schéma d'annotation fermé), avec `verification_independante: false` sauf contrôle humain publié.

## Sommaire

- [Pop (`pop`)](#famille-pop) — 9 sous-genres
- [Rock (`rock`)](#famille-rock) — 7 sous-genres
- [Country (`country`)](#famille-country) — 5 sous-genres
- [R&B / soul (`rb_soul`)](#famille-rb_soul) — 6 sous-genres
- [Rap / hip-hop (`rap_hiphop`)](#famille-rap_hiphop) — 7 sous-genres
- [Dance / électronique (`dance_electronique`)](#famille-dance_electronique) — 6 sous-genres
- [Folk (`folk`)](#famille-folk) — 4 sous-genres
- [Jazz (`jazz`)](#famille-jazz) — 6 sous-genres
- [Musique latine (`latin`)](#famille-latin) — 6 sous-genres
- [Blues (`blues`)](#famille-blues) — 3 sous-genres
- [Metal (`metal`)](#famille-metal) — 4 sous-genres
- [Comédie musicale et chanson pour écran (`ecran_musical`)](#famille-ecran_musical) — 3 sous-genres
- [Musique savante (`musique_savante`)](#famille-musique_savante) — 3 sous-genres
- [Règles de décision générales R1–R8](#regles-de-decision-generales)
- [Schéma d'annotation fermé](#schema-dannotation-ferme-7-champs-requis)
- [Motifs fermés d'`inconnu_motive`](#motifs-fermes-dinconnu_motive)
- [Correspondance avec le tag « Genre source » du catalogue](#correspondance-avec-le-tag-genre-source)
- [Versionnage et maintenance](#versionnage-et-maintenance)

## Principes

- Un sous-genre se decide sur un faisceau de criteres musicaux observables (tempo et metrique, instrumentation et timbres, pulsation et groove, forme et role du chant), jamais sur un seul indice comme le BPM ou l'artiste seul.
- Les intervalles de tempo cites sont des indices typiques du sous-genre, pas des seuils automatiques : un meme tempo peut relever de plusieurs familles.
- Le tag de genre source du catalogue (pop, rock, country, rb, rap, inconnu, doubles) est une piste de depart, pas une annotation au sens de cette taxonomie.
- Tout desaccord entre sources ou annotateurs est conserve dans le champ desaccords_conserves ; il n'est jamais ecrase par une valeur unique silencieuse.
- inconnu_motive est un resultat legitime et compte, jamais un echec a masquer : tout motif hors de la liste fermee publiee ici est interdit par construction du schema.
- Aucune etiquette 'verifiee independamment' par defaut : verification_independante vaut false sauf source independante distincte, citee precisement, et controle humain publie (chantier 57, etape suivante).

Portée : Cette taxonomie publie le vocabulaire controle des etiquettes. Elle ne contient aucune annotation de chanson : aucun exemple-type ci-dessous n'est une annotation, et aucune valeur n'est 'verifiee independamment' par defaut.

## Règles de décision générales

### `R1_trait_dominant`

La famille est celle du trait musical dominant de la chanson entiere : role du chant (chante, parle-rythme, absent), pulsation porteuse et instrumentation porteuse. Un couplet invité ne change pas la famille si le refrain et la production restent ceux de la famille dominante.

### `R2_pop_rock_vs_rock_pop`

pop_rock (famille pop) contre rock_pop (famille rock) : si le refrain est un hook pop chante dominant et que guitares/batterie rock sont en accompagnement, famille pop, sous-genre pop_rock. Si un riff de guitare ou une batterie rock portent la structure d'un bout a l'autre et que le chant reste une ligne rock (pas un hook pop repete), famille rock, sous-genre rock_pop. Defaut en cas d'egalite parfaite : trancher par l'instrumentation du refrain, pas par l'artiste.

### `R3_rap_melodique_vs_rb_pop`

Si le phrasé vocal est majoritairement parle-rythme (rap) meme quand il devient melodique par endroits, famille rap_hiphop. Si le chant est melodique continu sur groove R&B, famille rb_soul ou pop_rb selon R5.

### `R4_dance_chantee_vs_edm`

Si la voix chantee domine la duree et la structure (couplet-refrain chanté), famille pop (pop_dance) ou dance selon la production. Si une section instrumentale electronique (drop, build) occupe la place structurelle principale et que le chant sert d'element ou de hook secondaire, famille dance_electronique.

### `R5_pop_rb_vs_rb_contemporain`

pop_rb (famille pop) : refrain pop chante clair dominant, teinte R&B en accompagnement. rb_contemporain (famille rb_soul) : groove, phrasé et production R&B dominants, refrain quand il existe reste dans le registre R&B.

### `R6_country_pop_vs_pop_country`

country_pop (famille country) des qu'un marqueur country fort est present et audible (banjo, fiddle, pedal steel, rythme country binaire sautant, twang vocal marque). pop_country_crossover (famille pop) quand seuls la guitare acoustique et le chant doux rappellent la country, sous production pop dominante sans marqueur country fort.

### `R7_folk_vs_pop_folk_vs_pop_alternative`

folk (famille folk) : chant et guitare/piano acoustiques portent l'essentiel, production sparse, pas de hook pop dominant. pop_folk (famille pop) : meme base acoustique mais refrain hook pop repete sous production mainstream. pop_alternative (famille pop) : chant pop dominant mais production indie/minimaliste non mainstream.

### `R8_latin_langue_vs_production`

La langue seule ne decide pas de la famille latin : une chanson en espagnol sur production pop generique sans marqueur latin (dembow, clave/montuno, rythme de salsa ou de bachata, instrumentation latine porteuse) reste dans sa famille de production. Un marqueur latin structurel audible fait basculer en famille latin, quelle que soit la langue du refrain.

Compteurs du lot de 1 331 vérifiés le 22 décembre 2026 dans `CATALOGUE.md` : `pop` 557, `rock` 64, `country` 27, `rb` 23, `rap` 18, `pop, rock` 8, `pop, rb` 1, `inconnu` 633. Ces tags sont des pistes, jamais des annotations (voir § Correspondance avec le tag « Genre source »).

## Famille Pop (`pop`)

Chanson chanteе mainstream : chant melodique dominant, refrain-hook repete, production pop contemporaine. Famille de rattachement des chansons Billboard du catalogue qui ne relevent pas prioritairement d'une autre famille par R1.

**Critères généraux de la famille :**
- Chant melodique dominant sur toute la chanson
- Refrain-hook repete, structure couplet-refrain claire
- Production pop : synthétiseurs, guitare/basse/batterie ou programmation, mixage radio
**Valeurs admises (fermées) de sous-genres :** `pop_principale`, `pop_ballade`, `pop_dance`, `pop_rock`, `pop_country_crossover`, `pop_folk`, `pop_rb`, `pop_alternative`, `kpop_pop`

### `pop_principale` — Pop principale (famille `pop`)

**Critères musicaux écrits (observables) :**
- Refrain-hook pop chante dominant, melodie simple et repetitive
- Couplet-refrain binaire 4/4 typique, tempo moyen a rapide
- Production pop mainstream ; pas de trait dominant d'un autre sous-genre pop

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Ed Sheeran — « Shape Of You » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop principale vs pop dance** — R4 : si un beat dance programme domine et que le chant reste dominant, pop_dance ; si la production reste pop generique, pop_principale. Titres-tests : « Ed Sheeran — Shape Of You ».

### `pop_ballade` — Pop ballade (famille `pop`)

**Critères musicaux écrits (observables) :**
- Tempo lent a modere, pulsation douce ou piano/guitare en arpèges
- Refrain chante montant, dramatisation par crescendo et chœurs
- Texte et melodie au premier plan ; production sparse au couplet, pleine au refrain

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Adele — « Hello » (tag source catalogue : pop)
- Lewis Capaldi — « Someone You Loved » (tag source catalogue : pop)
- Ed Sheeran — « Perfect » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop ballade vs rb ballade** — R5 etêndue a la ballade : melisme, groove R&B et phrasé soul dominants -> rb_ballade (famille rb_soul) ; piano/guitare pop et refrain pop clair -> pop_ballade. Titres-tests : « Adele — Hello » ; « Sam Smith — Stay With Me ».

### `pop_dance` — Pop dance (famille `pop`)

**Critères musicaux écrits (observables) :**
- Beat dance programme regulier sous chant pop dominant
- Structure couplet-refrain chantée conservee ; pas de long drop instrumental
- Refrain hook chante, danse par la pulsation plus que par la production electronique

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Dua Lipa — « Don't Start Now » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop dance vs EDM festival** — R4 : drop instrumental structurel dominant -> edm_festival (famille dance_electronique) ; chant dominant d'un bout a l'autre -> pop_dance. Titres-tests : « Dua Lipa — Don't Start Now » ; « Calvin Harris — This Is What You Came For ».

### `pop_rock` — Pop-rock (famille pop) (famille `pop`)

**Critères musicaux écrits (observables) :**
- Refrain-hook pop chante dominant
- Guitares et batterie rock en accompagnement, riff secondaire
- Dynamique et mixage pop radio

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Kelly Clarkson — « Stronger (What Doesn't Kill You) » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop-rock vs rock-pop** — R2 : hook pop dominant -> pop_rock ; riff/batterie rock porteurs de structure -> rock_pop. Titres-tests : « Kelly Clarkson — Stronger » ; « Imagine Dragons — Thunder ».

### `pop_country_crossover` — Pop country crossover (famille pop) (famille `pop`)

**Critères musicaux écrits (observables) :**
- Duo ou chant doux, guitares acoustiques, harmonies vocales douces
- Production pop dominante, tempo doux a moyen
- Aucun marqueur country fort (pas de banjo/fiddle/pedal steel dominant)

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Dan + Shay & Justin Bieber — « 10,000 Hours » (tag source catalogue : inconnu ; exemple musical, pas annotation)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop country vs country pop** — R6 : marqueur country fort audible -> country_pop ; seule.l'acoustique douce sous prod pop -> pop_country_crossover. Titres-tests : « Dan + Shay & Justin Bieber — 10,000 Hours » ; « Florida Georgia Line — Cruise ».

### `pop_folk` — Pop folk (famille pop) (famille `pop`)

**Critères musicaux écrits (observables) :**
- Guitare acoustique ou ukulele en fingerpicking/arpèges porteur
- Refrain-hook pop repete, production mainstream autour de l'acoustique
- Chant melodique pop clair

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Ed Sheeran — « Thinking Out Loud » (tag source catalogue : pop)
- Jason Mraz — « Im Yours - Deluxe Version » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop folk vs folk acoustique moderne** — R7 : hook pop repete + production mainstream -> pop_folk ; sparse et narratif sans hook dominant -> folk_acoustique_moderne. Titres-tests : « Ed Sheeran — Thinking Out Loud » ; « Jason Mraz — I Won't Give Up ».

### `pop_rb` — Pop teintée R&B (famille pop) (famille `pop`)

**Critères musicaux écrits (observables) :**
- Refrain pop chante clair et melodique dominant
- Groove R&B (synthés doux, basse ronde, léger melisme) en accompagnement
- Phrasé chante, pas rapé

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Ariana Grande — « Dangerous Woman » (tag source catalogue : pop, rb (desaccord source conserve))

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop rb vs rb contemporain** — R5 : refrain pop dominant -> pop_rb ; groove et phrasé R&B dominants -> rb_contemporain. Titres-tests : « Ariana Grande — Dangerous Woman » ; « Bruno Mars — That's What I Like ».

### `pop_alternative` — Pop alternative / indie pop (famille `pop`)

**Critères musicaux écrits (observables) :**
- Chant pop dominant mais production minimaliste, lo-fi ou atypique
- Structure ou refrain non conventionnels (murmure, rupture, hook)=, timbres indie
- Refrain moins immédiatement mainstream que pop_principale

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Billie Eilish — « Bad Guy » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **pop alternative vs pop principale** — Production minimaliste/atypique dominante avec chant pop -> pop_alternative ; production pop mainstream pleine -> pop_principale. Titres-tests : « Billie Eilish — Bad Guy » ; « Ed Sheeran — Shape Of You ».

### `kpop_pop` — K-pop pop (famille `pop`)

**Critères musicaux écrits (observables) :**
- Structure K-pop : hook court repete (souvent en anglais), breaks chantes percussifs, transitions sectionnelles marquees
- Chant principalement coreen, ou anglais destine au marche K-pop documente par une source precise
- Production pop dense, chorégraphie-synchrone : sections courtes et contrastées

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- BTS — « Dynamite » (tag source catalogue : pop ; chanson entierement en anglais, rattachee ici par structure et provenance documentee, pas par la langue seule)
- BTS — « Butter » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **k-pop en anglais vs pop principale** — L'anglais seul ne suffit pas : kpop_pop exige (a) chant coreen dominant, ou (b) source precise documentant la production K-pop ET structure hook/breaks K-pop observable. Sinon pop_principale. Titres-tests : « BTS — Dynamite » ; « BTS — Butter ».

## Famille Rock (`rock`)

Chanson portée par guitares et batterie rock : riff, dynamique guitare/batterie et ligne chantée rock dominent la structure.

**Critères généraux de la famille :**
- Guitares (electriques le plus souvent) et batterie live ou simulees rock porteuses
- Riffs, accords puissants ou arpèges rock, dynamique couplets/refrains marquee
- Chant plustot rock (voix pleine, clamee ou melée) plutot que hook pop
**Valeurs admises (fermées) de sous-genres :** `rock_alternatif`, `indie_rock`, `rock_pop`, `hard_rock`, `rock_doux`, `punk_pop`, `folk_rock`

### `rock_alternatif` — Rock alternatif (famille `rock`)

**Critères musicaux écrits (observables) :**
- Riffs et batterie rock dominants, timbres alternatifs (guitares saturees, effets, cordes synthétiques)
- Dynamique arena ou contraste fort/fable
- Chant rock clame ou urgent sur refrain large

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Imagine Dragons — « Radioactive » (tag source catalogue : rock)
- Imagine Dragons — « Believer » (tag source catalogue : rock)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rock alternatif vs rock-pop** — R2 : riff/batterie porteurs -> rock_alternatif ou rock_pop selon l'ancrage ; hook pop chanté dominant sur fond rock -> rock_pop. Titres-tests : « Imagine Dragons — Believer » ; « Imagine Dragons — Thunder ».

### `indie_rock` — Indie rock (famille `rock`)

**Critères musicaux écrits (observables) :**
- Guitares indie (clair ou legerement sature), batterie live, production moins polie
- Refrains mutliples, chant parfois indolent ou melée
- Pas de hook pop mainstream dominant

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Foster The People — « Pumped Up Kicks » (tag source catalogue : pop)
- fun. — « Some Nights » (tag source catalogue : rock)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **indie rock vs pop alternative** — R1/R7 : guitares/batterie rock dominants en continu -> indie_rock ; prod indie sparse sous chant pop -> pop_alternative. Titres-tests : « Foster The People — Pumped Up Kicks » ; « Billie Eilish — Bad Guy ».

### `rock_pop` — Rock-pop (famille rock) (famille `rock`)

**Critères musicaux écrits (observables) :**
- Hook chante repete proche de la pop mais porte par guitares/batterie rock
- Riff ou groove rock present du couplet au refrain
- Refrain large clame, pas seulement chante doux

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Imagine Dragons — « Thunder » (tag source catalogue : pop, rock (desaccord source conserve))

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rock-pop vs pop-rock** — R2 : si le riff/batterie rock portent la structure entiere, rock_pop ; si le hook pop domine et le rock accompagne, pop_rock. Titres-tests : « Imagine Dragons — Thunder » ; « Kelly Clarkson — Stronger ».

### `hard_rock` — Hard rock (famille `rock`)

**Critères musicaux écrits (observables) :**
- Guitares saturees dominantes, riffs puissants appuyes, batterie lourde
- Chant puissant, souvent aigu ou clame
- Tempo moyen a rapide, solos de guitare frequents

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **hard rock vs metal** — Si la saturation et la lourdeur restent dans le registre rock (riffs derives blues, chant melodique) -> hard_rock ; si distorsion extrême, double pedale et techniques metal dominent -> famille metal. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `rock_doux` — Rock doux / soft rock (famille `rock`)

**Critères musicaux écrits (observables) :**
- Ballade ou tempo doux portee par piano ou guitare, crescendo rock au refrain final
- Chant emotif soutenu, harmonies rock douces
- Production moins affichee pop que pop_ballade ; ancrage guitare/piano rock

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Harry Styles — « Sign Of The Times » (tag source catalogue : rock)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rock doux vs pop ballade** — Ancrage piano/guitare rock et crescendo final rock -> rock_doux ; refrain pop piano mainstream sans apport rock -> pop_ballade. Titres-tests : « Harry Styles — Sign Of The Times » ; « Adele — Hello ».

### `punk_pop` — Punk-pop (famille `rock`)

**Critères musicaux écrits (observables) :**
- Guitares punk palm-muted rapides, accords courts et repetes
- Chant jeune, parfois crie, phrases courtes et rapides
- Refrain chanté immédiat, duree souvent courte

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Olivia Rodrigo — « Good 4 U » (tag source catalogue : inconnu ; explosion guitare pop-punk au refrain)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **punk-pop vs pop-rock** — Attaque punk (palm-muting rapide, chant crie bref) dominante -> punk_pop ; guitares rock plus larges sous hook pop -> pop_rock. Titres-tests : « Olivia Rodrigo — Good 4 U » ; « Kelly Clarkson — Stronger ».

### `folk_rock` — Folk-rock (famille `rock`)

**Critères musicaux écrits (observables) :**
- Base folk (guitare acoustique, banjo, harmonica, clapping/stomping) amplifiee en refrains rock
- Batterie et guitares electriques entrent aux refrains
- Chant folk direct sous livraison rock

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- The Lumineers — « Ho Hey » (tag source catalogue : rock)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **folk-rock vs folk acoustique** — R7 etendue : entree batterie/guitares electriques rock aux refrains -> folk_rock ; acoustique sparse sur toute la chanson -> famille folk. Titres-tests : « The Lumineers — Ho Hey » ; « Jason Mraz — I Won't Give Up ».

## Famille Country (`country`)

Chanson country : marqueurs country audibles (banjo, fiddle, pedal steel, twang, rythme binaire sautant ou shuffle) ou production country mainstream assumee.

**Critères généraux de la famille :**
- Au moins un marqueur country fort audible, ou production country documentée par source precise
- Guitare acoustique centrale, souvent banjo/fiddle/pedal steel
- Rythme binaire, shuffle ou 2-step frequent
**Valeurs admises (fermées) de sous-genres :** `country_traditionnel`, `country_pop`, `country_rock`, `americana`, `outlaw_country`

### `country_traditionnel` — Country traditionnelle (famille `country`)

**Critères musicaux écrits (observables) :**
- Banjo/fiddle/pedal steel audibles, shuffle ou temps doux binaire
- Chant twang clair, narration de vie quotidienne ou amoureuse
- Production country classique, peu de beat programme

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Chris Stapleton — « Tennessee Whiskey » (tag source catalogue : country)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **country traditionnelle vs americana** — Accent country mainstream + pedal steel/fiddle dominants -> country_traditionnel ; melange roots folk/blues sans centre country net -> americana. Titres-tests : « Chris Stapleton — Tennessee Whiskey » ; « Taylor Swift — Begin Again ».

### `country_pop` — Country pop (famille `country`)

**Critères musicaux écrits (observables) :**
- Marqueur country fort (banjo, fiddle, twang) sous beat pop ou programmation legere
- Refrain hook pop chante, couplet parfois parle-rythme country-rap
- Production hybride radio country/pop

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Florida Georgia Line Featuring Nelly — « Cruise » (tag source catalogue : country)
- Sam Hunt — « Body Like A Back Road » (tag source catalogue : country)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **country pop vs pop country crossover** — R6 : banjo/fiddle/twang audibles -> country_pop meme avec beat pop ; acoustique douce sans marqueur fort -> pop_country_crossover. Titres-tests : « Sam Hunt — Body Like A Back Road » ; « Dan + Shay & Justin Bieber — 10,000 Hours ».

### `country_rock` — Country-rock (famille `country`)

**Critères musicaux écrits (observables) :**
- Guitares electriques rock dominantes aux refrains
- Twang vocal ou banjo/fiddle conserves comme marqueurs country
- Dynamique rock sous livraison country

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Jason Aldean — « Burnin' It Down » (tag source catalogue : country)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **country-rock vs hard rock** — Marqueur country audible (twang, banjo, fiddle) sous guitares rock -> country_rock ; guitares rock sans aucun marqueur country -> famille rock. Titres-tests : « Jason Aldean — Burnin' It Down ».

### `americana` — Americana (famille `country`)

**Critères musicaux écrits (observables) :**
- Melange roots : folk, country, blues, guitare acoustique et electrique sobre
- Narration, timbres bruts, production peu polie
- Aucun centre pop/country mainstream net

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Taylor Swift — « Begin Again » (tag source catalogue : country ; guitare acoustique, narration, prod minimale)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **americana vs folk acoustique moderne** — Racines country/blues audibles (twang leger, shuffle, guitare electrique roots) -> americana ; folk pur acoustique sans marqueur roots country -> famille folk. Titres-tests : « Taylor Swift — Begin Again » ; « Noah Kahan — Stick Season ».

### `outlaw_country` — Outlaw country (famille `country`)

**Critères musicaux écrits (observables) :**
- Timbre vocal rugueux, guitare electrique bluesy, production brute
- Refus des codes pop country : tempo libre, phrasé peu lisse
- Marqueurs country presents mais livraison anti-pop

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Chris Stapleton — « Broken Halos » (tag source catalogue : country)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **outlaw country vs blues-rock** — Chant et structure country + livraison rugueuse anti-pop -> outlaw_country ; grille et phrasé blues dominants sans ancrage country -> blues_rock (famille blues). Titres-tests : « Chris Stapleton — Broken Halos ».

## Famille R&B / soul (`rb_soul`)

Chant soul/R&B dominant : mélisme, groove syncopé, basse ronde, harmonies soul, phrasé expressif sur production R&B/funk.

**Critères généraux de la famille :**
- Chant melodique expressif, souvent melismatique, sur groove R&B/soul
- Basse et batterie groove syncopes, claviers soul (piano electrique, orgue, synthés doux)
- Refrains chantes dans le registre soul/R&B, pas de hook pop generique dominant
**Valeurs admises (fermées) de sous-genres :** `soul_classique`, `neo_soul`, `rb_contemporain`, `rb_ballade`, `funk_classique`, `disco_funk`

### `soul_classique` — Soul classique (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Cuivres soul, orgue/piano electrique, chœurs gospel presents
- Groove soul des annees 1960-1970, chant expressif non melismatique excessif
- Basse mélodique porteuse

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **soul classique vs neo-soul** — Cuivres/chœurs 1960-70 et groove soul classique -> soul_classique ; piano electrique/jazz et phrasé contemporain -> neo_soul. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `neo_soul` — Neo-soul (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Piano electrique/jazz, groove souple non programme, chant expressif
- Harmonies soul/jazz, basse laisse respirer
- Ballade ou tempo doux souvent

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- John Legend — « All Of Me » (tag source catalogue : rb)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **neo-soul vs pop ballade** — Phrasé soul, melisme et groove neo-soul dominants -> neo_soul ; refrain pop piano clair sans groove soul -> pop_ballade. Titres-tests : « John Legend — All Of Me » ; « Ed Sheeran — Perfect ».

### `rb_contemporain` — R&B contemporain (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Beat R&B programme ou groove dense, synthés doux, chant melismatique
- Couplet-refrain chantes sans hook pop generique ; parfois phrasé rapé doux
- Basses rondes, hi-hats souples

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Bruno Mars — « That's What I Like » (tag source catalogue : rb)
- Justin Bieber — « Yummy » (tag source catalogue : rb)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rb contemporain vs pop rb** — R5 : groove/phrasé R&B dominants -> rb_contemporain ; refrain pop clair dominant -> pop_rb. Titres-tests : « Bruno Mars — That's What I Like » ; « Ariana Grande — Dangerous Woman ».

### `rb_ballade` — Ballade R&B / soul ballade (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Tempo lent, piano ou guitare doux, chant melismatique et soutenu
- Crescendo emotif type soul ballade, chœurs gospel possibles
- Groove leger mais phrasé integralement soul/R&B

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Sam Smith — « Stay With Me » (tag source catalogue : rb)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rb ballade vs pop ballade** — Melisme, appuis gospel/soul et phrasé R&B dominants -> rb_ballade ; ligne pop piano mainstream -> pop_ballade. Titres-tests : « Sam Smith — Stay With Me » ; « Adele — Hello ».

### `funk_classique` — Funk classique (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Basse slap ou funk syncopée porteuse, guitares rythmiques ('chicken scratch')
- Cuivres funk, groove repetitif danse
- Chant court, appele-reponse, groove avant melodie

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Mark Ronson Featuring Bruno Mars — « Uptown Funk! » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **funk vs disco-funk / dance** — Basse funk syncopée et guitares rythmiques dominantes -> funk_classique ; beat four-on-the-floor disco dominant -> disco_funk ; drop electronique -> dance. Titres-tests : « Mark Ronson Featuring Bruno Mars — Uptown Funk! ».

### `disco_funk` — Disco-funk (famille `rb_soul`)

**Critères musicaux écrits (observables) :**
- Beat four-on-the-floor ou bassline disco octave, cordes/cuivres disco
- Basse disco porteuse, chant funk/pop danse
- Production dansee mais ancrage funk/soul, pas drop EDM

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Dua Lipa — « Levitating » (tag source catalogue : pop)
- Bruno Mars — « Treasure » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **disco-funk vs pop dance / EDM** — Bassline disco et cordes funk dominantes -> disco_funk ; beat programme generique sous chant pop -> pop_dance (R4) ; drop electronique -> edm_festival. Titres-tests : « Dua Lipa — Levitating » ; « Dua Lipa — Don't Start Now ».

## Famille Rap / hip-hop (`rap_hiphop`)

Voix parle-rythmee (rap) dominante sur beat hip-hop : batterie programmee ou échantillonnee, phrasé rythmé sur la grille comme instrument principal.

**Critères généraux de la famille :**
- Débit rapé dominant (au moins la moitie des couplets) ou phrasé parle-rythme equivalent
- Beat hip-hop : kick/snare programme ou échantilloné, basse 808 ou échantillons
- Structure couplets rapes, refrain chanté ou rapé selon sous-genre
**Valeurs admises (fermées) de sous-genres :** `hiphop_boombap`, `trap`, `drill`, `rap_melodique`, `rap_pop`, `rap_rock`, `hiphop_alternatif`

### `hiphop_boombap` — Hip-hop boom bap / classique (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- Batterie échantillonée dure (kick/snare boom bap), tempo souvent 85-100 BPM
- Boucles d'échantillons soul/funk/rock repetees
- Débit rapé regulier sur grille carrée

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Eminem — « Berzerk » (tag source catalogue : rap)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **boom bap vs trap** — Hi-hats roulants et 808 glissantes demi-tempo -> trap ; boucle échantillonée en grille carrée sous débit régulier -> hiphop_boombap. Titres-tests : « Eminem — Berzerk » ; « Drake — God's Plan ».

### `trap` — Trap (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- 808 profondes, hi-hats roulants et snaps, souvent demi-tempo (65-85 BPM ressenti, hi-hats en double)
- Piano ou nappes sombres repetitives
- Débit rapé ou mélodique sur beat sparse

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Drake — « God's Plan » (tag source catalogue : inconnu)
- Fetty Wap — « Trap Queen » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **trap vs rap melodique** — Si le phrasé reste rapé (malgre mélodie) sur beat trap -> trap ; si le chant devient melodique continu et le rap disparait -> rap_melodique ou pop selon R3/R5. Titres-tests : « Fetty Wap — Trap Queen » ; « Post Malone — Circles ».

### `drill` — Drill (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- 808 glissantes syncopées, hi-hats en swing, kick detcalé par rapport a la grille trap
- Nappes mineures sombres, tempo rapide ressenti en double
- Débit rapé tendu, souvent en rafales

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **drill vs trap** — 808 glissante syncopée + swing de batterie -> drill ; grille trap reguliere demi-tempo -> trap. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `rap_melodique` — Rap mélodique (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- Voix alterne rapé et chanté melodique, autotune possible
- Beat sparse (souvent trap ou pop sombre), guitare/piano repetitifs
- Refrain chanté, couplets mi-parles mi-chantes

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Post Malone — « Circles » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rap melodique vs pop / rb** — R3 : phrasé parle-rythme present de facon structurante -> rap_melodique ; chant melodique continu sur groove R&B -> rb_contemporain ; hook pop plein -> pop_principale. Titres-tests : « Post Malone — Circles » ; « Bruno Mars — That's What I Like ».

### `rap_pop` — Rap-pop (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- Couplet rapé + refrain chanté hook pop complet chante par l'artiste ou un invite
- Beat hip-hop/pop accessible, basse presente mais lumiere sur le hook
- Débit rapé clair, aucun phrasé trap agressif dominant

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Flo Rida — « Whistle » (tag source catalogue : rap)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rap-pop vs pop (couplet rap invite)** — R1 : si l'artiste principal rape les couplets et le refrain est un hook pop, rap_pop ; si seul un couplet invité est rapé sous chanson pop de l'artiste principal, famille de l'artiste principal (pop). Titres-tests : « Flo Rida — Whistle ».

### `rap_rock` — Rap-rock (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- Voix rape dominante sur guitares electriques et batterie rock
- Riffs rock sous couplets rapes, refrain clame ou chanté rock
- Fusion structurante, pas simple morceau pop avec un couplet rap

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- twenty one pilots — « Stressed Out » (tag source catalogue : rap ; piano rapé, cas limite conserve)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **rap-rock vs hip-hop alternatif** — Guitares/batterie rock porteuses sous rap -> rap_rock ; prod electronique/indie atypique sous rap sans batterie rock dominante -> hiphop_alternatif. Titres-tests : « twenty one pilots — Stressed Out ».

### `hiphop_alternatif` — Hip-hop alternatif (famille `rap_hiphop`)

**Critères musicaux écrits (observables) :**
- Débit rapé sur prod atypique : electronique, indie, percussions inattendues, chœurs, samples eclectiques
- Structure non standard (ruptures, absence de refrain classique)
- Experimentation rythmique ou timbrale dominante

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Childish Gambino — « This Is America » (tag source catalogue : inconnu ; voix gospel et percussions sur prod non trap standard)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **hip-hop alternatif vs trap** — Beat trap conventionnel 808/hi-hats -> trap ; prod atypique et structure non standard dominantes -> hiphop_alternatif. Titres-tests : « Childish Gambino — This Is America » ; « Drake — God's Plan ».

## Famille Dance / électronique (`dance_electronique`)

Production electronique danse dominante : beat programme, synthese et sections instrumentales portent la structure, chant secondaire ou absent.

**Critères généraux de la famille :**
- Pulsation electronique programmee (four-on-the-floor ou grille dance) porteuse
- Sonorites synthetisees : leads, pads, basses electroniques, drops/builds
- Forme pensee pour la danse/club : intros instrumentales, montées, drops
**Valeurs admises (fermées) de sous-genres :** `edm_festival`, `house`, `techno`, `trance`, `bass_music`, `electro`

### `edm_festival` — EDM festival / big room (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Build-up puis drop synth lead large, kick four-on-the-floor massif
- Chant (s'il existe) en intro/refrain court, drop instrumental dominant
- Tempo typique 120-150 BPM

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Calvin Harris Featuring Rihanna — « This Is What You Came For » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **EDM vs pop dance** — R4 : drop instrumental structurel plus long que les sections chantees -> edm_festival ; chant dominant d'un bout a l'autre -> pop_dance. Titres-tests : « Calvin Harris Featuring Rihanna — This Is What You Came For » ; « Dua Lipa — Don't Start Now ».

### `house` — House (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Kick four-on-the-floor continu, offbeat bassline ou piano house
- Boucles vocales samplees ou chant repetitif house
- Pas de drop big-room ; groove continu de club

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- David Guetta Featuring Sia — « Titanium » (tag source catalogue : pop ; piano house et kick continu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **house vs EDM festival** — Kick continu + piano/boucle house sans drop festival -> house ; build/drop synth lead massif -> edm_festival. Titres-tests : « David Guetta Featuring Sia — Titanium » ; « Calvin Harris Featuring Rihanna — This Is What You Came For ».

### `techno` — Techno (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Kick et percussions industri/metalliques repetitives, sequences synth
- Peu ou pas de chant melodique ; motifs rythmiques et textures dominants
- Forme longue de club, variation par couches

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **techno vs electro / EDM** — Repetition minimale de club sans drop melodique ni chant -> techno ; drop melodique festival -> edm_festival ; chanson electronique structuree -> electro. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `trance` — Trance (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Arpeges rapides en ostinato, pads larges, melodie synth lead repetitive
- Build longs et breakdowns melodiques
- Tempo typique 130-150 BPM, sensation de montée continue

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **trance vs EDM festival** — Arpeges ostinato et breakdown melodique long -> trance ; drop big-room court et massif -> edm_festival. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `bass_music` — Bass music (dubstep et dérivés) (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Basse wobble/saturée modulée dominante, rythmes syncopés half-time possibles
- Drops de basses, silence/percussions avant l'impact
- Chant secondaire ou absent

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Skrillex — « First Of The Year (Equinox) » (present au catalogue ; tag source : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **bass music vs trap** — Basse modulee electronique dominante et drop half-time -> bass_music ; beat rapé 808/hi-hats sous voix rap -> famille rap_hiphop (trap). Titres-tests : « Skrillex — First Of The Year (Equinox) » ; « Drake — God's Plan ».

### `electro` — Electro / pop electronique produite (famille `dance_electronique`)

**Critères musicaux écrits (observables) :**
- Production entierement synthetisée porteuse, chant traite comme element electronique
- Couplet-refrain electronique sans guitare/batterie acoustique dominante
- Timbre synthé (vocoder, leads, basses) structurant

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **electro vs pop dance** — R4 : si le chant pop naturel domine la production synthetisee -> pop_dance/pop_principale ; si la synthese et la forme electronique dominent et que le chant est un element traite -> electro. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Famille Folk (`folk`)

Chant et instruments acoustiques au premier plan : guitare fingerpicking, piano ou banjo sobre, production sparse, narration ou intimite avant le hook.

**Critères généraux de la famille :**
- Instrumentation acoustique dominante (guitare, piano, banjo, cordes légères)
- Production sparse, peu de programmation ou de batterie dominante
- Chant narratif ou intimiste, refrain sans hook pop repete dominant
**Valeurs admises (fermées) de sous-genres :** `folk_traditionnel`, `folk_acoustique_moderne`, `folk_indie`, `auteur_compositeur_folk`

### `folk_traditionnel` — Folk traditionnel (famille `folk`)

**Critères musicaux écrits (observables) :**
- Repertoire ou livraison traditionnelle : banjo clawhammer, fiddle, chant sans amplification pop
- Tempo et metrique de danse traditionnelle ou de ballade ancienne
- Harmonies simples, production brute

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **folk traditionnel vs folk acoustique moderne** — Livraison et instrumentation traditionnelles (banjo/fiddle, phrasé ancien) -> folk_traditionnel ; auteur contemporain guitare/piano -> folk_acoustique_moderne. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `folk_acoustique_moderne` — Folk acoustique moderne (famille `folk`)

**Critères musicaux écrits (observables) :**
- Guitare acoustique ou piano au premier plan, production douce et sparse
- Chant doux et melodique, refrain sans hook pop repete
- Rythme souple, fingerpicking ou accords arpèges

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Jason Mraz — « I Won't Give Up » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **folk acoustique vs pop folk** — R7 : hook pop repete + prod mainstream -> pop_folk ; sparse/narratif sans hook -> folk_acoustique_moderne. Titres-tests : « Jason Mraz — I Won't Give Up » ; « Ed Sheeran — Thinking Out Loud ».

### `folk_indie` — Indie folk (famille `folk`)

**Critères musicaux écrits (observables) :**
- Fingerpicking guitare ou piano, textures indie (cordes, sons chambre)
- Chant emotif ou melée, arrangements progressifs mais acoustiques
- Refrain construit par accumulation, pas hook pop

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Hozier — « Take Me To Church » (tag source catalogue : pop)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **indie folk vs pop alternative / soul** — Base fingerpicking folk dominante -> folk_indie meme si l'interpretation est soulée ; prod indie electronique sous chant pop -> pop_alternative ; melisme soul dominant -> neo_soul. Titres-tests : « Hozier — Take Me To Church » ; « Billie Eilish — Bad Guy ».

### `auteur_compositeur_folk` — Auteur-compositeur folk (singer-songwriter) (famille `folk`)

**Critères musicaux écrits (observables) :**
- Chant et un instrument (guitare/piano) portent presque tout
- Texte narratif au premier plan, melodie sobre au service des mots
- Silences et respirations audibles, production minimale

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Noah Kahan — « Stick Season » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **auteur-compositeur folk vs folk acoustique moderne** — Si le texte narratif et l'intimite guitare/piano seul dominent -> auteur_compositeur_folk ; arr. acoustique plus plein avec refrain construit -> folk_acoustique_moderne. Titres-tests : « Noah Kahan — Stick Season » ; « Jason Mraz — I Won't Give Up ».

## Famille Jazz (`jazz`)

Langage jazz : improvisation, swing ou grille jazz, harmonies etendus, interactions instrumentales — famille publiee pour les acquisitions futures ; aucun titre du lot de 1331 n'en est un exemple-type verifie (voir note ci-dessous).

**Critères généraux de la famille :**
- Improvisation instrumentale ou vocale substantielle, ou grille/rythme swing jazz
- Harmonies etendues (7e, 9e, accords alteres) et walking bass ou ride swing
- Interaction entre solistes ; pas de hook pop dominant
> **Note catalogue :** Verification du 22 decembre 2026 sur les 1331 lignes de CATALOGUE.md : les artistes jazz canoniques recherches (Norah Jones, Michael Buble, Jamie Cullum, Diana Krall, Tony Bennett, Lady Gaga & Tony Bennett, Miles Davis, John Coltrane, Ella Fitzgerald, Dave Brubeck, etc.) sont absents du lot, a l'exception de faux positifs (Lauren Bennett dans 'Party Rock Anthem' ; 'Ella Mai'). Les cinq sous-genres ci-dessous sont donc publies sans exemple catalogue, pour ne pas inventer une presence.

**Valeurs admises (fermées) de sous-genres :** `jazz_swing_traditionnel`, `bebop`, `cool_jazz`, `smooth_jazz`, `jazz_fusion`, `jazz_vocal_crooner`

### `jazz_swing_traditionnel` — Jazz swing traditionnel (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Beat swing 4/4 (ride shuffle, walking bass), cuivres et clarinette/saxophone en section
- Improvisation sur grille blues ou standards, arrangements big band ou combos
- Refrains successifs des solistes

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **swing traditionnel vs jazz vocal crooner** — Sections instrumentales et solos dominants -> jazz_swing_traditionnel ; chant crooner dominant sur combo -> jazz_vocal_crooner. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `bebop` — Bebop (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Tempos rapides, phrases syncopéees virtuoses, harmonies alterees
- Grilles rapides avec substitutions chromatiques
- Solos instrumentaux denses dominnants

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **bebop vs cool jazz** — Vitesse et densite chromatique dominantes -> bebop ; tempo modere, espace et timbres doux -> cool_jazz. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `cool_jazz` — Cool jazz (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Tempo modere, nuance douce, espace entre les notes
- Arrangements ecrits legers, cuivres doux, piano sobre
- Improvisation contenue, pas de virtuosite bebop affichee

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **cool jazz vs smooth jazz** — Langage jazz (grille, improvisation, walking/swing) -> cool_jazz ; production pop/R&B lisse sans improvisation substantielle -> smooth_jazz. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `smooth_jazz` — Smooth jazz (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Production R&B/pop lisse : synthés doux, beat programme souple
- Melodie instrumentale (saxo, guitare) type refrain pop, peu d'improvisation
- Harmonies jazz legeres sur structure pop

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **smooth jazz vs neo-soul / pop instrumentale** — Melodie instrumentale jazz/pop lisse sans chant -> smooth_jazz ; chant soul dominant -> neo_soul ; chant pop -> famille pop. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `jazz_fusion` — Jazz fusion (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Grooves rock/funk sur harmonies jazz, guitares electriques et synthétiseurs
- Metriques impaires possibles, solos longs melant rock et jazz
- Batterie fusion marque, pas swing classique dominant

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **fusion vs rock instrumental** — Harmonies etendues et improvisation jazz dominantes -> jazz_fusion ; riffs rock sans langage jazz -> famille rock ou electro selon la prod. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `jazz_vocal_crooner` — Jazz vocal / crooner (famille `jazz`)

**Critères musicaux écrits (observables) :**
- Chant crooner ou vocalese au premier plan sur combo jazz
- Phrasé jazz (syncopes, scat possible), repertoire de standards
- Orchestre/combo jazz en accompagnement, pas beat programme dominant

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **jazz vocal vs pop ballade / comedie musicale** — Combo/grille jazz et phrasé jazz dominants -> jazz_vocal_crooner ; orchestre de comédie musicale ou piano pop sans swing -> ecran_musical ou pop_ballade. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Famille Musique latine (`latin`)

Musique latine : marqueur latin structurel audible (dembow reggaeton, clave/montuno salsa, requinto bachata, banda/corrido) quelle que soit la langue. Famille 'autre nommee explicitement' du scope, promue famille car materielle dans le corpus.

**Critères généraux de la famille :**
- Au moins un marqueur latin structurel audible porte la pulsation ou la forme
- Percussions latines, basse tumbao, guitare requinto, cuivres latins ou dembow selon sous-genre
- La langue (espagnol, anglais, portugais) ne decide pas seule : voir R8
**Valeurs admises (fermées) de sous-genres :** `latin_pop`, `reggaeton`, `salsa_mambo`, `bachata`, `latin_rock`, `regional_mexicano`

### `latin_pop` — Latin pop (famille `latin`)

**Critères musicaux écrits (observables) :**
- Hook pop chante (espagnol ou anglais) sur rythmes/percussions latines audibles
- Basse tumbao ou percussions latines en accompagnement structurel
- Production pop mainstream teintee latine, refrain repete

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Enrique Iglesias Featuring Descemer Bueno & Gente de Zona — « Bailando » (tag source catalogue : inconnu)
- Shakira Featuring Maluma — « Chantaje » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **latin pop vs pop en espagnol** — R8 : percussions/rythme latin structurel audible -> latin_pop meme si le refrain est en anglais ; espagnol sur prod pop generique sans marqueur latin -> famille pop. Titres-tests : « Shakira Featuring Maluma — Chantaje » ; « Camila Cabello — Havana ».

### `reggaeton` — Reggaeton (famille `latin`)

**Critères musicaux écrits (observables) :**
- Dembow : patron de percussions reggaeton repetitif porte la pulsation
- Basse electronique ronde sur groove dembow, synthés doux
- Voix rape/chantee espagnole ou anglaise sur le dembow

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Bad Bunny Featuring Drake — « MIA » (tag source catalogue : inconnu)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **reggaeton vs latin pop / trap latino** — Dembow dominant -> reggaeton (meme si un couplet incremente le trap) ; percussions latines generiques sous hook pop sans dembow -> latin_pop ; beat trap sans dembow -> rap_hiphop.trap. Titres-tests : « Bad Bunny Featuring Drake — MIA ».

### `salsa_mambo` — Salsa / mambo (famille `latin`)

**Critères musicaux écrits (observables) :**
- Clave (son/clave) et montuno de piano ou guitare repetitifs
- Cuivres latins, congas/bongo, basse tumbao
- Sections mambo instrumentales, chant en appele-reponse

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **salsa vs latin pop** — Clave/montuno et cuivres salsa dominants -> salsa_mambo ; percussions latines d'accompagnement sous hook pop -> latin_pop. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `bachata` — Bachata (famille `latin`)

**Critères musicaux écrits (observables) :**
- Guitare requinto en arpèges rapproches, bongo martillo, basse douce
- Tempo doux a moyen, chant romantique proche du bolero
- Groove bachata binaire caracteristique (derecha/majao possible)

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **bachata vs latin pop / ballade pop** — Requinto + bongo dominant -> bachata meme si le chant est pop en anglais ; ballade pop sans requinto -> pop_ballade. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `latin_rock` — Latin rock (famille `latin`)

**Critères musicaux écrits (observables) :**
- Guitares/batterie rock dominants avec percussions latines structurelles
- Chant (espagnol ou anglais) sur forme rock, groove latin dans la basse/percussions
- Refrain rock clame avec tumbao ou congas audibles

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **latin rock vs rock / latin pop** — Percussions latines structurelles sous forme rock -> latin_rock ; rock sans percussions latines -> famille rock ; hook pop sans guitare rock -> latin_pop. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `regional_mexicano` — Regional mexicano (corrido / banda) (famille `latin`)

**Critères musicaux écrits (observables) :**
- Banda : cuivres et tuba/clari, ou corrido : guitare requinto et bajo sexto
- Rythme de polka/ranchera binaire rapide, chant narratif espagnol le plus souvent
- Harmonies simples, narration de faits

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **regional mexicano vs country / latin pop** — Cuivres banda ou requinto/bajo sexto dominants -> regional_mexicano ; banjo/fiddle country -> country ; percussions latines generiques -> latin_pop. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Famille Blues (`blues`)

Blues : grille 12 mesures (ou ramifications), shuffle/swing lent, guitare et harmonica expressifs, chant plaintif — 'autre nommee explicitement' pour acquisitions futures ; aucun exemple verifie dans le lot de 1331.

**Critères généraux de la famille :**
- Grille blues (12 mesures le plus souvent) ou phrasé blues dominant
- Guitare expressive, harmonica, piano blues, shuffle ou slow lent
- Chant plaintif ou crie, pas de hook pop dominant
**Valeurs admises (fermées) de sous-genres :** `blues_acoustique`, `blues_electrique`, `blues_rock`

### `blues_acoustique` — Blues acoustique (delta) (famille `blues`)

**Critères musicaux écrits (observables) :**
- Guitare acoustique en bottleneck/fingerpicking, pas de batterie domminante
- Grille 12 mesures a tempo doux/moyen, chant plaintif
- Production brute, peu d'effets

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **blues acoustique vs folk** — Grille blues + phrasé plaintif/bottleneck dominants -> blues_acoustique ; narration folk sur grille non blues -> famille folk. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `blues_electrique` — Blues electrique (famille `blues`)

**Critères musicaux écrits (observables) :**
- Guitare electrique saturee expressive, harmonica amplifie possible
- Rythme shuffle ou beat blues, basse/batterie blues
- Solos de guitare longs sur grille 12 mesures

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **blues electrique vs blues-rock / soul blues** — Grille blues dominante sans riff rock autonome -> blues_electrique ; riff rock autonome dominant -> blues_rock ; cuivres soul et chant soul -> soul_classique. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `blues_rock` — Blues-rock (famille `blues`)

**Critères musicaux écrits (observables) :**
- Riffs de guitare electrique derives du blues sous forme rock
- Batterie rock puissante, tempo moyen/rapide
- Grille ou phrasé blues reconnaissables malgre l'amplification rock

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **blues-rock vs hard rock / outlaw country** — Phrasé et grille blues audibles sous riffs rock -> blues_rock ; riff rock sans phrasé blues -> hard_rock ; ancrage country dominant -> outlaw_country. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Famille Metal (`metal`)

Metal : distorsion extreme, riffs syncopes, double pedale ou voix gutturale/criée selon sous-genre — 'autre nommee explicitement' pour acquisitions futures ; aucun exemple verifie dans le lot de 1331.

**Critères généraux de la famille :**
- Guitares fortement distordues, riffs dominants
- Batterie metal (double pedale, blast ou syncopes lourdes) selon sous-genre
- Voix clamee, aigue ou gutturale possible ; pas de hook pop dominant
**Valeurs admises (fermées) de sous-genres :** `heavy_metal_classique`, `thrash_metal`, `metal_alternatif`, `nu_metal`

### `heavy_metal_classique` — Heavy metal classique (famille `metal`)

**Critères musicaux écrits (observables) :**
- Riffs de guitare twin-lead, solos virtuoses, chant aigu ou puissant
- Tempo moyen a rapide, batterie metal sans blast dominant
- Forme chanson a refrains, pas de rap

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **heavy metal vs hard rock** — Distorsion metal, twin-lead et chant aigu dominants -> heavy_metal_classique ; blues rock plus doux -> hard_rock. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `thrash_metal` — Thrash metal (famille `metal`)

**Critères musicaux écrits (observables) :**
- Tempo rapide, palm-muted thrash, double pedale frequente
- Chant crie/rapide, riffs syncopés agressifs
- Structures changeantes, pas de refrain pop

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **thrash vs heavy metal classique** — Vitesse palm-muted et chant crie dominants -> thrash_metal ; chant melodique aigu et twin-lead -> heavy_metal_classique. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `metal_alternatif` — Metal alternatif (famille `metal`)

**Critères musicaux écrits (observables) :**
- Riffs metal sous refrain chanté melodique de type rock alternatif
- Dynamiques fort/calme, chant clair au refrain, crie au couplet possible
- Production metal, structure chanson

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **metal alternatif vs hard rock / rock alternatif** — Lourdeur metal (guitares/batterie) sous refrain melodique -> metal_alternatif ; sans lourdeur metal -> rock_alternatif ou hard_rock. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `nu_metal` — Nu metal / rap metal (famille `metal`)

**Critères musicaux écrits (observables) :**
- Voix alterne rap/cri sur riffs metal syncopés et basse funk
- DJ/scratch ou electronique possible, groove lourd
- Refrain clame, couplets rapes

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **nu metal vs rap-rock** — Riffs metal dominants sous rap -> nu_metal ; guitares rock classiques sous rap sans lourdeur metal -> rap_rock (famille rap_hiphop). Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Famille Comédie musicale et chanson pour écran (`ecran_musical`)

Chanson écrite pour une scène ou un récit filmé : chant dialogué, orchestre musical, fonction narrative dans l'œuvre. 'Autre nommee explicitement' du scope.

**Critères généraux de la famille :**
- Chanson concue pour un film, une comédie musicale ou un récit chanté identifie par une source precise
- Orchestre musical, chant dialogué ou character-song, fonction narrative audible
- La version et son contexte d'interpretation decident, pas seulement la composition
**Valeurs admises (fermées) de sous-genres :** `comedie_musicale_scene`, `bande_originale_chantee`, `chanson_film_dialoguee`

### `comedie_musicale_scene` — Comédie musicale (scène) (famille `ecran_musical`)

**Critères musicaux écrits (observables) :**
- Numero de scène : chant dialogué, monologue chanté ou ensemble orchestre
- Orchestre de fosse, changement de tempo selon l'action
- Le texte avance une scène, pas un refrain pop autonome

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **comedie musicale vs bande originale chantée** — Numero pense pour la scène/dialogue -> comedie_musicale_scene ; chanson autonome de bande originale de film -> bande_originale_chantee. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `bande_originale_chantee` — Bande originale chantée (famille `ecran_musical`)

**Critères musicaux écrits (observables) :**
- Chanson autonome ecrite pour un film musical/animation, orchestre ou piano de film
- Refrain thèmatique lie au récit, interpretation du personnage ou de la bande originale
- Source precise identifiant le film nécessaire en plus des criteres musicaux

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Idina Menzel — « Let It Go » (tag source catalogue : pop ; version de la bande originale du film musical)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **bande originale vs pop (meme composition, autre performance)** — On annote la performance, pas la composition abstraite : l'interpretation de bande originale (orchestre musical, voix du personnage) -> bande_originale_chantee ; une reprise pop generique de la meme chanson -> famille pop, sous-genre selon R1. Titres-tests : « Idina Menzel — Let It Go » ; « Demi Lovato — Let It Go ».

### `chanson_film_dialoguee` — Chanson de film dialoguée (famille `ecran_musical`)

**Critères musicaux écrits (observables) :**
- Duo dialogué chanté entre personnages, progression narrative en chant
- Orchestration film, ruptures de tempo suivant le dialogue
- Refrain absent ou subordonné au récit chanté

**Exemples-types du catalogue (lot de 1 331, exemples musicaux — pas des annotations) :**
- Lady Gaga & Bradley Cooper — « Shallow » (tag source catalogue : inconnu ; duo chanté de film)

Disponibilité dans le catalogue : `present_lot_1`.

**Cas limites nommés et règle de décision :**
- **chanson dialoguée vs pop ballade duo** — Dialogue chanté narratif structurel + source precise du film -> chanson_film_dialoguee ; ballade duo pop autonome -> pop_ballade. Titres-tests : « Lady Gaga & Bradley Cooper — Shallow ».

## Famille Musique savante (`musique_savante`)

Musique savante instrumentale ou vocale écrite : répertoire classique, minimalisme matériel, electroacoustique savante. 'Autre nommee explicitement' pour acquisitions futures ; aucun exemple verifie dans le lot de 1331 chansons chantees Billboard.

**Critères généraux de la famille :**
- Ecriture savante identifiable (partition, orchestre de concert, systeme compositionnel)
- Pas de hook pop ni de structure couplet-refrain rapé/chante de chanson commerciale
- Source precise (compositeur, œuvre, catalogue) requise en plus des criteres musicaux
**Valeurs admises (fermées) de sous-genres :** `repertoire_classique`, `minimalisme_materiel`, `electroacoustique_savante`

### `repertoire_classique` — Répertoire classique (famille `musique_savante`)

**Critères musicaux écrits (observables) :**
- Orchestre/chambre de concert, formes savantes (sonate, symphonie, thème et variations)
- Notation ecrite et interpretation de repertoire
- Developpement thematique plutot que refrain repete

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **repertoire classique vs bande originale de film** — Œuvre de concert identifiee par source precise -> repertoire_classique ; musique ecrite pour un film -> famille ecran_musical si elle est chantée, sinon motif hors_taxonomie_v1 (musique de film instrumentale hors perimetre v1). Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `minimalisme_materiel` — Minimalisme matériel (famille `musique_savante`)

**Critères musicaux écrits (observables) :**
- Motifs repetitifs courts en phase/lentement changeants, pulsation persistante
- Texture construite par accumulation de cellules repetees
- Duree longue, pas de refrain

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **minimalisme vs boucle EDM/techno** — Systeme compositionnel savant documente par source precise -> minimalisme_materiel ; boucle de club sans source savante -> famille dance_electronique. Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

### `electroacoustique_savante` — Électroacoustique savante (famille `musique_savante`)

**Critères musicaux écrits (observables) :**
- Sons concrets/electroniques traites compositionnellement, pas de beat dance dominant
- Forme acousmatique ou mixte instrument/électronique documentée
- Source precise (compositeur, œuvre, studio) requise

**Exemples-types du catalogue :** aucun — disponibilité `absent_lot_1_verifie` (vérification bornée du 22 décembre 2026 sur les 1 331 lignes ; ne pas inventer de présence).

**Cas limites nommés et règle de décision :**
- **electroacoustique vs electro** — Traitement compositionnel documente par source savante precise sans pulsation dance -> electroacoustique_savante ; chanson electronique a pulsation -> electro (famille dance_electronique). Aucun titre-test dans le lot de 1 331 (sous-genre publié pour les acquisitions futures).

## Schéma d'annotation fermé (11 champs requis)

Schema ferme et complet d'une annotation genre/sous-genre pour une identite du corpus. Tous les champs publies sont requis ; additionalProperties est ferme : aucun champ hors de cette liste n'est admis, et aucun champ requis ne peut etre omis en silence. Une annotation incomplete n'existe pas : soit tous les champs sont remplis, soit la chanson reste hors du fichier d'annotations avec un motif d'inconnu_motive publie dans une annotation complete.

| Champ | Type | Requis ? | Règle |
|---|---|---|---|

| `identite_chanson` | string | oui | Cle unique de l'identite de chanson dans le catalogue commite (artiste cree normalise + titre, ou cle du manifeste si elle existe). Une annotation par identite ; les variantes Taylor's Version etc. sont regroupees comme  |
| `genre` | string | oui | Identifiant de famille de cette taxonomie, ou inconnu_motive si et seulement si motif_inconnu_motive est non-null. |
| `sous_genre` | string ou null | oui | Identifiant du sous-genre, qui doit appartenir a la famille indiquee par genre (familles[].valeurs_admises_sous_genres). Null si et seulement si genre vaut inconnu_motive. |
| `motif_inconnu_motive` | string ou null | oui | Motif ferme pris dans motifs_inconnu_motive ci-dessous. Non-null si et seulement si genre vaut inconnu_motive ; null sinon. Tout motif hors de cette liste est rejete par construction (enum ferme). |
| `sources_precises` | array | oui | Au moins une source precise par annotation. Chaque entree nomme : (1) la source (titre, auteur/editeur ou base, revision ou date), (2) la localisation precise consulte (page, section, ligne du catalogue, horodatage, pass |
| `methode` | string | oui | Methode d'annotation. regle_automatique : regle deterministe nommee dans sources_precises ou l'annotateur. assistant_llm_relu_humain : brouillon LLM obligatoirement relu et valide par un humain nommé dans annotateur. ann |
| `annotateur` | string | oui | Identifiant stable de l'annotateur : personne humaine nommee, ou systeme/regle avec version (ex. 'regle_auto genre v1.0.0'). Pour assistant_llm_relu_humain, c'est l'humain relecteur qui signe, pas le modele. |
| `date_annotation` | string | oui | Date ISO YYYY-MM-DD de l'annotation. |
| `confiance` | number | oui | Confiance de l'annotateur dans cette etiquette, entre 0 et 1. Une valeur de 1 est interdite sans verification_independante documentee (voir regle de coherence C5). |
| `verification_independante` | boolean | oui | false par defaut, toujours. true seulement si une source independante distincte des sources de l'annotation est citee precisement dans sources_precises ET qu'un controle humain publie (chantier 57) confirme l'etiquette.  |
| `desaccords_conserves` | array | oui | Desaccords constates, jamais ecrases : tags sources contradictoires (ex. 'pop, rock'), annotations concurrentes, relectures divergentes. Tableau vide uniquement pour 'aucun desaccord observe', decision explicite de l'ann |

**Champs requis (liste fermée, `additionalProperties: false`) :** `identite_chanson`, `genre`, `sous_genre`, `motif_inconnu_motive`, `sources_precises`, `methode`, `annotateur`, `date_annotation`, `confiance`, `verification_independante`, `desaccords_conserves`.

**Règles de cohérence :**
- C1 : genre == 'inconnu_motive' ssi sous_genre == null ssi motif_inconnu_motive != null. Toute autre combinaison est rejetee.
- C2 : si genre != 'inconnu_motive', sous_genre doit figurer dans familles[genre].valeurs_admises_sous_genres et motif_inconnu_motive doit valoir null.
- C3 : sources_precises compte au moins un element, et chaque element nomme une source et une localisation precises (pas de mention generique).
- C4 : methode == 'assistant_llm_relu_humain' exige que annotateur designe l'humain relecteur (un modele seul ne peut pas signer).
- C5 : confiance == 1 ou verification_independante == true exigent une verification independante documentee (source independante precise + controle humain publie) ; sinon confiance < 1 et verification_independante == false.
- C6 : additionnalProperties ferme et champs_requis complets : aucun champ facultatif silencieux, aucun champ hors schema.

Méthodes admises fermées : `regle_automatique`, `assistant_llm_relu_humain`, `annotation_humaine`. Une annotation `assistant_llm_relu_humain` n'existe que relu par l'humain nommé dans `annotateur`.

## Motifs fermés d'`inconnu_motive`

Liste fermée et exhaustive. Tout motif hors de cette liste est **interdit par construction du schéma** (`enum` fermé sur `motif_inconnu_motive`) : un annotateur qui ne trouve aucun motif de la liste ne peut pas écrire d'étiquette, il doit résoudre le cas ou retenir le motif le plus proche en le nommant dans `desaccords_conserves`.

### `sources_contradictoires_sans_departage_humain` — Sources contradictoires sans départage humain

Deux sources precises se contredisent (ex. tag catalogue 'pop, rock', ou base A contre base B) et aucun humain ne les a departagees au moment de l'annotation. Les deux valeurs restent conservees dans desaccords_conserves.

### `catalogue_muet_criteres_non_observables` — Catalogue muet et critères non observables

Le catalogue commite ne donne aucun tag utile (genre source 'inconnu', cas de 633 lignes du lot 1) et les criteres musicaux de cette taxonomie ne peuvent pas etre observes sur le materiau disponible (MIDI seul, sans ecoute ni projection).

### `sources_imprecises_sans_criteres_observables` — Sources imprécises sans critères observables

La seule source disponible est une mention vague (tag unique 'pop'/'rb'/'rap' du catalogue sans detail, ou mention generale) et aucun critere observable ne permet de trancher le sous-genre ni de confirmer la famille.

### `materiau_insuffisant_ou_inaccessible` — Matériau insuffisant ou inaccessible

Le materiau necessaire aux criteres est absent, corrompu ou inaccessible : candidat en echec du manifeste (22 fichiers invalides), quarantaine de paire contradictoire, ou chanson non materialisee dans le lot prive.

### `cas_limite_non_tranche_par_les_regles_v1` — Cas limite non tranché par les règles v1

Les criteres observables placent la chanson a egalite entre deux familles/sous-genres et aucune regle publie (R1-R8 ou cas limite nomme) ne la tranche en version 1.0.0. Le candidat et le nom du cas limite sont conserves dans desaccords_conserves.

### `famille_hors_taxonomie_v1` — Famille hors taxonomie v1

Les criteres observables sont clairs mais ne correspondent a aucune famille publiee en v1.0.0 (ex. musique de film instrumentale pure). L'annotation reste inconnu_motive jusqu'a une version ulterieure de la taxonomie qui cree la famille ; le besoin est consigne, jamais force dans une mauvaise famille.

### `desaccord_annotateurs_non_resolu` — Désaccord d'annotateurs non résolu

Apres relecture independante, deux annotateurs maintiennent des valeurs differentes sans source qui departage. Les deux annotations et leurs sources sont conservees ; la valeur publiee est inconnu_motive avec ce motif, pas un vote silencieux.

## Correspondance avec le tag « Genre source »

Le tag 'Genre source' de CATALOGUE.md est une piste d'annotation, jamais une annotation. Cette correspondance indique seulement la famille candidate a examiner en premier.

- `pop` → famille pop (sous-genre a determiner par criteres)
- `rock` → famille rock (sous-genre a determiner)
- `country` → famille country (sous-genre a determiner)
- `rb` → famille rb_soul (sous-genre a determiner)
- `rap` → famille rap_hiphop (sous-genre a determiner)
- `pop, rock` → desaccord source conserve tel quel ; trancher par R2 ou motif sources_contradictoires_sans_departage_humain
- `pop, rb` → desaccord source conserve tel quel ; trancher par R5 ou motif correspondant
- `inconnu` → aucune piste : partir des criteres observables ou motif catalogue_muet_criteres_non_observables

## Versionnage et maintenance

Tout ajout de famille, sous-genre ou motif incremente la version (semver). Un identifiant publie n'est jamais reutilise pour un autre sens ni supprime silencieusement ; les retraits passent par un champ de deprecated explicite dans la version suivante. Les exemples-types ne sont jamais promus annotations sans passer par le schema_annotation.

- **v1.0.0** (2026-12-22) : Publication initiale chantier 57 (tache r57-taxonomie-publiee) : 13 familles, 69 sous-genres, schema d'annotation ferme, 7 motifs fermes d'inconnu_motive, regles R1-R8.

---
*Fichiers publiés : `corpus/pop/genre-taxonomie.json` (version `1.0.0`) et le présent `corpus/pop/genre-taxonomie.md`. Prochaine étape du chantier 57 : extraction des sources d'étiquetage par chanson, annotations selon le schéma d'annotation fermé, couverture fermée des 1 331 identités, puis échantillon de contrôle relu humainement publié.*

