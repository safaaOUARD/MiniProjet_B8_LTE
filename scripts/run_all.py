#!/usr/bin/env python3
"""
Mini-projet B8 — Lanceur de la campagne de simulation ns-3 (scénarios 0 à 6).

Chaque configuration est exécutée avec 10 graines (RngRun = 1..10), en parallèle sur les
cœurs du processeur. Une exécution déjà faite (CSV présent) est sautée : le script peut
être relancé après une interruption.

Usage :
    python3 scripts/run_all.py              # tous les scénarios
    python3 scripts/run_all.py s2 s4        # seulement certains scénarios
    python3 scripts/run_all.py --seeds 3    # moins de graines (test rapide)
"""
import argparse
import itertools
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS3 = ROOT / "ns3" / "ns-3.42"
BIN = NS3 / "build" / "scratch"
OUT = ROOT / "results"


def binary(name):
    return str(BIN / f"ns3.42-{name}-optimized")


def jobs(seeds):
    """Liste de (scénario, programme, arguments, fichier attendu)."""
    J = []
    R = range(1, seeds + 1)
    # S0 — cartes de couverture (déterministes, une seule exécution)
    for layout, n, c in [("quai", 1, 0), ("quai", 1, 1), ("quai", 2, 1), ("quai", 3, 0),
                         ("quai", 3, 1), ("mixte", 2, 1), ("mixte", 3, 1)]:
        J.append(("s0", "s0_couverture", [f"--layout={layout}", f"--nEnb={n}", f"--containers={c}"],
                  OUT / "s0" / f"couverture_{layout}_enb{n}_cont{c}.csv"))
    # S1 — validation, avec / sans conteneurs
    for c, r in itertools.product([1, 0], R):
        cfg = "avec_conteneurs" if c else "sans_conteneurs"
        J.append(("s1", "s1_validation", [f"--containers={c}", f"--run={r}"],
                  OUT / "s1" / f"{cfg}_run{r}_flows.csv"))
    # S2 — charge montante des grues
    for rate, n, r in itertools.product([4, 8, 15], range(1, 11), R):
        J.append(("s2", "s2_charge_grues", [f"--rateMbps={rate}", f"--nCranes={n}", f"--run={r}"],
                  OUT / "s2" / f"r{rate}_n{n}_run{r}_flows.csv"))
    # S3 — ordonnanceurs
    for s, r in itertools.product(["RR", "PF", "MT"], R):
        J.append(("s3", "s3_ordonnanceurs", [f"--sched={s}", f"--run={r}"],
                  OUT / "s3" / f"{s}_run{r}_flows.csv"))
    # S4 — handover (les plus longues d'abord : 5 km/h)
    for v, a, r in itertools.product([5, 15, 30], ["A3_faible", "A3_moyen", "A3_fort", "A2A4"], R):
        J.append(("s4", "s4_handover", [f"--algo={a}", f"--speed={v}", f"--run={r}"],
                  OUT / "s4" / f"{a}_v{v}_run{r}_flows.csv"))
    # S5 — QoS et bearers dédiés
    for c, r in itertools.product(["sans_bearers", "bearers_PF", "bearers_PSS", "bearers_CQA"], R):
        J.append(("s5", "s5_qos_bearers", [f"--cfg={c}", f"--run={r}"],
                  OUT / "s5" / f"{c}_run{r}_flows.csv"))
    # S6 — dimensionnement (bonus)
    configs = [("quai", n) for n in (1, 2, 3)] + [("mixte", n) for n in (2, 3)]
    for (layout, n), rb, r in itertools.product(configs, [25, 50, 100], R):
        J.append(("s6", "s6_dimensionnement",
                  [f"--layout={layout}", f"--nEnb={n}", f"--rb={rb}", f"--run={r}"],
                  OUT / "s6" / f"{layout}_rb{rb}_enb{n}_run{r}_flows.csv"))
    return J


def execute(job):
    scen, prog, args, expected = job
    if expected.exists():
        return job, 0, 0.0, "déjà fait"
    t = time.time()
    p = subprocess.run([binary(prog), *args, f"--outDir={OUT}"], cwd=NS3,
                       capture_output=True, text=True)
    ok = p.returncode == 0 and expected.exists()
    return job, (0 if ok else 1), time.time() - t, (p.stderr[-500:] if not ok else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="*", default=[])
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    J = [j for j in jobs(a.seeds) if not a.scenarios or j[0] in a.scenarios]
    print(f"{len(J)} exécutions, {a.jobs} en parallèle", flush=True)
    t0, done, fails = time.time(), 0, []
    with ThreadPoolExecutor(a.jobs) as ex:
        for fut in as_completed([ex.submit(execute, j) for j in J]):
            job, rc, dt, msg = fut.result()
            done += 1
            if rc:
                fails.append((job, msg))
                print(f"ÉCHEC {job[1]} {' '.join(job[2])}\n{msg}", flush=True)
            if done % 25 == 0 or done == len(J):
                print(f"[{done}/{len(J)}] {time.time() - t0:.0f} s écoulées", flush=True)
    print(f"Terminé : {len(J) - len(fails)} réussies, {len(fails)} échecs, "
          f"{(time.time() - t0) / 60:.1f} min")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
