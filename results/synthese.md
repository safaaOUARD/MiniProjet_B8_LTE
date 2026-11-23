# Synthèse des résultats de simulation — Mini-projet B8

Moyennes sur 10 graines (IC 95 % dans les CSV de results/synthese/).

## S0 — Couverture (grille 5 m, RSRP médian sans ombrage)

| configuration    |   LOS_zone_% |   LOS_parc_% |   RSRP>-100_zone_% |   RSRP>-100_parc_% |   RSRP_median_parc_dBm |   SINR>0dB_zone_% |
|:-----------------|-------------:|-------------:|-------------------:|-------------------:|-----------------------:|------------------:|
| mixte_enb2_cont1 |         47.6 |         18.8 |               64.6 |               45.1 |                 -101.8 |              98.4 |
| mixte_enb3_cont1 |         51.8 |         25.2 |               74.5 |               60.5 |                  -96.8 |              96.1 |
| quai_enb1_cont0  |        100   |        100   |              100   |              100   |                  -78   |             100   |
| quai_enb1_cont1  |         37.8 |          3.6 |               46   |               16.4 |                 -109.3 |             100   |
| quai_enb2_cont1  |         40.2 |          7.3 |               55.4 |               30.8 |                 -105.1 |              99.5 |
| quai_enb3_cont0  |        100   |        100   |              100   |              100   |                  -74.2 |              93.1 |
| quai_enb3_cont1  |         42.6 |         11.1 |               65.1 |               46   |                 -101   |              94.9 |

## S1 — Validation et effet des piles (moyenne sur graines)

| config          | terminal       |   dist_enb_m |   dl_rsrp_dbm |   dl_sinr_db |   ul_sinr_db |
|:----------------|:---------------|-------------:|--------------:|-------------:|-------------:|
| sans_conteneurs | grue_quai_STS  |        64.03 |        -61.82 |        61.42 |        38.61 |
| sans_conteneurs | grue_parc_RTG  |       276.13 |        -73.55 |        49.69 |        33.79 |
| sans_conteneurs | camera_quai    |       202.24 |        -72.41 |        50.83 |        36.08 |
| sans_conteneurs | camera_parc    |       475.66 |        -78.58 |        44.66 |        29.44 |
| sans_conteneurs | capteur_reefer |       235.05 |        -74.43 |        48.8  |        35.93 |
| avec_conteneurs | grue_quai_STS  |        64.03 |        -61.82 |        61.42 |        38.61 |
| avec_conteneurs | grue_parc_RTG  |       276.13 |        -93.78 |        29.46 |        13.83 |
| avec_conteneurs | camera_quai    |       202.24 |        -72.41 |        50.83 |        36.08 |
| avec_conteneurs | camera_parc    |       475.66 |       -106.36 |        16.88 |         1.85 |
| avec_conteneurs | capteur_reefer |       235.05 |       -100.39 |        22.85 |        11.45 |

## S2 — Grues supportées par cellule (10 MHz, critère : pertes ≤ 1 % pour chaque grue)

|   debit_par_grue_Mbps |   grues_supportees_par_cellule |   debit_montant_max_cellule_Mbps |
|----------------------:|-------------------------------:|---------------------------------:|
|                     4 |                              5 |                             31.1 |
|                     8 |                              3 |                             34.4 |
|                    15 |                              1 |                             34.4 |

## S3 — Ordonnanceurs (DL full buffer, fading EPA 3 km/h)

| sched   |   total |   total_ic95 |    edge |   edge_ic95 |   jain |   jain_ic95 |
|:--------|--------:|-------------:|--------:|------------:|-------:|------------:|
| RR      |  26.419 |        0.797 | 398.49  |      79.876 |  0.85  |       0.024 |
| PF      |  31.847 |        0.669 | 886.663 |     114.232 |  0.937 |       0.016 |
| MT      |  31.565 |        0.406 |  77.865 |     113.454 |  0.055 |       0.001 |

## S4 — Handover (moyennes par engin et par trajet)

|                           |   ho |   pingpong |   ho_fail |   mission_delay |   mission_p99 |   mission_loss |   telem_loss |
|:--------------------------|-----:|-----------:|----------:|----------------:|--------------:|---------------:|-------------:|
| ('parc', 5, 'A2A4')       | 1.37 |       0.07 |      0.03 |           27.7  |        167.89 |          32.17 |        84.24 |
| ('parc', 5, 'A3_faible')  | 2.1  |       0.13 |      0.07 |           31.6  |        177.6  |          37.98 |        85.47 |
| ('parc', 5, 'A3_fort')    | 0.67 |       0    |      0.13 |           31.37 |        181.42 |          32.69 |        85.92 |
| ('parc', 5, 'A3_moyen')   | 1.17 |       0    |      0.07 |           31.82 |        169.95 |          37.36 |        82.81 |
| ('parc', 15, 'A2A4')      | 1.2  |       0.03 |      0    |           33.97 |        183.3  |          35.73 |        87.92 |
| ('parc', 15, 'A3_faible') | 1.4  |       0.13 |      0    |           28.59 |        169.12 |          30.71 |        84.74 |
| ('parc', 15, 'A3_fort')   | 0.33 |       0    |      0    |           38.56 |        187.27 |          40.11 |        88.96 |
| ('parc', 15, 'A3_moyen')  | 0.77 |       0    |      0    |           39.03 |        191.89 |          39.04 |        85.12 |
| ('parc', 30, 'A2A4')      | 1.47 |       0.17 |      0    |           33.92 |        175.52 |          36.07 |        85.3  |
| ('parc', 30, 'A3_faible') | 0.93 |       0.1  |      0    |           33.95 |        175.55 |          43.16 |        85.68 |
| ('parc', 30, 'A3_fort')   | 0.33 |       0    |      0    |           33.42 |        186.32 |          33.04 |        81.45 |
| ('parc', 30, 'A3_moyen')  | 0.87 |       0.03 |      0    |           28.96 |        183.65 |          26.88 |        80.1  |
| ('quai', 5, 'A2A4')       | 4.53 |       0.33 |      0    |            9.47 |         86.27 |           1.14 |         3.2  |
| ('quai', 5, 'A3_faible')  | 4.8  |       0.07 |      0    |            8.8  |         87.27 |           0.7  |         2.22 |
| ('quai', 5, 'A3_fort')    | 0.87 |       0    |      0    |           13.35 |        147.74 |           2.48 |         2.84 |
| ('quai', 5, 'A3_moyen')   | 1.8  |       0    |      0    |            9.65 |         90.34 |           0.87 |         1.32 |
| ('quai', 15, 'A2A4')      | 3.63 |       0.63 |      0    |            9.08 |         77.07 |           0.76 |         1.32 |
| ('quai', 15, 'A3_faible') | 2.73 |       0.2  |      0    |            8.43 |         73    |           0.63 |         1.76 |
| ('quai', 15, 'A3_fort')   | 1.07 |       0    |      0    |           13.56 |        155.94 |           3.4  |         2.72 |
| ('quai', 15, 'A3_moyen')  | 1.23 |       0    |      0    |           10.41 |        118    |           1.23 |         1.19 |
| ('quai', 30, 'A2A4')      | 2.67 |       0.53 |      0    |            9.32 |         97.5  |           1.2  |         0.61 |
| ('quai', 30, 'A3_faible') | 2.07 |       0.13 |      0    |            9.26 |         81.44 |           0.98 |         0.66 |
| ('quai', 30, 'A3_fort')   | 0.5  |       0    |      0    |           16.02 |        162.14 |           4.94 |         1.54 |
| ('quai', 30, 'A3_moyen')  | 0.9  |       0    |      0    |            9.46 |        102.48 |           1.22 |         0.82 |

## S5 — QoS et bearers dédiés

| config       | flux                       |   delai_ms |   gigue_ms |   %>20ms |   pertes_% |
|:-------------|:---------------------------|-----------:|-----------:|---------:|-----------:|
| sans_bearers | Commandes grues (DL)       |     353.23 |       2.74 |    99.82 |       1.48 |
| sans_bearers | Retour d'état grues (UL)   |     450.59 |       1.13 |    99.76 |       5.84 |
| sans_bearers | Voix PTT (DL)              |     317.85 |       2.78 |    99.53 |       0.15 |
| sans_bearers | Voix PTT (UL)              |      56.74 |       0.69 |     9.97 |       0.04 |
| sans_bearers | Vidéo grues + caméras (UL) |     301.57 |       0.78 |    66.5  |      17.89 |
| sans_bearers | Données IHM grues (DL)     |     352.19 |       2.81 |    99.85 |      28.74 |
| bearers_PF   | Commandes grues (DL)       |       6.59 |       2.67 |     0.02 |       0    |
| bearers_PF   | Retour d'état grues (UL)   |       5.69 |       0    |     0    |       0    |
| bearers_PF   | Voix PTT (DL)              |       6.54 |       2.67 |     0    |       0    |
| bearers_PF   | Voix PTT (UL)              |       5.69 |       0    |     0    |       0    |
| bearers_PF   | Vidéo grues + caméras (UL) |     317.18 |       0.84 |    66.51 |      18.51 |
| bearers_PF   | Données IHM grues (DL)     |     502.95 |       3.34 |    99.89 |      48.94 |
| bearers_PSS  | Commandes grues (DL)       |       6.42 |       2.67 |     0.04 |       0    |
| bearers_PSS  | Retour d'état grues (UL)   |       5.69 |       0    |     0    |       0    |
| bearers_PSS  | Voix PTT (DL)              |       6.49 |       2.67 |     0.01 |       0    |
| bearers_PSS  | Voix PTT (UL)              |       5.69 |       0    |     0    |       0    |
| bearers_PSS  | Vidéo grues + caméras (UL) |     317.18 |       0.84 |    66.51 |      18.51 |
| bearers_PSS  | Données IHM grues (DL)     |     502.95 |       3.34 |    99.89 |      48.94 |
| bearers_CQA  | Commandes grues (DL)       |       4.01 |       0    |     0    |       0    |
| bearers_CQA  | Retour d'état grues (UL)   |       5.69 |       0    |     0    |       0    |
| bearers_CQA  | Voix PTT (DL)              |       3.99 |       0    |     0    |       0    |
| bearers_CQA  | Voix PTT (UL)              |       5.69 |       0    |     0    |       0    |
| bearers_CQA  | Vidéo grues + caméras (UL) |     317.18 |       0.84 |    66.51 |      18.51 |
| bearers_CQA  | Données IHM grues (DL)     |     367.68 |       2.78 |    99.74 |      30.98 |

## S6 — Dimensionnement (offert 50.6 Mbit/s montant)

| placement       |   bande_MHz |   debit_ecoule_Mbps |   ic95 |   flux_satisfaits_% |   grues_ok_% |   cameras_ok_% |   iot_ok_% |
|:----------------|------------:|--------------------:|-------:|--------------------:|-------------:|---------------:|-----------:|
| 1 eNB quai      |           5 |                 9.1 |    0.5 |                49.1 |          0   |            0   |         72 |
| 1 eNB quai      |          10 |                15.6 |    1   |                43.2 |          0   |            0   |         57 |
| 1 eNB quai      |          20 |                28.7 |    0.9 |                53.8 |          0   |           46.7 |         59 |
| 2 eNB quai      |           5 |                11.9 |    0.7 |                23.5 |          0   |            0   |         36 |
| 2 eNB quai      |          10 |                21   |    2.1 |                29.7 |          0   |            8.3 |         42 |
| 2 eNB quai      |          20 |                30.6 |    3.1 |                41.5 |         31.2 |           40   |         37 |
| 3 eNB quai      |           5 |                13.6 |    1.1 |                27.6 |          0   |            1.7 |         30 |
| 3 eNB quai      |          10 |                26.8 |    2.4 |                42.6 |         31.2 |           20   |         40 |
| 3 eNB quai      |          20 |                34.3 |    1.8 |                51.8 |         57.5 |           35   |         38 |
| 1 quai + 1 parc |           5 |                10.6 |    1.3 |                27.4 |          0   |            0   |         29 |
| 1 quai + 1 parc |          10 |                22.6 |    2   |                30.3 |          0   |            8.3 |         31 |
| 1 quai + 1 parc |          20 |                33.6 |    2.6 |                54.4 |         36.2 |           43.3 |         40 |
| 2 quai + 1 parc |           5 |                14.6 |    1.9 |                30.9 |          0   |            0   |         38 |
| 2 quai + 1 parc |          10 |                27.9 |    3.1 |                34.7 |         10   |           11.7 |         43 |
| 2 quai + 1 parc |          20 |                35.6 |    1.7 |                51.5 |         52.5 |           33.3 |         46 |
