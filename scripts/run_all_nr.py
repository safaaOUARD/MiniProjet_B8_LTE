#!/usr/bin/env python3
"""
Mini-projet B8 — Lanceur de la campagne NR (5G-LENA), pendant de run_all.py.

Les binaires NR (scratch/s1_validation_nr, ...) sont à compiler d'abord (voir nr/README_NR.md).
Les CSV sont écrits dans results_nr/, avec le même schéma que results/ (LTE).

Usage :
    python3 scripts/run_all_nr.py              # s1, s2, s3
    python3 scripts/run_all_nr.py s2 --seeds 3 # test rapide
    python3 scripts/run_all_nr.py --tdd "DL|F|UL|UL|UL|UL|UL|UL|UL|UL|"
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
OUT = ROOT / "results_nr"


def binary(name):
    return str(BIN / f"ns3.42-{name}-optimized")


def jobs(seeds, extra):
    J = []
    R = range(1, seeds + 1)
    for c, r in itertools.product([1, 0], R):
        cfg = "avec_conteneurs" if c else "sans_conteneurs"
        J.append(("s1", "s1_validation_nr", [f"--containers={c}", f"--run={r}", *extra],
                  OUT / "s1" / f"{cfg}_run{r}_flows.csv"))
    for rate, n, r in itertools.product([4, 8, 15], range(1, 11), R):
        J.append(("s2", "s2_charge_grues_nr", [f"--rateMbps={rate}", f"--nCranes={n}", f"--run={r}", *extra],
                  OUT / "s2" / f"r{rate}_n{n}_run{r}_flows.csv"))
    for s, r in itertools.product(["RR", "PF", "MT"], R):
        J.append(("s3", "s3_ordonnanceurs_nr", [f"--sched={s}", f"--run={r}", *extra],
                  OUT / "s3" / f"{s}_run{r}_flows.csv"))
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
    ap.add_argument("--tdd", default=None, help="motif TDD passé à tous les scénarios")
    ap.add_argument("--numerology", type=int, default=None)
    ap.add_argument("--outdir", default="results_nr", help="dossier de sortie (relatif à la racine du projet)")
    a = ap.parse_args()
    global OUT
    OUT = ROOT / a.outdir
    extra = []
    if a.tdd:
        extra.append(f"--tdd={a.tdd}")
    if a.numerology is not None:
        extra.append(f"--numerology={a.numerology}")
    J = [j for j in jobs(a.seeds, extra) if not a.scenarios or j[0] in a.scenarios]
    print(f"{len(J)} exécutions NR, {a.jobs} en parallèle", flush=True)
    t0, done, fails = time.time(), 0, []
    with ThreadPoolExecutor(a.jobs) as ex:
        for fut in as_completed([ex.submit(execute, j) for j in J]):
            job, rc, dt, msg = fut.result()
            done += 1
            if rc:
                fails.append((job, msg))
                print(f"ÉCHEC {job[1]} {' '.join(job[2])}\n{msg}", flush=True)
            if done % 25 == 0 or done == len(J):
                print(f"[{done}/{len(J)}] {time.time() - t0:.0f} s", flush=True)
    print(f"Terminé : {len(J) - len(fails)} réussies, {len(fails)} échecs")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
