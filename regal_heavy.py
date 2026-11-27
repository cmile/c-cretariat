"""Regalux "Heavy" Holzregal aus Seitenteil-Latten 18 x 90 mm (110 cm) und Regalböden 80 x 46,2 cm.

Einzelregal: 4 Latten + 4 Böden. Doppelregal: 6 Latten + 8 Böden, die mittleren Latten
vorn und hinten werden von den Böden beider Felder geteilt.

Aufruf:  blender --background --python regal_heavy.py
Erzeugt regal_heavy.blend und regal_heavy.png neben diesem Skript.

Gesichert (Händlerangaben): Boden 800 x 462 mm, Seitenteilhöhe 1100 mm, Nadelholz unbehandelt.
Geschätzt (bitte am echten Teil nachmessen und hier anpassen): alles unter "ANNAHMEN".
"""
import math
import os

import bmesh
import bpy

MM = 0.001

# --- gesicherte Maße ---
W = 800 * MM        # Bodenlänge = Regalbreite
D = 462 * MM        # Bodenbreite = Regaltiefe
H = 1100 * MM       # Pfostenhöhe
N_SHELVES = 4

# --- Angaben des Nutzers ---
POST_T = 18 * MM        # Stärke der Seitenteil-Latte
POST_W = 90 * MM        # Breite der Seitenteil-Latte
CROSS_W = 90 * MM       # Querholz: Breite (in Regalbreite)
CROSS_H = 18 * MM       # Querholz: Höhe
# Boden: Längslatten auf zwei Querhölzern, kein umlaufender Rahmen
# Seitenteile sitzen an den langen Seiten (vorn/hinten) der Böden

# --- ANNAHMEN ---
N_SLATS = 5             # Längslatten je Boden
SLAT_W = 85 * MM        # Breite einer Latte
SLAT_T = 18 * MM        # Stärke einer Latte
BOTTOM_TOP = 100 * MM   # Oberkante des untersten Bodens
SCREW_R = 4 * MM        # Radius des Schraubenkopfs
# Oberkanten der Böden; der oberste schließt bündig mit den Latten ab
SHELF_TOPS = [BOTTOM_TOP + i * (H - BOTTOM_TOP) / (N_SHELVES - 1) for i in range(N_SHELVES)]
TOTAL_D = D + 2 * POST_T  # Außentiefe inkl. Seitenteile
REGAL_GAP = 500 * MM      # Abstand zwischen Einzel- und Doppelregal in der Szene
DOUBLE_X0 = W + REGAL_GAP
W_DOUBLE = 1200 * MM      # Bodenlänge im Doppelregal (Nutzervorgabe, kein Katalogmaß geprüft)
H_TALL = 1740 * MM        # längere Seitenteil-Variante (Nutzervorgabe)
# Doppelregal: linkes Ende und Mitte hoch, rechtes Ende bleibt bei H
DOUBLE_POST_H = {"L": H_TALL, "M1": H_TALL, "R": H}
# Zusätzliche Böden (Oberkanten) je Feld im Doppelregal: links zwei weitere,
# der oberste bündig mit den hohen Latten, der andere mittig darunter
DOUBLE_EXTRA_TOPS = {0: [(H + H_TALL) / 2, H_TALL]}
# Eckboden (Händlermaß 46,2 x 82,5 cm): Trapez mit 45°-Gehrung, lange Kante außen
CORNER_L = 825 * MM       # lange Kante
MITER_W = 35 * MM         # Breite der Leiste unter der Gehrung (aus dem Produktfoto geschätzt)
SCENE_W = DOUBLE_X0 + CORNER_L + W_DOUBLE


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def wood_material():
    mat = bpy.data.materials.new("Nadelholz")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.65

    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 25.0, 25.0)  # Maserung längs der lokalen X-Achse
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.62, 0.42, 0.22, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.86, 0.68, 0.44, 1)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    mat.diffuse_color = (0.80, 0.62, 0.38, 1)
    return mat


def board(name, length, size_y, size_z, center, mat, coll, along="X"):
    """Brett mit Länge entlang der lokalen X-Achse (Maserung), bei Bedarf gedreht."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.name = name
    ob.dimensions = (length, size_y, size_z)
    bpy.ops.object.transform_apply(scale=True)
    if along == "Y":
        ob.rotation_euler = (0, 0, math.pi / 2)
    elif along == "Z":
        ob.rotation_euler = (0, -math.pi / 2, 0)
    ob.location = center
    ob.data.materials.append(mat)
    bev = ob.modifiers.new("Fase", "BEVEL")
    bev.width = 1.5 * MM
    bev.segments = 2
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def new_collection(name, parent):
    coll = bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll


def post_positions(n_bays, x0, w):
    """(Name, Lage, x-Mitte, y-Mitte) der Seitenteil-Latten eines Regals mit n_bays Feldern.

    Die Latten liegen flach vor der Vorder- bzw. Hinterkante der Böden. Außen sind sie
    deckungsgleich mit den Enden der Querhölzer; zwischen zwei Feldern sitzt nur eine
    Latte mittig auf dem Stoß, die sich beide Böden teilen.
    """
    xs = [("L", POST_W / 2)]
    xs += [(f"M{i}", i * w) for i in range(1, n_bays)]
    xs += [("R", n_bays * w - POST_W / 2)]
    for tag, x in xs:
        for pos, y in (("vorn", -POST_T / 2), ("hinten", D + POST_T / 2)):
            yield tag, pos, x0 + x, y


def build_shelf(bay, idx, x0, w, top_z, mat, parent):
    n = idx + 1
    coll = new_collection(f"{parent.name}_Feld{bay + 1}_Boden{n}", parent)
    pre = f"{parent.name}_F{bay + 1}_B{n}"
    gap = (D - N_SLATS * SLAT_W) / (N_SLATS - 1)
    for i in range(N_SLATS):
        y = i * (SLAT_W + gap) + SLAT_W / 2
        board(f"{pre}_Latte_{i + 1}", w, SLAT_W, SLAT_T, (x0 + w / 2, y, top_z - SLAT_T / 2), mat, coll)
    cross_z = top_z - SLAT_T - CROSS_H / 2
    for tag, x in (("L", CROSS_W / 2), ("R", w - CROSS_W / 2)):
        board(f"{pre}_Querholz_{tag}", D, CROSS_W, CROSS_H, (x0 + x, D / 2, cross_z), mat, coll, along="Y")
    return cross_z


def screw_material():
    mat = bpy.data.materials.get("Schraube")
    if mat is None:
        mat = bpy.data.materials.new("Schraube")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.55, 0.55, 0.57, 1)
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.35
    return mat


def build_regal(name, n_bays, x0, w, mat, parent, post_h=None, extra_tops=None):
    """Regal mit n_bays Feldern nebeneinander, linke vordere Bodenecke bei x0.

    post_h: abweichende Lattenhöhen je Latte ("L", "M1", ..., "R").
    extra_tops: zusätzliche Boden-Oberkanten je Feldindex.
    """
    root = new_collection(name, parent)
    bay_cross_zs = []
    for bay in range(n_bays):
        tops = SHELF_TOPS + (extra_tops or {}).get(bay, [])
        bay_cross_zs.append([build_shelf(bay, i, x0 + bay * w, w, top, mat, root) for i, top in enumerate(tops)])

    posts = new_collection(f"{name}_Seitenteile", root)
    screws = new_collection(f"{name}_Schrauben", root)
    smat = screw_material()
    for pi, (tag, pos, x, y) in enumerate(post_positions(n_bays, x0, w)):
        h = (post_h or {}).get(tag, H)
        board(f"{name}_Seitenteil_{tag}_{pos}", h, POST_T, POST_W, (x, y, h / 2), mat, posts, along="Z")
        # Je Boden zwei Schrauben ins Querholz. Eine Mittellatte bekommt je Boden nur eine
        # Schraube pro Seite: links ins Querholz des linken, rechts ins Querholz des rechten Feldes.
        col = pi // 2  # 0 = linkes Ende, n_bays = rechtes Ende
        if col == 0:
            targets = [(dx, 0) for dx in (-POST_W / 4, POST_W / 4)]
        elif col == n_bays:
            targets = [(dx, n_bays - 1) for dx in (-POST_W / 4, POST_W / 4)]
        else:
            targets = [(-POST_W / 4, col - 1), (POST_W / 4, col)]
        outer_y = y - POST_T / 2 if pos == "vorn" else y + POST_T / 2
        for k, (dx, bay) in enumerate(targets):
            for bi, z in enumerate(bay_cross_zs[bay]):
                bpy.ops.mesh.primitive_cylinder_add(radius=SCREW_R, depth=1 * MM, vertices=16,
                                                    location=(x + dx, outer_y, z),
                                                    rotation=(math.pi / 2, 0, 0))
                ob = bpy.context.active_object
                ob.name = f"{name}_Schraube_{tag}_{pos}_B{bi + 1}_{k + 1}"
                ob.data.materials.append(smat)
                for c in ob.users_collection:
                    c.objects.unlink(ob)
                screws.objects.link(ob)


def prism(name, pts_uv, z0, z1, mirror, loc_xy, rot_z, mat, coll):
    """Prisma aus einem Grundriss-Polygon. Lokal: x = u (Faserrichtung), y = v bzw. -v bei mirror."""
    bm = bmesh.new()
    sign = -1.0 if mirror else 1.0
    bottom = [bm.verts.new((u, sign * v, z0)) for u, v in pts_uv]
    top = [bm.verts.new((u, sign * v, z1)) for u, v in pts_uv]
    n = len(pts_uv)
    bm.faces.new(bottom)
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = (loc_xy[0], loc_xy[1], 0)
    ob.rotation_euler = (0, 0, rot_z)
    me.materials.append(mat)
    bev = ob.modifiers.new("Fase", "BEVEL")
    bev.width = 1.5 * MM
    bev.segments = 2
    coll.objects.link(ob)
    return ob


def build_corner_shelf(pre, top_z, mirror, loc_xy, rot_z, mat, coll):
    """Eckboden: u = Länge ab dem geraden Ende, v = Tiefe ab der kurzen (inneren) Kante.

    Die Gehrung läuft von (CORNER_L - D, 0) nach (CORNER_L, D). Die Außenspitze ist quer zur
    Gehrung gekappt, damit dort ein um 45° gedrehtes Seitenteil flach anliegt. Unten sitzt am
    geraden Ende ein Querholz und entlang der Gehrung eine Leiste, die an der Innenecke
    übersteht und dort das zweite gedrehte Seitenteil trägt.
    """
    short = CORNER_L - D
    t = POST_W / 2 * math.sqrt(2)   # Kappung: je Boden die halbe Lattenbreite
    gap = (D - N_SLATS * SLAT_W) / (N_SLATS - 1)
    for i in range(N_SLATS):
        v0 = i * (SLAT_W + gap)
        v1 = v0 + SLAT_W
        if i == N_SLATS - 1:
            pts = [(0, v0), (short + v0, v0), (CORNER_L - t / 2, D - t / 2), (CORNER_L - t, D), (0, D)]
        else:
            pts = [(0, v0), (short + v0, v0), (short + v1, v1), (0, v1)]
        prism(f"{pre}_Latte_{i + 1}", pts, top_z - SLAT_T, top_z, mirror, loc_xy, rot_z, mat, coll)
    z1 = top_z - SLAT_T
    z0 = z1 - CROSS_H
    prism(f"{pre}_Querholz", [(0, 0), (CROSS_W, 0), (CROSS_W, D), (0, D)], z0, z1, mirror, loc_xy, rot_z, mat, coll)
    # Gehrungsleiste: Rechteck entlang der Gehrung, von 45 mm vor der Innenecke bis zur Kappung
    r = 1 / math.sqrt(2)
    a0, a1 = -POST_W / 2, D * math.sqrt(2) - POST_W / 2
    pt = lambda a, b: (short + (a - b) * r, (a + b) * r)
    prism(f"{pre}_Gehrungsleiste", [pt(a0, 0), pt(a1, 0), pt(a1, MITER_W), pt(a0, MITER_W)],
          z0, z1, mirror, loc_xy, rot_z, mat, coll)
    return (z0 + z1) / 2


def add_screw(name, loc, axis, coll):
    """axis: "X", "Y" oder ein Winkel um Z (Bohrrichtung in der Grundrissebene, 0 = entlang Y)."""
    if axis == "Y":
        rot = (math.pi / 2, 0, 0)
    elif axis == "X":
        rot = (0, math.pi / 2, 0)
    else:
        rot = (math.pi / 2, 0, axis)
    bpy.ops.mesh.primitive_cylinder_add(radius=SCREW_R, depth=1 * MM, vertices=16, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(screw_material())
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)


def build_corner_regal(name, x0, mat, parent):
    """Eckregal: hoher Eckteil aus zwei Eckboden-Schenkeln, rechts daran ein niedriges Feld.

    Schenkel A läuft entlang der Rückwand (x0 .. x0 + CORNER_L), gerades Ende rechts an der
    Mittellatte. Schenkel B läuft von der Ecke nach vorn (y von D bis D - CORNER_L).
    Rechts von der Mittellatte folgt ein normales Feld mit W_DOUBLE breiten Böden.
    """
    root = new_collection(name, parent)
    posts = new_collection(f"{name}_Seitenteile", root)
    screws = new_collection(f"{name}_Schrauben", root)
    tall_tops = SHELF_TOPS + [(H + H_TALL) / 2, H_TALL]
    xm = x0 + CORNER_L            # Stoß an der Mittellatte
    xr = xm + W_DOUBLE            # rechtes Ende
    yb = D - CORNER_L             # vorderes (gerades) Ende von Schenkel B

    tall_zs = []
    for i, top in enumerate(tall_tops):
        ca = new_collection(f"{name}_SchenkelA_Boden{i + 1}", root)
        tall_zs.append(build_corner_shelf(f"{name}_A_B{i + 1}", top, True, (xm, 0), math.pi, mat, ca))
        cb = new_collection(f"{name}_SchenkelB_Boden{i + 1}", root)
        build_corner_shelf(f"{name}_B_B{i + 1}", top, False, (x0 + D, yb), math.pi / 2, mat, cb)
    low_zs = [build_shelf(1, i, xm, W_DOUBLE, top, mat, root) for i, top in enumerate(SHELF_TOPS)]

    q = POST_W / 4

    def post_y(tag, x, back, h, screw_sets):
        """Latte vor der Vorder- (back=False) oder Rückseite, Breite in x. screw_sets: [(dx, zs)]."""
        y = D + POST_T / 2 if back else -POST_T / 2
        board(f"{name}_Seitenteil_{tag}", h, POST_T, POST_W, (x, y, h / 2), mat, posts, along="Z")
        ys = y + POST_T / 2 if back else y - POST_T / 2
        for k, (dx, zs) in enumerate(screw_sets):
            for bi, z in enumerate(zs):
                add_screw(f"{name}_Schraube_{tag}_B{bi + 1}_{k + 1}", (x + dx, ys, z), "Y", screws)

    def post_x(tag, y, x_face, outward, h, zs):
        """Latte an einer Längsseite von Schenkel B, Breite in y. outward = -1 (links) oder +1 (rechts)."""
        x = x_face + outward * POST_T / 2
        board(f"{name}_Seitenteil_{tag}", h, POST_W, POST_T, (x, y, h / 2), mat, posts, along="Z")
        for k, dy in enumerate((-q, q)):
            for bi, z in enumerate(zs):
                add_screw(f"{name}_Schraube_{tag}_B{bi + 1}_{k + 1}", (x + outward * POST_T / 2, y + dy, z), "X", screws)

    both = lambda zs: [(-q, zs), (q, zs)]
    for back, pos in ((False, "vorn"), (True, "hinten")):
        post_y(f"R_{pos}", xr - POST_W / 2, back, H, both(low_zs))
        post_y(f"M_{pos}", xm, back, H_TALL, [(-q, tall_zs), (q, low_zs)])
    # Ecke: zwei um 45° gedrehte Latten an den Enden der Gehrung (innen und außen),
    # verschraubt in die Stirnenden der beiden Gehrungsleisten
    r = 1 / math.sqrt(2)
    ex, ey = -r, r                      # Richtung der Gehrung von der Innen- zur Außenecke
    ix, iy = x0 + D, 0.0                # Innenecke
    miter_len = D * math.sqrt(2)
    for tag, a_face, outward in (("Ecke_innen", -POST_W / 2, -1), ("Ecke_aussen", miter_len - POST_W / 2, 1)):
        a_mid = a_face + outward * POST_T / 2
        ob = board(f"{name}_Seitenteil_{tag}", H_TALL, POST_T, POST_W,
                   (ix + a_mid * ex, iy + a_mid * ey, H_TALL / 2), mat, posts, along="Z")
        ob.rotation_euler = (0, -math.pi / 2, math.pi / 4)
        a_out = a_face + outward * POST_T
        for k, lat in enumerate((-MITER_W / 2, MITER_W / 2)):   # je eine Schraube pro Gehrungsleiste
            for bi, z in enumerate(tall_zs):
                loc = (ix + a_out * ex + lat * r, iy + a_out * ey + lat * r, z)
                add_screw(f"{name}_Schraube_{tag}_B{bi + 1}_{k + 1}", loc, math.pi / 4, screws)
    # gerades Ende von Schenkel B
    post_x("B_Ende_aussen", yb + POST_W / 2, x0, -1, H_TALL, tall_zs)
    post_x("B_Ende_innen", yb + POST_W / 2, x0 + D, 1, H_TALL, tall_zs)


def setup_render(out_png):
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"

    bpy.ops.mesh.primitive_plane_add(size=8, location=(SCENE_W / 2, D / 2, 0))
    floor = bpy.context.active_object
    floor.name = "Boden_Kulisse"
    fmat = bpy.data.materials.new("Kulisse")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.75, 0.75, 1)
    floor.data.materials.append(fmat)

    target = bpy.data.objects.new("Kameraziel", None)
    target.location = (SCENE_W / 2, D / 2, H_TALL * 0.42)
    scene.collection.objects.link(target)

    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    cam.data.lens = 50
    cam.location = (SCENE_W / 2 + 2.6, -5.6, 3.0)
    scene.collection.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    scene.camera = cam

    sun = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)

    world = bpy.data.worlds.new("Welt")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.92, 0.95, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.filepath = out_png


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    reset_scene()
    mat = wood_material()
    root = new_collection("Regale_Heavy", bpy.context.scene.collection)
    build_regal("Einzelregal", 1, 0.0, W, mat, root)
    build_corner_regal("Eckregal", DOUBLE_X0, mat, root)
    setup_render(os.path.join(here, "regal_heavy.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, "regal_heavy.blend"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
