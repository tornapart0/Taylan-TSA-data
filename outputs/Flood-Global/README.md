# Global river flood exposure projections

Ask Offline Assistant “Where are the largest global flood exposure increases by 2080?” or “Show global river flood projections for Bangladesh in 2050.” The answers use the bundled data and require no network.

The maps show changes in average annual exposed population share, in percentage points, with population held fixed. Open the SVGs in a browser. The CSV contains 191 countries across the baseline and seven scenarios for each future window. The country boundaries are generalized, and small countries may only be visible in the data. Each map colors a national statistic and does not indicate where in that country floodwater would reach.

The INFORM workbook labels the baseline 2022 and uses a 1960–1999 historical climate reference. Its 2050 and 2080 projections are calculated over 2030–2069 and 2060–2099. EX_FL is annualized exposed population, and EX_FL_REL is that quantity relative to total population, in percent. The default maps use RCP4.5 and RCP8.5 with constant population to show the effect of modeled changes in river flood hazard. The CSV also carries the published scenarios with future population changes. The scenarios are conditional and their difference is not a statistical confidence interval.

This is a country-scale river-overflow screening tool. It includes the hydrology that drives river floods, including rainfall and snowmelt. Urban surface flooding, localized flash flooding, coastal storm surge, and individual flood timing are outside its scope. No new global GNN was trained and no forecast skill was measured for these projections.

## Sources

- [European Commission JRC INFORM Climate Change Tool and downloadable workbook](https://drmkc.jrc.ec.europa.eu/inform-index/INFORM-Climate-Change/INFORM-Climate-Change-Tool). See Indicator Data and Metadata, indicators EX_FL and EX_FL_REL.
- [INFORM methodology](https://drmkc.jrc.ec.europa.eu/inform-index/INFORM-Climate-Change/Methodology).
- [WRI Aqueduct Floods Hazard Maps](https://www.wri.org/data/aqueduct-floods-hazard-maps).
- [Natural Earth country boundaries, 1:110m](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/).

To rebuild, use Python with openpyxl installed and run build.py with the original workbook and boundaries in the same directory.
