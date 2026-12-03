#!/usr/bin/env python3
"""Generate an original, detailed WISE CITY RP urban-furniture GLB batch.
Run with: blender --background --python tools/blender/produce_urban_props.py
All geometry and materials are original procedural work for WISE CITY RP.
"""
import bpy, math, os, json
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "props", "urban_furniture")
os.makedirs(OUT, exist_ok=True)

def mat(name, color, metallic=0.0, rough=0.45, emission=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    if emission:
        emission_socket = p.inputs.get("Emission Color") or p.inputs.get("Emission")
        strength_socket = p.inputs.get("Emission Strength")
        if emission_socket:
            emission_socket.default_value = (*emission, 1.0)
        if strength_socket:
            strength_socket.default_value = 2.2
    return m

MAT = {
 "graphite": mat("Automotive graphite powder coat",(0.055,0.068,0.078),0.78,0.28),
 "steel": mat("Brushed stainless steel",(0.38,0.43,0.47),0.88,0.24),
 "aluminium": mat("Anodized aluminium",(0.62,0.66,0.68),0.82,0.25),
 "black": mat("Rubber and black polymer",(0.018,0.022,0.026),0.0,0.72),
 "glass": mat("Smoked safety glass",(0.12,0.22,0.25),0.18,0.12),
 "blue": mat("WISE civic deep blue",(0.018,0.105,0.24),0.52,0.3),
 "white": mat("Warm ceramic white",(0.82,0.84,0.82),0.12,0.32),
 "red": mat("Signal red",(0.72,0.025,0.018),0.12,0.25),
 "amber": mat("Signal amber",(1.0,0.38,0.018),0.08,0.22,(1.0,0.18,0.01)),
 "green": mat("Signal green",(0.015,0.48,0.12),0.08,0.22,(0.01,0.35,0.04)),
 "warm_led": mat("Warm LED diffuser",(1.0,0.78,0.43),0.0,0.2,(1.0,0.62,0.25)),
 "concrete": mat("Architectural cast concrete",(0.38,0.39,0.37),0.0,0.86),
 "wood": mat("Thermo treated timber",(0.24,0.105,0.045),0.0,0.48),
 "green": mat("Landscape evergreen",(0.055,0.22,0.10),0.0,0.82),
 "soil": mat("Dark planter soil",(0.075,0.043,0.024),0.0,0.96),
 "yellow": mat("Road safety yellow",(0.95,0.55,0.025),0.25,0.34),
 "screen": mat("Digital display glass",(0.012,0.035,0.055),0.28,0.16,(0.015,0.08,0.14)),
 "paper": mat("Sign enamel",(0.9,0.91,0.88),0.22,0.3),
}

def finish(obj, material, bevel=0.025):
    if material: obj.data.materials.append(material)
    if obj.type == "MESH":
        for p in obj.data.polygons: p.use_smooth = True
        if bevel:
            mod=obj.modifiers.new("Machined edge radii","BEVEL")
            mod.width=bevel; mod.segments=3
            mod.profile=0.5
            mod2=obj.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return obj

def box(name, loc, scale, material, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o,material,bevel)

def cyl(name, loc, radius, depth, material, vertices=48, bevel=0.012):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name
    return finish(o,material,bevel)

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o,material,0)

def torus(name, loc, major, minor, material, rot=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, major_radius=major, minor_radius=minor, location=loc)
    o=bpy.context.object; o.name=name
    if rot: o.rotation_euler=rot
    return finish(o,material,0)

def rod(name, a, b, radius, material, vertices=24):
    mid=(Vector(a)+Vector(b))*0.5
    d=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length, location=mid)
    o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return finish(o,material,0.008)

def curve(name, points, radius, material):
    c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.resolution_u=24
    c.bevel_depth=radius; c.bevel_resolution=5
    s=c.splines.new("BEZIER"); s.bezier_points.add(len(points)-1)
    for p,co in zip(s.bezier_points,points):
        p.co=co; p.handle_left_type="AUTO"; p.handle_right_type="AUTO"
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o)
    o.data.materials.append(material); return o

def reset(name):
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    for c in list(bpy.data.collections):
        if c.name != "Collection": bpy.data.collections.remove(c)
    col=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[col.name]

def export(slug, label, category="urban_furniture"):
    bpy.ops.object.select_all(action="SELECT")
    path=os.path.join(OUT,slug+".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_materials="EXPORT", export_cameras=False, export_lights=False)
    return {"id":slug,"name_en":label,"path":"res://assets/models/props/urban_furniture/"+slug+".glb",
            "category":category,"license":"Original WISE CITY RP procedural geometry and materials; no third-party mesh data.",
            "format":"glb","status":"generated_pending_visual_and_Godot_validation"}

assets=[]

# 01 — curved-head, multi-part civic LED street lamp
reset("StreetLamp")
cyl("Flanged foundation",(0,0,0.10),0.24,0.20,MAT["concrete"])
cyl("Anchor collar",(0,0,0.25),0.15,0.12,MAT["steel"])
cyl("Tapered mast lower",(0,0,1.75),0.085,2.95,MAT["graphite"])
cyl("Mast upper",(0,0,3.35),0.062,1.0,MAT["aluminium"])
curve("Swan neck arm",[(0,0,3.75),(0,0,4.12),(0.25,0,4.34),(0.72,0,4.34),(1.05,0,4.22)],0.052,MAT["graphite"])
box("LED luminaire housing",(1.0,0,4.17),(0.72,0.30,0.13),MAT["aluminium"],0.06)
box("Diffuser lens",(1.0,-0.002,4.095),(0.60,0.22,0.018),MAT["warm_led"],0.025)
box("Service access panel",(0,-0.086,1.0),(0.09,0.012,0.28),MAT["steel"],0.015)
assets.append(export("wise_civic_led_street_lamp","Civic LED street lamp"))

# 02 — premium glazed bus shelter with curved roof, seating and signage
reset("BusShelter")
for x in (-1.65,1.65):
    for y in (-0.58,0.58):
        rod("Structural post",(x,y,0.12),(x,y,2.55),0.045,MAT["graphite"])
box("Roof fascia",(0,0.58,2.52),(3.55,0.12,0.18),MAT["blue"],0.05)
box("Roof canopy",(0,0,2.62),(3.48,1.35,0.12),MAT["aluminium"],0.07)
for x in (-1.5,-0.5,0.5,1.5):
    box("Safety glass panel",(x,0.56,1.36),(0.92,0.025,2.1),MAT["glass"],0.012)
box("Rear lower kick panel",(0,0.535,0.35),(3.2,0.06,0.42),MAT["graphite"],0.025)
for x in (-1.0,-0.5,0,0.5,1.0):
    box("Timber seat slat",(x,-0.28,0.56),(0.43,0.42,0.055),MAT["wood"],0.025)
for x in (-1.35,1.35):
    rod("Seat support",(x,-0.28,0.18),(x,-0.28,0.54),0.035,MAT["steel"])
box("Route information display",(1.38,0.47,1.75),(0.36,0.06,0.58),MAT["screen"],0.025)
box("Shelter nameplate",(0,0.49,2.35),(1.0,0.035,0.16),MAT["white"],0.015)
assets.append(export("wise_premium_glazed_bus_shelter","Premium glazed bus shelter"))

# 03 — three-aspect traffic signal with visors and backplate
reset("TrafficSignal")
rod("Signal pole",(0,0,0.1),(0,0,3.5),0.095,MAT["graphite"])
cyl("Pole base",(0,0,0.25),0.19,0.36,MAT["steel"])
box("Signal backplate",(0,-0.17,2.55),(0.52,0.36,1.48),MAT["graphite"],0.10)
for z,m in [(3.0,MAT["red"]),(2.55,MAT["amber"]),(2.10,MAT["green"])]:
    cyl("Lens bezel",(0,-0.38,z),0.19,0.09,MAT["steel"])
    sphere("LED lens",(0,-0.44,z),(0.145,0.055,0.145),m)
    box("Sun visor",(0,-0.42,z+0.17),(0.48,0.18,0.055),MAT["graphite"],0.025)
assets.append(export("wise_three_aspect_traffic_signal","Three-aspect traffic signal"))

# 04 — detailed cast-iron hydrant with caps and chains
reset("Hydrant")
cyl("Main barrel",(0,0,0.64),0.19,0.88,MAT["red"])
cyl("Bonnet",(0,0,1.12),0.22,0.18,MAT["red"])
sphere("Crown",(0,0,1.23),(0.19,0.19,0.12),MAT["red"])
cyl("Top nut",(0,0,1.36),0.065,0.16,MAT["steel"],6)
for side in (-1,1):
    rod("Side outlet neck",(0,0,0.75),(side*0.27,0,0.75),0.11,MAT["red"])
    cyl("Outlet flange",(side*0.30,0,0.75),0.15,0.10,MAT["steel"])
    cyl("Outlet cap",(side*0.37,0,0.75),0.12,0.10,MAT["red"])
    torus("Outlet rim",(side*0.425,0,0.75),0.09,0.012,MAT["steel"],(0,math.pi/2,0))
cyl("Foot flange",(0,0,0.18),0.27,0.14,MAT["steel"])
assets.append(export("wise_cast_iron_fire_hydrant","Cast iron fire hydrant"))

# 05 — sculpted park bench, timber slats and cast supports
reset("ParkBench")
for x in (-0.78,0.78):
    for y in (-0.23,0.23):
        rod("Leg",(x,y,0.12),(x,y,0.48),0.045,MAT["graphite"])
    curve("Arm rest",[(x,-0.25,0.49),(x,-0.25,0.72),(x,0.18,0.72),(x,0.25,0.58)],0.035,MAT["steel"])
for i in range(7):
    y=-0.27+i*0.09
    box("Seat timber slat",(0,y,0.53),(1.85,0.075,0.065),MAT["wood"],0.028)
for i in range(5):
    z=0.72+i*0.085
    box("Backrest timber slat",(0,0.26,z),(1.82,0.065,0.07),MAT["wood"],0.025)
assets.append(export("wise_modern_park_bench","Modern timber and steel park bench"))

# 06 — street litter bin with domed hood and stainless liner
reset("LitterBin")
cyl("Pedestal",(0,0,0.12),0.19,0.22,MAT["steel"])
cyl("Bin body",(0,0,0.78),0.25,1.12,MAT["graphite"])
for z in (0.28,1.25):
    torus("Reinforcing rim",(0,0,z),0.245,0.025,MAT["steel"])
box("Waste aperture",(0,-0.246,0.98),(0.30,0.025,0.18),MAT["black"],0.07)
cyl("Domed lid",(0,0,1.39),0.27,0.10,MAT["steel"])
sphere("Rounded cap",(0,0,1.44),(0.20,0.20,0.08),MAT["steel"])
box("Collection label",(0,-0.253,0.58),(0.18,0.012,0.12),MAT["white"],0.015)
assets.append(export("wise_stainless_litter_bin","Stainless civic litter bin"))

# 07 — digital parking meter with weather hood and tactile controls
reset("ParkingMeter")
cyl("Post footing",(0,0,0.12),0.16,0.20,MAT["concrete"])
cyl("Support post",(0,0,0.85),0.045,1.35,MAT["steel"])
box("Meter enclosure",(0,-0.02,1.62),(0.34,0.25,0.64),MAT["blue"],0.075)
box("Display glass",(0,-0.154,1.77),(0.23,0.018,0.16),MAT["screen"],0.025)
box("Keypad panel",(0,-0.154,1.55),(0.20,0.018,0.13),MAT["steel"],0.02)
for x in (-0.055,0,0.055):
    for z in (1.52,1.56,1.60):
        sphere("Rubber keypad",(x,-0.17,z),(0.014,0.012,0.012),MAT["black"])
box("Rain hood",(0,-0.02,1.98),(0.42,0.34,0.055),MAT["graphite"],0.025)
box("Ticket slot",(0,-0.154,1.40),(0.13,0.018,0.025),MAT["black"],0.01)
assets.append(export("wise_smart_parking_meter","Smart parking meter"))

# 08 — stainless anti-ram bollard with reflective rings
reset("Bollard")
cyl("Anchoring base",(0,0,0.10),0.16,0.16,MAT["concrete"])
cyl("Bollard shaft",(0,0,0.53),0.085,0.78,MAT["steel"])
sphere("Rounded cap",(0,0,0.94),(0.085,0.085,0.09),MAT["steel"])
for z in (0.62,0.76):
    torus("Reflective safety band",(0,0,z),0.086,0.014,MAT["yellow"])
assets.append(export("wise_stainless_safety_bollard","Stainless reflective safety bollard"))

# 09 — architectural planter with soil and varied foliage
reset("Planter")
box("Stone planter shell",(0,0,0.38),(1.25,0.72,0.72),MAT["concrete"],0.11)
box("Recessed soil surface",(0,0,0.76),(1.05,0.53,0.035),MAT["soil"],0.03)
for x,y,z,s in [(-0.34,-0.08,1.00,0.25),(0.0,0.05,1.15,0.31),(0.34,-0.02,1.02,0.24),(-0.15,0.14,1.22,0.20),(0.22,0.16,1.20,0.22)]:
    sphere("Evergreen foliage",(x,y,z),(s,s*0.82,s*1.18),MAT["green"])
assets.append(export("wise_architectural_planter","Architectural landscape planter"))

# 10 — illuminated wayfinding pylon
reset("Wayfinding")
box("Pylon plinth",(0,0,0.12),(0.72,0.52,0.24),MAT["concrete"],0.06)
box("Pylon body",(0,0,1.42),(0.58,0.22,2.55),MAT["blue"],0.12)
box("Header lightbox",(0,-0.12,2.35),(0.46,0.025,0.48),MAT["white"],0.035)
box("Arrow panel upper",(0,-0.124,1.72),(0.42,0.018,0.30),MAT["paper"],0.02)
box("Arrow panel lower",(0,-0.124,1.30),(0.42,0.018,0.30),MAT["paper"],0.02)
box("LED base strip",(0,-0.12,0.30),(0.44,0.025,0.035),MAT["warm_led"],0.01)
assets.append(export("wise_illuminated_wayfinding_pylon","Illuminated civic wayfinding pylon"))

# 11 — utility cabinet with double doors, hinges and vents
reset("UtilityCabinet")
box("Cabinet plinth",(0,0,0.08),(0.92,0.62,0.16),MAT["concrete"],0.04)
box("Weatherproof cabinet",(0,0,0.90),(0.86,0.56,1.52),MAT["graphite"],0.075)
for x in (-0.20,0.20):
    box("Access door",(x,-0.286,0.92),(0.38,0.025,1.27),MAT["aluminium"],0.035)
    for z in (0.52,0.60,1.28,1.36):
        box("Vent slot",(x,-0.305,z),(0.22,0.012,0.018),MAT["black"],0.008)
    box("Door handle",(x+0.12,-0.325,0.95),(0.025,0.025,0.14),MAT["steel"],0.01)
for z in (0.20,1.60):
    torus("Cabinet seal",(0,0,z),0.02,0.006,MAT["steel"])
assets.append(export("wise_weatherproof_utility_cabinet","Weatherproof street utility cabinet"))

# 12 — municipal mailbox with collection flap and raised top
reset("Mailbox")
cyl("Post base",(0,0,0.12),0.13,0.20,MAT["concrete"])
cyl("Support post",(0,0,0.76),0.045,1.22,MAT["graphite"])
box("Mailbox body",(0,-0.02,1.52),(0.66,0.38,0.78),MAT["blue"],0.11)
sphere("Rounded mailbox crown",(0,0,1.90),(0.33,0.19,0.13),MAT["blue"])
box("Mail slot",(0,-0.218,1.69),(0.40,0.025,0.055),MAT["black"],0.018)
box("Collection plate",(0,-0.222,1.36),(0.34,0.018,0.20),MAT["paper"],0.025)
box("Flag hinge",(0.34,0,1.55),(0.04,0.08,0.12),MAT["steel"],0.015)
rod("Collection flag",(0.36,0,1.58),(0.55,0,1.80),0.018,MAT["red"])
assets.append(export("wise_municipal_mailbox","Municipal postal mailbox"))

# 13 — vending machine with glass, product bays and coin interface
reset("VendingMachine")
box("Machine cabinet",(0,0,1.08),(0.92,0.72,2.12),MAT["graphite"],0.09)
box("Display window",(0,-0.37,1.30),(0.60,0.025,1.18),MAT["glass"],0.035)
for z in (0.93,1.27,1.61):
    box("Product shelf",(0,-0.39,z),(0.54,0.035,0.035),MAT["steel"],0.008)
for x in (-0.19,0,0.19):
    for z in (1.05,1.39,1.72):
        sphere("Packaged product",(x,-0.415,z),(0.065,0.045,0.10),MAT["yellow"] if z>1.3 else MAT["red"])
box("Payment terminal",(0.37,-0.38,1.35),(0.16,0.04,0.30),MAT["screen"],0.025)
box("Dispense hatch",(0,-0.38,0.48),(0.52,0.08,0.22),MAT["black"],0.04)
box("Brand header",(0,-0.37,2.08),(0.62,0.025,0.18),MAT["blue"],0.025)
assets.append(export("wise_civic_vending_machine","Civic vending machine"))

# 14 — enamel street-name sign on decorative twin brackets
reset("StreetSign")
rod("Sign post",(0,0,0.08),(0,0,2.95),0.055,MAT["graphite"])
for z in (2.25,2.65):
    rod("Mounting arm",(-0.08,0,z),(0.10,0,z),0.025,MAT["steel"])
    box("Enamel street blade",(0.48,0,z),(0.92,0.12,0.28),MAT["blue"],0.035)
    box("Reflective sign face",(0.48,-0.066,z),(0.82,0.012,0.19),MAT["paper"],0.015)
assets.append(export("wise_enamel_street_name_sign","Enamel street-name sign"))

# 15 — public information / emergency call point with speaker grille
reset("PublicCallPoint")
box("Call point pedestal",(0,0,0.12),(0.48,0.42,0.24),MAT["concrete"],0.06)
box("Call point enclosure",(0,0,1.02),(0.42,0.30,1.62),MAT["blue"],0.085)
box("Instruction lightbox",(0,-0.16,1.55),(0.28,0.02,0.30),MAT["white"],0.02)
box("Call button bezel",(0,-0.18,1.12),(0.19,0.05,0.19),MAT["red"],0.045)
sphere("Emergency call button",(0,-0.213,1.12),(0.065,0.025,0.065),MAT["warm_led"])
for i in range(7):
    box("Speaker grille",(0,-0.16,0.78+i*0.035),(0.20,0.012,0.012),MAT["black"],0.004)
box("Service access panel",(0,-0.16,0.48),(0.26,0.02,0.12),MAT["steel"],0.015)
assets.append(export("wise_public_emergency_call_point","Public emergency call point"))

manifest={"schema":"wise-city-urban-furniture-batch-v1","batch":"asset-production-batch-01",
          "license":"All 15 models are original procedural geometry and materials created for WISE CITY RP. No third-party meshes or game assets.",
          "engine_target":"Godot 4.7 glTF 2.0 GLB","validation_note":"Generated by Blender; visual review, Godot import, collision setup and Android performance checks remain required.",
          "count":len(assets),"assets":assets}
with open(os.path.join(OUT,"urban_furniture_manifest.json"),"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
print("WISE CITY urban furniture generated:",len(assets),"GLB models")

# WISE CITY production pipeline: GLB generation is followed by container validation and Git LFS commit.

# Pipeline retry marker: urban export dependency fix 2026-12-03T16:10Z
