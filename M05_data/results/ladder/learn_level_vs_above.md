# Learn at level, use from above? (11.12, offline, no flight)

Clothes template learned at LEVEL from 5 views of the user (flight 135835, turban-confirmed).

| where scored | frames (user / stranger boxes) | median score user | median score strangers | AUC user vs strangers |
|---|---|---|---|---|
| LEVEL (135835, baseline) | 87 / 102 | 0.81 | 0.29 | **0.99** |
| FROM ABOVE, template learned at LEVEL (123521 + 125027) | 80 / 77 | 0.21 | 0.37 | **0.10** |
| FROM ABOVE, template learned FROM ABOVE (10 views, alone at the start) | 58 / 57 | 0.57 | 0.40 | **0.99** |

AUC 1.0 = the user always scores higher than any stranger; 0.5 = no better than a coin flip.
User = the turban pick, strangers = other boxes in the same frame (so frames need 2+ people and a turban pick).
