# Dominante ou demi-cadence — MUTH-151

Exécution Python locale sur le MIDI original `docs/courses/mcgill/MUTH-151/dominante-ou-demi-cadence.mid`, 515 octets, 48 attaques, PPQ 480, empreinte Git recalculée `c30a11d2160a8393c2b3823a76a41abf38f87eef`. Lecture mido, appariement et tranches avec identifiants de notes, signature et fin de fichier; aucun marqueur interprété. Modules exécutés : `terminal_directions.py` `9efec7cc96634fe283ae35ac61c03f477e507558`, `voice_leading.py` `580ca1443f70dc4dfc92dd2bed265fedbd14338a`, `tonal_relations.py` `f99888075650a9aa9d9e760e38e0d439aebfa4eb`. Lecteur local reproduisant le contrat des tranches; pas de CLI intégrale.

Deux candidats de dominante terminale sont retrouvés, chacun après des appuis compatibles avec do majeur. Les touches finales sont exactement [43,55,59,74], aux ticks 6240–7200 et 15840–16800.

| Passage | Attaques extrêmes du suffixe monotone | Mouvements | Inactivité jusqu'à fin de mesure | Inactivité totale observée |
|---|---|---|---:|---:|
| A | 79,77,76,76,74 (sol5–fa5–mi5–mi5–ré5), tick initial 3840 | −2,−1,0,−2 ; conjoint | 480 | 2400 |
| B | 67,67,69,72,72,74 (sol4–sol4–la4–do5–do5–ré5), tick initial 12480 | 0,+2,+3,0,+2 ; saut de tierce conservé | 480 | 480 |

Le suffixe de B commence à la dernière attaque de sol de la mesure précédente, avant le début de m. 3 de la fiche : le sol est réattaqué, sans changement de direction. Le silence de fin de mesure est identique, mais A comporte en plus une mesure de séparation. La relation de contraste est produite une fois, avec les identifiants de notes et les appuis antérieurs. Elle ne certifie pas une demi-cadence, ne sépare pas les voix polyphoniques et ne prouve pas à elle seule l'identité de l'accompagnement. La différence de direction est un indice pour une interprétation à plusieurs échelles, pas un jugement de fonction. L'opération pourra comparer des réalisations compositionnelles aux mêmes appuis terminaux. Aucun test ni CI ni générateur de production modifié.
