"""Plot held-out 3-hour forecasts by gauge."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
with (ROOT/'observations-3h/training/test_predictions.csv').open() as f:
    rows = list(csv.DictReader(f))
with (ROOT/'radar-terrain-3h/training/test_predictions.csv').open() as f:
    radar = {(r['target_utc'], r['node_id']): r for r in csv.DictReader(f)}
for row in rows:
    other = radar[(row['target_utc'], row['node_id'])]
    assert row['observed_m3s'] == other['observed_m3s'] and row['persistence_m3s'] == other['persistence_m3s']
    row['radar_gnn_m3s'] = other['gnn_m3s']
labels = {'01570500':'Harrisburg', '01576000':'Marietta', '01578310':'Conowingo'}
colors = {'observed_m3s':'#183b35', 'gnn_m3s':'#a24031', 'radar_gnn_m3s':'#856225', 'persistence_m3s':'#53749a'}
canvas = Image.new('RGB', (1280, 960), '#fbf8ee')
draw = ImageDraw.Draw(canvas)
def font(size):
    return ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', size)

draw.text((45,25), 'Lower Susquehanna | 3-hour discharge forecast', font=font(33), fill='#183b35')
for index, (label, color) in enumerate(zip(('Observed','GNN','GNN + radar and terrain','Persistence'), colors.values())):
    x = 48 + index*260
    draw.line((x,88,x+25,88),fill=color,width=4)
    draw.text((x+33,78),label,font=font(18),fill='#252c28')
for index, (site, name) in enumerate(labels.items()):
    series = [row for row in rows if row['node_id']==site]
    top = 130 + index*250
    draw.text((46,top),name+'  •  '+site+'  •  m³/s',font=font(19),fill='#183b35')
    left, right, y0, y1 = 110,1235,top+32,top+205
    maximum = max(float(row[key]) for row in series for key in colors)
    minimum = min(float(row[key]) for row in series for key in colors)
    for n in range(4):
        y = y0 + n*(y1-y0)/3
        value = maximum - n*(maximum-minimum)/3
        draw.line((left,y,right,y),fill='#ddd9cd')
        draw.text((left-9,y),f'{value:,.0f}',font=font(14),fill='#43534c',anchor='rm')
    for key, color in colors.items():
        points = [(left+i*(right-left)/(len(series)-1),
                   y0+(maximum-float(row[key]))*(y1-y0)/max(maximum-minimum,1))
                  for i,row in enumerate(series)]
        draw.line(points,fill=color,width=2)
    for day in (0,len(series)//2,len(series)-1):
        x = left+day*(right-left)/(len(series)-1)
        draw.text((x,y1+12),series[day]['target_utc'][:10],font=font(13),fill='#43534c',anchor='mt')
canvas.save(ROOT/'holdout-3h.png')
