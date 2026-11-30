# Comparaison LTE / 5G NR (ulrich)

## S2 — charge montante des grues

Grues supportées par cellule (pertes ≤ 1 % pour chaque grue, ≥ 90 % des graines) :

| Débit par grue | LTE (FDD 10 MHz) | NR (TDD 10 MHz) |
|---|---|---|
| 4 Mbit/s | 5 | 3 |
| 8 Mbit/s | 3 | 3 |
| 15 Mbit/s | 1 | 1 |

## S1 — latence des commandes de grue (descendant)

| Configuration | Techno | Délai moyen (ms) | p99 (ms) | Pertes (%) |
|---|---|---|---|---|
| avec_conteneurs | LTE | 4.01 ± 0.11 | 4.01 | 0.00 |
| avec_conteneurs | NR | 5.20 ± 0.03 | 6.25 | 0.00 |
| sans_conteneurs | LTE | 4.01 ± 0.11 | 4.01 | 0.00 |
| sans_conteneurs | NR | 5.19 ± 0.00 | 6.00 | 0.00 |

## S3 — ordonnanceurs (descendant, 20 UE x 30 Mbit/s)

| Ordonnanceur | Techno | Débit total (Mbit/s) | Bord de cellule (kbit/s) |
|---|---|---|---|
| RR | LTE | 26.4 ± 0.8 | 398 |
| RR | NR | 1.5 ± 0.9 | 0 |
| PF | LTE | 31.8 ± 0.7 | 887 |
| PF | NR | 1.1 ± 0.2 | 34 |
| MT | LTE | 31.6 ± 0.4 | 18 |
| MT | NR | 4.0 ± 0.0 | 0 |

> Attention : NR est ici TDD (motif configurable), LTE bande 7 est FDD. Une part du montant plus faible en NR explique à elle seule une partie de l'écart.
