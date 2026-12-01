# Susquehanna streamflow hindcast

This study uses 1,157 consecutive hourly observations from Harrisburg, Marietta, and Conowingo between February 13 and April 1, 2024. The chronological holdout starts March 23 and contains 232 target hours, or 696 station-hour predictions per run. Rainfall is retrospective ERA5 reanalysis. Radar and terrain variants add Sentinel-1 and elevation features, with acquisition plus 72 hours as a radar availability proxy.

| Lead time | Persistence MAE | GNN MAE | Radar and terrain GNN MAE |
|---|---:|---:|---:|
| 3 hours | 83.1 | 147.3 | 131.9 |
| 6 hours | 134.2 | 196.5 | 201.8 |

MAE is in m³/s. Persistence achieved the lowest MAE at both lead times. The holdout contained zero exceedances of the training-defined high-flow thresholds, so flood detection skill could not be evaluated. This short study is a retrospective evaluation.

- [3-hour run](observations-3h/training/) and [6-hour run](observations-6h/training/)
- [3-hour radar and terrain run](radar-terrain-3h/training/) and [6-hour radar and terrain run](radar-terrain-6h/training/)
- [Holdout chart](holdout-3h.png), [prepared dataset](dataset/), and [GNN instructions](../Flood-GNN/README.md)

## Sources

- [USGS gauge discharge](dataset/metadata.json) and [river topology reference](https://pubs.usgs.gov/of/2014/1235/pdf/ofr2014-1235.pdf)
- [ERA5 historical precipitation request via Open-Meteo](https://archive-api.open-meteo.com/v1/archive?latitude=40.25%2C40.05%2C39.658&longitude=-76.89%2C-76.53%2C-76.175&start_date=2024-01-01&end_date=2024-04-30&hourly=precipitation&models=era5&timezone=GMT)
- [Sentinel-1 RTC and Copernicus GLO-30 source records](dataset/satellite-provenance.json)
