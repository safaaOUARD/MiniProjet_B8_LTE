# Mini-projet B8 — Simulation d'un réseau LTE privé pour un terminal de Tanger Med

Module *Systèmes mobiles avancés 4G/5G* — BOUHADRI Ikram, OUARD Safaa, IRAOUI Ibtissam.

Simulation du chapitre 7 : ns-3.42 + module LTE/EPC (LENA), analyse en Python.

## Organisation

```
MiniProjet_B8_LTE/
├── ns3/ns-3.42/                 ns-3 compilé (modules lte, buildings, flow-monitor…)
│   └── scratch/                 ← CODE DE SIMULATION (annexe du rapport)
│       ├── port-common.h        bibliothèque commune : terminal, EPC, trafic, mesures
│       ├── s0_couverture.cc     cartes de couverture RSRP/SINR
│       ├── s1_validation.cc     scénario 1 : validation, effet des piles
│       ├── s2_charge_grues.cc   scénario 2 : charge montante des grues
│       ├── s3_ordonnanceurs.cc  scénario 3 : RR / PF / MT
│       ├── s4_handover.cc       scénario 4 : mobilité des AGV et handover X2
│       ├── s5_qos_bearers.cc    scénario 5 : QoS et bearers dédiés
│       └── s6_dimensionnement.cc scénario bonus : bande et nombre de cellules
├── scripts/
│   ├── run_all.py               lance toute la campagne (10 graines, en parallèle)
│   └── analyse.py               IC 95 %, figures et tableaux de synthèse
├── results/                     CSV bruts (un fichier par exécution) + synthese/ + synthese.md
└── figures/                     figures PNG du chapitre 7
```

## Reproduire

```bash
cd ns3/ns-3.42 && ./ns3 build && cd ../..
python3 scripts/run_all.py          # ~25 min sur 10 cœurs ; reprend là où il s'est arrêté
python3 scripts/analyse.py
```

Une exécution isolée : `cd ns3/ns-3.42 && ./ns3 run "s2_charge_grues --nCranes=6 --rateMbps=8 --run=1"`.
Graines fixées (`RngSeed = 2026`, `RngRun = 1..10`) : résultats reproductibles à l'identique.

## Paramètres de référence (§7.2)

| Paramètre | Valeur |
|---|---|
| Zone | portion de terminal 1 km × 0,5 km, quai le long de y = 0 (hypothèse) |
| Piles de conteneurs | 2 rangées × 19 blocs de 30 × 160 m, hauteur 13 m (5 EVP), allées de 20 m |
| eNodeB | 1 à 3, mâts de 25 m le long du quai (y = 70 m), X2 ; variante « mixte » avec un site dans le parc |
| Bande | 10 MHz (50 RB) FDD, bande 7 (2,6 GHz) ; 5 et 20 MHz au scénario bonus |
| Puissances | eNodeB 43 dBm, UE 23 dBm ; contrôle de puissance montant LENA (P0 = −80 dBm, α = 1) |
| Propagation | 3GPP TR 38.901 UMa + `BuildingsChannelConditionModel` (LOS/NLOS géométrique par les piles), ombrage log-normal |
| Fading rapide | trace EPA 3 km/h au scénario 3 (sinon désactivé) |
| Ordonnanceur | Proportional Fair ; RR / MT au scénario 3 ; PSS / CQA au scénario 5 |
| Cœur | EPC sur site (MME, SGW/PGW, HSS), serveur applicatif relié en SGi (0,5 ms) |
| RLC | UM, tampon 256 ko |
| Durée / graines | 30 s (S4 : durée d'un trajet de 300 m) ; 10 graines, moyenne ± IC 95 % (Student) |

## Choix de modélisation à justifier dans le rapport

1. **Propagation.** Le modèle `HybridBuildingsPropagationLossModel` de ns-3 choisit LOS/NLOS
   entre deux nœuds extérieurs **selon la seule distance** : les piles de conteneurs n'auraient
   eu aucun effet. On utilise donc le modèle 3GPP UMa, avec un test géométrique de la ligne de
   vue à travers les blocs (`BuildingsChannelConditionModel`).
2. **Sens descendant au scénario 3.** Dans ns-3, les ordonnanceurs RR/PF/MT ne diffèrent
   qu'en descendant ; la partie montante est la même pour tous.
3. **Fading au scénario 3.** Sans évanouissements rapides, PF se comporte exactement comme RR
   (aucune diversité multi-utilisateurs à exploiter).
4. **QoS au scénario 5.** Chaque grue porte sur le même terminal la vidéo et les commandes :
   le bearer dédié sépare les files RLC, et c'est ce qui protège les commandes.
5. **Contrôle de puissance.** Une étude de sensibilité (P0 = −80 à −106 dBm, α = 0,8 ou 1) a
   montré que la valeur par défaut de LENA donne les meilleurs débits montants ici.

## Démonstration NetAnim (soutenance)

```bash
cd ns3/ns-3.42 && ./ns3 run s7_netanim_demo     # produit netanim/port_tanger_med.xml (~25 s)
../../netanim/lancer_netanim.sh                  # ouvre NetAnim
```

Dans NetAnim : bouton « ouvrir » (icône dossier) → `netanim/port_tanger_med.xml` → Play.
Couleurs : eNodeB rouge, EPC et centre de contrôle gris, grues bleu, caméras violet, IoT jaune,
PTT vert ; les AGV changent de couleur à chaque handover (orange = cellule 1, turquoise = 2,
rose = 3). Les paquets ne sont dessinés que sur les liens filaires (S1-U, X2, SGi).

## Tableau de bord Streamlit

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run dashboard/app.py
```

S'ouvre dans le navigateur (http://localhost:8501). Le menu de gauche donne accès à : Accueil (topologie),
S0 à S6 (graphiques interactifs, tableaux, analyse rédigée, figure PNG du rapport), **Animation du réseau**
(AGV colorés par cellule, handovers, RSRP et délai paquet), **Simulateur en direct** (lance une vraie
simulation ns-3 avec les paramètres choisis) et Synthèse et limites.
# MiniProjet_B8_LTE
