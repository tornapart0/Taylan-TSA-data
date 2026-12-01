"""Render local source images and export validated, declarative designs."""
import io
import json
import math
from pathlib import Path
import shutil
import sys
import textwrap
import subprocess
import struct
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
OPENSCAD = ROOT / "work/OpenSCAD.app/Contents/MacOS/OpenSCAD"


def source_image(path, page):
    if path.suffix.lower() == ".pdf":
        import pymupdf
        with pymupdf.open(path) as pdf:
            if not 1 <= page <= len(pdf):
                raise ValueError(f"PDF page must be between 1 and {len(pdf)}.")
            source = pdf[page - 1]
            scale = min(2.5, 1800 / max(source.rect.width, source.rect.height))
            return source.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes("png")
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((1800, 1800))
        output = io.BytesIO()
        image.save(output, "PNG")
        return output.getvalue()


def font(size):
    try:
        return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
    except OSError:
        return ImageFont.load_default()


def schematic(spec, folder):
    nodes, edges = spec["nodes"], spec["connections"]
    if not 1 <= len(nodes) <= 12 or len(edges) > 24:
        raise ValueError("A schematic supports up to 12 components and 24 connections.")
    identifiers = [node["id"] for node in nodes]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Component IDs must be unique.")
    columns = min(3, len(nodes))
    rows = math.ceil(len(nodes) / columns)
    width = columns * 410 + 120
    height = 180 + rows * 220
    canvas = Image.new("RGB", (width, height), "#f2e5ca")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, width, 115), fill="#213a2c")
    draw.text((45, 24), str(spec["title"])[:70], fill="#f2e5ca", font=font(33))
    draw.text((45, 72), "Schematic redraw  •  " + str(spec.get("source", ""))[:95],
              fill="#f2e5ca", font=font(17))
    centers = {node["id"]: (265 + i % columns * 410, 215 + i // columns * 220)
               for i, node in enumerate(nodes)}
    for link in edges:
        source, target = link["from"], link["to"]
        if source not in centers or target not in centers or source == target:
            raise ValueError("A connection must join two different listed components.")
        ax, ay = centers[source]
        bx, by = centers[target]
        dx, dy = bx - ax, by - ay
        boundary = 1 / max(abs(dx) / 120, abs(dy) / 45)
        start = (ax + dx * boundary, ay + dy * boundary)
        end = (bx - dx * boundary, by - dy * boundary)
        draw.line((start, end), fill="#40583d", width=4)
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        ex, ey = end
        draw.polygon([end, (ex-16*ux+8*uy, ey-16*uy-8*ux),
                            (ex-16*ux-8*uy, ey-16*uy+8*ux)], fill="#40583d")
        label = str(link.get("label", ""))[:38]
        if label:
            point = ((start[0] + ex) / 2, (start[1] + ey) / 2 - 12)
            draw.rectangle(draw.textbbox(point, label, font=font(15), anchor="mm"), fill="#f2e5ca")
            draw.text(point, label, fill="#181b16", font=font(15), anchor="mm")
    for node in nodes:
        x, y = centers[node["id"]]
        draw.rounded_rectangle((x-120, y-45, x+120, y+45), radius=14,
                               fill="#f9f4e8", outline="#213a2c", width=3)
        label = "\n".join(textwrap.wrap(node["label"][:78], width=22)[:3])
        for i, line in enumerate(label.splitlines()):
            draw.text((x, y + (i - (len(label.splitlines()) - 1) / 2) * 20),
                      line, anchor="mm", fill="#181b16", font=font(18))
    canvas.save(folder / "schematic.png")


def vector(values, length, positive=False):
    if len(values) != length or any(type(v) not in (int, float) or not math.isfinite(v)
                                    or abs(v) > 100000 or (positive and v <= 0) for v in values):
        raise ValueError("CAD dimensions and positions must be finite millimeter values.")
    return values


def write_scad(path, geometry, spec, parameters=()):
    notes = [str(spec["title"]), "Dimensions in millimeters."]
    notes.extend(f"Draft assumption: {note}" for note in spec.get("assumptions", []))
    for item in spec.get("sources", []):
        role = item.get("role", "Dimension evidence")
        notes.append(f"{role}: {item['name']} {item.get('location', '')}")
    comments = '\n'.join('// ' + line for note in notes for line in note.splitlines())
    path.write_text('\n'.join((comments, '/* [Dimensions in mm] */', *parameters,
                               '/* [Hidden] */', '$fn = 96;', geometry, '')))


def render_scad(path):
    if not OPENSCAD.is_file():
        raise RuntimeError("The local OpenSCAD renderer is unavailable.")
    result = subprocess.run([str(OPENSCAD), "--export-format", "binstl", "-o", str(path.with_suffix(".stl")), str(path)],
                            capture_output=True, text=True, timeout=60)
    if result.returncode or not path.with_suffix(".stl").is_file():
        raise RuntimeError(result.stderr.strip() or "OpenSCAD could not render the model.")


def cad(spec, folder):
    from build123d import Box, Cylinder, Polygon, Pos, Rot, export_step, extrude

    features = spec["features"]
    if not 1 <= len(features) <= 32:
        raise ValueError("Use 1–32 solid features.")
    model = None
    geometry = ""
    parameters = []
    for index, feature in enumerate(features, 1):
        center = vector(feature["center"], 3)
        kind, operation = feature["shape"], feature["operation"]
        rotation = vector(feature.get("rotation", [0, 0, 0]), 3)
        repeat = feature.get("repeat", 1)
        if type(repeat) is not int or not 1 <= repeat <= 48:
            raise ValueError("Radial repetition supports 1–48 copies.")
        if kind == "cylinder" and operation == "cut" and feature.get("through") and model is not None:
            if any(rotation):
                raise ValueError("An angled cut needs an explicit cutter length.")
            diameter, _ = vector(feature["size"], 2, positive=True)
            bounds = model.bounding_box()
            center = [center[0], center[1], (bounds.min.Z + bounds.max.Z) / 2]
            feature["center"] = center
            feature["size"] = [diameter, bounds.max.Z - bounds.min.Z + 2]
        position = Pos(*center)
        center_parameter = f"feature_{index}_center"
        parameters.append(f"{center_parameter} = {json.dumps(center)};")
        if kind == "box":
            size = vector(feature["size"], 3, positive=True)
            solid = Box(*size)
            size_parameter = f"feature_{index}_size"
            parameters.append(f"{size_parameter} = {json.dumps(size)};")
            primitive = f"cube({size_parameter}, center=true);"
        elif kind == "cylinder":
            diameter, height = vector(feature["size"], 2, positive=True)
            solid = Cylinder(diameter / 2, height)
            diameter_parameter = f"feature_{index}_diameter"
            height_parameter = f"feature_{index}_height"
            parameters.extend((f"{diameter_parameter} = {diameter};", f"{height_parameter} = {height};"))
            primitive = f"cylinder(d={diameter_parameter}, h={height_parameter}, center=true);"
        elif kind == "profile":
            points = feature.get("points", [])
            height, = vector(feature["size"], 1, positive=True)
            if not 3 <= len(points) <= 120 or len({tuple(point) for point in points}) != len(points):
                raise ValueError("A profile needs 3–120 distinct polygon points.")
            for point in points:
                vector(point, 2)
            profile = Polygon(*(tuple(point) for point in points), align=None)
            solid = Pos(0, 0, -height / 2) * extrude(profile, amount=height, dir=(0, 0, 1))
            points_parameter = f"feature_{index}_points"
            height_parameter = f"feature_{index}_height"
            parameters.extend((f"{points_parameter} = {json.dumps(points)};", f"{height_parameter} = {height};"))
            primitive = f"linear_extrude(height={height_parameter}, center=true) polygon({points_parameter});"
        else:
            raise ValueError("Supported CAD shapes are boxes, cylinders, and extruded profiles.")
        feature_scad = f"translate({center_parameter}) "
        if any(rotation):
            rotation_parameter = f"feature_{index}_rotation"
            parameters.append(f"{rotation_parameter} = {json.dumps(rotation)};")
            feature_scad += f"rotate({rotation_parameter}) "
            rx, ry, rz = rotation
            solid = Rot(0, 0, rz) * Rot(0, ry, 0) * Rot(rx, 0, 0) * solid
        feature_scad += primitive
        solid = position * solid
        if repeat > 1:
            count_parameter = f"feature_{index}_count"
            parameters.append(f"{count_parameter} = {repeat};")
            feature_scad = (f"for (i = [0:{count_parameter}-1]) "
                            f"rotate([0,0,i*360/{count_parameter}]) {feature_scad}")
            if operation == "cut":
                feature_scad = "union() { " + feature_scad + " }"
        for copy in range(repeat):
            part = solid if copy == 0 else Rot(0, 0, 360 * copy / repeat) * solid
            if operation == "add":
                model = part if model is None else model + part
            elif operation == "cut" and model is not None:
                model = model - part
            else:
                raise ValueError("Start with an additive solid before making cuts.")
        boolean = "union" if operation == "add" else "difference"
        geometry = f"{boolean}() {{\n{geometry}\n{feature_scad}\n}}" if geometry else feature_scad
    if model is None or not model.is_valid or not model.solids() or model.volume <= 0:
        raise ValueError("These dimensions did not produce a valid solid.")
    if not export_step(model, folder / "model.step"):
        raise RuntimeError("CAD export failed.")
    write_scad(folder / "model.scad", geometry, spec, parameters)
    render_scad(folder / "model.scad")

    mesh = (folder / "model.stl").read_bytes()
    if len(mesh) < 84:
        raise ValueError("OpenSCAD returned an incomplete STL.")
    count = struct.unpack_from("<I", mesh, 80)[0]
    if not count or len(mesh) != 84 + 50 * count:
        raise ValueError("OpenSCAD did not return a nonempty binary STL.")
    def project(vertex):
        x, y, z = vertex
        return ((x-y)*0.866, z-(x+y)*0.5, x+y+z)
    triangles = [
        [project(face[i:i+3]) for i in (3, 6, 9)]
        for face in struct.iter_unpack("<12fH", memoryview(mesh)[84:])
    ]
    points = [point for triangle in triangles for point in triangle]
    x_min, x_max = min(p[0] for p in points), max(p[0] for p in points)
    y_min, y_max = min(p[1] for p in points), max(p[1] for p in points)
    scale = min(750 / max(1e-8, x_max-x_min), 430 / max(1e-8, y_max-y_min))
    canvas = Image.new("RGB", (960, 590), "#f2e5ca")
    draw = ImageDraw.Draw(canvas)
    draw.text((36, 35), str(spec["title"])[:70], font=font(28), fill="#213a2c")
    for triangle in sorted(triangles, key=lambda tri: sum(point[2] for point in tri)):
        coords = [(480 + (x - (x_min+x_max)/2)*scale,
                   325 - (y - (y_min+y_max)/2)*scale) for x, y, _ in triangle]
        draw.polygon(coords, fill="#779471", outline="#4d684d", width=1)
    canvas.save(folder / "preview.png")


def sketch(spec, folder):
    points = spec["points"]
    if not 3 <= len(points) <= 120:
        raise ValueError("Use 3–120 polygon points.")
    for point in points:
        vector(point, 2)
    height, = vector([spec["height"]], 1, positive=True)
    if len({tuple(point) for point in points}) != len(points):
        raise ValueError("Each sketch point must be unique.")
    path = folder / "sketch.scad"
    write_scad(path, f"linear_extrude(height={height}) polygon({json.dumps(points)});", spec)
    render_scad(path)


def hydro_bundle(rotor):
    rotor = rotor.resolve()
    if rotor.parent != OUTPUTS.resolve() or not rotor.name.startswith("cad-"):
        raise ValueError("Choose an Offline Assistant rotor output.")
    rotor_spec = json.loads((rotor / "design.json").read_text())
    geometry = rotor_spec["hydro"]
    diameter, width, bore = vector([geometry["diameter"], geometry["width"], geometry["bore"]], 3, positive=True)
    bundle = rotor / "system"
    temporary = rotor / f".system-{uuid4().hex[:8]}"
    temporary.mkdir()
    electrical = temporary / "electrical"
    mount = temporary / "mount"
    electrical.mkdir()
    mount.mkdir()
    try:
        electrical_spec = json.loads((ROOT / "work/creek-electrical-template.json").read_text())
        mount_spec = json.loads((ROOT / "work/creek-mount-template.json").read_text())
        delta = (width - 611.5) / 2
        for feature in mount_spec["features"]:
            if feature["center"][0]:
                feature["center"][0] += math.copysign(1, feature["center"][0]) * delta
            else:
                feature["size"][0] += 2 * delta
        mount_spec["assumptions"][1] = (
            f"Rotor envelope {diameter:g} mm diameter × {width:g} mm overall width; bore {bore:g} mm. "
            f"Estimated pedestal spacing {746 + 2 * delta:.2f} mm center-to-center for fit-up only."
        )
        mount_spec["sources"] = rotor_spec.get("sources", [])
        schematic(electrical_spec, electrical)
        cad(mount_spec, mount)
        for destination, spec in ((electrical, electrical_spec), (mount, mount_spec)):
            (destination / "design.json").write_text(json.dumps(spec, indent=2) + "\n")
        (temporary / "assembly.scad").write_text(
            "// Fit-up concept in millimeters. Bearings and generator mount interfaces are placeholders.\n"
            "shaft_height = 450; // nominal concept shaft centerline, not a surveyed creek height\n"
            'color("darkseagreen") import("mount/model.stl");\n'
            'color("burlywood") translate([0,0,shaft_height]) rotate([0,90,0]) import("../model.stl");\n'
        )
        temporary.rename(bundle)
    except Exception:
        shutil.rmtree(temporary)
        raise
    return bundle


def landscape(spec, folder):
    """Draw a scaled rectangle-based concept plan from validated meter coordinates."""
    width, depth = vector(spec["site"], 2, positive=True)
    if max(width / depth, depth / width) > 20:
        raise ValueError("Provide site dimensions with an aspect ratio of 20:1 or less.")
    zones = spec["zones"]
    if not 1 <= len(zones) <= 16:
        raise ValueError("A site map needs 1–16 zones.")
    colors = {"crops": "#b6c99c", "water": "#a0bdcd", "habitat": "#729b75",
              "building": "#d6ac86", "access": "#e0cda6", "utility": "#d5c4ba"}
    canvas = Image.new("RGB", (1420, 860), "#f4ebd9")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1420, 125), fill="#213a2c")
    draw.text((48, 26), spec["title"][:70], fill="#fff4dd", font=font(35))
    draw.text((48, 79), f"Concept site plan  •  {width:g} × {depth:g} m  •  North at top",
              fill="#ecdfc2", font=font(20))
    scale = min(970 / width, 615 / depth)
    x0, y0 = 54 + (970-width*scale)/2, 145 + (615-depth*scale)/2
    boundary = (x0, y0, x0 + width*scale, y0 + depth*scale)
    draw.rectangle(boundary, fill="#e9e4ce", outline="#213a2c", width=3)
    for i, zone in enumerate(zones, 1):
        x, y, w, h = vector(zone["rect"], 4)
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > width+1e-6 or y+h > depth+1e-6:
            raise ValueError(f"Zone {i} falls outside the site boundary.")
        kind = zone.get("kind", "")
        rect = (x0+x*scale, y0+y*scale, x0+(x+w)*scale, y0+(y+h)*scale)
        draw.rectangle(rect, fill=colors.get(kind, "#bbccb4"), outline="#30483a", width=2)
        center = ((rect[0]+rect[2])/2, (rect[1]+rect[3])/2)
        draw.ellipse((center[0]-12, center[1]-12, center[0]+12, center[1]+12), fill="#26392d")
        draw.text(center, str(i), anchor="mm", fill="#fff6dc", font=font(14))
        row = 195 + 36*(i-1)
        draw.ellipse((1076, row, 1098, row+22), fill=colors.get(kind, "#bbccb4"), outline="#30483a")
        draw.text((1087, row+11), str(i), anchor="mm", fill="#213a2c", font=font(12))
        draw.text((1110, row), str(zone["name"])[:30], fill="#213a2c", font=font(18))
    draw.text((1075, 147), "Site zones", fill="#213a2c", font=font(25))
    bar = 10 ** math.floor(math.log10(width/3))
    draw.line((x0, 806, x0+bar*scale, 806), fill="#213a2c", width=5)
    draw.text((x0, 814), f"{bar:g} m", fill="#213a2c", font=font(17))
    draw.text((1075, 815), "Concept layout · verify site conditions", fill="#213a2c", font=font(16))
    canvas.save(folder / "site-map.png")
    guide = [spec["title"], "=" * len(spec["title"]), "",
             "Operating plan", "--------------"]
    guide.extend(f"{i}. {item}" for i, item in enumerate(spec["operations"], 1))
    guide.extend(("", "Assumptions and field checks", "----------------------------"))
    guide.extend(f"- {item}" for item in spec["assumptions"])
    guide.extend(("", "Offline references", "------------------"))
    guide.extend(f"- {item}" for item in spec.get("sources", []))
    (folder / "operating-plan.txt").write_text("\n".join(guide) + "\n")


def main():
    mode = sys.argv[1]
    if mode == "hydro":
        print(hydro_bundle(Path(sys.argv[2])))
        return
    if mode == "image":
        sys.stdout.buffer.write(source_image(Path(sys.argv[2]), int(sys.argv[3])))
        return
    handlers = {"schematic": schematic, "cad": cad, "sketch": sketch, "landscape": landscape}
    if mode not in handlers:
        raise ValueError("Unknown design type.")
    spec = json.load(sys.stdin)
    folder = OUTPUTS / f"{mode}-{uuid4().hex[:8]}"
    folder.mkdir()
    try:
        handlers[mode](spec, folder)
        (folder / "design.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    except Exception:
        for file in folder.iterdir():
            file.unlink()
        folder.rmdir()
        raise
    print(folder)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
