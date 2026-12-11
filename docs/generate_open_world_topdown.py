from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch, Polygon
from matplotlib.lines import Line2D

OUT = Path(__file__).resolve().parent
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

# Coordinates are in metres and match scripts/world_expansion.gd.
WORLD_W, WORLD_H = 9000, 8500

regional = {
    "West belt": [(-4300, -3300), (-4480, -1500), (-4490, 450), (-4300, 2100), (-3700, 4000)],
    "East belt": [(3700, -4000), (4300, -2200), (4490, -500), (4480, 1600), (4200, 4050)],
    "South coastal highway": [(-3700, 4000), (-1900, 4180), (0, 4210), (2100, 4180), (4200, 4050)],
    "North mountain highway": [(-4300, -3300), (-2200, -4100), (0, -4160), (2200, -4100), (3700, -4000)],
    "Port to belt": [(-545, -70), (-900, -260), (-1450, -620), (-2350, -1050), (-4300, -1500)],
    "Airport to belt": [(472, -10), (760, -140), (1350, -520), (2300, -1250), (4300, -2200)],
    "City to south": [(0, 108), (0, 620), (0, 1450), (0, 2500), (0, 4210)],
    "City to north": [(0, -116), (0, -650), (0, -1500), (0, -2500), (0, -4160)],
}

local = {
    "City-port road": [(-90, -4), (-185, -12), (-290, -46), (-370, -70)],
    "Port bridge": [(-350, -70), (-385, -70), (-418, -70), (-487, -70), (-519, -70), (-545, -70)],
    "City-airport highway": [(92, 1), (190, 2), (300, -18), (402, -40)],
    "Airport access": [(402, -40), (448, -40), (472, -10)],
    "North snowy road": [(0, -116), (-2, -220), (6, -300), (7, -375), (5, -474)],
    "Desert race road": [(105, 106), (105, 162), (192, 182), (270, 223), (335, 270), (390, 292)],
}

places = {
    "Winter district": (5, -425, "#a9d6e5"),
    "Mountain base": (365, -425, "#778da9"),
    "Port / harbour": (-430, -74, "#168aad"),
    "Old town": (-202, 116, "#e9c46a"),
    "Downtown": (35, -22, "#f4a261"),
    "Rich quarter": (180, 117, "#e76f51"),
    "Airport": (438, -42, "#90be6d"),
    "Desert race hub": (390, 285, "#d4a373"),
}


def style_ax(ax, title, xlim, ylim):
    ax.set_facecolor("#0b1320")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("East / West (metres)", color="#dce8f2")
    ax.set_ylabel("North / South (metres)", color="#dce8f2")
    ax.set_title(title, color="white", fontsize=20, weight="bold", pad=16)
    ax.grid(True, color="#294157", alpha=0.35, linewidth=0.7)
    ax.tick_params(colors="#b8c8d8")
    for spine in ax.spines.values():
        spine.set_color("#3d5a73")


def draw_map(path, zoom=False):
    fig, ax = plt.subplots(figsize=(14, 12), dpi=180)
    if zoom:
        xlim, ylim = (-700, 700), (-650, 550)
        title = "WISE CITY RP — Core connection plan"
    else:
        xlim, ylim = (-4700, 4700), (-4500, 4500)
        title = "WISE CITY RP — Seamless Open World 9 x 8.5 km"
    style_ax(ax, title, xlim, ylim)

    # The single continuous landmass.
    if not zoom:
        ax.add_patch(Rectangle((-4500, -4250), WORLD_W, WORLD_H,
                               facecolor="#1b4332", edgecolor="#8fd694", linewidth=2.5,
                               alpha=0.72, zorder=0))
        ax.text(0, 4350, "ONE CONTINUOUS WORLD ROOT: OpenWorld", color="#c7f9cc",
                ha="center", va="top", fontsize=12, weight="bold")

    # Water at the western port.
    ax.add_patch(Ellipse((-535, -82), 185, 170, facecolor="#168aad", edgecolor="#76c7d8",
                         alpha=0.8, zorder=1))

    # Regional roads under local roads.
    for name, points in regional.items():
        xs, ys = zip(*points)
        ax.plot(xs, ys, color="#d9d9d9", linewidth=5.0 if "belt" in name or "highway" in name else 3.8,
                alpha=0.95, solid_capstyle="round", zorder=2)
        ax.plot(xs, ys, color="#5c677d", linewidth=1.6, alpha=0.9, zorder=3)

    for name, points in local.items():
        xs, ys = zip(*points)
        color = "#ffe082" if "bridge" in name else "#f6bd60"
        ax.plot(xs, ys, color=color, linewidth=4.5 if "bridge" in name else 2.8,
                solid_capstyle="round", zorder=4)
        if "bridge" in name:
            ax.plot(xs, ys, color="#8d5524", linewidth=1.1, linestyle=(0, (5, 4)), zorder=5)

    # District footprints / authored content zones.
    zones = [
        (-285, -120, 170, 190, "Port industrial"),
        (-270, 65, 140, 130, "Old town"),
        (-55, -115, 180, 185, "Downtown"),
        (125, 55, 150, 145, "Rich quarter"),
        (360, -140, 170, 220, "Airport"),
        (315, 205, 165, 145, "Desert race"),
        (-55, -505, 155, 150, "Winter"),
        (280, -510, 180, 170, "Mountain base"),
    ]
    for x, y, w, h, label in zones:
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#ffffff", edgecolor="#d9ed92",
                               linewidth=1.2, alpha=0.08, zorder=1))
        if zoom or not (abs(x) > 1000 or abs(y) > 1000):
            ax.text(x + w / 2, y + h - 8, label, color="#e9f5db", fontsize=8,
                    ha="center", va="top", zorder=8)

    # Main places and labels.
    for label, (x, y, color) in places.items():
        if zoom or (xlim[0] <= x <= xlim[1] and ylim[0] <= y <= ylim[1]):
            ax.scatter([x], [y], s=170 if zoom else 115, c=color, edgecolors="white",
                       linewidths=1.5, zorder=10)
            ax.text(x, y + (42 if zoom else 65), label, color="white", fontsize=10 if zoom else 8.5,
                    ha="center", va="bottom", weight="bold", zorder=11,
                    bbox=dict(boxstyle="round,pad=0.28", facecolor="#0b1320", alpha=0.78,
                              edgecolor=color, linewidth=0.8))

    # Connection callouts.
    if zoom:
        ax.annotate("Marine bridge", xy=(-490, -70), xytext=(-600, 260),
                    color="#ffe082", fontsize=10, arrowprops=dict(arrowstyle="->", color="#ffe082"),
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="#0b1320", alpha=0.85))
        ax.annotate("Airport highway", xy=(350, -30), xytext=(430, 310),
                    color="#f6bd60", fontsize=10, arrowprops=dict(arrowstyle="->", color="#f6bd60"),
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="#0b1320", alpha=0.85))
        ax.text(0, -610, "No map seam | no sector loading | all content is under OpenWorld",
                color="#c7f9cc", ha="center", fontsize=11, weight="bold")

    legend = [
        Line2D([0], [0], color="#d9d9d9", lw=5, label="Regional highway"),
        Line2D([0], [0], color="#f6bd60", lw=4, label="City road"),
        Line2D([0], [0], color="#ffe082", lw=4, label="Bridge"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#f4a261", label="District", markersize=9),
    ]
    leg = ax.legend(handles=legend, loc="lower left", frameon=True, facecolor="#101d2e",
                    edgecolor="#3d5a73", labelcolor="white", fontsize=9)
    for txt in leg.get_texts():
        txt.set_color("white")

    fig.text(0.5, 0.018, "Schematic based on current Godot world coordinates — not a final satellite render",
             ha="center", color="#9fb3c8", fontsize=8)
    fig.tight_layout(rect=(0, 0.035, 1, 0.98))
    fig.savefig(path, facecolor="#0b1320", bbox_inches="tight")
    plt.close(fig)


draw_map(OUT / "open_world_topdown.png", zoom=False)
draw_map(OUT / "open_world_core_connections.png", zoom=True)
print("created", OUT / "open_world_topdown.png")
print("created", OUT / "open_world_core_connections.png")
