"""Extract INFORM country exposure and render four offline scenario maps."""
import csv
import json
from pathlib import Path
from openpyxl import load_workbook

folder = Path(__file__).resolve().parent
book = load_workbook(folder / 'INFORM-source.xlsx', read_only=True, data_only=True)
boundaries = json.loads((folder / 'boundaries.geojson').read_text())['features']
data = {}
for iso, indicator, value, year, scenario in book['Indicator Data '].values:
    if indicator not in ('EX_FL', 'EX_FL_REL'):
        continue
    case = 'baseline' if year == 2022 else scenario.split()[-1]
    row = data.setdefault((iso, year, case), {'iso': iso, 'year': year, 'scenario': case})
    field = 'people' if indicator == 'EX_FL' else 'percent'
    assert field not in row
    row[field] = value if isinstance(value, (float, int)) else None

rows = sorted(data.values(), key=lambda r: (r['year'], r['scenario'], r['iso']))
assert len(rows) == 15 * 191
for row in rows:
    baseline = data[row['iso'], 2022, 'baseline']
    for field in ('people', 'percent'):
        v, b = row[field], baseline[field]
        row[field + '_change'] = None if v is None or b is None else v - b
(folder / 'river-flood.json').write_text(json.dumps(rows))
with (folder / 'river-flood.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

colors = ['#245a89', '#83b7d5', '#eee6cc', '#f4ae67', '#d15b31', '#8b282a']
legend = ['Below −0.5', '−0.5 to −0.1', 'Within ±0.1', '+0.1 to +0.5', '+0.5 to +2', '+2 or more']
cuts = [-.5, -.1, .1, .5, 2]
for year in (2050, 2080):
    for rcp in ('RCP45', 'RCP85'):
        case = rcp + '-ConstantPop'
        lookup = {r['iso']: r['percent_change'] for r in rows if (r['year'], r['scenario']) == (year, case)}
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="680" viewBox="0 0 1200 680">',
                 '<rect width="1200" height="680" fill="#151c19"/>',
                 '<g fill="#f4efdf" font-family="Helvetica, sans-serif">',
                 f'<text x="36" y="48" font-size="30">River flood exposure around {year} · RCP {rcp[3]}.{rcp[4]}</text>',
                 '<text x="36" y="78" font-size="17">Change in average annual exposed share vs. historical baseline · population held fixed</text>',
                 '<rect x="24" y="100" width="1152" height="464" fill="#20302c"/>']
        for feature in boundaries:
            p = feature['properties']
            if p['ADMIN'] == 'Antarctica':
                continue
            code = next((p.get(k) for k in ('ISO_A3', 'ISO_A3_EH', 'ADM0_A3') if p.get(k) in lookup), None)
            value = lookup.get(code)
            fill = '#626c64' if value is None else colors[sum(value >= c for c in cuts)]
            geometry = feature['geometry']
            polygons = geometry['coordinates'] if geometry['type'] == 'MultiPolygon' else [geometry['coordinates']]
            for polygon in polygons:
                path = ' '.join('M' + ' L'.join(f'{24+(x+180)*3.2:.2f},{100+(85-y)*3.2:.2f}' for x,y,*_ in ring) + ' Z' for ring in polygon)
                parts.append(f'<path d="{path}" fill="{fill}" fill-rule="evenodd" stroke="#20302c" stroke-width=".55"/>')
        for i, (color, label) in enumerate(zip(colors + ['#626c64'], legend + ['No mapped value'])):
            x = 36 + i * 163
            parts.append(f'<rect x="{x}" y="587" width="17" height="17" fill="{color}"/><text x="{x+24}" y="601" font-size="14">{label}</text>')
        parts.append('<text x="36" y="644" font-size="15">Values in percentage points · Source: JRC INFORM Climate Change and WRI Aqueduct · Boundaries: Natural Earth</text></g></svg>')
        (folder / f'{year}-{rcp}.svg').write_text('\n'.join(parts))
        eligible = [r for r in rows if (r['year'], r['scenario']) == (year, case) and r['people_change'] is not None]
        print(year, rcp, len(eligible), 'total', round(sum(r['people'] for r in eligible)),
              'change', round(sum(r['people_change'] for r in eligible)),
              'highest exposure', [(r['iso'], round(r['people'])) for r in sorted(eligible, key=lambda r:r['people'], reverse=True)[:6]],
              'largest increases', [(r['iso'], round(r['people_change'])) for r in sorted(eligible, key=lambda r:r['people_change'], reverse=True)[:8]])
