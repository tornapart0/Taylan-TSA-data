"""Fetch and normalize a retrospective lower Susquehanna research dataset."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import csv
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

OUT = Path(__file__).resolve().parent / 'dataset'
IDS = ('01570500', '01576000', '01578310')
START = '2024-01-01'
END = '2024-04-30'
HOUR = timedelta(hours=1)
USGS = 'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items'
WEATHER = 'https://archive-api.open-meteo.com/v1/archive'


def fetch(url):
    with urlopen(url, timeout=55) as response:
        return json.load(response)


def streamflow(site):
    query = urlencode(dict(monitoring_location_id='USGS-'+site, parameter_code='00060',
                           datetime=START+'/'+END+'T23:59:59Z', limit=10000, f='json'))
    first_url = USGS+'?'+query
    request = first_url
    values = {}
    while request:
        response = fetch(request)
        for item in response['features']:
            row = item['properties']
            stamp = datetime.fromisoformat(row['time'])
            if stamp.minute or stamp.second or row['approval_status'] != 'Approved' or row['value'] is None:
                continue
            if row['unit_of_measure'] != 'ft^3/s':
                raise ValueError(f'Unexpected discharge units at {site}: {row["unit_of_measure"]}')
            value = float(row['value'])*0.028316846592
            if math.isfinite(value) and value >= 0:
                if stamp in values and values[stamp] != value:
                    raise ValueError(f'Conflicting discharge values at {site}, {stamp}')
                values[stamp] = value
        request = next((item['href'] for item in response['links'] if item['rel'] == 'next'), None)
    return values, first_url


def write(name, header, rows):
    with (OUT/name).open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    weather_url = WEATHER+'?'+urlencode(dict(latitude='40.25,40.05,39.658', longitude='-76.89,-76.53,-76.175',
                                             start_date=START, end_date=END, hourly='precipitation',
                                             models='era5', timezone='GMT'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        rain_request = pool.submit(fetch, weather_url)
        flow = list(pool.map(streamflow, IDS))
        weather = rain_request.result()
    rainfall = []
    for station in weather:
        if station['hourly_units']['precipitation'] != 'mm' or station['utc_offset_seconds'] != 0:
            raise ValueError('Expected hourly precipitation in mm and UTC.')
        rainfall.append({datetime.fromisoformat(t).replace(tzinfo=timezone.utc): v
                         for t,v in zip(station['hourly']['time'],station['hourly']['precipitation'])
                         if v is not None and math.isfinite(v) and v >= 0})
    complete = sorted(set.intersection(*(set(data) for data in [*[d for d,_ in flow], *rainfall])))
    runs = [[]]
    for stamp in complete:
        if runs[-1] and stamp-runs[-1][-1] != HOUR:
            runs.append([])
        runs[-1].append(stamp)
    stamps = max(runs, key=len)
    if len(stamps)<300:
        raise ValueError(f'Only {len(stamps)} consecutive complete hours; choose another window.')
    train_end = int(len(stamps)*0.60)
    thresholds = [sorted(data[t] for t in stamps[:train_end])[math.ceil(train_end*.95)-1] for data,url in flow]
    OUT.mkdir(exist_ok=False)
    write('nodes.csv', ['node_id','threshold_m3s'], zip(IDS,thresholds))
    write('edges.csv', ['upstream_id','downstream_id'], zip(IDS,IDS[1:]))
    write('observations.csv', ['timestamp','node_id','rain_mm','flow_m3s'],
          ((stamp.isoformat(), site, rain[stamp], values[stamp])
           for stamp in stamps for site,rain,(values,_) in zip(IDS,rainfall,flow)))
    metadata = {
        'kind':'observed', 'provenance':'USGS approved observed discharge; ERA5 retrospective reanalysis precipitation via Open-Meteo.',
        'candidate_date_range_utc':[START,END], 'retained_range_utc':[stamps[0].isoformat(),stamps[-1].isoformat()],
        'hours':len(stamps), 'complete_hours_before_contiguity_filter':len(complete),
        'selection':'Longest contiguous intersection; exact top-of-hour gauge values; no interpolation.',
        'units':'Hourly precipitation accumulation in mm; discharge converted from ft³/s to m³/s.',
        'thresholds':'Training-only station-specific 95th percentile; research high-flow proxy, not official flood stage.',
        'topology':'Harrisburg → Marietta → Conowingo; simplified gauge chain, reservoir operations unmodeled.',
        'graph_source':'https://pubs.usgs.gov/of/2014/1235/pdf/ofr2014-1235.pdf',
        'streamflow_requests': [url for _,url in flow], 'weather_request':weather_url,
        'satellite_features':False,
    }
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps(metadata,indent=2))


if __name__=='__main__':
    main()
