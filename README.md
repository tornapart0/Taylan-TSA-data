# Taylan TSA Data

Offline Assistant source, local AI configuration, sample requests, and project outputs for the TSA project.

- [Sample prompts](SAMPLE-PROMPTS.md)
- [Global river-flood projections](outputs/Flood-Global/README.md) and [country results](outputs/Flood-Global/river-flood.csv)
- [Susquehanna flood forecasting study](outputs/Flood-Susquehanna/README.md) with observations, predictions, metrics, charts, and checkpoints
- [Flood GNN toolkit](outputs/Flood-GNN/README.md) with the synthetic example and Earth Engine export script
- [Project outputs](outputs/) with CAD, electrical schematics, ecoregion maps, and farm plans

## Local setup on macOS

The launcher uses Node from the ChatGPT macOS app and runs with the network restrictions in [offline.sb](work/offline.sb). The model and generation settings live in [assistant.mjs](work/assistant.mjs). The assistant starts Ollama on loopback with cloud features disabled, uses `qwen3-vl:4b-instruct`, and stores weights under `work/models`.

1. Install the macOS ChatGPT app and Ollama. Put the Ollama executable at `work/runtime/ollama` or link to the installed executable. Before using the offline launcher, run `OLLAMA_MODELS="$PWD/work/models" OLLAMA_NO_CLOUD=1 work/runtime/ollama serve` and in another terminal run `work/runtime/ollama pull qwen3-vl:4b-instruct`. Stop the setup server after the download.
2. Create `work/zim-env` with Python 3.12 and Tk support. Install `libzim pymupdf Pillow pyobjc pyshp build123d torch` in that environment. For rebuilding flood data, also install `numpy planetary-computer pyproj rasterio openpyxl`.
3. Put or link a local OpenSCAD app at `work/OpenSCAD.app` for CAD rendering. For U.S. ecoregion maps, place EPA Level III contiguous U.S. and Alaska shapefiles under `work/us-ecoregions` and `work/us-alaska`, and Census 2024 1:20m state boundaries under `work/us-states`.
4. Create `outputs/Books-and-Papers` for your local papers, books and ZIM archives. Open `outputs/Offline-Assistant.command` or launch the bundled app in `outputs`. The AppleScript sources are in `work` if the app bundles need to be recompiled on another Mac.

The repository includes the prepared flood datasets and trained flood checkpoints. The private source library, model weights, installed runtimes, and caches are excluded. The global flood rebuild uses the original INFORM workbook linked in its README.
