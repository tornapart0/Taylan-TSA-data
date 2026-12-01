"""Offline regional maps from EPA and U.S. Census boundary data."""
import json
import math
from pathlib import Path
import re
import sys
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont
import shapefile

WORK = Path(__file__).resolve().parent
OUTPUTS = WORK.parent / "outputs"
EPA = "EPA - U.S. Level III Ecoregion Descriptions.txt"
LIBRARY = OUTPUTS / "Books-and-Papers"
COLORS = ["#9fb88a", "#e1bc83", "#9dc0cb", "#c89576", "#7da58f", "#bcb6cf",
          "#c7cb91", "#bdb096", "#94a7c4", "#d0a5b2", "#e4d3a5", "#98bba9"]
INK = "#24392d"


def font(size):
    return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)


def load_regions(dataset, state=None, region=None):
    path = next((WORK / dataset).glob("*.shp"))
    with shapefile.Reader(str(path), encodingErrors="replace") as reader:
        for index, rec in enumerate(reader.iterRecords()):
            if state and rec["STATE_NAME"] != state:
                continue
            if region and rec["US_L3NAME"] != region:
                continue
            code = str(rec["US_L3CODE"]).strip()
            if not code.isdigit():
                continue
            yield int(code), rec["US_L3NAME"], reader.shape(index)


def hawaii():
    path = next((WORK / "us-states").glob("*.shp"))
    with shapefile.Reader(str(path)) as reader:
        index = next(i for i, row in enumerate(reader.iterRecords()) if row["STUSPS"] == "HI")
        return [(0, "Hawaiian Islands", reader.shape(index))]


def descriptions():
    text = (LIBRARY / EPA).read_text()
    blocks = re.split(r"(?m)^(\d{1,3})[.]\s+([^\n]+)\n", text)
    return {int(blocks[i]): (blocks[i+1].strip(), blocks[i+2].strip())
            for i in range(1, len(blocks)-2, 3)}


def region_data(name):
    if name == "Alaska":
        return list(load_regions("us-alaska"))
    if name == "Hawaii":
        return hawaii()
    if name == "United States":
        return list(load_regions("us-ecoregions"))
    if name in json.loads((WORK / "us-state-names.json").read_text()):
        return list(load_regions("us-ecoregions", state=name))
    return [*load_regions("us-ecoregions", region=name), *load_regions("us-alaska", region=name)]


def render_layer(draw, shapes, area, *, codes=False):
    if not shapes:
        return
    bounds = [s.bbox for _, _, s in shapes]
    xmin, ymin = min(b[0] for b in bounds), min(b[1] for b in bounds)
    xmax, ymax = max(b[2] for b in bounds), max(b[3] for b in bounds)
    left, top, width, height = area
    scale = min(width/(xmax-xmin), height/(ymax-ymin))
    left += (width-(xmax-xmin)*scale)/2
    top += (height-(ymax-ymin)*scale)/2
    largest = {}
    for code, _, shape in shapes:
        points = [(round(left+(x-xmin)*scale), round(top+(ymax-y)*scale)) for x, y in shape.points]
        indices = list(shape.parts) + [len(points)]
        for start, end in zip(indices, indices[1:]):
            ring = points[start:end]
            if len(set(ring)) < 3:
                continue
            signed = sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(ring, ring[1:]+ring[:1]))
            if not signed:
                continue
            draw.polygon(ring, fill=COLORS[code % len(COLORS)] if signed > 0 else "#f0e9d9",
                         outline="#637563", width=1)
            if codes and signed > largest.get(code, (0, None))[0]:
                x = (min(p[0] for p in ring)+max(p[0] for p in ring))/2
                y = (min(p[1] for p in ring)+max(p[1] for p in ring))/2
                largest[code] = signed, (x,y)
    for code, (size, pos) in largest.items():
        if code and size > 500:
            draw.text(pos, str(code), anchor="mm", fill=INK, font=font(15), stroke_width=1,
                      stroke_fill="#f4ead9")


def region_map(name, folder):
    shapes = region_data(name)
    if not shapes:
        raise ValueError(f"No matching boundary for {name}.")
    names = dict((code, label) for code, label, _ in shapes)
    canvas = Image.new("RGB", (1520, 960), "#f0e9d9")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1520, 112), fill=INK)
    draw.text((40, 24), name + (" · regional overview" if name == "Hawaii" else " · ecoregions"), fill="#fff0d2", font=font(38))
    draw.text((42, 77), "EPA Level III ecoregions  •  Census state outlines", fill="#eee0c7", font=font(18))
    if name == "United States":
        render_layer(draw, shapes, (38, 132, 1444, 585))
        for name2, x, w in (("Alaska", 65, 490), ("Hawaii", 650, 360)):
            draw.text((x, 750), name2, fill=INK, font=font(19))
            extra = region_data(name2)
            render_layer(draw, extra, (x, 780, w, 151))
            names.update((c, l) for c, l, _ in extra)
    else:
        render_layer(draw, shapes, (42, 150, 885, 748), codes=True)
        if name == "Hawaii":
            draw.text((970, 174), "State outline", fill=INK, font=font(24))
            draw.text((970, 218), "See the local NPS habitat reference for\nplant and wildlife examples on Hawaiʻi Island.", fill=INK, font=font(19), spacing=6)
        else:
            for i, (code, label) in enumerate(sorted(names.items())):
                y = 157+36*i
                draw.rectangle((966,y,1000,y+25),fill=COLORS[code % len(COLORS)],outline=INK)
                draw.text((983,y+12),str(code),anchor="mm",fill=INK,font=font(13))
                draw.text((1011,y+2),label,fill=INK,font=font(17))
    canvas.save(folder / "ecoregion-map.png")
    regions = descriptions()
    notes = [f"{name} regional reference", "", "Regional habitat descriptions and representative species. Use site surveys for local occurrence.", ""]
    for code, label in sorted(names.items()):
        if code in regions:
            notes.extend((f"{code}. {label}", regions[code][1], ""))
    if name in {"Hawaii", "United States"}:
        notes.extend(("Hawaiʻi Island reference", "See the NPS Hawaiʻi Volcanoes Habitats and Wildlife fact sheet in Books and Papers.", ""))
    notes.extend(("Sources", f"EPA: {EPA}", "U.S. Census Bureau: 2024 cartographic boundary files for state outlines.",
                  "For additional vegetation and fauna descriptions, see USDA Forest Service - Description of U.S. Ecoregions.pdf in Books and Papers. The Forest Service uses Bailey’s regional classification."))
    (folder / "regional-reference.txt").write_text("\n".join(notes) + "\n")


def main():
    mode, name = sys.argv[1:3]
    if mode == "context":
        regs = descriptions()
        selected = sorted({(code,label) for code,label,_ in region_data(name)})
        print(json.dumps([
            {"code":code, "name":label, "excerpt":" ".join(regs[code][1].split()[:95])}
            for code,label in selected[:12] if code in regs
        ]))
        return
    folder = OUTPUTS / f"ecoregion-{uuid4().hex[:8]}"
    folder.mkdir()
    region_map(name, folder)
    print(folder)


if __name__ == "__main__":
    main()
