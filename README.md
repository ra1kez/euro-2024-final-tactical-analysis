# UEFA Euro 2024 Final — Tactical & Performance Analysis

Independent, event-data-based analysis of the UEFA Euro 2024 Final: **Spain 2–1 England**, played at the Olympiastadion in Berlin.

The project explores chance quality, match momentum, passing relationships, attacking progression and defensive-action locations using StatsBomb event data and Python. It is being developed as a portfolio project relevant to performance analysis.

> **Project status:** the analysis script and documentation are committed. The six supplied chart exports are WebP files (not JPGs) and their repository upload is still pending, so the relative image embeds below will render once those assets are added. The five-page tactical report is still in progress; no report PDF or placeholder has been published.

## Match at a glance

| Detail | Value |
|---|---|
| Competition | UEFA Euro 2024 |
| Match | Spain 2–1 England |
| Venue | Olympiastadion, Berlin |
| Event data | StatsBomb Open Data |
| Data retrieval | `statsbombpy` |
| Match selection | Competition ID `55`, season ID `282`; script selects the row labelled `Final` |
| Match ID | Resolved dynamically from the competition match listing by the script; not hard-coded |

## Project objectives

- Compare the teams' shot locations, shot-level expected goals (xG) and cumulative xG.
- Visualise completed-pass connections and average pass locations.
- Estimate pass-related expected-threat (xT) progression using a fixed 12 × 8 grid.
- Compare the locations and spatial concentrations of selected defensive event types.
- Build a reproducible Python workflow that retrieves the public event data and generates the charts.

## Key figures shown in the current visualisations

The values below are read from the generated charts and are descriptive outputs of this implementation, not independently revalidated match statistics.

| Measure | Spain | England |
|---|---:|---:|
| Shot-level xG total | 1.79 | 0.73 |
| Positive pass xT total | 1.93 | 0.82 |
| Defensive events in the plotted event set | 233 | 236 |

The xG totals are sums of the StatsBomb `shot_statsbomb_xg` event field. The xT totals are sums of positive pass-level differences from the fixed grid described below. They are different metrics and should not be compared as if they were on the same scale.

## Visualisations

The following are the six supplied chart exports and their intended repository filenames. The source uploads are WebP rather than JPG; the image assets themselves are not yet present in the repository, so these embeds are pending the binary-file upload.

### 1. Spain — passing network

![Spain passing network](visualisations/1_pass_network_spain.webp)

Completed passes before Spain's first recorded substitution are grouped by player pair. Nodes are positioned at each player's average pass origin; node size represents pass volume and link width represents the number of passes between the pair (links shown only at three or more passes).

### 2. Spain — pass xT creation zones

![Spain xT heatmap](visualisations/2_xt_heatmap_spain.webp)

Positive pass xT is accumulated into the grid cell where each completed pass began. Brighter cells therefore identify origins of passes with positive grid-value progression, not shot locations or total possession.

### 3. Match — shot map and cumulative xG

![Shot map and xG timeline](visualisations/3_shotmap_xg_timeline.webp)

Shot marker size is scaled from the StatsBomb shot xG field; goals are highlighted with stars. The adjacent step plot accumulates shot xG over match minutes.

### 4. Defensive actions and pressing locations

![Defensive actions and pressing locations](visualisations/4_defensive_actions_pressing.webp)

The plotted event set includes StatsBomb events typed as Pressure, Interception, Ball Recovery and Duel. The density contours are spatial KDE visualisations of those event locations. This is a location map, not a calibrated measure of pressing intensity or success.

### 5. England — passing network

![England passing network](visualisations/5_pass_network_england.webp)

The same passing-network construction is applied to England before its first recorded substitution.

### 6. England — pass xT creation zones

![England xT heatmap](visualisations/6_xt_heatmap_england.webp)

Positive pass xT is accumulated by pass-origin grid cell using the same grid as Spain.

## Methodology

### Data retrieval and event preparation

The script calls `statsbombpy` to retrieve the matches for StatsBomb competition ID `55`, season ID `282`, selects the match whose `competition_stage` is `Final`, and then retrieves that match's event data. The match ID is obtained from the returned match table at runtime.

StatsBomb event locations and pass end locations are unpacked into numeric x/y columns. The pitch coordinate system used in the script is 120 × 80 (StatsBomb pitch coordinates).

### Expected Goals (xG)

The analysis does **not** fit or train an xG model. It uses the event-level `shot_statsbomb_xg` values supplied in StatsBomb Open Data, filling missing values with zero for the chart calculation. Team xG is the sum of those shot values. The cumulative timeline sorts each team's shots by event minute and cumulatively sums their xG values.

Consequently, the xG values depend on StatsBomb's provider model and data rather than a model implemented by this project.

### Expected Threat (xT)

The script embeds a fixed 12-column × 8-row xT value grid (described in the source as the standard Karun Singh grid). For each completed pass with valid start and end coordinates:

1. Map the start and end coordinates to grid cells by scaling x from 0–120 and y from 0–80.
2. Read the grid value at the destination and subtract the grid value at the origin.
3. Retain only positive differences for the heatmap and total.
4. Add each positive difference to the heatmap cell corresponding to the pass origin.

This is a grid-based pass-progression estimate. The displayed total is **positive pass xT only**; negative pass values are excluded rather than netted against positive values. The heatmap represents the origins of positive-value passes.

### Passing networks

For each team, the script restricts the network sample to completed passes before that team's first recorded substitution. It calculates each passer's mean pass-origin location and count of passes. Passes with a recipient are grouped by an alphabetically sorted player pair, so the plotted relationship is **undirected**: passes in either direction contribute to the same pair count. Only pairs with at least three passes are drawn. Node size is scaled by the player's pass count and edge width by the pair's pass count.

### Defensive actions and spatial density

The defensive event sample consists of event types `Pressure`, `Interception`, `Ball Recovery` and `Duel`, with valid event locations. The script plots each team's locations and a kernel-density estimate using `mplsoccer.Pitch.kdeplot`. Since all Duel events are included without an additional outcome/subtype filter, the plotted count should be read as the count of these selected event types—not as a count of successful tackles, successful pressures or defensive recoveries alone.

## Technology stack

- Python
- pandas
- NumPy
- Matplotlib
- mplsoccer
- statsbombpy

See [requirements.txt](requirements.txt) for the direct imports used by the script.

## Getting started

Use Python 3.10 or later as a practical environment baseline; the original script does not declare or pin a specific Python version.

```bash
git clone https://github.com/ra1kez/euro-2024-final-tactical-analysis.git
cd euro-2024-final-tactical-analysis

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/generate_charts.py
```

The script retrieves match and event data at runtime through `statsbombpy`. An internet connection is required. No local raw-data files are required by the current script. The generated chart files are written to the current working directory using the PNG filenames specified in the source.

## Repository structure

```text
.
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── scripts/
│   └── generate_charts.py
├── visualisations/
│   ├── 1_pass_network_spain.webp
│   ├── 2_xt_heatmap_spain.webp
│   ├── 3_shotmap_xg_timeline.webp
│   ├── 4_defensive_actions_pressing.webp
│   ├── 5_pass_network_england.webp
│   └── 6_xt_heatmap_england.webp
└── data/
    └── README.md
```

A notebook is not included because the supplied project currently consists of a standalone Python script; no notebook has been fabricated. The `report/` directory and PDF link will be added with the final report.

## Data source and acknowledgements

- **StatsBomb Open Data:** match and event data are retrieved through the `statsbombpy` interface. See the [StatsBomb Open Data repository](https://github.com/statsbomb/open-data) and [statsbombpy project](https://github.com/statsbomb/statsbombpy).
- **mplsoccer:** pitch drawing and football visualisation utilities.
- The fixed xT grid is embedded in the supplied analysis script and is attributed there to the Karun Singh grid approach. See the source code for the exact values used.

Please consult the original data and library documentation when reproducing or extending the analysis. Respect the StatsBomb Open Data terms and attribution requirements.

## Author

**ra1kez** — undergraduate B.Tech student in Electronics and Communication Engineering at NITK Surathkal.

This independent portfolio project is being developed in the context of preparation for the AIFF–FIFA Talent Development Scheme Internship, with a focus on Performance Analysis.

## Tactical report

The final five-page tactical PDF is currently being redesigned and is **not yet available**. It will be added here when finished.
