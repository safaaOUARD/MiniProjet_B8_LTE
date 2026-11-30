"""
Mini-projet B8 — Tableau de bord des résultats de simulation (Streamlit)
Réseau LTE privé pour un terminal à conteneurs du port Tanger Med.

Une seule application ; le menu de gauche choisit la page affichée.
Lancement :  streamlit run dashboard/app.py
"""
import subprocess
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FIG = ROOT / "figures"
NS3 = ROOT / "ns3" / "ns-3.42"
BIN = NS3 / "build" / "scratch"
LIVE = ROOT / "results_live"

st.set_page_config(page_title="LTE privé — Tanger Med", page_icon="📡", layout="wide")

# ----------------------------------------------------------------------------- style
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
CELL_COL = {1: "#eb6834", 2: "#1baf7a", 3: "#e87ba4"}
ENB = {("quai", 1): [(500, 70)], ("quai", 2): [(330, 70), (670, 70)],
       ("quai", 3): [(170, 70), (500, 70), (830, 70)],
       ("mixte", 2): [(500, 70), (500, 275)], ("mixte", 3): [(250, 70), (750, 70), (500, 275)]}
LAYOUT = dict(template="plotly_white", font=dict(size=13), margin=dict(l=10, r=10, t=50, b=40),
              legend=dict(orientation="h", yanchor="top", y=-0.24, x=0))
st.markdown("""<style>
.block-container {padding-top: 1.6rem; max-width: 1400px;}
div[data-testid="stMetricValue"] {font-size: 1.7rem;}
.analyse {background: #f3f7fd; border-left: 4px solid #2a78d6; padding: 0.8rem 1.1rem; border-radius: 6px;}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- outils
def ci95(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan
    if len(x) == 1:
        return x[0], 0.0
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def agg(df, keys, col):
    rows = []
    for k, g in df.groupby(keys):
        m, h = ci95(g[col])
        rows.append((*(k if isinstance(k, tuple) else (k,)), m, h))
    return pd.DataFrame(rows, columns=[*keys, col, "ic95"])


@st.cache_data
def load(scen, kind):
    files = sorted((RES / scen).glob(f"*_{kind}.csv"))
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else pd.DataFrame()


@st.cache_data
def read_csv(path):
    return pd.read_csv(path)


def jain(x):
    x = np.asarray(x, float)
    return x.sum() ** 2 / (len(x) * (x ** 2).sum()) if (x ** 2).sum() > 0 else np.nan


def terminal_shapes(fig, stacks=True, legend_y=False):
    """Dessine le quai, la mer et les piles de conteneurs sur une figure Plotly."""
    fig.add_shape(type="rect", x0=0, x1=1000, y0=-20, y1=0, fillcolor="#9ec5f4", line_width=0, layer="below")
    if stacks:
        for y0, y1 in [(100, 260), (290, 450)]:
            for k in range(19):
                x0 = 25 + 50 * k
                fig.add_shape(type="rect", x0=x0, x1=x0 + 30, y0=y0, y1=y1, line=dict(color="#8f8d86", width=1),
                              fillcolor="rgba(201,199,191,0.55)", layer="below")
    fig.update_xaxes(range=[0, 1000], title="x (m) — le long du quai", showgrid=False)
    # pas d'échelle 1:1 imposée : le plan occupe toute la largeur (sinon il devient minuscule)
    fig.update_yaxes(range=[-20, 500], title="y (m)", showgrid=False)


def bar_ci(df, x, y, color=None, order=None, color_order=None, ytitle="", text_fmt=".1f", show_text=None):
    """Barres groupées avec intervalle de confiance à 95 %."""
    fig = go.Figure()
    groups = [None] if color is None else (color_order or list(df[color].unique()))
    if show_text is None:
        show_text = len(groups) <= 2  # pas d'étiquettes quand il y a trop de barres
    for i, g in enumerate(groups):
        d = df if g is None else df[df[color] == g]
        if order:
            d = d.set_index(x).reindex(order).reset_index()
        fig.add_bar(x=d[x], y=d[y], name=str(g) if g is not None else y, marker_color=C[i % len(C)],
                    error_y=dict(type="data", array=d["ic95"], color="#52514e", thickness=1.2),
                    text=d[y].map(lambda v: f"{v:{text_fmt}}") if show_text else None,
                    textposition="outside" if show_text else "none",
                    hovertemplate="%{x}<br>%{y:.2f} ± %{error_y.array:.2f}<extra>" + (str(g) if g else "") + "</extra>")
    fig.update_layout(barmode="group", yaxis_title=ytitle, **LAYOUT)
    return fig


def analyse(md):
    st.markdown(f'<div class="analyse">{md}</div>', unsafe_allow_html=True)
    st.write("")


def report_png(name, caption):
    p = FIG / name
    if p.exists():
        with st.expander("Figure statique pour le rapport (PNG)"):
            st.image(str(p), caption=caption, width="stretch")
            st.download_button("Télécharger la figure", p.read_bytes(), file_name=name, mime="image/png")


def header(title, objectif, config):
    st.title(title)
    a, b = st.columns(2)
    a.markdown(f"**Objectif.** {objectif}")
    b.markdown(f"**Configuration.** {config}")


# ============================================================================= pages
def page_accueil():
    st.title("Réseau LTE privé pour un terminal à conteneurs — Tanger Med")
    st.caption("Mini-projet B8 · Systèmes mobiles avancés 4G/5G · BOUHADRI Ikram, OUARD Safaa, IRAOUI Ibtissam")
    st.markdown(
        "Simulation **ns-3.42 + module LTE/EPC (LENA)** d'un réseau privé : cœur EPC, cartes SIM et serveur "
        "applicatif **sur le site du port**. Chaque résultat est la moyenne de **10 graines** avec intervalle "
        "de confiance à 95 %. Choisissez une page dans le menu de gauche.")
    n = sum(len(list((RES / s).glob("*_flows.csv"))) for s in ["s1", "s2", "s3", "s4", "s5", "s6"]) + \
        len(list((RES / "s0").glob("*.csv")))
    k = st.columns(4)
    k[0].metric("Simulations exécutées", n)
    k[1].metric("Scénarios", "6 + bonus")
    k[2].metric("Graines par configuration", 10)
    k[3].metric("Zone simulée", "1 km × 0,5 km")

    fig = go.Figure()
    terminal_shapes(fig)
    fig.add_scatter(x=[170, 500, 830], y=[70] * 3, mode="markers+text", text=["eNB1", "eNB2", "eNB3"],
                    textposition="bottom center", marker=dict(symbol="triangle-up", size=18, color=C[7]), name="eNodeB (mât 25 m)")
    fig.add_scatter(x=[440, 560, 320, 680, 200], y=[30] * 5, mode="markers", marker=dict(symbol="square", size=11, color=C[0]),
                    name="Grue de quai STS (20 m)")
    fig.add_scatter(x=[465, 565, 365, 665, 265], y=[275, 180, 375, 275, 180], mode="markers",
                    marker=dict(symbol="square", size=11, color=C[1]), name="Grue de parc RTG (12 m)")
    fig.add_scatter(x=[100, 400, None, 200, 500], y=[90, 90, None, 275, 275], mode="lines", line=dict(color=C[2], width=4),
                    name="Trajets cavaliers / AGV")
    fig.add_scatter(x=[300, 700, 765], y=[40, 40, 465], mode="markers", marker=dict(size=10, color=C[6]), name="Caméras")
    fig.add_scatter(x=[615, 415, 515, 715], y=[275, 180, 375, 180], mode="markers",
                    marker=dict(symbol="diamond", size=9, color=C[3]), name="Capteurs IoT reefer")
    fig.update_layout(height=520, title="Topologie simulée : 38 blocs de conteneurs de 13 m, quai le long de y = 0", **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    st.subheader("Paramètres de référence")
    st.table(pd.DataFrame({
        "Paramètre": ["Bande", "Puissances", "Propagation", "Cœur", "Ordonnanceur", "Durée / graines"],
        "Valeur": ["10 MHz (50 RB) FDD, bande 7 (2,6 GHz) ; 5 et 20 MHz au bonus",
                   "eNodeB 43 dBm, terminal 23 dBm, contrôle de puissance LENA (P0 = −80 dBm, α = 1)",
                   "3GPP TR 38.901 UMa + test LOS/NLOS géométrique à travers les piles (BuildingsChannelConditionModel)",
                   "EPC sur site (MME, SGW/PGW, HSS), serveur du centre de contrôle via SGi (0,5 ms)",
                   "Proportional Fair (RR/MT au S3, PSS/CQA au S5)",
                   "30 s (S4 : un trajet de 300 m) ; 10 graines, moyenne ± IC 95 %"]}))


def page_s0():
    header("S0 — Couverture radio du terminal",
           "visualiser où le réseau passe et où les piles de conteneurs créent des zones d'ombre.",
           "grille de 5 m à 1,5 m de haut, RSRP médian (sans ombrage), SINR avec cellules voisines chargées.")
    files = sorted((RES / "s0").glob("couverture_*.csv"))
    names = {"quai_enb1_cont0": "1 eNodeB — terrain dégagé", "quai_enb1_cont1": "1 eNodeB — avec piles",
             "quai_enb2_cont1": "2 eNodeB quai — avec piles", "quai_enb3_cont0": "3 eNodeB quai — terrain dégagé",
             "quai_enb3_cont1": "3 eNodeB quai — avec piles", "mixte_enb2_cont1": "1 quai + 1 parc — avec piles",
             "mixte_enb3_cont1": "2 quai + 1 parc — avec piles"}
    keys = [f.stem.replace("couverture_", "") for f in files]
    c1, c2 = st.columns([2, 1])
    k = c1.selectbox("Configuration", keys, index=keys.index("quai_enb3_cont1") if "quai_enb3_cont1" in keys else 0,
                     format_func=lambda s: names.get(s, s))
    var = c2.radio("Grandeur affichée", ["RSRP (dBm)", "SINR (dB)", "Visibilité directe"], horizontal=True)
    d = read_csv(RES / "s0" / f"couverture_{k}.csv")
    col = {"RSRP (dBm)": "rsrp_dbm", "SINR (dB)": "sinr_db", "Visibilité directe": "los"}[var]
    p = d.pivot(index="y", columns="x", values=col)
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale="Blues",
                               zmin={"rsrp_dbm": -125, "sinr_db": -5, "los": 0}[col],
                               zmax={"rsrp_dbm": -55, "sinr_db": 40, "los": 1}[col],
                               colorbar=dict(title=var), hovertemplate="x=%{x} m, y=%{y} m<br>%{z:.1f}<extra></extra>"))
    lay, n = k.split("_enb")[0], int(k.split("_enb")[1][0])
    terminal_shapes(fig, stacks=k.endswith("cont1"))
    ex, ey = zip(*ENB[(lay, n)])
    fig.add_scatter(x=ex, y=ey, mode="markers", marker=dict(symbol="triangle-up", size=18, color=C[7],
                    line=dict(color="white", width=1.5)), name="eNodeB")
    fig.update_layout(height=560, **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    t = read_csv(RES / "synthese" / "s0_couverture.csv")
    t["configuration"] = t.configuration.map(lambda s: names.get(s, s))
    st.dataframe(t, hide_index=True, width="stretch")
    analyse("Sans piles, une seule eNodeB couvre toute la zone (RSRP médian −78 dBm dans le parc). "
            "Avec les piles de 13 m, des eNodeB placées <b>uniquement sur le quai</b> ne voient directement que "
            "<b>4 % (1 eNodeB) à 11 % (3 eNodeB) du parc</b> : le signal ne passe que dans les allées "
            "perpendiculaires au quai. Ajouter un site dans l'allée centrale (« 2 quai + 1 parc ») porte la part du "
            "parc avec RSRP &gt; −100 dBm de 46 % à 60 %. Le placement des sites compte autant que leur nombre, "
            "comme l'observent les études de couverture portuaire [30], [31].")
    report_png("s0_cartes_couverture.png", "Cartes de couverture RSRP")


def page_s1():
    header("S1 — Validation et effet des piles de conteneurs",
           "valider le modèle et mesurer l'effet des piles sur la liaison radio (scénario de référence).",
           "1 eNodeB, 5 terminaux fixes (2 grues, 2 caméras, 1 capteur), avec et sans piles.")
    u, f = load("s1", "ues"), load("s1", "flows")
    names = {"sans_conteneurs": "Sans piles", "avec_conteneurs": "Avec piles"}
    u["Configuration"], f["Configuration"] = u.config.map(names), f.config.map(names)
    order = list(dict.fromkeys(u.label))
    metric = st.radio("Indicateur", ["RSRP descendant (dBm)", "SINR descendant (dB)", "SINR montant (dB)",
                                     "Débit montant reçu (% de l'offert)", "Délai montant (ms)"], horizontal=True)
    if metric.startswith("Débit") or metric.startswith("Délai"):
        src = f[f.dir == "UL"].copy()
        src["v"] = 100 * src.thr_kbps / src.offered_kbps if metric.startswith("Débit") else src.delay_ms
    else:
        src = u.copy()
        src["v"] = src[{"RSRP descendant (dBm)": "dl_rsrp_dbm", "SINR descendant (dB)": "dl_sinr_db",
                        "SINR montant (dB)": "ul_sinr_db"}[metric]]
    a = agg(src, ["label", "Configuration"], "v")
    fig = bar_ci(a, "label", "v", "Configuration", order=order, color_order=["Sans piles", "Avec piles"], ytitle=metric)
    if metric.startswith("RSRP"):
        fig.update_yaxes(range=[-125, -40])
    if metric.startswith("Délai"):
        fig.update_yaxes(type="log")
    st.plotly_chart(fig, width="stretch")
    analyse("Les terminaux du quai (grue STS, caméra du quai) gardent la visibilité directe : aucun effet. "
            "Dans le parc, les piles font perdre <b>20 à 28 dB de RSRP</b>. La grue de parc RTG ne transmet plus que "
            "~52 % de sa vidéo de 8 Mbit/s et la caméra du fond du parc ~39 % de ses 3 Mbit/s, alors que tout passe "
            "sans piles. <b>Le lien limitant est le sens montant</b> : le terminal émet avec 23 dBm, contre 43 dBm "
            "pour l'eNodeB. Le modèle se comporte donc de façon cohérente avec la physique, ce qui le valide pour "
            "la suite.")
    st.dataframe(read_csv(RES / "synthese" / "s1_validation.csv"), hide_index=True, width="stretch")
    report_png("s1_effet_conteneurs.png", "Effet des piles de conteneurs")


def page_s2():
    header("S2 — Charge montante des grues",
           "trouver combien de grues télécommandées une cellule de 10 MHz peut servir.",
           "1 eNodeB, 1 à 10 grues (STS et RTG en alternance) à 4, 8 ou 15 Mbit/s + 2 caméras de 3 Mbit/s.")
    f = load("s2", "flows")
    cr = f[f.type.str.startswith("grue") & (f.app == "video")]
    pr = cr.groupby(["rate_mbps", "n_cranes", "run"]).agg(total=("thr_kbps", "sum"), loss=("loss_pct", "mean"),
                                                            delay=("delay_ms", "mean")).reset_index()
    pr["total"] /= 1000
    t = read_csv(RES / "synthese" / "s2_grues_supportees.csv")
    k = st.columns(3)
    for i, r in enumerate(t.itertuples()):
        k[i].metric(f"Grues supportées à {r.debit_par_grue_Mbps:g} Mbit/s", int(r.grues_supportees_par_cellule))
    m = st.radio("Indicateur", ["Débit vidéo écoulé (Mbit/s)", "Pertes moyennes par grue (%)", "Délai vidéo (ms)"],
                 horizontal=True)
    col = {"Débit vidéo écoulé (Mbit/s)": "total", "Pertes moyennes par grue (%)": "loss", "Délai vidéo (ms)": "delay"}[m]
    fig = go.Figure()
    for i, r in enumerate(sorted(pr.rate_mbps.unique())):
        a = agg(pr[pr.rate_mbps == r], ["n_cranes"], col)
        fig.add_scatter(x=a.n_cranes, y=a[col], error_y=dict(array=a.ic95), mode="lines+markers",
                        name=f"{r:g} Mbit/s par grue", line=dict(color=C[i]))
        if col == "total":
            fig.add_scatter(x=list(range(1, 11)), y=[n * r for n in range(1, 11)], mode="lines", showlegend=False,
                            line=dict(color=C[i], dash="dot", width=1), hoverinfo="skip")
    if col == "loss":
        fig.add_hline(y=1, line_dash="dash", annotation_text="seuil 1 %")
    if col == "delay":
        fig.update_yaxes(type="log")
    fig.update_layout(xaxis_title="Nombre de grues dans la cellule", yaxis_title=m, height=460, **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    analyse("La capacité montante d'une cellule de 10 MHz plafonne vers <b>31 à 34 Mbit/s</b>. Avec le critère "
            "« pertes ≤ 1 % pour chaque grue », une cellule supporte <b>5 grues à 4 Mbit/s, 3 à 8 Mbit/s et une seule "
            "à 15 Mbit/s</b> (débit moyen observé sur un terminal réel [38]). Au-delà de la saturation, les files RLC "
            "se remplissent : le délai passe de ~7 ms à plusieurs centaines de ms et les pertes montent vite. "
            "Les grues RTG du parc saturent en premier, à cause de leur moins bon SINR. Pour un terminal à trafic "
            "surtout montant, il faut donc <b>dimensionner sur le sens montant</b>, comme le souligne [38].")
    c1, c2 = st.columns(2)
    c1.dataframe(t, hide_index=True, width="stretch")
    c2.dataframe(read_csv(RES / "synthese" / "s2_pertes_par_type.csv"), hide_index=True, width="stretch")
    report_png("s2_charge_grues.png", "Charge montante des grues")


def page_s3():
    header("S3 — Comparaison des ordonnanceurs",
           "comparer Round Robin, Proportional Fair et Max Throughput en capacité et en équité.",
           "1 eNodeB, 20 terminaux (10 quai, 10 parc), trafic descendant saturant, fading EPA 3 km/h.")
    f, u = load("s3", "flows"), load("s3", "ues")
    x = f.merge(u[["run", "config", "ue", "dl_sinr_db", "label", "type"]].rename(columns={"label": "l2", "type": "t2"}),
                on=["run", "config", "ue"])
    rows = [{"sched": s, "run": r, "Débit total (Mbit/s)": g.thr_kbps.sum() / 1000,
             "Bord de cellule (kbit/s)": g.nsmallest(4, "dl_sinr_db").thr_kbps.mean(), "Indice de Jain": jain(g.thr_kbps)}
            for (s, r), g in x.groupby(["sched", "run"])]
    pr = pd.DataFrame(rows)
    order = ["RR", "PF", "MT"]
    names = {"RR": "Round Robin", "PF": "Proportional Fair", "MT": "Max Throughput"}
    cols = st.columns(3)
    for c, m in zip(cols, ["Débit total (Mbit/s)", "Bord de cellule (kbit/s)", "Indice de Jain"]):
        a = agg(pr, ["sched"], m)
        a["sched"] = a.sched.map(names)
        fig = bar_ci(a, "sched", m, order=[names[o] for o in order], ytitle=m, text_fmt=".2f" if "Jain" in m else ".0f")
        fig.update_traces(marker_color=[C[0], C[1], C[2]])
        fig.update_layout(title=m, showlegend=False, height=360)
        c.plotly_chart(fig, width="stretch")
    g = x.groupby(["sched", "ue", "t2"]).agg(sinr=("dl_sinr_db", "mean"), thr=("thr_kbps", "mean")).reset_index()
    fig = go.Figure()
    for i, s in enumerate(order):
        d = g[g.sched == s]
        fig.add_scatter(x=d.sinr, y=d.thr / 1000, mode="markers", name=names[s], marker=dict(size=10, color=C[i]),
                        text=d.t2, hovertemplate="SINR %{x:.1f} dB<br>%{y:.2f} Mbit/s<br>%{text}<extra>" + names[s] + "</extra>")
    fig.update_layout(xaxis_title="SINR descendant moyen (dB)", yaxis_title="Débit par terminal (Mbit/s)",
                      yaxis_type="log", height=420, title="Débit de chaque terminal selon sa qualité radio", **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    analyse("<b>PF est le meilleur compromis</b> : le meilleur débit total (31,8 Mbit/s), plus du double du débit "
            "en bord de cellule de RR (887 contre 398 kbit/s) et un indice de Jain de 0,94. Il exploite la "
            "diversité multi-utilisateurs : chaque terminal est servi quand son canal est bon. "
            "<b>MT</b> atteint presque la même capacité mais affame les terminaux du parc (Jain 0,06). Dans une "
            "petite cellule privée, beaucoup de terminaux atteignent déjà le MCS maximal : MT ne gagne donc presque "
            "rien en capacité. Sans fast fading, PF et RR donneraient le même résultat : le fading est nécessaire "
            "pour cette comparaison.")
    report_png("s3_ordonnanceurs.png", "Ordonnanceurs")


def pingpong(ho, window=1.0):
    n = 0
    for _, g in ho[ho.event == "start"].sort_values("time").groupby("ue"):
        ev = g[["time", "cell", "target"]].values
        n += sum(1 for a, b in zip(ev[:-1], ev[1:]) if b[1] == a[2] and b[2] == a[1] and b[0] - a[0] < window)
    return n


@st.cache_data
def s4_per_run():
    u, f = load("s4", "ues"), load("s4", "flows")
    rows = []
    for (algo, v, r), g in u[u.type.str.startswith("agv")].groupby(["algo", "speed_kmh", "run"]):
        ho = pd.read_csv(RES / "s4" / f"{algo}_v{v:g}_run{r}_ho.csv")
        for lane in ["quai", "parc"]:
            gl = g[g.type == f"agv_{lane}"]
            fl = f[(f.algo == algo) & (f.speed_kmh == v) & (f.run == r) & f.ue.isin(gl.ue)]
            rows.append({"algo": algo, "speed": v, "run": r, "lane": lane, "Handovers par trajet": gl.n_ho.sum() / len(gl),
                         "Ping-pong par trajet": pingpong(ho[ho.ue.isin(gl.ue)]) / len(gl),
                         "Échecs (HO + RLF) par trajet": (gl.n_ho_fail.sum() + gl.n_rlf.sum()) / len(gl),
                         "Pertes mission DL (%)": fl[fl.app == "mission"].loss_pct.mean(),
                         "Délai p99 mission DL (ms)": fl[fl.app == "mission"].p99_ms.mean(),
                         "Pertes télémétrie UL (%)": fl[fl.app == "telemetrie"].loss_pct.mean()})
    return pd.DataFrame(rows)


ALGO = {"A3_faible": "A3 1 dB / 40 ms", "A3_moyen": "A3 3 dB / 256 ms", "A3_fort": "A3 6 dB / 640 ms", "A2A4": "A2-A4-RSRQ"}


def page_s4():
    header("S4 — Mobilité des cavaliers / AGV et handover",
           "régler l'algorithme de handover (hystérésis, TTT) pour des engins qui roulent entre les cellules.",
           "3 eNodeB reliées par X2, 6 AGV (3 sur la voie du quai, 3 dans l'allée du parc) à 5, 15, 30 km/h, RRC réel.")
    pr = s4_per_run()
    c1, c2 = st.columns([1, 3])
    lane = c1.radio("Voie des engins", ["quai", "parc"], format_func=lambda s: "Voie du quai (y = 90 m)" if s == "quai" else "Allée du parc (y = 275 m)")
    m = c2.radio("Indicateur", [c for c in pr.columns if c not in ("algo", "speed", "run", "lane")], horizontal=True)
    a = agg(pr[pr.lane == lane], ["speed", "algo"], m)
    a["Algorithme"] = a.algo.map(ALGO)
    a["Vitesse"] = a.speed.map(lambda v: f"{v:g} km/h")
    fig = bar_ci(a, "Vitesse", m, "Algorithme", order=["5 km/h", "15 km/h", "30 km/h"],
                 color_order=list(ALGO.values()), ytitle=m, text_fmt=".2f")
    fig.update_layout(height=440)
    st.plotly_chart(fig, width="stretch")
    analyse("<b>Sur la voie du quai</b> : un réglage trop faible (A3 1 dB / 40 ms) ou l'algorithme A2-A4 "
            "multiplie les handovers (jusqu'à ~5 par trajet de 300 m), et A2-A4 génère le plus de <b>ping-pong</b>. "
            "Un réglage trop fort (A3 6 dB / 640 ms) supprime le ping-pong mais déclenche le handover <b>trop tard</b> : "
            "les pertes du flux de mission montent jusqu'à ~5 % et le délai p99 dépasse 150 ms, d'autant plus que "
            "l'engin roule vite. <b>A3 3 dB / 256 ms est le meilleur compromis</b> : ~1 à 2 handovers par trajet, "
            "aucun ping-pong et ~1 % de pertes. <b>Dans l'allée du parc</b>, la télémétrie montante perd ~85 % des "
            "paquets quel que soit l'algorithme : le problème n'est pas le handover mais la couverture (masquage par "
            "les piles), ce que confirment S0 et le scénario bonus.")
    report_png("s4_handover.png", "Handover")


def page_s5():
    header("S5 — QoS et bearers dédiés",
           "vérifier que les bearers dédiés protègent les flux critiques (commandes des grues, voix PTT).",
           "cellule chargée dans les 2 sens ; commandes en GBR QCI 3, voix en GBR QCI 1, vidéo QCI 7, reste QCI 9.")
    f = load("s5", "flows")
    names = {"sans_bearers": "Sans bearer dédié (PF)", "bearers_PF": "Bearers dédiés + PF",
             "bearers_PSS": "Bearers dédiés + PSS", "bearers_CQA": "Bearers dédiés + CQA"}
    groups = {("commande", "DL"): "Commandes grues (DL)", ("etat_grue", "UL"): "État grues (UL)",
              ("voix", "DL"): "Voix PTT (DL)", ("voix", "UL"): "Voix PTT (UL)",
              ("video", "UL"): "Vidéo (UL)", ("donnees_ihm", "DL"): "Données IHM (DL)"}
    per = f.groupby(["config", "run", "app", "dir"]).agg(
        **{"Délai moyen (ms)": ("delay_ms", "mean"), "Gigue (ms)": ("jitter_ms", "mean"),
           "% paquets > 20 ms": ("pct_gt20ms", "mean"), "Pertes (%)": ("loss_pct", "mean")}).reset_index()
    per["Flux"] = [groups.get((a, d)) for a, d in zip(per.app, per.dir)]
    per = per.dropna(subset=["Flux"])
    per["Configuration"] = per.config.map(names)
    sa, avec = per[per.config == "sans_bearers"], per[per.config == "bearers_CQA"]
    k = st.columns(4)
    for c, fl in zip(k, ["Commandes grues (DL)", "Voix PTT (DL)"]):
        before = sa[sa.Flux == fl]["Délai moyen (ms)"].mean()
        after = avec[avec.Flux == fl]["Délai moyen (ms)"].mean()
        c.metric(f"{fl} — délai", f"{after:.1f} ms", f"{after - before:.0f} ms avec bearers + CQA", delta_color="inverse")
    for c, fl in zip(k[2:], ["Commandes grues (DL)", "État grues (UL)"]):
        before = sa[sa.Flux == fl]["% paquets > 20 ms"].mean()
        after = avec[avec.Flux == fl]["% paquets > 20 ms"].mean()
        c.metric(f"{fl} — paquets > 20 ms", f"{after:.1f} %", f"{after - before:.0f} pts", delta_color="inverse")
    m = st.radio("Indicateur", ["Délai moyen (ms)", "Gigue (ms)", "% paquets > 20 ms", "Pertes (%)"], horizontal=True)
    a = agg(per, ["Flux", "Configuration"], m)
    fig = bar_ci(a, "Flux", m, "Configuration", order=list(groups.values()), color_order=list(names.values()), ytitle=m)
    if m.startswith("Délai"):
        fig.update_yaxes(type="log")
        # axe log : la ligne prend la valeur réelle, l'annotation prend log10(valeur)
        fig.add_hline(y=20, line_dash="dash", line_color="#52514e")
        fig.add_annotation(x=1, xref="paper", y=np.log10(20), yref="y", text="exigence 20 ms [32]",
                           showarrow=False, xanchor="right", yanchor="bottom", font=dict(color="#52514e"))
    fig.update_layout(height=460)
    st.plotly_chart(fig, width="stretch")

    run = st.slider("Graine pour la distribution des délais", 1, 10, 1)
    fig = go.Figure()
    for i, (c, n) in enumerate(names.items()):
        pf = RES / "s5" / f"{c}_run{run}_pkts.csv"
        if not pf.exists():
            continue
        pk, pm = read_csv(pf), read_csv(RES / "s5" / f"{c}_run{run}_portmap.csv")
        d = np.sort(pk[pk.port.isin(pm[pm.app == "commande"].port)].delay_ms.values)
        idx = np.linspace(0, len(d) - 1, min(len(d), 800)).astype(int)
        fig.add_scatter(x=d[idx], y=(idx + 1) / len(d) * 100, mode="lines", name=n, line=dict(color=C[i]))
    fig.add_vline(x=20, line_dash="dash", line_color="#52514e")
    fig.add_annotation(x=np.log10(20), xref="x", y=1, yref="paper", text="20 ms", showarrow=False,
                       xanchor="left", yanchor="top", font=dict(color="#52514e"))
    fig.update_layout(xaxis_type="log", xaxis_title="Délai des commandes de grue (ms)", yaxis_title="Répartition (%)",
                      title="Distribution du délai des commandes (DL)", height=400, **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    analyse("Sans bearer dédié, les commandes partagent la file RLC de la grue avec ses gros flux de données : "
            "elles attendent derrière et arrivent avec <b>~350 ms de délai</b> (99,8 % au-delà de 20 ms) ; il en va "
            "de même pour la voix PTT descendante (~320 ms). Avec des <b>bearers dédiés</b>, chaque flux a sa propre "
            "file et le délai tombe à <b>~6,5 ms</b>, soit 0 % de paquets au-delà de 20 ms. L'ordonnanceur "
            "<b>CQA</b>, qui tient compte de la QoS, descend encore à ~4 ms. Le gain vient donc surtout de la séparation "
            "en bearers, l'ordonnanceur apportant un plus. Le prix est payé par le trafic best-effort (données IHM), "
            "dont les pertes augmentent : c'est exactement le rôle de la QoS dans un réseau privé.")
    report_png("s5_qos_bearers.png", "QoS et bearers dédiés")


def page_s6():
    header("Bonus — Dimensionnement du terminal",
           "déterminer la bande et le nombre de cellules nécessaires pour toute la charge du terminal.",
           "34 terminaux (8 grues, 6 caméras, 6 AGV, 10 IoT, 4 PTT), 50,6 Mbit/s montants ; 5/10/20 MHz ; 1 à 3 sites.")
    t = read_csv(RES / "synthese" / "s6_dimensionnement.csv")
    m = st.radio("Indicateur", ["debit_ecoule_Mbps", "flux_satisfaits_%", "grues_ok_%", "cameras_ok_%"], horizontal=True,
                 format_func=lambda s: {"debit_ecoule_Mbps": "Débit montant écoulé (Mbit/s)", "flux_satisfaits_%": "Flux satisfaits (%)",
                                        "grues_ok_%": "Grues satisfaites (%)", "cameras_ok_%": "Caméras satisfaites (%)"}[s])
    t2 = t.copy()
    t2["Bande"] = t2.bande_MHz.map(lambda b: f"{b} MHz")
    t2["ic95"] = t2["ic95"] if m == "debit_ecoule_Mbps" else 0
    fig = bar_ci(t2, "placement", m, "Bande", color_order=["5 MHz", "10 MHz", "20 MHz"], ytitle=m)
    if m == "debit_ecoule_Mbps":
        fig.add_hline(y=50.6, line_dash="dash", annotation_text="débit offert 50,6 Mbit/s")
    fig.update_layout(height=460)
    st.plotly_chart(fig, width="stretch")
    analyse("Le débit écoulé croît avec la bande et le nombre de cellules : de <b>9 Mbit/s</b> (1 site, 5 MHz) à "
            "<b>36 Mbit/s</b> (2 sites quai + 1 site parc, 20 MHz). Mais <b>aucune configuration testée ne satisfait "
            "tous les flux</b>. Les grues et caméras du parc, masquées par les piles, restent limitées en montant, et "
            "réutiliser la même fréquence dans toutes les cellules (réutilisation 1) crée du brouillage montant entre "
            "cellules. Un site dans le parc améliore les grues RTG. Conclusion pour le rapport : un terminal de ce type "
            "demande <b>20 MHz et des sites répartis dans le parc</b> (mâts d'éclairage), voire de la coordination "
            "d'interférences ou la <b>5G privée</b>, avec plus de bande et une meilleure capacité montante (chapitre 8).")
    st.dataframe(t, hide_index=True, width="stretch")
    report_png("s6_dimensionnement.png", "Dimensionnement")


# ----------------------------------------------------------------------------- animation
@st.cache_data
def anim_data(cfg, run):
    m = pd.read_csv(RES / "s4" / f"{cfg}_run{run}_meas.csv")
    ho = pd.read_csv(RES / "s4" / f"{cfg}_run{run}_ho.csv")
    return m, ho


def page_animation():
    st.title("Animation du réseau — mobilité et handovers")
    st.markdown("Rejoue une simulation du **scénario 4** : les AGV roulent le long du terminal et leur couleur "
                "indique la cellule qui les sert. Chaque changement de couleur est un **handover X2**.")
    c1, c2, c3 = st.columns(3)
    algo = c1.selectbox("Algorithme de handover", list(ALGO), index=0, format_func=ALGO.get)
    speed = c2.selectbox("Vitesse des AGV", [30, 15, 5], format_func=lambda v: f"{v} km/h")
    run = c3.selectbox("Graine", list(range(1, 11)))
    cfg = f"{algo}_v{speed}"
    if not (RES / "s4" / f"{cfg}_run{run}_meas.csv").exists():
        st.warning("Cette simulation n'est pas disponible (graine non exécutée).")
        return
    m, ho = anim_data(cfg, run)
    s = m[m.serving == 1].copy()
    s["t"] = s.time.round(1)
    times = np.sort(s.t.unique())
    times = times[:: max(1, len(times) // 160)]
    hs = ho[ho.event == "start"]

    def frame(t):
        d = s[s.t == t]
        lab = [f"AGV{u + 1} · C{c}" for u, c in zip(d.ue, d.cell)]
        return go.Scatter(x=d.x, y=d.y, mode="markers+text", text=lab, textposition="top center",
                          marker=dict(size=16, color=[CELL_COL.get(int(c), "#999") for c in d.cell],
                                      line=dict(color="white", width=1.5)),
                          customdata=d.rsrp_dbm, hovertemplate="%{text}<br>RSRP %{customdata:.1f} dBm<extra></extra>",
                          name="AGV", showlegend=False)

    fig = go.Figure()
    terminal_shapes(fig)
    fig.add_scatter(x=[170, 500, 830], y=[70] * 3, mode="markers+text", text=["eNB1", "eNB2", "eNB3"],
                    textposition="bottom center", marker=dict(symbol="triangle-up", size=20,
                    color=[CELL_COL[1], CELL_COL[2], CELL_COL[3]], line=dict(color="#0b0b0b", width=1)), name="eNodeB")
    def clock(t):  # compteur affiché dans le graphique (mis à jour à chaque image)
        return go.Scatter(x=[500], y=[485], mode="text", hoverinfo="skip", showlegend=False,
                          text=[f"<b>t = {t:.1f} s</b>   —   handovers effectués : <b>{(hs.time <= t).sum()}</b>"],
                          textfont=dict(size=16, color="#0b0b0b"))

    fig.add_trace(frame(times[0]))
    fig.add_trace(clock(times[0]))
    fig.frames = [go.Frame(data=[frame(t), clock(t)], traces=[1, 2], name=f"{t:.1f}") for t in times]
    fig.update_layout(
        height=620, title=f"Algorithme {ALGO[algo]} — AGV à {speed} km/h", showlegend=False,
        template="plotly_white", font=dict(size=13),
        margin=dict(l=10, r=10, t=50, b=130),
        updatemenus=[dict(type="buttons", x=0, y=-0.2, xanchor="left", yanchor="top", direction="left", buttons=[
            dict(label="▶ Lecture", method="animate", args=[None, dict(frame=dict(duration=80, redraw=False), transition=dict(duration=0), fromcurrent=True)]),
            dict(label="⏸ Pause", method="animate", args=[[None], dict(frame=dict(duration=0), mode="immediate")])])],
        sliders=[dict(x=0.22, len=0.78, y=-0.17, yanchor="top", currentvalue=dict(prefix="t = ", suffix=" s"),
                      steps=[dict(method="animate", label=f"{t:.0f}", args=[[f"{t:.1f}"], dict(mode="immediate",
                              frame=dict(duration=0, redraw=True))]) for t in times])])
    st.plotly_chart(fig, width="stretch")
    st.caption("Couleurs : orange = cellule 1, turquoise = cellule 2, rose = cellule 3. "
               "« C2 » = cellule de service. AGV 1 à 3 : voie du quai ; AGV 4 à 6 : allée du parc.")

    st.subheader("Ce que mesure un AGV pendant son trajet")
    ue = st.selectbox("AGV", sorted(m.ue.unique()), format_func=lambda u: f"AGV {u + 1}")
    mu = m[m.ue == ue]
    fig = go.Figure()
    for c in sorted(mu.cell.unique()):
        d = mu[mu.cell == c]
        fig.add_scatter(x=d.time, y=d.rsrp_dbm, mode="lines", name=f"RSRP cellule {c}", line=dict(color=CELL_COL.get(int(c))))
    for t in hs[hs.ue == ue].time:
        fig.add_vline(x=t, line_dash="dash", line_color="#52514e")
    fig.update_layout(xaxis_title="Temps (s)", yaxis_title="RSRP (dBm)", height=330,
                      title="RSRP mesuré des 3 cellules (pointillés : handovers)", **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    pk = RES / "s4" / f"{cfg}_run{run}_pkts.csv"
    if pk.exists():
        p, pm = read_csv(pk), read_csv(RES / "s4" / f"{cfg}_run{run}_portmap.csv")
        port = pm[(pm.ue == ue) & (pm.app == "mission")].port
        d = p[p.port.isin(port)]
        fig = go.Figure(go.Scattergl(x=d.time, y=d.delay_ms, mode="markers", marker=dict(size=3, color=C[0]), name="délai"))
        for t in hs[hs.ue == ue].time:
            fig.add_vline(x=t, line_dash="dash", line_color="#52514e")
        fig.update_layout(xaxis_title="Temps (s)", yaxis_title="Délai (ms)", yaxis_type="log", height=300,
                          title="Délai de chaque paquet du flux de mission (DL)", **LAYOUT)
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Le journal paquet par paquet n'existe que pour les graines 1 à 3.")

    with st.expander("Démonstration NetAnim (application ns-3)"):
        st.markdown("L'animation officielle de ns-3 montre aussi le cœur EPC et les liens S1/X2/SGi. "
                    "Ouvrir ensuite `netanim/port_tanger_med.xml` avec l'icône dossier, puis Play.")
        if st.button("Ouvrir NetAnim"):
            script = ROOT / "netanim" / "lancer_netanim.sh"
            try:
                subprocess.Popen([str(script)])
                st.success("NetAnim s'ouvre dans une nouvelle fenêtre.")
            except OSError:
                st.warning("NetAnim ne peut pas être lancé ici (le script est prévu pour macOS/Linux et "
                           "NetAnim doit être compilé dans `netanim/netanim-src`). Ouvrez "
                           "`netanim/port_tanger_med.xml` dans NetAnim depuis une machine Linux ou macOS.")


# ----------------------------------------------------------------------------- simulateur
SIMS = {
    "S1 — Effet des conteneurs": ("s1_validation", "~5 s"),
    "S2 — Charge des grues": ("s2_charge_grues", "5 à 15 s"),
    "S3 — Ordonnanceurs": ("s3_ordonnanceurs", "~40 s"),
    "S4 — Handover": ("s4_handover", "15 s à 3 min selon la vitesse"),
    "S5 — QoS et bearers": ("s5_qos_bearers", "~15 s"),
    "Bonus — Dimensionnement": ("s6_dimensionnement", "20 à 40 s"),
}


def page_simulateur():
    st.title("Simulateur en direct (ns-3)")
    st.markdown("Lance **une vraie simulation ns-3** avec les paramètres choisis, puis affiche ses résultats. "
                "Idéal pour une démonstration pendant la soutenance.")
    sc = st.selectbox("Scénario", list(SIMS))
    prog, dur = SIMS[sc]
    args = []
    c = st.columns(3)
    if prog == "s1_validation":
        args.append(f"--containers={int(c[0].toggle('Piles de conteneurs', True))}")
    elif prog == "s2_charge_grues":
        args += [f"--nCranes={c[0].slider('Nombre de grues', 1, 10, 4)}",
                 f"--rateMbps={c[1].select_slider('Débit vidéo par grue (Mbit/s)', [4, 8, 15], 8)}"]
    elif prog == "s3_ordonnanceurs":
        args.append(f"--sched={c[0].radio('Ordonnanceur', ['RR', 'PF', 'MT'], 1, horizontal=True)}")
    elif prog == "s4_handover":
        args += [f"--algo={c[0].selectbox('Algorithme', list(ALGO), 1, format_func=ALGO.get)}",
                 f"--speed={c[1].select_slider('Vitesse (km/h)', [5, 15, 30], 30)}"]
    elif prog == "s5_qos_bearers":
        args.append(f"--cfg={c[0].selectbox('Configuration', ['sans_bearers', 'bearers_PF', 'bearers_PSS', 'bearers_CQA'], 3)}")
    else:
        args += [f"--layout={c[0].radio('Placement', ['quai', 'mixte'], horizontal=True)}",
                 f"--nEnb={c[1].select_slider('eNodeB', [1, 2, 3], 3) if True else 3}",
                 f"--rb={c[2].select_slider('Bande (RB)', [25, 50, 100], 50)}"]
    run = c[-1].number_input("Graine", 1, 1000, 1) if prog != "s6_dimensionnement" else 1
    args.append(f"--run={run}")
    if prog == "s6_dimensionnement" and "--layout=mixte" in args and "--nEnb=1" in args:
        st.warning("Le placement « mixte » demande 2 ou 3 eNodeB.")
        return
    st.caption(f"Durée de calcul estimée : {dur}.  Commande : `./ns3 run \"{prog} {' '.join(args)}\"`")
    if st.button("▶ Lancer la simulation", type="primary"):
        exe = BIN / f"ns3.42-{prog}-optimized"
        if not exe.exists():
            st.error(f"Binaire ns-3 introuvable : `{exe}`. ns-3 n'est pas compilé sur cette machine "
                     "(Windows) : le simulateur en direct demande un build Linux/macOS d'ns-3.42, "
                     "ou WSL / Docker. Les pages de résultats fonctionnent sans lui.")
            return
        out = LIVE / datetime.now().strftime("%Y%m%d_%H%M%S")
        t0 = time.time()
        with st.spinner("Simulation ns-3 en cours…"):
            p = subprocess.run([str(BIN / f"ns3.42-{prog}-optimized"), *args, f"--outDir={out}"], cwd=NS3,
                               capture_output=True, text=True)
        if p.returncode != 0:
            st.error("La simulation a échoué :\n\n" + p.stderr[-1500:])
            return
        st.session_state["live"] = (str(out), time.time() - t0, sc)
    if "live" in st.session_state:
        out, dt, name = st.session_state["live"]
        fl = list(Path(out).rglob("*_flows.csv"))
        ue = list(Path(out).rglob("*_ues.csv"))
        if not fl:
            return
        f, u = pd.read_csv(fl[0]), pd.read_csv(ue[0])
        st.success(f"{name} : simulation terminée en {dt:.1f} s.")
        k = st.columns(4)
        k[0].metric("Débit montant écoulé", f"{f[f.dir == 'UL'].thr_kbps.sum() / 1000:.1f} Mbit/s")
        k[1].metric("Débit descendant écoulé", f"{f[f.dir == 'DL'].thr_kbps.sum() / 1000:.1f} Mbit/s")
        k[2].metric("Flux avec pertes ≤ 1 %", f"{100 * (f.loss_pct <= 1).mean():.0f} %")
        k[3].metric("Handovers", int(u.n_ho.sum()))
        f["flux"] = f.label + " · " + f.app + " (" + f.dir + ")"
        fig = go.Figure()
        fig.add_bar(x=f.flux, y=f.offered_kbps / 1000, name="Offert", marker_color="#c9c7bf")
        fig.add_bar(x=f.flux, y=f.thr_kbps / 1000, name="Reçu", marker_color=C[0])
        fig.update_layout(barmode="group", yaxis_title="Mbit/s", height=420, title="Débit par flux", **LAYOUT)
        st.plotly_chart(fig, width="stretch")
        st.dataframe(f[["label", "app", "dir", "offered_kbps", "thr_kbps", "loss_pct", "delay_ms", "jitter_ms", "pct_gt20ms"]]
                     .round(2), hide_index=True, width="stretch")
        st.dataframe(u[["label", "type", "cell", "dist_enb_m", "dl_rsrp_dbm", "dl_sinr_db", "ul_sinr_db", "n_ho"]].round(1),
                     hide_index=True, width="stretch")


# ----------------------------------------------------------------------------- LTE vs NR
NR_DIRS = {"Motif TDD par défaut (60 % montant)": "results_nr",
           "Motif TDD « UL-rich » (90 % montant)": "results_nr_ulrich"}


def _load_all(base, scen):
    files = sorted((base / scen).glob("*_flows.csv"))
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def _s2_per_run(df):
    rows = []
    for (rate, n, run), g in df.groupby(["rate_mbps", "n_cranes", "run"]):
        v = g[(g.app == "video") & g.type.str.startswith("grue")]
        if len(v):
            rows.append({"rate": rate, "n": n, "run": run, "thr": v.thr_kbps.sum() / 1000,
                         "ok": float((v.loss_pct <= 1.0).all()), "p95": v.p95_ms.mean()})
    return pd.DataFrame(rows)


def _supported(pr):
    res = {}
    for rate, g in pr.groupby("rate"):
        best = 0
        for n, gn in sorted(g.groupby("n")):
            if gn.ok.mean() >= 0.9:
                best = n
            else:
                break
        res[rate] = best
    return res


@st.cache_data(show_spinner=False)
def nr_data(nr_dir):
    return {s: (_load_all(RES, s), _load_all(ROOT / nr_dir, s)) for s in ["s1", "s2", "s3"]}


def page_nr():
    header("Comparaison LTE / 5G NR",
           "Comparer LTE (FDD) et 5G NR (TDD, 5G-LENA) sur les mêmes scénarios S1, S2 et S3.",
           "10 MHz à 2,6 GHz, 43/23 dBm, UMa 3GPP, numérologie 30 kHz, 10 graines, IC 95 %.")
    label = st.radio("Motif TDD du NR", list(NR_DIRS), horizontal=True)
    nr_dir = NR_DIRS[label]
    if not (ROOT / nr_dir / "s2").exists():
        st.warning(f"Résultats NR absents : lancez `python3 scripts/run_all_nr.py` (dossier `{nr_dir}/`).")
        return
    D = nr_data(nr_dir)
    st.info("Le LTE bande 7 est **FDD** (10 MHz montant en permanence) ; le NR est **TDD** : le montant n'a droit "
            "qu'à une part du temps. Le motif TDD est le paramètre déterminant de l'écart.")

    st.subheader("S2 — charge montante des grues")
    (l2, n2) = D["s2"]
    if len(l2) and len(n2):
        pl, pn = _s2_per_run(l2), _s2_per_run(n2)
        sl, sn = _supported(pl), _supported(pn)
        st.dataframe(pd.DataFrame({"Débit par grue (Mbit/s)": sorted(sl),
                                   "LTE : grues supportées": [sl[r] for r in sorted(sl)],
                                   "NR : grues supportées": [sn.get(r, 0) for r in sorted(sl)]}),
                     hide_index=True, width="stretch")
        rate = st.radio("Débit par grue (Mbit/s)", sorted(sl), horizontal=True, key="nr_rate")
        fig = go.Figure()
        for lab, pr, col in [("LTE", pl, C[0]), ("NR", pn, C[1])]:
            a = agg(pr[pr.rate == rate], ["n"], "thr")
            fig.add_scatter(x=a.n, y=a.thr, error_y=dict(type="data", array=a.ic95), mode="lines+markers",
                            name=lab, line=dict(color=col))
        fig.update_layout(xaxis_title="Grues dans la cellule", yaxis_title="Débit montant des vidéos (Mbit/s)",
                          height=400, title=f"Débit montant total à {rate:g} Mbit/s par grue", **LAYOUT)
        st.plotly_chart(fig, width="stretch")

    st.subheader("S1 — latence des commandes (descendant)")
    (l1, n1) = D["s1"]
    if len(l1) and len(n1):
        rows = []
        for cfg in sorted(set(l1.config) & set(n1.config)):
            for lab, df in [("LTE", l1), ("NR", n1)]:
                g = df[(df.config == cfg) & (df.app == "commande")]
                m, h = ci95(g.groupby("run").delay_ms.mean())
                rows.append({"Configuration": cfg.replace("_", " "), "Techno": lab, "Délai moyen (ms)": round(m, 2),
                             "IC 95 % (ms)": round(h, 2), "p99 (ms)": round(g.p99_ms.mean(), 2),
                             "Pertes (%)": round(g.loss_pct.mean(), 2)})
        t = pd.DataFrame(rows)
        c1, c2 = st.columns([2, 3])
        c1.dataframe(t, hide_index=True, width="stretch")
        fig = go.Figure()
        for lab, col in [("LTE", C[0]), ("NR", C[1])]:
            s = t[t.Techno == lab]
            fig.add_bar(x=s.Configuration, y=s["Délai moyen (ms)"], error_y=dict(type="data", array=s["IC 95 % (ms)"]),
                        name=lab, marker_color=col)
        fig.update_layout(barmode="group", yaxis_title="Délai moyen (ms)", height=330, **LAYOUT)
        c2.plotly_chart(fig, width="stretch")

    st.subheader("S3 — ordonnanceurs (20 UE × 30 Mbit/s, descendant)")
    (l3, n3) = D["s3"]
    if len(l3) and len(n3):
        if "ulrich" in nr_dir:
            st.warning("Avec ce motif (10 % de slots descendants), S3 n'est pas représentatif : "
                       "utilisez le motif par défaut pour comparer les ordonnanceurs.")
        rows = []
        for s in ["RR", "PF", "MT"]:
            for lab, df in [("LTE", l3), ("NR", n3)]:
                g = df[df.config == s]
                if g.empty:
                    continue
                tot = g.groupby("run").thr_kbps.sum() / 1000
                edge = g.groupby("run")[["thr_kbps"]].apply(lambda x: x.nsmallest(4, "thr_kbps").thr_kbps.mean())
                m, h = ci95(tot)
                rows.append({"Ordonnanceur": s, "Techno": lab, "Débit total (Mbit/s)": round(m, 1),
                             "IC 95 %": round(h, 1), "Bord de cellule (kbit/s)": round(edge.mean())})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    for f in ["comparaison_s2_lte_nr" + ("_ulrich" if "ulrich" in nr_dir else "") + ".png"]:
        report_png(f, "Débit montant LTE vs NR (S2)")


# ----------------------------------------------------------------------------- synthèse
def page_synthese():
    st.title("Synthèse et limites du modèle")
    st.table(pd.DataFrame({
        "Scénario": ["S0 Couverture", "S1 Conteneurs", "S2 Grues", "S3 Ordonnanceurs", "S4 Handover", "S5 QoS", "Bonus"],
        "Résultat clé": [
            "Depuis le quai, seuls 4 à 11 % du parc sont en visibilité directe",
            "−20 à −28 dB de RSRP derrière les piles ; le sens montant est le lien limitant",
            "10 MHz : 5 grues à 4 Mbit/s, 3 à 8 Mbit/s, 1 à 15 Mbit/s (~34 Mbit/s montants max)",
            "PF : meilleur compromis (31,8 Mbit/s, Jain 0,94) ; MT affame le bord de cellule",
            "A3 3 dB / 256 ms : 0 ping-pong, ~1 % de pertes ; trop fort = handover tardif",
            "Bearers dédiés : commandes de 353 ms à 6,6 ms (4 ms avec CQA), 0 % > 20 ms",
            "Aucune configuration ne sert toute la charge : 20 MHz + sites dans le parc, ou 5G privée"]}))
    st.subheader("Limites du modèle simulé")
    st.markdown(
        "- Piles de conteneurs modélisées par des blocs : pas de réflexions sur le métal, pas de diffraction détaillée.\n"
        "- Zone type de terminal, pas le plan exact de Tanger Med ; aucun réseau LTE privé n'y est documenté publiquement.\n"
        "- Trafic vidéo à débit constant (UDP), débits pris comme hypothèses encadrées par les cas réels [37], [38].\n"
        "- L'ordonnancement montant de ns-3 est le même pour tous les ordonnanceurs, d'où le sens descendant au S3.\n"
        "- Un bug connu de ns-3 (tampon HARQ après un handover avec RRC réel) a interrompu une exécution du S4, "
        "remplacée par une autre graine.\n"
        "- Module LTE uniquement : la migration vers la 5G privée s'appuie sur 5G-LENA [35], [36].")
    syn = RES / "synthese.md"
    if syn.exists():
        st.download_button("Télécharger toutes les synthèses (Markdown)", syn.read_bytes(), "synthese.md")


# ============================================================================= menu
PAGES = {
    "Accueil": page_accueil,
    "S0 · Couverture": page_s0,
    "S1 · Effet des conteneurs": page_s1,
    "S2 · Charge des grues": page_s2,
    "S3 · Ordonnanceurs": page_s3,
    "S4 · Handover": page_s4,
    "S5 · QoS et bearers": page_s5,
    "Bonus · Dimensionnement": page_s6,
    "5G NR · Comparaison LTE/NR": page_nr,
    "Animation du réseau": page_animation,
    "Simulateur en direct": page_simulateur,
    "Synthèse et limites": page_synthese,
}
with st.sidebar:
    st.markdown("### 📡 LTE privé — Tanger Med")
    choice = st.radio("Menu", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption("ns-3.42 · LENA · 10 graines · IC 95 %")
PAGES[choice]()
