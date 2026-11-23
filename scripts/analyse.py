#!/usr/bin/env python3
"""
Mini-projet B8 — Analyse des résultats ns-3 et tracé des figures du chapitre 7.

Lit les CSV de results/ (un fichier par exécution), calcule pour chaque configuration la
moyenne sur les graines et l'intervalle de confiance à 95 % (loi de Student), puis écrit :
  - figures/*.png           : les courbes du rapport ;
  - results/synthese/*.csv  : les tableaux de synthèse ;
  - results/synthese.md     : un résumé lisible des résultats clés.

Usage : python3 scripts/analyse.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FIG = ROOT / "figures"
SYN = RES / "synthese"
FIG.mkdir(exist_ok=True)
SYN.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- style graphique
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
SEQ = LinearSegmentedColormap.from_list(
    "bleu", ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"])
plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "legend.frameon": False, "lines.linewidth": 2, "lines.markersize": 7,
})
REPORT = []  # lignes du résumé markdown


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=200)
    plt.close(fig)
    print("  figure :", name)


def ci95(x):
    """Moyenne et demi-largeur de l'IC à 95 % (Student) d'un échantillon de graines."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan
    if len(x) == 1:
        return x[0], 0.0
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def agg(df, keys, col):
    """Agrège une métrique par configuration : moyenne, IC95, nombre de graines."""
    rows = []
    for k, g in df.groupby(keys):
        m, h = ci95(g[col])
        rows.append((*(k if isinstance(k, tuple) else (k,)), m, h, len(g)))
    return pd.DataFrame(rows, columns=[*keys, col, col + "_ic95", "n"])


def load(scen, kind):
    files = sorted((RES / scen).glob(f"*_{kind}.csv"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)


def jain(x):
    x = np.asarray(x, float)
    return x.sum() ** 2 / (len(x) * (x ** 2).sum()) if (x ** 2).sum() > 0 else np.nan


def bars(ax, labels, means, errs, colors=None, fmt="{:.1f}"):
    x = np.arange(len(labels))
    colors = colors or [C[0]] * len(labels)
    b = ax.bar(x, means, yerr=errs, color=colors, width=0.6, capsize=4,
               error_kw={"ecolor": INK2, "elinewidth": 1})
    ax.set_xticks(x, labels)
    for xi, m in zip(x, means):
        ax.annotate(fmt.format(m), (xi, m), xytext=(0, 4), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.5, color=INK)
    return b


# ---------------------------------------------------------------- géométrie (dessin)
def draw_terminal(ax, enbs=None, stacks=True):
    if stacks:
        for y0, y1 in [(100, 260), (290, 450)]:
            for k in range(19):
                x0 = 25 + 50 * k
                ax.add_patch(mpatches.Rectangle((x0, y0), 30, y1 - y0, fill=False,
                                                ec=INK2, lw=0.6, alpha=0.7))
    ax.axhspan(-20, 0, color="#9ec5f4", alpha=0.5, lw=0)
    ax.text(10, -12, "mer / poste à quai", fontsize=7.5, color=INK2, va="center")
    if enbs:
        ex, ey = zip(*enbs)
        ax.scatter(ex, ey, marker="^", s=110, c=C[7], ec="white", lw=1.2, zorder=5,
                   label="eNodeB (25 m)")
    ax.set_xlim(0, 1000)
    ax.set_ylim(-20, 500)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m) — le long du quai")
    ax.set_ylabel("y (m)")


ENB = {("quai", 1): [(500, 70)], ("quai", 2): [(330, 70), (670, 70)],
       ("quai", 3): [(170, 70), (500, 70), (830, 70)],
       ("mixte", 2): [(500, 70), (500, 275)], ("mixte", 3): [(250, 70), (750, 70), (500, 275)]}


# ================================================================ S0 — couverture
def s0():
    print("S0 — cartes de couverture")
    cases = [("quai", 1, 0, "1 eNodeB, terrain dégagé"), ("quai", 1, 1, "1 eNodeB, avec piles"),
             ("quai", 3, 1, "3 eNodeB sur le quai, avec piles"),
             ("mixte", 3, 1, "3 eNodeB (2 quai + 1 parc), avec piles")]
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.2))
    rows = []
    for ax, (lay, n, c, title) in zip(axs.flat, cases):
        f = RES / "s0" / f"couverture_{lay}_enb{n}_cont{c}.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        p = d.pivot(index="y", columns="x", values="rsrp_dbm")
        im = ax.imshow(p.values, origin="lower", extent=[0, 1000, 0, 500], cmap=SEQ,
                       vmin=-125, vmax=-55, interpolation="nearest")
        draw_terminal(ax, ENB[(lay, n)], stacks=bool(c))
        ax.set_title(title)
    cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.02)
    cb.set_label("RSRP descendant (dBm)")
    fig.savefig(FIG / "s0_cartes_couverture.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("  figure : s0_cartes_couverture.png")

    for f in sorted((RES / "s0").glob("couverture_*.csv")):
        d = pd.read_csv(f)
        d = d[d.in_stack == 0]
        parc = d[d.y > 100]
        rows.append({"configuration": f.stem.replace("couverture_", ""),
                     "LOS_zone_%": 100 * d.los.mean(), "LOS_parc_%": 100 * parc.los.mean(),
                     "RSRP>-100_zone_%": 100 * (d.rsrp_dbm > -100).mean(),
                     "RSRP>-100_parc_%": 100 * (parc.rsrp_dbm > -100).mean(),
                     "RSRP_median_parc_dBm": parc.rsrp_dbm.median(),
                     "SINR>0dB_zone_%": 100 * (d.sinr_db > 0).mean()})
    t = pd.DataFrame(rows).round(1)
    t.to_csv(SYN / "s0_couverture.csv", index=False)
    REPORT.append("## S0 — Couverture (grille 5 m, RSRP médian sans ombrage)\n\n" +
                  t.to_markdown(index=False) + "\n")

    # Figure de topologie (réutilisable au §7.2)
    fig, ax = plt.subplots(figsize=(10, 5.4))
    draw_terminal(ax, ENB[("quai", 3)])
    ax.scatter([440, 560, 320, 680, 200], [30] * 5, marker="s", s=60, c=C[0], label="Grue de quai (STS, 20 m)")
    ax.scatter([465, 565, 365, 665, 265], [275, 180, 375, 275, 180], marker="s", s=60, c=C[1],
               label="Grue de parc (RTG, 12 m)")
    ax.plot([100, 400], [90, 90], c=C[2], lw=2.5)
    ax.plot([200, 500], [275, 275], c=C[2], lw=2.5, label="Trajets cavaliers / AGV")
    ax.scatter([300, 700, 765], [40, 40, 465], marker="o", s=45, c=C[6], label="Caméras")
    ax.scatter([615, 415, 515, 715], [275, 180, 375, 180], marker="D", s=35, c=C[3], label="Capteurs IoT reefer")
    ax.set_title("Zone simulée : portion de terminal 1 km × 0,5 km, 38 blocs de conteneurs (13 m)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4, fontsize=8.5)
    save(fig, "s0_topologie_terminal.png")


# ================================================================ S1 — validation
def s1():
    print("S1 — validation et effet des conteneurs")
    u, f = load("s1", "ues"), load("s1", "flows")
    if u.empty:
        return
    labels = list(dict.fromkeys(u.label))
    nice = {"grue_quai_STS": "Grue quai\n(STS)", "grue_parc_RTG": "Grue parc\n(RTG)",
            "camera_quai": "Caméra\nquai", "camera_parc": "Caméra\nparc", "capteur_reefer": "Capteur\nreefer"}
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.2))
    tab = []
    for ax, (col, src, ylab, title) in zip(axs, [
            ("dl_rsrp_dbm", u, "RSRP (dBm)", "RSRP descendant"),
            ("ul_sinr_db", u, "SINR (dB)", "SINR montant (à l'eNodeB)"),
            ("thr_ratio", None, "% du débit offert", "Débit montant reçu / offert")]):
        if col == "thr_ratio":
            src = f[f.dir == "UL"].copy()
            src["thr_ratio"] = 100 * src.thr_kbps / src.offered_kbps
        x = np.arange(len(labels))
        for i, (cfg, name) in enumerate([("sans_conteneurs", "Sans piles"), ("avec_conteneurs", "Avec piles")]):
            a = agg(src[src.config == cfg], ["label"], col).set_index("label").reindex(labels)
            base = -125 if col == "dl_rsrp_dbm" else 0  # barres RSRP ancrées en bas de l'axe
            ax.bar(x + (i - 0.5) * 0.36, a[col] - base, 0.34, bottom=base, yerr=a[col + "_ic95"],
                   color=C[i], capsize=3, label=name, error_kw={"ecolor": INK2, "elinewidth": 1})
        ax.set_xticks(x, [nice.get(l, l) for l in labels], fontsize=8.5)
        ax.set_ylabel(ylab)
        ax.set_title(title)
        if col == "dl_rsrp_dbm":
            ax.set_ylim(-125, -45)
    axs[0].legend(loc="upper right", fontsize=8.5)
    save(fig, "s1_effet_conteneurs.png")

    for cfg in ["sans_conteneurs", "avec_conteneurs"]:
        for l in labels:
            uu, ff = u[(u.config == cfg) & (u.label == l)], f[(f.config == cfg) & (f.label == l)]
            row = {"config": cfg, "terminal": l}
            for col in ["dist_enb_m", "dl_rsrp_dbm", "dl_sinr_db", "ul_sinr_db"]:
                row[col] = ci95(uu[col])[0]
            for app in ff.app.unique():
                fa = ff[ff.app == app]
                d = fa.dir.iloc[0]
                row[f"{app}_{d}_debit_kbps"] = ci95(fa.thr_kbps)[0]
                row[f"{app}_{d}_delai_ms"] = ci95(fa.delay_ms)[0]
                row[f"{app}_{d}_pertes_%"] = ci95(fa.loss_pct)[0]
            tab.append(row)
    t = pd.DataFrame(tab).round(2)
    t.to_csv(SYN / "s1_validation.csv", index=False)
    short = t[["config", "terminal", "dist_enb_m", "dl_rsrp_dbm", "dl_sinr_db", "ul_sinr_db"]]
    REPORT.append("## S1 — Validation et effet des piles (moyenne sur graines)\n\n" + short.to_markdown(index=False) + "\n")


# ================================================================ S2 — charge des grues
def s2():
    print("S2 — charge montante des grues")
    f = load("s2", "flows")
    if f.empty:
        return
    cr = f[f.type.str.startswith("grue") & (f.app == "video")]
    per_run = cr.groupby(["rate_mbps", "n_cranes", "run"]).agg(
        total=("thr_kbps", "sum"), loss=("loss_pct", "mean"), delay=("delay_ms", "mean"),
        worst=("loss_pct", "max")).reset_index()
    per_run["total"] /= 1000
    allul = f[f.dir == "UL"].groupby(["rate_mbps", "n_cranes", "run"]).thr_kbps.sum().reset_index()
    per_run = per_run.merge(allul.rename(columns={"thr_kbps": "cell_ul"}), on=["rate_mbps", "n_cranes", "run"])
    per_run["cell_ul"] /= 1000

    fig, axs = plt.subplots(1, 3, figsize=(14, 4.2))
    rates = sorted(per_run.rate_mbps.unique())
    for i, r in enumerate(rates):
        d = per_run[per_run.rate_mbps == r]
        for ax, col, ylab in [(axs[0], "total", "Débit vidéo reçu, toutes grues (Mbit/s)"),
                              (axs[1], "loss", "Pertes moyennes par grue (%)"),
                              (axs[2], "delay", "Délai moyen vidéo (ms)")]:
            a = agg(d, ["n_cranes"], col)
            ax.errorbar(a.n_cranes, a[col], yerr=a[col + "_ic95"], color=C[i], marker="o",
                        capsize=3, label=f"{r:g} Mbit/s par grue")
            ax.set_ylabel(ylab)
            ax.set_xlabel("Nombre de grues dans la cellule")
            ax.set_xticks(range(1, 11))
        n = np.arange(1, 11)
        axs[0].plot(n, n * r, color=C[i], lw=1, ls=":", alpha=0.8)
    axs[1].axhline(1, color=INK2, lw=1, ls="--")
    axs[1].annotate("seuil 1 %", (10, 1), xytext=(-4, 4), textcoords="offset points", ha="right", fontsize=8, color=INK2)
    axs[2].set_yscale("log")
    axs[0].set_title("Débit écoulé (pointillés : débit offert)")
    axs[1].set_title("Pertes de paquets vidéo")
    axs[2].set_title("Délai (échelle log)")
    axs[0].legend()
    save(fig, "s2_charge_grues.png")

    # Nombre de grues supportées : plus grand N tel que pertes vidéo <= 1 % pour CHAQUE grue
    # (moyenne sur les graines de la pire grue)
    rows = []
    for r in rates:
        d = per_run[per_run.rate_mbps == r]
        ok = [n for n in sorted(d.n_cranes.unique()) if d[d.n_cranes == n].worst.mean() <= 1.0]
        nmax = 0
        for n in range(1, 11):
            if n in ok:
                nmax = n
            else:
                break
        cap = agg(d, ["n_cranes"], "cell_ul").cell_ul.max()
        rows.append({"debit_par_grue_Mbps": r, "grues_supportees_par_cellule": nmax,
                     "debit_montant_max_cellule_Mbps": round(cap, 1)})
    t = pd.DataFrame(rows)
    t.to_csv(SYN / "s2_grues_supportees.csv", index=False)
    agg(per_run, ["rate_mbps", "n_cranes"], "total").round(2).to_csv(SYN / "s2_debit_total.csv", index=False)
    REPORT.append("## S2 — Grues supportées par cellule (10 MHz, critère : pertes ≤ 1 % pour chaque grue)\n\n" +
                  t.to_markdown(index=False) + "\n")

    # Par type de grue (STS en visibilité / RTG dans le parc)
    d = cr.copy()
    d["kind"] = d.type.str.replace("grue_", "")
    a = d.groupby(["rate_mbps", "n_cranes", "kind"]).loss_pct.mean().unstack().round(1)
    a.to_csv(SYN / "s2_pertes_par_type.csv")


# ================================================================ S3 — ordonnanceurs
def s3():
    print("S3 — ordonnanceurs")
    f, u = load("s3", "flows"), load("s3", "ues")
    if f.empty:
        return
    x = f.merge(u[["run", "config", "ue", "dl_sinr_db"]], on=["run", "config", "ue"])
    rows = []
    for (s, r), g in x.groupby(["sched", "run"]):
        edge = g.nsmallest(4, "dl_sinr_db").thr_kbps.mean()  # 20 % des UE les moins favorisés
        rows.append({"sched": s, "run": r, "total": g.thr_kbps.sum() / 1000, "edge": edge,
                     "jain": jain(g.thr_kbps), "p5": np.percentile(g.thr_kbps, 5)})
    pr = pd.DataFrame(rows)
    order = [s for s in ["RR", "PF", "MT"] if s in pr.sched.unique()]
    names = {"RR": "Round Robin", "PF": "Proportional Fair", "MT": "Max Throughput"}
    fig, axs = plt.subplots(1, 4, figsize=(15, 4))
    for ax, col, ylab, fmt in [(axs[0], "total", "Débit total cellule (Mbit/s)", "{:.1f}"),
                               (axs[1], "edge", "Débit bord de cellule (kbit/s)", "{:.0f}"),
                               (axs[2], "jain", "Indice de Jain", "{:.2f}")]:
        a = agg(pr, ["sched"], col).set_index("sched").reindex(order)
        bars(ax, [names[s] for s in order], a[col], a[col + "_ic95"], [C[i] for i in range(len(order))], fmt)
        ax.set_ylabel(ylab)
        ax.tick_params(axis="x", labelsize=8)
    axs[0].set_title("Capacité")
    axs[1].set_title("Bord de cellule (20 % des UE)")
    axs[2].set_title("Équité")
    axs[2].set_ylim(0, 1.1)
    # Débit par UE en fonction du SINR
    for i, s in enumerate(order):
        g = x[x.sched == s].groupby("ue").agg(sinr=("dl_sinr_db", "mean"), thr=("thr_kbps", "mean"))
        axs[3].scatter(g.sinr, g.thr / 1000, color=C[i], s=30, label=names[s], ec="white", lw=0.6)
    axs[3].set_xlabel("SINR descendant moyen (dB)")
    axs[3].set_ylabel("Débit par terminal (Mbit/s)")
    axs[3].set_yscale("symlog", linthresh=0.1)
    axs[3].set_title("Débit par terminal")
    axs[3].legend(fontsize=8)
    save(fig, "s3_ordonnanceurs.png")
    t = pd.concat([agg(pr, ["sched"], c).set_index("sched")[[c, c + "_ic95"]] for c in ["total", "edge", "jain"]], axis=1).reindex(order).round(3)
    t.to_csv(SYN / "s3_ordonnanceurs.csv")
    REPORT.append("## S3 — Ordonnanceurs (DL full buffer, fading EPA 3 km/h)\n\n" + t.to_markdown() + "\n")


# ================================================================ S4 — handover
def pingpong(ho, window=1.0):
    """Compte les ping-pong : retour vers la cellule d'origine en moins de `window` s."""
    n = 0
    for _, g in ho[ho.event == "start"].sort_values("time").groupby("ue"):
        ev = g[["time", "cell", "target"]].values
        for a, b in zip(ev[:-1], ev[1:]):
            if b[1] == a[2] and b[2] == a[1] and b[0] - a[0] < window:
                n += 1
    return n


def s4():
    print("S4 — mobilité et handover")
    u, f = load("s4", "ues"), load("s4", "flows")
    if u.empty:
        return
    rows = []
    for (algo, v, r), g in u[u.type.str.startswith("agv")].groupby(["algo", "speed_kmh", "run"]):
        cfg = f"{algo}_v{v:g}"
        ho = pd.read_csv(RES / "s4" / f"{cfg}_run{r}_ho.csv")
        ho = ho[ho.ue.isin(g.ue)]
        for lane in ["quai", "parc"]:
            gl = g[g.type == f"agv_{lane}"]
            hl = ho[ho.ue.isin(gl.ue)]
            fl = f[(f.algo == algo) & (f.speed_kmh == v) & (f.run == r) & f.ue.isin(gl.ue)]
            rows.append({"algo": algo, "speed": v, "run": r, "lane": lane,
                         "ho": gl.n_ho.sum() / len(gl), "ho_fail": (gl.n_ho_fail.sum() + gl.n_rlf.sum()) / len(gl),
                         "pingpong": pingpong(hl) / len(gl),
                         "mission_delay": fl[fl.app == "mission"].delay_ms.mean(),
                         "mission_loss": fl[fl.app == "mission"].loss_pct.mean(),
                         "telem_loss": fl[fl.app == "telemetrie"].loss_pct.mean(),
                         "mission_p99": fl[fl.app == "mission"].p99_ms.mean()})
    pr = pd.DataFrame(rows)
    algos = [a for a in ["A3_faible", "A3_moyen", "A3_fort", "A2A4"] if a in pr.algo.unique()]
    lbl = {"A3_faible": "A3 1 dB / 40 ms", "A3_moyen": "A3 3 dB / 256 ms", "A3_fort": "A3 6 dB / 640 ms", "A2A4": "A2-A4-RSRQ"}
    speeds = sorted(pr.speed.unique())
    q = pr[pr.lane == "quai"]
    fig, axs = plt.subplots(1, 4, figsize=(16, 4.2))
    w = 0.8 / len(algos)
    for ax, col, ylab, title in [(axs[0], "ho", "Handovers par trajet de 300 m", "Nombre de handovers"),
                                 (axs[1], "pingpong", "Ping-pong par trajet (< 1 s)", "Ping-pong"),
                                 (axs[2], "mission_loss", "Pertes (%)", "Pertes du flux de mission (DL)"),
                                 (axs[3], "mission_p99", "Délai 99e percentile (ms)", "Délai p99 (mission, DL)")]:
        for i, a in enumerate(algos):
            ag = agg(q[q.algo == a], ["speed"], col).set_index("speed").reindex(speeds)
            ax.bar(np.arange(len(speeds)) + (i - (len(algos) - 1) / 2) * w, ag[col], w * 0.92,
                   yerr=ag[col + "_ic95"], color=C[i], capsize=2, label=lbl[a],
                   error_kw={"ecolor": INK2, "elinewidth": 0.8})
        ax.set_xticks(range(len(speeds)), [f"{s:g} km/h" for s in speeds])
        ax.set_ylabel(ylab)
        ax.set_title(title)
    axs[0].legend(fontsize=8)
    fig.suptitle("Engins sur la voie du quai (y = 90 m) — 3 eNodeB reliées par X2", fontsize=11, color=INK)
    save(fig, "s4_handover.png")

    cols = ["ho", "pingpong", "ho_fail", "mission_delay", "mission_p99", "mission_loss", "telem_loss"]
    t = pd.concat([agg(pr, ["lane", "speed", "algo"], c).set_index(["lane", "speed", "algo"])[[c]] for c in cols], axis=1).round(2)
    t.to_csv(SYN / "s4_handover.csv")
    REPORT.append("## S4 — Handover (moyennes par engin et par trajet)\n\n" + t.to_markdown() + "\n")

    # Chronogramme d'un exemple : RSRP des 3 cellules + HO + délai paquets (graine 1)
    cfg = "A3_faible_v30" if (RES / "s4" / "A3_faible_v30_run1_meas.csv").exists() else None
    if cfg:
        m = pd.read_csv(RES / "s4" / f"{cfg}_run1_meas.csv")
        ho = pd.read_csv(RES / "s4" / f"{cfg}_run1_ho.csv")
        pk = pd.read_csv(RES / "s4" / f"{cfg}_run1_pkts.csv")
        pm = pd.read_csv(RES / "s4" / f"{cfg}_run1_portmap.csv")
        ue = ho[ho.event == "start"].ue.value_counts().idxmax() if not ho.empty else 0
        fig, axs = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
        mu = m[m.ue == ue]
        for c in sorted(mu.cell.unique()):
            d = mu[mu.cell == c]
            axs[0].plot(d.x, d.rsrp_dbm, color=C[int(c) - 1], lw=1.6, label=f"Cellule {c}")
        hx = ho[(ho.ue == ue) & (ho.event == "start")]
        pos = mu.drop_duplicates("time").set_index("time").x
        for t_ in hx.time:
            xx = np.interp(t_, pos.index, pos.values)
            for ax in axs:
                ax.axvline(xx, color=INK2, lw=0.8, ls="--")
        axs[0].set_ylabel("RSRP mesuré (dBm)")
        axs[0].legend(ncol=3, fontsize=8)
        axs[0].set_title(f"Exemple : engin {ue + 1} à 30 km/h, A3 1 dB / 40 ms (traits : handovers)")
        port = pm[(pm.ue == ue) & (pm.app == "mission")].port.iloc[0]
        p = pk[pk.port == port]
        px = np.interp(p.time, pos.index, pos.values)
        axs[1].scatter(px, p.delay_ms, s=3, color=C[0])
        axs[1].set_yscale("log")
        axs[1].set_ylabel("Délai paquet mission (ms)")
        axs[1].set_xlabel("Position de l'engin x (m)")
        save(fig, "s4_chronogramme_handover.png")


# ================================================================ S5 — QoS
def s5():
    print("S5 — QoS et bearers dédiés")
    f = load("s5", "flows")
    if f.empty:
        return
    order = [c for c in ["sans_bearers", "bearers_PF", "bearers_PSS", "bearers_CQA"] if c in f.config.unique()]
    lbl = {"sans_bearers": "Sans bearer\ndédié (PF)", "bearers_PF": "Bearers\ndédiés + PF",
           "bearers_PSS": "Bearers\ndédiés + PSS", "bearers_CQA": "Bearers\ndédiés + CQA"}
    groups = [("commande", "DL", "Commandes grues (DL)"), ("etat_grue", "UL", "Retour d'état grues (UL)"),
              ("voix", "DL", "Voix PTT (DL)"), ("voix", "UL", "Voix PTT (UL)")]
    per = f.groupby(["config", "run", "app", "dir"]).agg(
        delay=("delay_ms", "mean"), jitter=("jitter_ms", "mean"), gt20=("pct_gt20ms", "mean"),
        loss=("loss_pct", "mean"), thr=("thr_kbps", "sum")).reset_index()
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.4))
    w = 0.8 / len(order)
    for ax, col, ylab, title in [(axs[0], "delay", "Délai moyen (ms, échelle log)", "Délai"),
                                 (axs[1], "jitter", "Gigue moyenne (ms)", "Gigue"),
                                 (axs[2], "gt20", "% de paquets > 20 ms (ou perdus)", "Respect de l'exigence de 20 ms [32]")]:
        for i, c in enumerate(order):
            vals = [ci95(per[(per.config == c) & (per.app == a) & (per.dir == d)][col]) for a, d, _ in groups]
            ax.bar(np.arange(len(groups)) + (i - (len(order) - 1) / 2) * w, [v[0] for v in vals], w * 0.92,
                   yerr=[v[1] for v in vals], color=C[i], capsize=2, label=lbl[c].replace("\n", " "),
                   error_kw={"ecolor": INK2, "elinewidth": 0.8})
        short = ["Commandes\ngrues (DL)", "État grues\n(UL)", "Voix PTT\n(DL)", "Voix PTT\n(UL)"]
        ax.set_xticks(range(len(groups)), short, fontsize=8.5)
        ax.set_ylabel(ylab)
        ax.set_title(title)
    axs[0].set_yscale("log")
    axs[0].axhline(20, color=INK2, lw=1, ls="--")
    axs[2].set_ylim(0, 105)
    axs[0].legend(fontsize=8)
    save(fig, "s5_qos_bearers.png")

    # CDF du délai des commandes (graine 1)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for i, c in enumerate(order):
        pf = RES / "s5" / f"{c}_run1_pkts.csv"
        if not pf.exists():
            continue
        pk, pm = pd.read_csv(pf), pd.read_csv(RES / "s5" / f"{c}_run1_portmap.csv")
        ports = pm[pm.app == "commande"].port
        d = np.sort(pk[pk.port.isin(ports)].delay_ms.values)
        ax.plot(d, np.arange(1, len(d) + 1) / len(d) * 100, color=C[i], label=lbl[c].replace("\n", " "))
    ax.axvline(20, color=INK2, lw=1, ls="--")
    ax.annotate("20 ms", (20, 5), xytext=(4, 0), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_xlabel("Délai des commandes de grue (ms)")
    ax.set_ylabel("Fonction de répartition (%)")
    ax.set_title("Distribution du délai des commandes (DL)")
    ax.legend(fontsize=8)
    save(fig, "s5_cdf_commandes.png")

    rows = []
    for c in order:
        for a, d, name in groups + [("video", "UL", "Vidéo grues + caméras (UL)"), ("donnees_ihm", "DL", "Données IHM grues (DL)")]:
            g = per[(per.config == c) & (per.app == a) & (per.dir == d)]
            rows.append({"config": c, "flux": name, "delai_ms": ci95(g.delay)[0], "gigue_ms": ci95(g.jitter)[0],
                         "%>20ms": ci95(g.gt20)[0], "pertes_%": ci95(g.loss)[0]})
    t = pd.DataFrame(rows).round(2)
    t.to_csv(SYN / "s5_qos.csv", index=False)
    REPORT.append("## S5 — QoS et bearers dédiés\n\n" + t.to_markdown(index=False) + "\n")


# ================================================================ S6 — dimensionnement
def s6():
    print("S6 — dimensionnement (bonus)")
    f = load("s6", "flows")
    if f.empty:
        return
    ul = f[f.dir == "UL"]
    pr = ul.groupby(["layout", "n_enb", "bw_mhz", "run"]).agg(
        thr=("thr_kbps", "sum"), off=("offered_kbps", "sum"),
        ok=("loss_pct", lambda s: 100 * (s <= 1).mean())).reset_index()
    pr["thr"] /= 1000
    pr["off"] /= 1000
    off = pr.off.iloc[0]
    cfgs = [("quai", 1), ("quai", 2), ("quai", 3), ("mixte", 2), ("mixte", 3)]
    cfgs = [c for c in cfgs if ((pr.layout == c[0]) & (pr.n_enb == c[1])).any()]
    name = {("quai", 1): "1 eNB quai", ("quai", 2): "2 eNB quai", ("quai", 3): "3 eNB quai",
            ("mixte", 2): "1 quai + 1 parc", ("mixte", 3): "2 quai + 1 parc"}
    bws = sorted(pr.bw_mhz.unique())
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.6))
    w = 0.8 / len(bws)
    for ax, col, ylab, title in [(axs[0], "thr", "Débit montant écoulé (Mbit/s)", f"Débit écoulé (offert : {off:.1f} Mbit/s)"),
                                 (axs[1], "ok", "% de flux montants satisfaits (pertes ≤ 1 %)", "Flux satisfaits")]:
        for i, b in enumerate(bws):
            vals = [ci95(pr[(pr.layout == l) & (pr.n_enb == n) & (pr.bw_mhz == b)][col]) for l, n in cfgs]
            ax.bar(np.arange(len(cfgs)) + (i - (len(bws) - 1) / 2) * w, [v[0] for v in vals], w * 0.92,
                   yerr=[v[1] for v in vals], color=C[i], capsize=2, label=f"{b} MHz",
                   error_kw={"ecolor": INK2, "elinewidth": 0.8})
        ax.set_xticks(range(len(cfgs)), [name[c] for c in cfgs], fontsize=9)
        ax.set_ylabel(ylab)
        ax.set_title(title)
    axs[0].axhline(off, color=INK2, lw=1, ls="--")
    axs[1].set_ylim(0, 105)
    axs[0].legend(title="Bande", fontsize=8)
    save(fig, "s6_dimensionnement.png")

    rows = []
    for (l, n) in cfgs:
        for b in bws:
            g = pr[(pr.layout == l) & (pr.n_enb == n) & (pr.bw_mhz == b)]
            gu = ul[(ul.layout == l) & (ul.n_enb == n) & (ul.bw_mhz == b)]
            rows.append({"placement": name[(l, n)], "bande_MHz": b,
                         "debit_ecoule_Mbps": ci95(g.thr)[0], "ic95": ci95(g.thr)[1],
                         "flux_satisfaits_%": ci95(g.ok)[0],
                         "grues_ok_%": 100 * (gu[gu.type == "grue"].loss_pct <= 1).mean(),
                         "cameras_ok_%": 100 * (gu[gu.type == "camera"].loss_pct <= 1).mean(),
                         "iot_ok_%": 100 * (gu[gu.type == "iot"].loss_pct <= 1).mean()})
    t = pd.DataFrame(rows).round(1)
    t.to_csv(SYN / "s6_dimensionnement.csv", index=False)
    REPORT.append(f"## S6 — Dimensionnement (offert {off:.1f} Mbit/s montant)\n\n" + t.to_markdown(index=False) + "\n")


if __name__ == "__main__":
    for fn in (s0, s1, s2, s3, s4, s5, s6):
        try:
            fn()
        except Exception as e:  # une analyse ne bloque pas les suivantes
            import traceback
            traceback.print_exc()
            print(f"  !! {fn.__name__} : {e}")
    (RES / "synthese.md").write_text(
        "# Synthèse des résultats de simulation — Mini-projet B8\n\n"
        "Moyennes sur 10 graines (IC 95 % dans les CSV de results/synthese/).\n\n" + "\n".join(REPORT))
    print("Résumé :", RES / "synthese.md")
