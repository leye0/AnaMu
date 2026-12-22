↕ ↑ ↓ ⇅

On va changer d'approche pour le projet en cours. Le projet a eu une soixantaine de chantiers mais n'avance pas à mon goût. On va procéder ainsi: 

Chantier 101: on obtient les genres et les sous-genres des chansons pops midi en utilisant musicbrainz ou autre pour trouver les genres et sous-genres. 

Chantier 102: gros chantier, en gros on travaille à faire correspondre l'entièreté des concepts qu'on possède dans notre corpus à ce qu'on détecte dans les chansons. Le but est de développer une analyse humaine de la musique.

En résumé:

[Corpus de connaissances universitaires sur la musique]

[Comment chaque connaissance se traduit en élément détectable concret dans la musique]

[Comment ces traits ou groupes de traits sont décrits en langage humain]

[Corpus de midi]

On veut éviter de hardcoder des modules, et plutôt développer un langage qui va faire le pont entre connaissances académiques -> éléments détectables -> description humaine de ces traits.

Les éléments de bases (notes, instruments, vélocités, durée, etc) ainsi que certaines propriétés plus meta (tempo, genre, sous-genre, etc) sont les constituants de base.

Pour le langage humain d'analyse, voir le corpus d'analyse LLM de référence dans corpus/pop/llm-analysis. C'est CE genre de langage qu'on doit être capable d'utiliser.