# Flood GNN research starter

This project forecasts hourly discharge at connected gauging stations. It flags a forecast when it exceeds a supplied station-specific discharge threshold. The bundled dataset and checkpoint are synthetic and unvalidated for real flood warnings.

## Start from Offline Assistant

- “Create a synthetic flood GNN dataset.”
- “Train a flood GNN with a 3-hour horizon and a 12-hour lookback.”
- “Train a flood GNN from observed data in `"/absolute/path/to/data"`.”

Each request creates its own study folder. Quoted paths point to directories containing the normalized input files below. Train creates a checkpoint, metrics, and held-out forecast rows. To edit the model or change the seed, use the Python script directly with the local Python environment that has PyTorch.

```sh
python flood_gnn.py synthetic new-dataset --hours 1100 --seed 17
python flood_gnn.py prepare your-normalized-folder validated-data
python flood_gnn.py train new-dataset new-run --lookback 12 --horizon 3 --epochs 24
```

## Dataset contract

| File | Columns or keys |
| --- | --- |
| nodes.csv | `node_id,threshold_m3s`. Supply a research threshold in cubic meters per second for each station. |
| edges.csv | `upstream_id,downstream_id`. Use verified hydrologic connections from upstream to downstream. |
| observations.csv | `timestamp,node_id,rain_mm,flow_m3s`. Supply hourly rainfall totals in millimeters and discharge in cubic meters per second. Each timestamp needs one row per node. |
| metadata.json | `kind` is `observed` or `synthetic`. `provenance` records the original sources, date range, processing, and units. Include how you chose the thresholds. |

Timestamps use UTC with a `Z` or `+00:00` suffix. The validator flags gaps, missing station rows, unknown node IDs, duplicate observations, and invalid units or numeric values where verifiable. Raw agency exports need to be aligned, converted to consistent units, and paired with rainfall and verified river connections before import. This workflow never fills gaps automatically.

[USGS historical monitoring data](https://api.waterdata.usgs.gov/download/) can provide discharge observations. An alert stage in feet is a different quantity from a discharge threshold.

## Evaluation

Directed message passing combines each station’s inputs with its upstream neighbors. A GRU learns temporal patterns. Forecasts use only measurements available at the issue time. Split by target timestamp, use training statistics for normalization, select a checkpoint on validation loss, and report a final held-out comparison against persistence. The predictions table preserves issue time, target time, node, observed discharge, both predictions, and threshold. The example has no external rainfall forecast or independently calibrated flood stage.

[PyTorch graph accumulation](https://docs.pytorch.org/docs/stable/generated/torch.Tensor.index_add_.html) · [GRU documentation](https://docs.pytorch.org/docs/main/generated/torch.nn.GRU.html)

## Satellite and terrain inputs

Open [Google Earth Engine Code Editor](https://code.earthengine.google.com/) with a registered Earth Engine project and paste `earth_engine_export.js`. Replace the example coordinates, gauge IDs, and dates. Gauge IDs must match `nodes.csv`. Use small date windows and combine their CSVs locally if you need a longer history. Start the export from the Tasks panel, download the resulting CSV, and place it alongside the observation files as `satellite.csv`. Then tell Offline Assistant to train from the quoted path to that folder.

The export summarizes Sentinel-1 VV and VH radar backscatter and NASADEM elevation around each gauge. The GNN adds those values, imagery age, and a missing-data indicator to its hourly rainfall and discharge features. Cloud export requires a connection. Import, training, and evaluation are local. Satellite summaries describe observed conditions and do not supply future rainfall or a pixel-level inundation prediction.

The CSV includes `acquired_utc` and `available_utc`. The training join only uses imagery available as of each input hour, and masks scenes older than 30 days. The default 72-hour delay is an experiment assumption. Replace it with actual delivery timestamps before assessing real-world performance. Compare a run with satellite.csv to a run without it on the same held-out storms before claiming improved accuracy.

[Earth Engine table export](https://developers.google.com/earth-engine/guides/exporting_tables) · [Sentinel-1 catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD) · [NASADEM catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_NASADEM_HGT_001)
