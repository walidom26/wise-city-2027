"""WISE CITY RP asset batch generator.
Creates a first batch of detailed, game-ready urban street props and exports GLB.
Run with Blender 3.6+ in background mode.
"""
import bpy, math, os
from mathutils import Vector

OUT = os.path.join(os.getcwd(), "assets", "models", "generated", "urban")
os.makedirs(OUT, exist_ok=True)

def mat(name, color, metallic=0.0, rough=0.55):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Roughness"].default_value=rough
    return m

BLACK=mat("Powder-coated charcoal",(.035,.045,.052),.72,.32)
STEEL=mat("Brushed galvanized steel",(.34,.39,.42),.82,.28)
RED=mat("Emergency enamel red",(.62,.025,.018),.35,.3)
WHITE=mat("Reflective warm white",(.82,.84,.8),.12,.3)
GLASS=mat("Signal lens glass",(.015,.08,.035),.25,.16)
WOOD=mat("Oiled hardwood",(.24,.105,.045),.05,.42)
YELLOW=mat("Safety yellow",(.95,.55,.015),.18,.32)
CONCRETE=mat("Cast concrete",(.32,.34,.33),.0,.88)

def finish(obj, material, bevel=0.025):
    obj.data.materials.append(material)
    if bevel and obj.type=="MESH":
        mod=obj.modifiers.new("Soft manufactured edges","BEVEL"); mod.width=bevel; mod.segments=3
        obj.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return obj

def cyl(name, loc, radius, depth, material, vertices=32, bevel=.015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; return finish(o,material,bevel)

def cube(name, loc, scale, material, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o,material,bevel)

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,material,0)

def curve_pipe(name, pts, radius, material):
    c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.bevel_depth=radius; c.bevel_resolution=4
    s=c.splines.new("POLY"); s.points.add(len(pts)-1)
    for p,co in zip(s.points,pts): p.co=(*co,1)
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); return finish(o,material,0)

def reset(name):
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)

def export(name):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+".glb"),export_format="GLB",
        use_selection=True, export_apply=True, export_materials="EXPORT")
    reset("Scene")

# 1. Modern LED streetlight, 6.5 m
reset("Modern LED streetlight")
cyl("Flanged anchor", (0,0,.08),.22,.16,STEEL)
cyl("Mast", (0,0,3.0),.075,5.8,BLACK,48,.018)
cyl("Base collar", (0,0,.32),.105,.34,STEEL)
curve_pipe("Swept outreach",[(0,0,5.7),(.12,0,6.0),(.48,0,6.12),(1.05,0,6.12)],.055,BLACK)
cube("LED luminaire housing",(1.05,0,6.08),(.72,.28,.11),BLACK,.055)
cube("LED diffuser",(1.05,0,6.015),(.59,.20,.018),WHITE,.008)
for z in [.20,.28,.36]: cyl("Anchor bolt",(0,0,z),.018,.04,STEEL,16,.004)
export("streetlight_led_modern")

# 2. Cast-iron fire hydrant with caps and side outlets
reset("Fire hydrant")
cyl("Hydrant foot",(0,0,.13),.22,.26,RED)
cyl("Main barrel",(0,0,.62),.16,.78,RED)
cyl("Bonnet",(0,0,1.08),.19,.18,RED)
sphere("Top dome",(0,0,1.19),(.18,.18,.12),RED)
for a in [0, math.pi]:
    x,y=math.cos(a)*.22,math.sin(a)*.22
    cyl("Side outlet",(x,y,.68),.105,.22,RED)
    cyl("Outlet cap",(x*1.5,y*1.5,.68),.112,.035,STEEL)
    cyl("Cap nut",(x*1.62,y*1.62,.68),.028,.06,STEEL,6)
cyl("Top operating nut",(0,0,1.34),.055,.12,STEEL,6)
export("fire_hydrant_cast_iron")

# 3. Public bench, steel frame and hardwood slats
reset("Public bench")
for x in [-.72,.72]:
    for y in [-.27,.27]:
        cube("Leg support",(x,y,.27),(.075,.075,.52),BLACK,.025)
    cube("Side frame",(x,0,.53),(.085,.62,.08),STEEL,.02)
for i in range(5):
    y=-.24+i*.12
    cube("Seat hardwood slat",(0,y,.59),(1.58,.095,.055),WOOD,.018)
for i in range(5):
    z=.78+i*.105
    cube("Back hardwood slat",(0,.29,z),(1.58,.075,.075),WOOD,.018)
for x in [-.72,.72]:
    cube("Back upright",(x,.29,.96),(.07,.07,.95),BLACK,.02)
export("bench_hardwood_city")

# 4. Traffic signal with three recessed lenses and visor hoods
reset("Traffic signal")
cyl("Pole",(0,0,2.0),.07,4.0,STEEL,32)
cube("Signal housing",(0,0,3.0),(.38,.32,1.05),BLACK,.06)
for z,color in [(3.34,RED),(3.0,YELLOW),(2.66,mat("Signal green",(.02,.42,.08),.15,.2))]:
    cyl("Lens bezel",(0,-.18,z),.115,.055,STEEL)
    sphere("LED lens",(0,-.218,z),(.083,.025,.083),color)
    cube("Visor",(0,-.22,z+.105),(.26,.17,.045),BLACK,.02)
cube("Mounting bracket",(0,.22,3.0),(.08,.28,.12),STEEL,.02)
export("traffic_signal_three_aspect")

# 5. Stainless litter bin with lid, opening and feet
reset("Street litter bin")
cyl("Bin body",(0,0,.58),.27,1.0,STEEL,48,.035)
cyl("Lower band",(0,0,.16),.28,.10,BLACK)
cyl("Top rim",(0,0,1.08),.29,.09,BLACK)
cyl("Lid",(0,0,1.16),.30,.08,STEEL)
cube("Waste opening",(0,-.268,.82),(.24,.025,.16),BLACK,.035)
for a in range(4):
    x,y=.18*math.cos(a*math.pi/2),.18*math.sin(a*math.pi/2)
    cyl("Rubber foot",(x,y,.045),.035,.09,BLACK,20,.008)
export("street_litter_bin_stainless")

# 6. Heavy-duty road bollard with reflective bands
reset("Road bollard")
cyl("Cast base",(0,0,.09),.17,.18,STEEL)
cyl("Bollard shaft",(0,0,.57),.075,.92,BLACK,32,.025)
for z in [.82,.94]:
    cyl("Reflective band",(0,0,z),.078,.055,YELLOW,32,.008)
sphere("Rounded cap",(0,0,1.05),(.075,.075,.06),BLACK)
export("bollard_reflective")

# 7. Roadside utility cabinet with louvers, hinges and lock
reset("Utility cabinet")
cube("Cabinet shell",(0,0,.72),(.72,.48,1.35),mat("Utility cabinet green",(.12,.19,.16),.45,.38),.055)
for z in [.38,.46,.54,.62,.70,.78,.86]:
    cube("Vent louver",(0,-.247,z),(.36,.018,.025),STEEL,.008)
for x in [-.28,.28]:
    cyl("Door hinge",(x,-.255,.75),.025,.12,STEEL,16,.006)
cube("Access latch",(.22,-.27,1.02),(.045,.025,.10),BLACK,.008)
export("utility_cabinet_louvered")

# 8. Bus stop shelter with roof, glass panels, seat and timetable
reset("Bus stop shelter")
for x in [-1.45,1.45]:
    for y in [-.42,.42]:
        cyl("Shelter post",(x,y,1.35),.045,2.7,BLACK)
cube("Flat canopy",(0,0,2.72),(3.15,1.12,.12),BLACK,.045)
for x in [-.95,0,.95]:
    cube("Glass screen",(x,.40,1.35),(.88,.025,2.45),mat("Tempered glass",(.22,.32,.34),.1,.12),.012)
cube("Bench seat",(0,-.22,.55),(1.65,.42,.10),WOOD,.025)
cube("Bench support",(0,-.22,.34),(1.45,.10,.36),STEEL,.02)
cube("Timetable panel",(1.23,-.03,1.72),(.34,.055,.72),WHITE,.02)
cube("Timetable display",(1.23,-.065,1.75),(.25,.018,.55),BLACK,.008)
export("bus_stop_glass_shelter")

print("WISE CITY RP: exported 8 urban GLB assets to", OUT)

# Export validation is enforced by the GitHub Actions workflow after Blender exits.
