# Version 5G NR du mini-projet B8 (5G-LENA)

Réécriture en NR des scénarios LTE **S1, S2 et S3**, avec les mêmes terminaux, le même trafic
et le même format de CSV, pour comparer LTE et NR.

| Fichier | Rôle |
|---|---|
| `nr-port-common.h` | terminal (blocs de conteneurs, mâts), EPC 5G, trafic, export CSV |
| `s1_validation_nr.cc` | S1 : effet des piles de conteneurs, latence des commandes |
| `s2_charge_grues_nr.cc` | S2 : charge montante, nombre de grues par cellule |
| `s3_ordonnanceurs_nr.cc` | S3 : RR / PF / MT (→ `NrMacSchedulerTdmaRR/PF/MR`) |
| `../scripts/run_all_nr.py` | campagne NR (10 graines, en parallèle) → `results_nr/` |
| `../scripts/compare_lte_nr.py` | comparaison LTE/NR → `results/comparaison_lte_nr.md` + figures |

**Non portés** : S0 (cartes de couverture), S4 (handover X2 → Xn), S5 (bearers QoS) et S6
(dimensionnement). S4 et S5 dépendent des API de handover et de QoS de 5G-LENA, qui diffèrent
davantage de LTE ; à faire après validation de S1-S3.

## État (vérifié par un build Docker et des essais courts, 1 graine)

* **Compile et s'exécute** : S1, S2 et S3 avec ns-3.42 + 5G-LENA v3.3.1 (image Docker `b8-nr`).
* **S2** : 5 grues à 4 Mbit/s et 3 grues à 8 Mbit/s sans perte avec un motif TDD très « montant »
  (`DL|UL|UL|UL|UL|UL|UL|UL|UL|UL|`, 90 % de montant), soit les mêmes capacités que le LTE (5 et 3).
  Avec le motif par défaut (60 % de montant) : 1 grue à 4 Mbit/s et aucune à 8 Mbit/s. **Le motif
  TDD est donc le paramètre déterminant de la comparaison LTE/NR** (LTE bande 7 = FDD).
* **S1** : l'effet des piles de conteneurs apparaît (grue du parc : 55 % de pertes avec conteneurs,
  0 % sans).
* **S3** (20 UE, 30 Mbit/s chacun, descendant) : PF sert les 20 UE (bord de cellule ≈ 800 kbit/s),
  MT maximise le débit total mais laisse des UE à 0, RR est intermédiaire : même classement qu'en LTE.
* Non fait : campagne complète à 10 graines, S0, S4, S5, S6, et comparaison chiffrée finale.

### Problèmes rencontrés dans 5G-LENA 3.3 et correctifs (à citer dans le rapport)

1. **RLC par défaut = mode « saturation » de test** → réglé en UM / 256 ko comme en LTE.
2. **Blocage du MCS montant initial** : avec un MCS de départ de 0, un symbole ne transporte que
   8 octets ; l'ordonnanceur refuse tout DCI sous 12 octets, donc aucune donnée n'est émise, aucun
   SINR n'est mesuré et le MCS reste à 0. Dès ~7 UE (symboles répartis un par un) la cellule
   s'effondre (0 paquet reçu). Correctif : `StartingMcsUl` = 10 (idem `StartingMcsDl`, pour S3).
   Variables d'environnement `NR_START_MCS_UL` / `NR_START_MCS_DL` pour changer la valeur.
3. **Accès aléatoire simultané** : deux UE qui font leur RACH au même instant se perturbent et le
   RRC s'arrête (« unexpected event in state IDLE_WAIT_SIB2 / IDLE_CONNECTING »). Correctif :
   attachement échelonné, 1 UE tous les 200 ms (`NR_ATTACH_MS`), avec numérologie imposée à la
   création des UE (sinon `NS_ASSERT` dans `NrPhy::SlotAllocInfoExists`).
4. Une assertion `m_srList.size() >= params.m_srList.size()` se déclenche dans un build avec
   assertions ; elle est ignorée dans le build optimisé (faux positif probable : doublons de SR).

## Compilation avec Docker (recommandé)

ns-3.42 est compatible avec 5G-LENA v3.1, v3.2 et v3.3 ; le `Dockerfile` utilise **v3.3.1**.
Depuis la racine du projet (PowerShell) :

```powershell
docker build -f nr/Dockerfile -t b8-nr .
docker run --rm -it -v "${PWD}/results_nr:/work/results_nr" -v "${PWD}/results:/work/results" b8-nr
```

Dans le conteneur : `python3 scripts/run_all_nr.py --seeds 1` (test rapide), puis
`python3 scripts/compare_lte_nr.py`. La première construction est longue (20 à 40 min) ;
modifier un `nr/*.cc` ne relance ensuite que la dernière couche.

## Compilation à la main (Linux ou WSL Ubuntu)

```bash
cd ns3/ns-3.42
git clone https://gitlab.com/cttc-lena/nr.git contrib/nr      # puis git checkout <étiquette compatible>
cp ../../nr/*.cc ../../nr/*.h scratch/
./ns3 configure --enable-examples --build-profile=optimized -- -DNS3_NR=ON   # [VERIF] selon version
./ns3 build
```

Une exécution :

```bash
./ns3 run "s2_charge_grues_nr --nCranes=6 --rateMbps=8 --run=1 --outDir=../../results_nr"
```

Campagne puis comparaison :

```bash
python3 scripts/run_all_nr.py
python3 scripts/compare_lte_nr.py
```

## Différences LTE ↔ NR à expliquer dans le rapport

* **Duplex.** LTE bande 7 = FDD (10 MHz montant *et* 10 MHz descendant). NR 2,6 GHz ici = TDD :
  le montant n'a droit qu'à une part du temps, fixée par `--tdd`. Le motif par défaut
  `DL|DL|DL|F|UL|UL|UL|UL|UL|UL|` donne ≈ 60 % de montant. C'est la première cause d'écart sur S2 ;
  testez plusieurs motifs, par exemple `DL|F|UL|UL|UL|UL|UL|UL|UL|UL|`.
* **Numérologie.** 30 kHz (µ = 1) par défaut : slots de 0,5 ms au lieu des sous-trames de 1 ms de
  LTE, d'où une latence radio plus faible (option `--numerology`).
* **Antennes.** gNodeB 2×2 (réseau d'antennes), LTE : une antenne ; l'écart de gain vient aussi de là.
* **Ordonnanceurs.** NR propose TDMA et OFDMA ; MT de LTE devient MR (« max rate »).
* **Ce qui ne change pas** : 10 MHz, 2,6 GHz, puissances 43 / 23 dBm, UMa 3GPP, géométrie,
  trafic, durée 30 s, graines (`RngSeed = 2026`, `RngRun = 1..10`).
