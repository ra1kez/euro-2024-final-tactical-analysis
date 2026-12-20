from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mplsoccer import Pitch
from statsbombpy import sb

# ---------------------------------------------------------
# 0. LOAD UEFA EURO 2024 FINAL (SPAIN VS. ENGLAND)
# ---------------------------------------------------------
print("Fetching Euro 2024 Final data from StatsBomb...")
euro_matches = sb.matches(competition_id=55, season_id=282)
final_row = euro_matches[euro_matches["competition_stage"] == "Final"].iloc[0]
MATCH_ID = final_row["match_id"]

HOME = final_row["home_team"]  # Spain
AWAY = final_row["away_team"]  # England
print(
    f"Loaded: {HOME} {final_row['home_score']} - {final_row['away_score']} {AWAY} (match_id={MATCH_ID})"
)

events = sb.events(match_id=MATCH_ID)

# Unpack [x, y] coordinate lists safely (handles NaN on non-ball events)
locs = pd.DataFrame(
    events["location"]
    .apply(lambda v: v if isinstance(v, list) else [np.nan, np.nan])
    .tolist(),
    index=events.index,
    columns=["x", "y"],
)
events["x"] = locs["x"]
events["y"] = locs["y"]

end_locs = pd.DataFrame(
    events["pass_end_location"]
    .apply(lambda v: v if isinstance(v, list) else [np.nan, np.nan])
    .tolist(),
    index=events.index,
    columns=["end_x", "end_y"],
)
events["end_x"] = end_locs["end_x"]
events["end_y"] = end_locs["end_y"]

# Save all generated chart exports inside the repository's visualisations folder.
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "visualisations"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Styling palette (dark charcoal editorial aesthetic for your PDF)
BG_COLOR = "#0e1117"
PITCH_COLOR = "#161b22"
LINE_COLOR = "#4b5563"
SPAIN_COLOR = "#e63946"
ENGLAND_COLOR = "#3b82f6"
TEXT_COLOR = "#f3f4f6"

# Map StatsBomb maternal surnames to recognizable jersey names
FULL_NAME_MAP = {
    "Unai Simón Mendibil": "Unai Simón",
    "Marc Cucurella Saseta": "Cucurella",
    "Rodrigo Hernández Cascante": "Rodri",
    "Lamine Yamal Nasraoui Ebana": "Yamal",
    "Nicholas Williams Arthuer": "Williams",
    "Mikel Oyarzabal Ugarte": "Oyarzabal",
    "Daniel Carvajal Ramos": "Carvajal",
    "Daniel Olmo Carvajal": "Olmo",
    "Álvaro Borja Morata Martín": "Morata",
    "Fabián Ruiz Peña": "Fabián",
}


def clean_name(full_name):
    return FULL_NAME_MAP.get(full_name, full_name.split()[-1])


# ---------------------------------------------------------
# VISUAL 1: PASSING NETWORK (SPAIN - BEFORE 1ST SUB)
# ---------------------------------------------------------
print("Generating Visual 1: Passing Network...")
first_sub_min = events[
    (events["type"] == "Substitution") & (events["team"] == HOME)
]["minute"].min()

passes = events[
    (events["type"] == "Pass")
    & (events["team"] == HOME)
    & (events["pass_outcome"].isna())  # completed passes only
    & (events["minute"] < first_sub_min)
].copy()

passes["recipient"] = passes["pass_recipient"]
avg_locs = (
    passes.groupby("player")
    .agg(x=("x", "mean"), y=("y", "mean"), count=("x", "count"))
    .reset_index()
)

# Pass counts between player pairs (undirected for clean network lines)
pass_pairs = passes.dropna(subset=["recipient"]).copy()
pass_pairs["pair"] = pass_pairs.apply(
    lambda r: tuple(sorted([r["player"], r["recipient"]])), axis=1
)
pass_between = pass_pairs.groupby("pair").size().reset_index(name="pass_count")
pass_between = pass_between[
    pass_between["pass_count"] >= 3
]  # filter out 1-2 pass noise

pitch = Pitch(
    pitch_type="statsbomb",
    pitch_color=PITCH_COLOR,
    line_color=LINE_COLOR,
    line_zorder=1,
)
fig, ax = pitch.draw(figsize=(10, 7))
fig.patch.set_facecolor(BG_COLOR)

# Draw passing links
max_passes = pass_between["pass_count"].max()
for _, row in pass_between.iterrows():
    p1, p2 = row["pair"]
    if p1 in avg_locs["player"].values and p2 in avg_locs["player"].values:
        x1, y1 = avg_locs.loc[avg_locs["player"] == p1, ["x", "y"]].values[0]
        x2, y2 = avg_locs.loc[avg_locs["player"] == p2, ["x", "y"]].values[0]
        lw = (row["pass_count"] / max_passes) * 8.0
        alpha = 0.25 + (row["pass_count"] / max_passes) * 0.65
        pitch.lines(
            x1,
            y1,
            x2,
            y2,
            lw=lw,
            color="#f87171",
            alpha=alpha,
            zorder=2,
            ax=ax,
        )

# Draw player nodes
max_count = avg_locs["count"].max()
node_sizes = (avg_locs["count"] / max_count) * 900 + 250
pitch.scatter(
    avg_locs["x"],
    avg_locs["y"],
    s=node_sizes,
    color=SPAIN_COLOR,
    edgecolors="white",
    linewidth=1.5,
    zorder=3,
    ax=ax,
)

# Clean jersey-name labels
for _, row in avg_locs.iterrows():
    short_name = clean_name(row["player"])
    ax.text(
        row["x"],
        row["y"],
        short_name,
        color="white",
        fontsize=8.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=4,
    )

fig.suptitle(
    f"{HOME} Passing Network (Minutes 0–{int(first_sub_min)})",
    color=TEXT_COLOR,
    fontsize=16,
    fontweight="bold",
    y=0.96,
)
ax.set_title(
    "UEFA Euro 2024 Final | Line width = completed passes (min. 3) | Node size = pass volume",
    color="#9ca3af",
    fontsize=10,
    pad=10,
)
plt.savefig(
    OUTPUT_DIR / "1_pass_network_spain.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=BG_COLOR,
)
plt.close()

# ---------------------------------------------------------
# VISUAL 2: EXPECTED THREAT (xT) PROGRESSION HEATMAP (SPAIN)
# ---------------------------------------------------------
print("Generating Visual 2: Expected Threat (xT) Heatmap...")
# Standard Karun Singh 12x8 xT grid (attacking left -> right)
XT_GRID = np.array(
    [
        [
            0.00638303,
            0.00779616,
            0.00844854,
            0.00977659,
            0.01126267,
            0.01248344,
            0.01473596,
            0.0174506,
            0.02122129,
            0.02756312,
            0.03485072,
            0.0379259,
        ],
        [
            0.00750072,
            0.00878589,
            0.00942382,
            0.0105949,
            0.01214719,
            0.0138454,
            0.01611813,
            0.01870347,
            0.02401521,
            0.02953272,
            0.04066992,
            0.04647721,
        ],
        [
            0.0088799,
            0.00977745,
            0.01001304,
            0.01110462,
            0.01269174,
            0.01429128,
            0.01685596,
            0.01935132,
            0.0241224,
            0.02855202,
            0.05491138,
            0.06442595,
        ],
        [
            0.00941056,
            0.01082722,
            0.01016549,
            0.01132376,
            0.01262646,
            0.01484598,
            0.01689528,
            0.0199707,
            0.02385149,
            0.03511326,
            0.10805102,
            0.25745362,
        ],
        [
            0.00941056,
            0.01082722,
            0.01016549,
            0.01132376,
            0.01262646,
            0.01484598,
            0.01689528,
            0.0199707,
            0.02385149,
            0.03511326,
            0.10805102,
            0.25745362,
        ],
        [
            0.0088799,
            0.00977745,
            0.01001304,
            0.01110462,
            0.01269174,
            0.01429128,
            0.01685596,
            0.01935132,
            0.0241224,
            0.02855202,
            0.05491138,
            0.06442595,
        ],
        [
            0.00750072,
            0.00878589,
            0.00942382,
            0.0105949,
            0.01214719,
            0.0138454,
            0.01611813,
            0.01870347,
            0.02401521,
            0.02953272,
            0.04066992,
            0.04647721,
        ],
        [
            0.00638303,
            0.00779616,
            0.00844854,
            0.00977659,
            0.01126267,
            0.01248344,
            0.01473596,
            0.0174506,
            0.02122129,
            0.02756312,
            0.03485072,
            0.0379259,
        ],
    ]
)

n_rows, n_cols = XT_GRID.shape
all_spain_passes = (
    events[
        (events["type"] == "Pass")
        & (events["team"] == HOME)
        & (events["pass_outcome"].isna())
    ]
    .dropna(subset=["x", "y", "end_x", "end_y"])
    .copy()
)

# Clip coordinates into bin indices
all_spain_passes["x1_bin"] = np.clip(
    (all_spain_passes["x"] / 120 * n_cols).astype(int), 0, n_cols - 1
)
all_spain_passes["y1_bin"] = np.clip(
    (all_spain_passes["y"] / 80 * n_rows).astype(int), 0, n_rows - 1
)
all_spain_passes["x2_bin"] = np.clip(
    (all_spain_passes["end_x"] / 120 * n_cols).astype(int), 0, n_cols - 1
)
all_spain_passes["y2_bin"] = np.clip(
    (all_spain_passes["end_y"] / 80 * n_rows).astype(int), 0, n_rows - 1
)

all_spain_passes["xT_diff"] = (
    XT_GRID[all_spain_passes["y2_bin"], all_spain_passes["x2_bin"]]
    - XT_GRID[all_spain_passes["y1_bin"], all_spain_passes["x1_bin"]]
)

# Accumulate positive xT generated from each start zone
xt_pos = all_spain_passes[all_spain_passes["xT_diff"] > 0]
xt_heatmap = np.zeros((n_rows, n_cols))
for _, r in xt_pos.iterrows():
    xt_heatmap[int(r["y1_bin"]), int(r["x1_bin"])] += r["xT_diff"]

pitch = Pitch(
    pitch_type="statsbomb",
    pitch_color=PITCH_COLOR,
    line_color=LINE_COLOR,
    line_zorder=2,
)
fig, ax = pitch.draw(figsize=(10, 7))
fig.patch.set_facecolor(BG_COLOR)

# Plot xT grid overlay
pcm = ax.imshow(
    xt_heatmap,
    extent=[0, 120, 80, 0],
    origin="upper",
    cmap="magma",
    alpha=0.82,
    zorder=1,
)
cbar = fig.colorbar(pcm, ax=ax, shrink=0.65, pad=0.02)
cbar.set_label("Positive xT Generated (Pass Origins)", color=TEXT_COLOR)
cbar.ax.yaxis.set_tick_params(color=TEXT_COLOR)
plt.setp(plt.getp(cbar.ax.axes, "yticklabels"), color=TEXT_COLOR)

total_xt = xt_pos["xT_diff"].sum()
fig.suptitle(
    f"{HOME} Expected Threat (xT) Pass Creation Zones",
    color=TEXT_COLOR,
    fontsize=16,
    fontweight="bold",
    y=0.96,
)
ax.set_title(
    f"Total positive xT from passes: {total_xt:.2f} | Brighter zones = highest threat progression origins",
    color="#9ca3af",
    fontsize=10,
    pad=10,
)
plt.savefig(
    OUTPUT_DIR / "2_xt_heatmap_spain.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR
)
plt.close()

# ---------------------------------------------------------
# VISUAL 3: SHOT MAP & CUMULATIVE xG TIMELINE
# ---------------------------------------------------------
print("Generating Visual 3: Shot Map & xG Timeline...")
shots = events[events["type"] == "Shot"].copy()
shots["xg"] = shots["shot_statsbomb_xg"].fillna(0)
shots["is_goal"] = shots["shot_outcome"] == "Goal"

fig = plt.figure(figsize=(14, 6.5), facecolor=BG_COLOR)
gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1])

# Left panel: Shot Map (Spain right side, England mirrored left side)
ax1 = fig.add_subplot(gs[0])
pitch = Pitch(
    pitch_type="statsbomb", pitch_color=PITCH_COLOR, line_color=LINE_COLOR
)
pitch.draw(ax=ax1)

for team, color, flip in [
    (HOME, SPAIN_COLOR, False),
    (AWAY, ENGLAND_COLOR, True),
]:
    ts = shots[shots["team"] == team]
    sx = 120 - ts["x"] if flip else ts["x"]
    sy = 80 - ts["y"] if flip else ts["y"]
    goals = ts["is_goal"]

    # Non-goal shots
    pitch.scatter(
        sx[~goals],
        sy[~goals],
        s=ts.loc[~goals, "xg"] * 1200 + 40,
        color=color,
        alpha=0.55,
        edgecolors="white",
        linewidth=0.8,
        ax=ax1,
        label=f"{team} Shot",
    )
    # Goals (bright star highlight)
    pitch.scatter(
        sx[goals],
        sy[goals],
        s=ts.loc[goals, "xg"] * 1200 + 120,
        color=color,
        edgecolors="#facc15",
        linewidth=2.2,
        marker="*",
        zorder=5,
        ax=ax1,
        label=f"{team} Goal",
    )

ax1.set_title(
    f"Shot Map  |  {HOME}: {shots[shots['team']==HOME]['xg'].sum():.2f} xG  vs  {AWAY}: {shots[shots['team']==AWAY]['xg'].sum():.2f} xG",
    color=TEXT_COLOR,
    fontsize=12,
    fontweight="bold",
    pad=10,
)
ax1.legend(
    loc="lower center",
    ncol=2,
    facecolor=BG_COLOR,
    edgecolor=LINE_COLOR,
    labelcolor=TEXT_COLOR,
    fontsize=8.5,
)

# Right panel: Cumulative xG Step Timeline
ax2 = fig.add_subplot(gs[1])
ax2.set_facecolor(PITCH_COLOR)
for team, color in [(HOME, SPAIN_COLOR), (AWAY, ENGLAND_COLOR)]:
    ts = shots[shots["team"] == team].sort_values("minute")
    mins = [0] + ts["minute"].tolist() + [95]
    cxg = [0] + ts["xg"].cumsum().tolist() + [ts["xg"].sum()]
    ax2.step(mins, cxg, where="post", color=color, linewidth=2.5, label=team)

    # Mark goals on timeline with clean jersey names
    for _, g in ts[ts["is_goal"]].iterrows():
        y_val = ts[ts["minute"] <= g["minute"]]["xg"].sum()
        ax2.scatter(
            g["minute"],
            y_val,
            color="#facc15",
            edgecolors=color,
            s=110,
            zorder=5,
        )
        ax2.annotate(
            f"{clean_name(g['player'])} ({int(g['minute'])}')",
            xy=(g["minute"], y_val),
            xytext=(g["minute"] - 16, y_val + 0.12),
            color=TEXT_COLOR,
            fontsize=8.5,
            fontweight="bold",
        )

ax2.set_xlim(0, 96)
ax2.set_ylim(0, max(shots.groupby("team")["xg"].sum().max() + 0.4, 2.0))
ax2.set_xlabel("Minute", color=TEXT_COLOR, fontsize=10)
ax2.set_ylabel("Cumulative Expected Goals (xG)", color=TEXT_COLOR, fontsize=10)
ax2.set_title(
    "Cumulative xG Momentum Timeline",
    color=TEXT_COLOR,
    fontsize=12,
    fontweight="bold",
    pad=10,
)
ax2.tick_params(colors=TEXT_COLOR)
for spine in ax2.spines.values():
    spine.set_color(LINE_COLOR)
ax2.grid(color=LINE_COLOR, linestyle="--", alpha=0.35)
ax2.legend(facecolor=BG_COLOR, edgecolor=LINE_COLOR, labelcolor=TEXT_COLOR)

fig.suptitle(
    f"UEFA Euro 2024 Final: {HOME} 2–1 {AWAY} — Chance Quality & Momentum",
    color=TEXT_COLOR,
    fontsize=15,
    fontweight="bold",
    y=0.98,
)
plt.savefig(
    OUTPUT_DIR / "3_shotmap_xg_timeline.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR
)
plt.close()

# ---------------------------------------------------------
# VISUAL 4: DEFENSIVE ACTIONS & BALL RECOVERY MAP
# ---------------------------------------------------------
print("Generating Visual 4: Defensive Actions Map...")
def_types = ["Pressure", "Interception", "Ball Recovery", "Duel"]
def_events = events[events["type"].isin(def_types)].dropna(subset=["x", "y"])

fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor=BG_COLOR)
for ax, (team, color) in zip(
    axes, [(HOME, SPAIN_COLOR), (AWAY, ENGLAND_COLOR)]
):
    pitch = Pitch(
        pitch_type="statsbomb", pitch_color=PITCH_COLOR, line_color=LINE_COLOR
    )
    pitch.draw(ax=ax)
    td = def_events[def_events["team"] == team]
    pitch.kdeplot(
        td["x"],
        td["y"],
        ax=ax,
        fill=True,
        levels=15,
        thresh=0.25,
        cut=0,
        cmap="Reds" if team == HOME else "Blues",
        alpha=0.65,
        zorder=1,
    )
    pitch.scatter(
        td["x"],
        td["y"],
        s=14,
        color="white",
        alpha=0.35,
        zorder=2,
        ax=ax,
    )
    ax.set_title(
        f"{team} Defensive Actions & Pressing Zones (n={len(td)})",
        color=TEXT_COLOR,
        fontsize=11.5,
        fontweight="bold",
        pad=10,
    )

fig.suptitle(
    "Pressing Height & Ball Recovery Structure (Attacking Left → Right)",
    color=TEXT_COLOR,
    fontsize=15,
    fontweight="bold",
    y=0.98,
)
plt.savefig(
    OUTPUT_DIR / "4_defensive_actions_pressing.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=BG_COLOR,
)
plt.close()

# ---------------------------------------------------------
# VISUAL 5: PASSING NETWORK (ENGLAND - BEFORE 1ST SUB)
# ---------------------------------------------------------
print("Generating Visual 5: England Passing Network...")
first_sub_eng = events[
    (events["type"] == "Substitution") & (events["team"] == AWAY)
]["minute"].min()

eng_passes = events[
    (events["type"] == "Pass")
    & (events["team"] == AWAY)
    & (events["pass_outcome"].isna())  # completed passes only
    & (events["minute"] < first_sub_eng)
].copy()

eng_passes["recipient"] = eng_passes["pass_recipient"]
eng_avg_locs = (
    eng_passes.groupby("player")
    .agg(x=("x", "mean"), y=("y", "mean"), count=("x", "count"))
    .reset_index()
)

eng_pairs = eng_passes.dropna(subset=["recipient"]).copy()
eng_pairs["pair"] = eng_pairs.apply(
    lambda r: tuple(sorted([r["player"], r["recipient"]])), axis=1
)
eng_between = eng_pairs.groupby("pair").size().reset_index(name="pass_count")
eng_between = eng_between[eng_between["pass_count"] >= 3]

pitch = Pitch(
    pitch_type="statsbomb",
    pitch_color=PITCH_COLOR,
    line_color=LINE_COLOR,
    line_zorder=1,
)
fig, ax = pitch.draw(figsize=(10, 7))
fig.patch.set_facecolor(BG_COLOR)

max_eng_passes = eng_between["pass_count"].max()
for _, row in eng_between.iterrows():
    p1, p2 = row["pair"]
    if (
        p1 in eng_avg_locs["player"].values
        and p2 in eng_avg_locs["player"].values
    ):
        x1, y1 = eng_avg_locs.loc[
            eng_avg_locs["player"] == p1, ["x", "y"]
        ].values[0]
        x2, y2 = eng_avg_locs.loc[
            eng_avg_locs["player"] == p2, ["x", "y"]
        ].values[0]
        lw = (row["pass_count"] / max_eng_passes) * 8.0
        alpha = 0.25 + (row["pass_count"] / max_eng_passes) * 0.65
        pitch.lines(
            x1,
            y1,
            x2,
            y2,
            lw=lw,
            color="#60a5fa",
            alpha=alpha,
            zorder=2,
            ax=ax,
        )

max_eng_count = eng_avg_locs["count"].max()
eng_node_sizes = (eng_avg_locs["count"] / max_eng_count) * 900 + 250
pitch.scatter(
    eng_avg_locs["x"],
    eng_avg_locs["y"],
    s=eng_node_sizes,
    color=ENGLAND_COLOR,
    edgecolors="white",
    linewidth=1.5,
    zorder=3,
    ax=ax,
)

for _, row in eng_avg_locs.iterrows():
    short_name = row["player"].split()[-1]
    ax.text(
        row["x"],
        row["y"],
        short_name,
        color="white",
        fontsize=8.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=4,
    )

fig.suptitle(
    f"{AWAY} Passing Network (Minutes 0–{int(first_sub_eng)})",
    color=TEXT_COLOR,
    fontsize=16,
    fontweight="bold",
    y=0.96,
)
ax.set_title(
    "UEFA Euro 2024 Final | Line width = completed passes (min. 3) | Node size = pass volume",
    color="#9ca3af",
    fontsize=10,
    pad=10,
)
plt.savefig(
    OUTPUT_DIR / "5_pass_network_england.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=BG_COLOR,
)
plt.close()

# ---------------------------------------------------------
# VISUAL 6: EXPECTED THREAT (xT) PROGRESSION HEATMAP (ENGLAND)
# ---------------------------------------------------------
print("Generating Visual 6: England Expected Threat (xT) Heatmap...")
all_eng_passes = (
    events[
        (events["type"] == "Pass")
        & (events["team"] == AWAY)
        & (events["pass_outcome"].isna())
    ]
    .dropna(subset=["x", "y", "end_x", "end_y"])
    .copy()
)

all_eng_passes["x1_bin"] = np.clip(
    (all_eng_passes["x"] / 120 * n_cols).astype(int), 0, n_cols - 1
)
all_eng_passes["y1_bin"] = np.clip(
    (all_eng_passes["y"] / 80 * n_rows).astype(int), 0, n_rows - 1
)
all_eng_passes["x2_bin"] = np.clip(
    (all_eng_passes["end_x"] / 120 * n_cols).astype(int), 0, n_cols - 1
)
all_eng_passes["y2_bin"] = np.clip(
    (all_eng_passes["end_y"] / 80 * n_rows).astype(int), 0, n_rows - 1
)

all_eng_passes["xT_diff"] = (
    XT_GRID[all_eng_passes["y2_bin"], all_eng_passes["x2_bin"]]
    - XT_GRID[all_eng_passes["y1_bin"], all_eng_passes["x1_bin"]]
)

eng_xt_pos = all_eng_passes[all_eng_passes["xT_diff"] > 0]
eng_xt_heatmap = np.zeros((n_rows, n_cols))
for _, r in eng_xt_pos.iterrows():
    eng_xt_heatmap[int(r["y1_bin"]), int(r["x1_bin"])] += r["xT_diff"]

pitch = Pitch(
    pitch_type="statsbomb",
    pitch_color=PITCH_COLOR,
    line_color=LINE_COLOR,
    line_zorder=2,
)
fig, ax = pitch.draw(figsize=(10, 7))
fig.patch.set_facecolor(BG_COLOR)

pcm = ax.imshow(
    eng_xt_heatmap,
    extent=[0, 120, 80, 0],
    origin="upper",
    cmap="viridis",
    alpha=0.82,
    zorder=1,
)
cbar = fig.colorbar(pcm, ax=ax, shrink=0.65, pad=0.02)
cbar.set_label("Positive xT Generated (Pass Origins)", color=TEXT_COLOR)
cbar.ax.yaxis.set_tick_params(color=TEXT_COLOR)
plt.setp(plt.getp(cbar.ax.axes, "yticklabels"), color=TEXT_COLOR)

eng_total_xt = eng_xt_pos["xT_diff"].sum()
fig.suptitle(
    f"{AWAY} Expected Threat (xT) Pass Creation Zones",
    color=TEXT_COLOR,
    fontsize=16,
    fontweight="bold",
    y=0.96,
)
ax.set_title(
    f"Total positive xT from passes: {eng_total_xt:.2f} | Brighter zones = highest threat progression origins",
    color="#9ca3af",
    fontsize=10,
    pad=10,
)
plt.savefig(
    OUTPUT_DIR / "6_xt_heatmap_england.png",
    dpi=300,
    bbox_inches="tight",
    facecolor=BG_COLOR,
)
plt.close()

print("All 6 charts generated successfully!")
