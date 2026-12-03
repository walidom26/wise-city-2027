#!/usr/bin/env python3
"""WISE CITY RP — original urban infrastructure batch 02.
Run: blender --background --python tools/blender/produce_urban_infrastructure_02.py
All models are original procedural geometry/materials; not copied from OneState.
"""
import bpy, os, json, math
from mathutils import Vector

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
OUT=os.path.join(ROOT,"assets","models","props","urban_infrastructure_02")
os.makedirs(OUT,exist_ok=True)

def mat(name,color,metal=0.0,rough=.45,emission=None):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal; p.inputs["Roughness"].default_value=rough
    if emission:
        e=p.inputs.get("Emission Color") or p.inputs.get("Emission")
        s=p.inputs.get("Emission Strength")
        if e: e.default_value=(*emission,1)
        if s: s.default_value=1.8
    return m

M={
 "graphite":mat("Infrastructure graphite powder coat",(.035,.048,.06),.78,.27),
 "steel":mat("Brushed stainless steel",(.48,.53,.56),.88,.23),
 "alloy":mat("Anodised aluminium",(.68,.71,.72),.82,.25),
 "rubber":mat("Industrial rubber",(.018,.021,.024),0,.82),
 "glass":mat("Smoked laminated glass",(.045,.14,.18),.35,.12),
 "blue":mat("WISE civic navy enamel",(.012,.065,.16),.52,.28),
 "white":mat("Ceramic white enamel",(.82,.84,.82),.12,.31),
 "red":mat("Safety signal red",(.72,.025,.018),.12,.26),
 "amber":mat("Amber LED",(.95,.34,.018),.05,.22,(1,.20,.01)),
 "green":mat("Status green LED",(.015,.42,.12),.05,.22,(.01,.30,.04)),
 "concrete":mat("Cast architectural concrete",(.36,.38,.38),0,.88),
 "dark":mat("Display glass",(.008,.025,.04),.22,.13,(.01,.045,.08)),
 "wood":mat("Thermowood slats",(.24,.105,.045),0,.52),
 "yellow":mat("Road safety yellow",(.96,.58,.025),.22,.34),
 "soil":mat("Landscape soil",(.07,.042,.023),0,.96)
}

def finish(o,m,b=.018):
    if m:o.data.materials.append(m)
    if o.type=="MESH":
        for p in o.data.polygons:p.use_smooth=True
        if b:
            q=o.modifiers.new("Manufactured edge radii","BEVEL");q.width=b;q.segments=3
            o.modifiers.new("Weighted production normals","WEIGHTED_NORMAL")
    return o

def box(n,loc,size,m,b=.018):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=n;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m,b)

def cyl(n,loc,r,d,m,verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=loc)
    o=bpy.context.object;o.name=n
    return finish(o,m,.01)

def sphere(n,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
    o=bpy.context.object;o.name=n;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m,0)

def rod(n,a,b,r,m):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    return finish(o,m,.006)

def reset():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)

def export(slug,label,category):
    bpy.ops.object.select_all(action="SELECT")
    path=os.path.join(OUT,slug+".glb")
    bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",use_selection=True,
        export_apply=True,export_materials="EXPORT",export_cameras=False,export_lights=False)
    return {"id":slug,"name_en":label,"path":"res://assets/models/props/urban_infrastructure_02/"+slug+".glb",
            "category":category,"format":"glb",
            "license":"Original WISE CITY RP procedural geometry and materials; no third-party mesh data.",
            "status":"generated_pending_visual_review_Godot_import_collision_and_mobile_profiling"}

assets=[]

# 01 — dual-port AC electric vehicle charging station
reset()
box("Charger weighted concrete footing",(0,0,.12),(.72,.62,.24),M["concrete"],.06)
box("Weather sealed charging cabinet",(0,0,1.18),(.58,.38,1.92),M["white"],.10)
box("Upper navy fascia",(0,-.205,1.92),(.54,.025,.34),M["blue"],.035)
box("Status display glass",(0,-.224,1.93),(.32,.018,.19),M["dark"],.018)
for x in (-.17,.17): sphere("Charging status LED",(x,-.24,1.79),(.025,.012,.025),M["green"])
for x in (-.19,.19):
    box("Cable socket bezel",(x,-.215,1.35),(.16,.035,.18),M["graphite"],.035)
    cyl("Socket inner ring",(x,-.242,1.35),.052,.018,M["steel"])
    rod("Charging cable",(x,.02,1.35),(x*1.45,.20,.38),.026,M["rubber"])
    box("Charging connector handle",(x*1.45,.20,.30),(.10,.18,.24),M["graphite"],.035)
box("Lower service hatch",(0,-.205,.63),(.38,.025,.28),M["alloy"],.02)
assets.append(export("wise_dual_port_ev_charger","Dual-port public EV charging station","transport_infrastructure"))

# 02 — parking access control barrier with cabinet, boom and warning lamps
reset()
box("Barrier concrete plinth",(0,0,.10),(1.10,.72,.20),M["concrete"],.06)
box("Barrier cabinet",(0,0,.90),(.78,.55,1.48),M["white"],.09)
box("Control fascia",(0,-.285,1.22),(.55,.025,.34),M["blue"],.025)
box("Status display",(0,-.304,1.28),(.30,.012,.12),M["dark"],.01)
sphere("Access green lamp",(-.18,-.31,1.08),(.045,.02,.045),M["green"])
sphere("Access red lamp",(.18,-.31,1.08),(.045,.02,.045),M["red"])
rod("Boom pivot",(0,0,1.40),(.0,0,1.64),.11,M["steel"])
box("Barrier boom",(2.10,0,1.58),(4.15,.10,.10),M["white"],.035)
for x in [0.35,.85,1.35,1.85,2.35,2.85,3.35]:
    box("Reflective boom marking",(x,-.056,1.58),(.22,.012,.105),M["red"],.008)
assets.append(export("wise_automatic_parking_barrier","Automatic parking access barrier","transport_infrastructure"))

# 03 — stainless public drinking fountain, basin and push control
reset()
box("Fountain pedestal",(0,0,.53),(.62,.54,1.06),M["steel"],.10)
box("Basin slab",(0,-.12,1.12),(.92,.72,.16),M["alloy"],.10)
box("Basin inset",(0,-.12,1.205),(.58,.42,.025),M["graphite"],.09)
rod("Gooseneck tap",(-.12,-.20,1.20),(-.12,-.20,1.52),.035,M["steel"])
rod("Tap outlet",(-.12,-.20,1.52),(.02,-.20,1.52),.028,M["steel"])
sphere("Push button",(.25,-.29,1.22),(.06,.025,.06),M["blue"])
box("Drain grille",(0,-.12,1.225),(.18,.12,.012),M["dark"],.01)
assets.append(export("wise_stainless_public_drinking_fountain","Stainless public drinking fountain","public_amenity"))

# 04 — secure parcel locker bank with individual doors and touchscreen
reset()
box("Locker bank plinth",(0,0,.12),(2.65,.82,.24),M["concrete"],.05)
box("Weatherproof locker enclosure",(0,0,1.30),(2.55,.72,2.36),M["graphite"],.08)
for row in range(3):
  for col in range(6):
    x=-1.02+col*.408; z=.48+row*.70
    box("Individual parcel locker door",(x,-.372,z),(.36,.025,.62),M["steel"] if (row+col)%3 else M["blue"],.025)
    box("Door label window",(x,-.391,z+.18),(.13,.012,.045),M["dark"],.006)
    sphere("Electronic lock indicator",(x+.13,-.405,z-.13),(.018,.012,.018),M["green"])
box("Parcel terminal",(1.34,-.40,1.28),(.34,.10,1.10),M["blue"],.035)
box("Touchscreen",(1.34,-.46,1.53),(.24,.018,.28),M["dark"],.018)
box("Scanner window",(1.34,-.46,1.19),(.16,.018,.10),M["green"],.012)
assets.append(export("wise_secure_parcel_locker_bank","Secure smart parcel locker bank","public_amenity"))

# 05 — recycling station with three separated, clearly coded compartments
reset()
box("Recycling station base",(0,0,.12),(1.95,.72,.24),M["concrete"],.06)
for i,(x,color) in enumerate([(-.64,M["blue"]),(0,M["green"]),(.64,M["yellow"])]):
    box("Recycling compartment",(x,0,.88),(.58,.62,1.28),M["graphite"],.075)
    box("Colour coded front panel",(x,-.318,.93),(.46,.025,.80),color,.035)
    box("Deposit aperture",(x,-.34,1.42),(.30,.025,.12),M["dark"],.045)
    box("Top lid",(x,0,1.55),(.62,.68,.12),M["steel"],.045)
    box("Category icon plaque",(x,-.344,.58),(.26,.018,.16),M["white"],.02)
assets.append(export("wise_triple_stream_recycling_station","Three-stream civic recycling station","public_amenity"))

# 06 — premium bicycle parking rack with multiple inverted-U hoops
reset()
box("Rack anchoring strip",(0,0,.08),(3.25,.32,.16),M["concrete"],.04)
for x in [-1.25,-.42,.42,1.25]:
    rod("Bicycle rack inverted U left",(x-.22,0,.12),(x-.22,0,.88),.035,M["steel"])
    rod("Bicycle rack crown",(x-.22,0,.88),(x+.22,0,.88),.035,M["steel"])
    rod("Bicycle rack inverted U right",(x+.22,0,.88),(x+.22,0,.12),.035,M["steel"])
assets.append(export("wise_stainless_bicycle_parking_rack","Stainless multi-bay bicycle rack","street_furniture"))

# 07 — municipal smart parking payment terminal with solar canopy
reset()
box("Meter footing",(0,0,.12),(.62,.52,.24),M["concrete"],.05)
box("Payment terminal body",(0,0,1.25),(.46,.34,2.18),M["blue"],.075)
box("Sun shield",(0,-.02,2.40),(.68,.58,.10),M["graphite"],.035)
box("Solar panel",(0,-.02,2.46),(.48,.38,.025),M["dark"],.01)
box("Touchscreen",(0,-.183,1.78),(.30,.02,.34),M["dark"],.02)
box("Contactless reader",(0,-.19,1.35),(.18,.025,.14),M["alloy"],.02)
box("Ticket outlet",(0,-.19,1.05),(.20,.025,.10),M["graphite"],.015)
box("Coin return hatch",(0,-.19,.78),(.18,.025,.09),M["steel"],.015)
for x in (-.13,.13): sphere("Terminal status LED",(x,-.21,2.02),(.018,.01,.018),M["green"])
assets.append(export("wise_solar_smart_parking_terminal","Solar smart parking payment terminal","transport_infrastructure"))

# 08 — pedestrian refuge island bollard beacon with tactile base
reset()
cyl("Concrete beacon footing",(0,0,.13),.32,.26,M["concrete"])
cyl("Stainless lower collar",(0,0,.30),.22,.12,M["steel"])
cyl("Reflective bollard shaft",(0,0,.92),.13,1.12,M["graphite"])
for z in (.66,1.02): cyl("Reflective safety band",(0,0,z),.137,.10,M["yellow"])
cyl("Beacon crown",(0,0,1.52),.16,.18,M["alloy"])
sphere("LED beacon diffuser",(0,0,1.64),(.13,.13,.10),M["amber"])
assets.append(export("wise_pedestrian_refuge_beacon","Pedestrian refuge illuminated beacon","street_furniture"))

# 09 — modular public information kiosk with roof and map display
reset()
box("Kiosk plinth",(0,0,.12),(1.75,.88,.24),M["concrete"],.06)
box("Kiosk body",(0,0,1.38),(1.62,.72,2.36),M["white"],.07)
box("Kiosk roof cap",(0,0,2.62),(1.82,.88,.16),M["blue"],.045)
box("Large information display",(0,-.372,1.62),(1.30,.025,1.12),M["dark"],.035)
box("Display content panel",(0,-.392,1.62),(1.18,.012,.98),M["glass"],.018)
box("Map legend panel",(-.44,-.405,1.28),(.28,.012,.22),M["white"],.01)
box("Help call button",(.48,-.41,1.28),(.12,.035,.12),M["amber"],.025)
box("Lower service access",(0,-.37,.48),(.82,.025,.28),M["steel"],.02)
assets.append(export("wise_interactive_city_information_kiosk","Interactive city information kiosk","public_amenity"))

# 10 — covered motorcycle parking canopy with steel columns and roof ribs
reset()
for x in (-2.1,2.1):
  for y in (-.78,.78):
    rod("Canopy steel column",(x,y,.12),(x,y,2.85),.075,M["graphite"])
box("Canopy main roof",(0,0,2.88),(4.65,1.92,.16),M["alloy"],.06)
for x in [-1.8,-1.2,-.6,0,.6,1.2,1.8]:
    box("Roof standing seam rib",(x,0,2.98),(.035,1.82,.045),M["steel"],.012)
box("Rear fascia",(0,.94,2.75),(4.55,.10,.25),M["blue"],.025)
for x in (-1.45,1.45):
    box("LED canopy strip",(x,-.02,2.78),(.10,1.55,.025),M["amber"],.01)
for x in (-1.4,0,1.4):
    box("Motorcycle parking bay marking",(x,-.05,.015),(.95,1.48,.012),M["white"],.004)
assets.append(export("wise_covered_motorcycle_parking_canopy","Covered motorcycle parking canopy","transport_infrastructure"))

manifest={"schema":"wise-city-urban-infrastructure-v1","batch":"asset-production-batch-02",
 "engine_target":"Godot 4.7 glTF 2.0 GLB","count":len(assets),
 "license":"All ten models are original WISE CITY RP procedural geometry and materials. No third-party meshes, textures, logos, or OneState assets.",
 "status":"generated_pending_visual_review_Godot_import_collision_and_mobile_profiling","assets":assets}
with open(os.path.join(OUT,"urban_infrastructure_manifest.json"),"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
print("WISE CITY original infrastructure batch 02 generated:",len(assets),"GLB models")
