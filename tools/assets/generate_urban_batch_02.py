"""WISE CITY RP urban street-detail asset batch 02.
Procedural manufactured props with separate named meshes and PBR materials.
Blender 3.0+; outputs GLB to assets/models/generated/urban.
"""
import bpy, math, os
from mathutils import Vector

OUT=os.path.join(os.getcwd(),"assets","models","generated","urban")
os.makedirs(OUT,exist_ok=True)

def mat(n,c,metal=0.0,rough=.5):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    return m
DARK=mat("Graphite powder coat",(.025,.035,.043),.72,.3)
STEEL=mat("Satin stainless steel",(.42,.47,.49),.88,.24)
ALU=mat("Anodized aluminium",(.23,.29,.32),.78,.3)
RED=mat("Safety red enamel",(.62,.018,.012),.32,.3)
YELLOW=mat("Reflective amber",(.95,.48,.012),.18,.3)
WHITE=mat("Reflective ivory",(.86,.86,.80),.08,.35)
GLASS=mat("Smoked safety glass",(.035,.095,.12),.35,.12)
BLUE=mat("Transit blue enamel",(.018,.12,.29),.3,.32)
GREEN=mat("Public green enamel",(.035,.19,.12),.3,.38)
CONC=mat("Architectural cast concrete",(.31,.33,.32),0,.88)
WOOD=mat("Exterior hardwood",(.22,.095,.035),.05,.48)
SCREEN=mat("Digital display glass",(.008,.025,.04),.25,.1)

def finish(o,m,b=.02):
    o.data.materials.append(m)
    if b and o.type=="MESH":
        q=o.modifiers.new("Edge radii","BEVEL"); q.width=b; q.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def cube(n,loc,dim,m,b=.02):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n
    o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m,b)
def cyl(n,loc,r,d,m,v=32,b=.012):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=loc)
    return finish(bpy.context.object,m,b)
def uv(n,loc,sc,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc)
    o=bpy.context.object; o.name=n; o.scale=sc
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m,0)
def pipe(n,pts,r,m):
    c=bpy.data.curves.new(n,"CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=3
    s=c.splines.new("POLY"); s.points.add(len(pts)-1)
    for p,v in zip(s.points,pts): p.co=(*v,1)
    o=bpy.data.objects.new(n,c); bpy.context.collection.objects.link(o); o.data.materials.append(m); return o
def reset():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def export(n):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+".glb"),export_format="GLB",use_selection=True,export_apply=True)
    reset()

# 01 Parking meter with display, coin slot, buttons and protective cap
reset()
cyl("Meter pedestal",(0,0,.62),.07,1.2,STEEL)
cyl("Foot flange",(0,0,.08),.15,.12,DARK)
cube("Meter housing",(0,0,1.30),(.34,.24,.62),ALU,.07)
cube("LCD bezel",(0,-.128,1.42),(.23,.018,.17),DARK,.018)
cube("LCD glass",(0,-.141,1.42),(.19,.012,.13),SCREEN,.008)
cube("Coin slot",(0,-.145,1.20),(.11,.012,.018),DARK,.004)
for x in [-.07,0,.07]: cyl("Control key",(x,-.15,1.10),.018,.012,BLUE,16,.003)
cube("Rain hood",(0,0,1.64),(.42,.30,.07),DARK,.025)
export("parking_meter_digital")

# 02 Municipal mailbox, front collection door and embossed slot
reset()
cube("Mailbox body",(0,0,.92),(.72,.48,1.25),BLUE,.11)
uv("Rounded crown",(0,0,1.52),(.36,.24,.18),BLUE)
cube("Mail slot surround",(0,-.247,1.30),(.42,.025,.12),DARK,.02)
cube("Mail slot",(0,-.265,1.30),(.29,.012,.025),STEEL,.006)
cube("Collection door",(0,-.251,.78),(.50,.025,.48),BLUE,.025)
for x in [-.18,.18]: cyl("Door hinge",(x,-.28,.78),.018,.06,STEEL,16,.004)
cyl("Lock cylinder",(.20,-.28,.63),.025,.025,STEEL,20,.004)
cube("Concrete footing",(0,0,.12),(.58,.42,.20),CONC,.04)
export("municipal_mailbox")

# 03 Street information kiosk with roof, map panel and poster frame
reset()
for x in [-.62,.62]: cube("Kiosk leg",(x,0,1.12),(.07,.08,2.1),DARK,.018)
cube("Kiosk roof",(0,0,2.22),(1.42,.30,.12),ALU,.035)
cube("Map backing",(0,-.045,1.36),(1.20,.06,1.45),DARK,.02)
cube("Map print panel",(0,-.081,1.36),(1.08,.012,1.32),WHITE,.008)
cube("Route map graphic panel",(0,-.09,1.36),(.92,.008,1.12),BLUE,.006)
cube("Lower information box",(0,-.05,.48),(1.2,.14,.28),ALU,.025)
export("city_information_kiosk")

# 04 Public drinking fountain with basin and bubbler
reset()
cube("Pedestal",(0,0,.55),(.38,.34,1.0),STEEL,.08)
cyl("Basin rim",(0,-.10,1.08),.30,.08,STEEL,48,.025)
cyl("Basin inset",(0,-.10,1.13),.22,.035,DARK,48,.018)
pipe("Bubbler spout",[(0,-.06,1.16),(0,-.20,1.22),(0,-.29,1.22)],.018,STEEL)
uv("Push button",(.14,-.18,.94),(.035,.018,.035),RED)
cube("Base plate",(0,0,.08),(.48,.42,.12),DARK,.025)
export("public_drinking_fountain")

# 05 Phone booth with metal frame, glass and handset
reset()
for x in [-.58,.58]:
    for y in [-.30,.30]: cube("Corner upright",(x,y,1.25),(.07,.07,2.5),DARK,.018)
cube("Booth canopy",(0,0,2.52),(1.28,.72,.12),BLUE,.04)
for x in [-.29,.29]:
    cube("Glass side panel",(x,0,1.25),(.48,.025,2.20),GLASS,.01)
cube("Rear glass",(0,.30,1.25),(1.08,.025,2.2),GLASS,.01)
cube("Payphone backplate",(0,-.25,1.42),(.48,.08,.92),ALU,.025)
cube("Phone display",(0,-.298,1.68),(.30,.012,.15),SCREEN,.006)
cube("Keypad",(0,-.30,1.40),(.24,.012,.22),DARK,.008)
for i in range(3):
    for j in range(3): cyl("Keypad button",(-.07+j*.07,-.315,1.46-i*.06),.012,.012,WHITE,12,.002)
pipe("Handset cord",[(.19,-.30,1.56),(.28,-.32,1.48),(.28,-.32,1.28),(.18,-.30,1.22)],.009,DARK)
cube("Floor plate",(0,0,.05),(1.12,.60,.08),STEEL,.02)
export("public_phone_booth")

# 06 Folding roadwork barrier with reflective panel and feet
reset()
cube("Barrier beam",(0,0,.82),(2.0,.16,.34),RED,.06)
for x in [-.72,-.24,.24,.72]:
    cube("Reflective diagonal panel",(x,-.088,.82),(.20,.018,.29),WHITE,.012).rotation_euler[1]=math.radians(-18)
for x in [-.72,.72]:
    cube("Barrier leg",(x,0,.38),(.12,.14,.76),DARK,.025)
    cube("Stabilizer foot",(x,0,.08),(.50,.32,.12),DARK,.035)
export("roadwork_safety_barrier")

# 07 Decorative city planter with soil and foliage clusters
reset()
cube("Stone planter body",(0,0,.38),(1.35,.72,.72),CONC,.09)
cube("Planter rim",(0,0,.77),(1.48,.84,.12),STEEL,.035)
cube("Soil surface",(0,0,.84),(1.25,.62,.04),WOOD,.01)
for x in [-.42,-.14,.14,.42]:
    for y in [-.18,.12]:
        cyl("Plant stem",(x,y,1.05),.018,.42,GREEN,12,.004)
        uv("Leaf cluster",(x,y,1.25),(.16,.12,.18),GREEN)
export("urban_landscape_planter")

# 08 Bicycle rack with three inverted-U loops
reset()
for x in [-.62,0,.62]:
    pipe("Steel bicycle loop",[(x-.20,0,.08),(x-.20,0,.58),(x,0,.78),(x+.20,0,.58),(x+.20,0,.08)],.035,STEEL)
cube("Rack mounting rail",(0,0,.07),(1.75,.12,.08),DARK,.02)
export("bicycle_parking_rack")

# 09 Street name sign with twin plates and pole
reset()
cyl("Sign pole",(0,0,1.55),.045,3.1,STEEL,24)
for z in [2.48,2.12]:
    cube("Street sign plate",(0,-.05,z),(1.25,.07,.25),BLUE,.025)
    cube("Sign inset",(0,-.091,z),(1.14,.012,.17),WHITE,.008)
cyl("Pole finial",(0,0,3.15),.06,.08,STEEL)
export("street_name_signpost")

# 10 CCTV street pole with camera housing and sun hood
reset()
cyl("Camera pole",(0,0,2.0),.065,4.0,STEEL,32)
pipe("Camera arm",[(0,0,3.72),(.28,0,3.90),(.72,0,3.90)],.035,DARK)
cube("Camera body",(.80,0,3.90),(.34,.20,.18),WHITE,.045)
cyl("Camera lens",(.80,-.105,3.90),.055,.025,SCREEN,32,.006)
cube("Camera hood",(.80,0,4.02),(.42,.27,.055),DARK,.02)
export("cctv_security_pole")

# 11 Parking pay station with ticket slot and display
reset()
cube("Pay station pedestal",(0,0,.80),(.42,.34,1.55),ALU,.07)
cube("Display bezel",(0,-.18,1.25),(.30,.025,.25),DARK,.02)
cube("Display glass",(0,-.198,1.25),(.24,.012,.18),SCREEN,.008)
cube("Ticket slot",(0,-.19,.94),(.18,.018,.035),DARK,.006)
cube("Card reader",(0,-.19,.72),(.14,.035,.12),BLUE,.015)
cyl("Emergency key",(.14,-.21,.72),.018,.018,RED,16,.003)
cube("Base plinth",(0,0,.08),(.52,.44,.16),DARK,.03)
export("parking_payment_station")

# 12 Public recycling station with three separate apertures
reset()
cube("Recycling enclosure",(0,0,.68),(1.65,.62,1.25),STEEL,.06)
for x,m in [(-.52,BLUE),(0,GREEN),(.52,YELLOW)]:
    cube("Sorting lid",(x,-.01,1.34),(.48,.56,.10),m,.025)
    cube("Deposit aperture",(x,-.30,1.22),(.25,.02,.10),DARK,.035)
    cube("Front label",(x,-.316,.82),(.34,.015,.22),WHITE,.008)
cube("Base kickplate",(0,0,.10),(1.55,.55,.12),DARK,.025)
export("triple_recycling_station")

# 13 Traffic signal pedestrian crossing button
reset()
cyl("Pushbutton pole",(0,0,.85),.045,1.7,STEEL)
cube("Button housing",(0,-.08,1.48),(.22,.13,.38),YELLOW,.04)
cyl("Push button",(0,-.155,1.52),.055,.03,WHITE,32,.008)
cube("Instruction plate",(0,-.15,1.35),(.13,.012,.07),DARK,.006)
export("pedestrian_crossing_button")

# 14 Public clock with circular face, hands and support
reset()
cyl("Clock housing",(0,0,2.35),.48,.18,DARK,64,.035)
cyl("Clock face",(0,-.105,2.35),.405,.025,WHITE,64,.008)
cyl("Clock center",(0,-.13,2.35),.025,.025,STEEL,24,.004)
for a in range(12):
    t=a*math.pi/6
    cyl("Hour marker",(.33*math.sin(t),-.13,2.35+.33*math.cos(t)),.012,.012,DARK,12,.002)
cube("Minute hand",(0,-.145,2.48),(.018,.012,.23),DARK,.005)
cube("Hour hand",(.07,-.15,2.35),(.15,.012,.018),DARK,.005)
cyl("Clock post",(0,0,1.05),.075,2.1,STEEL,32)
export("public_analog_clock")

# 15 Steel street drain with slotted grate and concrete frame
reset()
cube("Drain frame",(0,0,.08),(1.20,.58,.12),CONC,.025)
cube("Drain grate",(0,-.01,.15),(1.08,.46,.055),DARK,.012)
for x in [-.45,-.30,-.15,0,.15,.30,.45]:
    cube("Drain slot",(x,-.01,.181),(.035,.39,.012),STEEL,.006)
export("storm_drain_grate")

# 16 Round cast-iron manhole cover with radial grooves
reset()
cyl("Manhole rim",(0,0,.10),.58,.16,STEEL,64,.018)
cyl("Manhole cover",(0,0,.19),.52,.06,DARK,64,.012)
for a in range(16):
    t=a*math.pi/8
    cube("Grip rib",(.25*math.cos(t),.25*math.sin(t),.226),(.025,.32,.012),STEEL,.004).rotation_euler[2]=t
cyl("Cover center",(0,0,.235),.10,.018,STEEL,32,.006)
export("cast_iron_manhole_cover")

# 17 Public service ATM kiosk
reset()
cube("ATM cabinet",(0,0,1.0),(.78,.52,1.9),ALU,.06)
cube("Screen bezel",(0,-.27,1.52),(.42,.025,.30),DARK,.02)
cube("ATM display",(0,-.29,1.52),(.34,.012,.22),SCREEN,.008)
cube("Card slot",(-.20,-.29,1.13),(.14,.02,.035),BLUE,.006)
cube("Cash slot",(.16,-.29,1.13),(.20,.02,.055),DARK,.008)
for i in range(4):
    for j in range(3): cyl("ATM keypad",(-.12+j*.12,-.30,.90-i*.075),.022,.015,STEEL,16,.004)
cube("Lower access panel",(0,-.27,.42),(.50,.02,.28),DARK,.02)
export("public_atm_kiosk")

# 18 Bus stop route map pylon with protective frame
reset()
cube("Map pylon base",(0,0,.12),(.65,.48,.24),CONC,.04)
cube("Map case",(0,0,1.25),(.78,.18,2.0),DARK,.04)
cube("Map print",(0,-.10,1.25),(.66,.012,1.75),WHITE,.01)
cube("Map glass",(0,-.112,1.25),(.68,.012,1.78),GLASS,.01)
cube("Header band",(0,-.12,2.23),(.78,.02,.18),BLUE,.015)
export("transit_route_map_pylon")

# 19 Emergency call pillar with illuminated call button
reset()
cube("Emergency pillar",(0,0,1.15),(.38,.32,2.25),RED,.07)
cube("Header light",(0,-.17,2.08),(.23,.018,.10),WHITE,.012)
cube("Speaker grille",(0,-.17,1.72),(.18,.018,.12),DARK,.008)
cyl("Emergency button",(0,-.19,1.28),.075,.035,YELLOW,32,.01)
cube("Lower access hatch",(0,-.17,.72),(.22,.018,.30),DARK,.015)
cube("Mounting foot",(0,0,.08),(.50,.44,.16),STEEL,.025)
export("emergency_call_pillar")

# 20 Modern vending machine with glass display and delivery hatch
reset()
cube("Vending cabinet",(0,0,1.05),(.90,.62,2.05),ALU,.065)
cube("Display window",(-.18,-.32,1.35),(.48,.025,1.15),GLASS,.015)
for z in [1.68,1.38,1.08]:
    for x in [-.32,-.16,0]:
        cube("Product pack",(x,-.35,z),(.09,.045,.18),YELLOW if z>1.3 else BLUE,.01)
cube("Control panel",(.29,-.33,1.52),(.20,.025,.55),DARK,.015)
cube("Payment screen",(.29,-.35,1.68),(.14,.012,.12),SCREEN,.006)
cube("Dispense hatch",(0,-.33,.48),(.50,.04,.22),DARK,.02)
cube("Base plinth",(0,0,.08),(.96,.66,.16),DARK,.03)
export("street_vending_machine")

print("WISE CITY RP batch 02: exported 20 urban prop GLBs")

# GLB file count and minimum-size checks run in the workflow.
