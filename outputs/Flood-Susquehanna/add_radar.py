"""Sample public Sentinel-1 RTC rasters and Copernicus point elevations."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import planetary_computer
from pyproj import Transformer
import rasterio
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'dataset'
STAC = 'https://planetarycomputer.microsoft.com/api/stac/v1/search'
EARTH_SEARCH = 'https://earth-search.aws.element84.com/v1/search'
SITES = {'01570500': (-76.89, 40.25), '01576000': (-76.53, 40.05), '01578310': (-76.175, 39.658)}


def fetch(url):
    with urlopen(url, timeout=22) as response:
        return json.load(response)


def sample(href, lon, lat):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_TIMEOUT='18'):
        with rasterio.open(planetary_computer.sign(href)) as raster:
            x, y = Transformer.from_crs('EPSG:4326', raster.crs, always_xy=True).transform(lon, lat)
            iy, ix = raster.index(x, y)
            pixel = abs(raster.transform.a)
            half = max(1, round(250/pixel))
            vals = raster.read(1, window=Window(ix-half, iy-half, 2*half+1, 2*half+1),
                               masked=True, boundless=True).compressed()
            vals = vals[np.isfinite(vals) & (vals > 0)]
            if not vals.size:
                raise ValueError('No positive radar pixels in sampling window.')
            return 10*math.log10(float(np.median(vals)))


def station(item):
    site, (lon, lat) = item
    query = urlencode(dict(collections='sentinel-1-rtc', bbox=f'{lon-.005},{lat-.005},{lon+.005},{lat+.005}',
                           datetime='2024-02-01T00:00:00Z/2024-04-01T23:59:59Z', limit=100))
    elevation_url = EARTH_SEARCH+'?'+urlencode(dict(collections='cop-dem-glo-30',
                                                    bbox=f'{lon-.001},{lat-.001},{lon+.001},{lat+.001}',limit=1))
    item = fetch(elevation_url)['features'][0]
    href = item['assets']['data']['href']
    if href.startswith('s3://'):
        bucket, key = href[5:].split('/', 1)
        href = f'https://{bucket}.s3.amazonaws.com/{key}'
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_TIMEOUT='18'):
        with rasterio.open(href) as dem:
            point = Transformer.from_crs('EPSG:4326', dem.crs, always_xy=True).transform(lon,lat)
            value = next(dem.sample([point], masked=True))[0]
            if np.ma.is_masked(value) or not math.isfinite(value):
                raise ValueError('No DEM elevation at gauge.')
            elevation = float(value)
    export = fetch(STAC+'?'+query)
    if any(link['rel']=='next' for link in export['links']):
        raise ValueError('Use a shorter STAC date window to avoid pagination.')
    rows, scenes = [], []
    for feature in export['features']:
        props = feature['properties']
        if props.get('sat:orbit_state') != 'ascending' or not all(k in feature['assets'] for k in ('vv','vh')):
            continue
        date = datetime.fromisoformat(props['datetime'].replace('Z','+00:00'))
        try:
            values = [sample(feature['assets'][band]['href'],lon,lat) for band in ('vv','vh')]
        except (ValueError, rasterio.errors.RasterioError) as error:
            print(f'Skipping scene {feature["id"]} at {site}: {type(error).__name__}', flush=True)
            continue
        rows.append([site,date.isoformat(),(date+timedelta(hours=72)).isoformat(),*values,elevation])
        scenes.append({'node_id':site,'scene_id':feature['id'],'acquired_utc':date.isoformat(),
                       'catalog_item':next(link['href'] for link in feature['links'] if link['rel']=='self')})
    return rows, scenes, elevation_url


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(station,SITES.items()))
    if not all(rows for rows,_,_ in results):
        raise ValueError('Missing radar coverage for one or more gauges.')
    with (DATA/'satellite.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['node_id','acquired_utc','available_utc','vv_db','vh_db','elevation_m'])
        for rows,_,_ in results:
            writer.writerows(sorted(rows))
    metadata = {'radar':'Copernicus Sentinel-1 RTC via Microsoft Planetary Computer; ascending orbit; median of positive gamma-nought power in ~500 m square; converted to dB.',
                'availability':'Acquisition + 72 h proxy. Historic delivery logs were unavailable.',
                'elevation':'Copernicus GLO-30 DEM surface elevation at each gauge coordinate via Earth Search.',
                'elevation_requests':[url for _,_,url in results],
                'scenes':[scene for _,scenes,_ in results for scene in scenes]}
    (DATA/'satellite-provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print([len(rows) for rows,_,_ in results])


if __name__=='__main__':
    main()
