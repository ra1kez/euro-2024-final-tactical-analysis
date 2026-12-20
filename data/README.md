# Data

This project retrieves match data directly from [StatsBomb Open Data](https://github.com/statsbomb/open-data) through the Python package [statsbombpy](https://github.com/statsbomb/statsbombpy).

## Match selection in the script

`scripts/generate_charts.py` requests the competition match list with:

- Competition ID: `55`
- Season ID: `282`

It selects the row whose `competition_stage` is `Final`, reads that row's match ID, and requests the corresponding event data. The match ID is therefore resolved dynamically rather than stored as a fixed constant.

## Access and reproducibility

1. Install the packages listed in the repository's `requirements.txt`.
2. Ensure that the Python environment has internet access.
3. Run `python scripts/generate_charts.py`.

The script downloads match metadata and event data at runtime using `statsbombpy`; this repository does not need a local copy of the raw event JSON files. The current script does not accept a local data path or cache the retrieved data.

## Data and attribution

StatsBomb Open Data is maintained by StatsBomb. Review the source repository's README and licence/terms before reusing the data, and include the required StatsBomb attribution in any public redistribution or derivative work. This analysis does not claim ownership of the underlying event data.
