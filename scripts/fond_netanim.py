#!/usr/bin/env python3
"""Image de fond NetAnim : plan du terminal, 1 pixel = 1 mètre, origine (0, -20) en haut à gauche.
NetAnim dessine l'axe y vers le bas : la mer (y < 0) apparaît donc en haut de l'écran."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp

out = Path(__file__).resolve().parent.parent / "netanim" / "fond_terminal.png"
W, H = 1000, 520
fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(500, -20)  # y vers le bas, comme NetAnim
ax.axis("off")
ax.add_patch(mp.Rectangle((0, -20), W, 20, color="#9ec5f4"))          # mer
ax.add_patch(mp.Rectangle((0, 0), W, 100, color="#ecebe6"))           # quai / zone de manutention
ax.add_patch(mp.Rectangle((0, 100), W, 400, color="#f4f3ef"))         # parc
for y0, y1 in [(100, 260), (290, 450)]:
    for k in range(19):
        ax.add_patch(mp.Rectangle((25 + 50 * k, y0), 30, y1 - y0, color="#c9c7bf", ec="#8f8d86", lw=0.5))
ax.text(8, -8, "MER - poste a quai", fontsize=9, color="#184f95", va="center")
ax.text(8, 50, "QUAI", fontsize=9, color="#52514e", va="center")
ax.text(8, 275, "allee centrale", fontsize=8, color="#52514e", va="center")
# Légende des couleurs (voie arrière, y 455-500)
items = [("#e34948", "eNodeB"), ("#2a78d6", "Grue STS/RTG"), ("#6250d6", "Camera"),
         ("#eda100", "Capteur IoT"), ("#008300", "PTT docker"), ("#eb6834", "AGV en cellule 1"),
         ("#1baf7a", "AGV en cellule 2"), ("#e87ba4", "AGV en cellule 3")]
ax.add_patch(mp.Rectangle((0, 455), W, 45, color="white", alpha=0.9))
for i, (c, t) in enumerate(items):
    x = 15 + 122 * i
    ax.add_patch(mp.Circle((x, 477), 6, color=c))
    ax.text(x + 10, 477, t, fontsize=7.5, color="#0b0b0b", va="center")
fig.savefig(out, dpi=100, facecolor="white")
print(out)
