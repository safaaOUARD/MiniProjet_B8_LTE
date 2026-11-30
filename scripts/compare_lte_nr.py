#!/usr/bin/env python3
"""
Mini-projet B8 — Comparaison LTE / 5G NR sur les mêmes scénarios (S1, S2, S3).

Lit results/ (LTE) et results_nr/ (NR), calcule moyenne ± IC 95 % (Student) sur les graines et
écrit :  results/comparaison_lte_nr.md,  figures/comparaison_s2_lte_nr.png,
         figures/comparaison_latence_lte_nr.png.

Usage :  python3 scripts/compare_lte_nr.py
"""
import glob
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
LTE, NR = ROOT / "results", ROOT / "results_nr"
FIG = ROOT / "figures"


def load(base, scen):
    files = sorted(glob.glob(str(base / scen / "*_flows.csv")))
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def ci95(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return 0.0
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def per_run(df, key, fn):
    """Applique fn à chaque (config, run) puis moyenne ± IC sur les runs."""
    rows = []
    for (cfg, run), g in df.groupby(["config", "run"]):
        rows.append({"config": cfg, "run": run, **fn(g), **key(g)})
    r = pd.DataFrame(rows)
    return r


def s2_metrics(g):
    v = g[(g.app == "video") & g.type.str.startswith("grue")]
    return {
        "thr_ul_mbps": v.thr_kbps.sum() / 1000.0,
        "loss_max_pct": v.loss_pct.max() if len(v) else np.nan,
        "ok": float((v.loss_pct <= 1.0).all()) if len(v) else np.nan,
        "p95_ms": v.p95_ms.mean() if len(v) else np.nan,
    }


def summary(df, rate_col="rate_mbps"):
    out = []
    for (rate, n), g in df.groupby([rate_col, "n_cranes"]):
        out.append({"rate": rate, "n": n,
                    "thr": g.thr_ul_mbps.mean(), "thr_ci": ci95(g.thr_ul_mbps),
                    "loss": g.loss_max_pct.mean(), "ok": g.ok.mean(), "p95": g.p95_ms.mean(),
                    "p95_ci": ci95(g.p95_ms), "runs": len(g)})
    return pd.DataFrame(out)


def supported(sm):
    """Plus grand n tel que, pour tous les n' <= n, >= 90 % des graines respectent pertes <= 1 %."""
    res = {}
    for rate, g in sm.groupby("rate"):
        best = 0
        for n in sorted(g.n):
            if g[g.n == n].ok.iloc[0] >= 0.9:
                best = n
            else:
                break
        res[rate] = best
    return res


def main():
    import argparse
    global NR
    ap = argparse.ArgumentParser()
    ap.add_argument("--nr", default="results_nr", help="dossier des résultats NR (relatif à la racine)")
    ap.add_argument("--tag", default="", help="suffixe des fichiers de sortie")
    a = ap.parse_args()
    NR = ROOT / a.nr
    sfx = f"_{a.tag}" if a.tag else ""
    md = [f"# Comparaison LTE / 5G NR{' (' + a.tag + ')' if a.tag else ''}\n"]
    ok_any = False

    # ------------------------------------------------------------ S2 : débit montant des grues
    l2, n2 = load(LTE, "s2"), load(NR, "s2")
    if len(l2) and len(n2):
        ok_any = True
        ls = summary(per_run(l2, lambda g: {"rate_mbps": g.rate_mbps.iloc[0], "n_cranes": g.n_cranes.iloc[0]}, s2_metrics))
        ns = summary(per_run(n2, lambda g: {"rate_mbps": g.rate_mbps.iloc[0], "n_cranes": g.n_cranes.iloc[0]}, s2_metrics))
        sl, sn = supported(ls), supported(ns)
        md.append("## S2 — charge montante des grues\n")
        md.append("Grues supportées par cellule (pertes ≤ 1 % pour chaque grue, ≥ 90 % des graines) :\n")
        md.append("| Débit par grue | LTE (FDD 10 MHz) | NR (TDD 10 MHz) |\n|---|---|---|")
        for r in sorted(set(sl) | set(sn)):
            md.append(f"| {r:g} Mbit/s | {sl.get(r, '—')} | {sn.get(r, '—')} |")
        md.append("")
        fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharex=True)
        for ax, rate in zip(axes, sorted(ls.rate.unique())):
            for sm, lab, col in [(ls, "LTE", "#2a78d6"), (ns, "NR", "#eb6834")]:
                g = sm[sm.rate == rate].sort_values("n")
                ax.errorbar(g.n, g.thr, yerr=g.thr_ci, marker="o", label=lab, color=col, capsize=2)
            ax.set_title(f"{rate:g} Mbit/s par grue")
            ax.set_xlabel("Grues dans la cellule")
            ax.set_ylabel("Débit montant total des vidéos (Mbit/s)")
            ax.grid(alpha=.3)
            ax.legend()
        fig.tight_layout()
        FIG.mkdir(exist_ok=True)
        fig.savefig(FIG / f"comparaison_s2_lte_nr{sfx}.png", dpi=150)
        plt.close(fig)

    # ------------------------------------------------------------ S1 : latence des commandes
    l1, n1 = load(LTE, "s1"), load(NR, "s1")
    if len(l1) and len(n1):
        ok_any = True
        md.append("## S1 — latence des commandes de grue (descendant)\n")
        md.append("| Configuration | Techno | Délai moyen (ms) | p99 (ms) | Pertes (%) |\n|---|---|---|---|---|")
        for cfg in sorted(set(l1.config) & set(n1.config)):
            for lab, df in [("LTE", l1), ("NR", n1)]:
                g = df[(df.config == cfg) & (df.app == "commande")]
                md.append(f"| {cfg} | {lab} | {g.delay_ms.mean():.2f} ± {ci95(g.groupby('run').delay_ms.mean()):.2f} "
                          f"| {g.p99_ms.mean():.2f} | {g.loss_pct.mean():.2f} |")
        md.append("")
        fig, ax = plt.subplots(figsize=(6, 4))
        labs, vals, errs, cols = [], [], [], []
        for cfg in sorted(set(l1.config) & set(n1.config)):
            for lab, df, col in [("LTE", l1, "#2a78d6"), ("NR", n1, "#eb6834")]:
                g = df[(df.config == cfg) & (df.app == "commande")].groupby("run").delay_ms.mean()
                labs.append(f"{lab}\n{cfg.replace('_', ' ')}")
                vals.append(g.mean())
                errs.append(ci95(g))
                cols.append(col)
        ax.bar(range(len(vals)), vals, yerr=errs, color=cols, capsize=3)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels(labs, fontsize=8)
        ax.set_ylabel("Délai moyen des commandes (ms)")
        ax.grid(axis="y", alpha=.3)
        fig.tight_layout()
        fig.savefig(FIG / f"comparaison_latence_lte_nr{sfx}.png", dpi=150)
        plt.close(fig)

    # ------------------------------------------------------------ S3 : ordonnanceurs
    l3, n3 = load(LTE, "s3"), load(NR, "s3")
    if len(l3) and len(n3):
        ok_any = True
        md.append("## S3 — ordonnanceurs (descendant, 20 UE x 30 Mbit/s)\n")
        md.append("| Ordonnanceur | Techno | Débit total (Mbit/s) | Bord de cellule (kbit/s) |\n|---|---|---|---|")
        for s in ["RR", "PF", "MT"]:
            for lab, df in [("LTE", l3), ("NR", n3)]:
                g = df[df.config == s]
                if g.empty:
                    continue
                tot = g.groupby("run").thr_kbps.sum() / 1000.0
                edge = g.groupby("run")[["thr_kbps"]].apply(lambda x: x.nsmallest(4, "thr_kbps").thr_kbps.mean())
                md.append(f"| {s} | {lab} | {tot.mean():.1f} ± {ci95(tot):.1f} | {edge.mean():.0f} |")
        md.append("")

    if not ok_any:
        raise SystemExit("Aucune paire de résultats LTE/NR trouvée : lancez d'abord "
                         "scripts/run_all_nr.py (voir nr/README_NR.md).")
    md.append("> Attention : NR est ici TDD (motif configurable), LTE bande 7 est FDD. "
              "Une part du montant plus faible en NR explique à elle seule une partie de l'écart.\n")
    (ROOT / "results" / f"comparaison_lte_nr{sfx}.md").write_text("\n".join(md), encoding="utf-8")
    try:
        print("\n".join(md))
    except UnicodeEncodeError:  # console Windows en cp1252
        print("\n".join(md).encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
