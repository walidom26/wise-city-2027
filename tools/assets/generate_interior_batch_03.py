"""WISE CITY RP interiors and faction equipment batch 03 (24 GLB assets)."""
import bpy, math, os
OUT=os.path.join(os.getcwd(),"assets","models","generated","interiors")
os.makedirs(OUT,exist_ok=True)
def mat(n,c,metal=0,rough=.5):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*c,1);p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough;return m
D=mat("Charcoal powder coat",(.035,.045,.055),.65,.3);S=mat("Brushed stainless steel",(.48,.52,.54),.85,.24);W=mat("Walnut veneer",(.20,.085,.035),.08,.42);P=mat("Warm ivory laminate",(.76,.73,.65),.05,.42);B=mat("Institutional navy",(.025,.075,.16),.3,.35);G=mat("Hospital enamel",(.78,.82,.79),.15,.34);GL=mat("Safety glass",(.04,.12,.15),.3,.12);R=mat("Emergency red",(.62,.02,.012),.2,.32);Y=mat("Safety yellow",(.95,.56,.015),.15,.35);M=mat("Medical green",(.02,.36,.22),.15,.3)
def cube(n,l,d,m,b=.025):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l);o=bpy.context.object;o.name=n;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 if b:q=o.modifiers.new("Manufactured edge radii","BEVEL");q.width=b;q.segments=3;o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
 return o
def cyl(n,l,r,d,m,v=32,b=.012):
 bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=l);o=bpy.context.object;o.name=n;o.data.materials.append(m);q=o.modifiers.new("Soft edges","BEVEL");q.width=b;q.segments=2;o.modifiers.new("Weighted normals","WEIGHTED_NORMAL");return o
def uv(n,l,s,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=l);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
def pipe(n,pts,r,m):
 c=bpy.data.curves.new(n,"CURVE");c.dimensions="3D";c.bevel_depth=r;c.bevel_resolution=3;s=c.splines.new("POLY");s.points.add(len(pts)-1)
 for p,v in zip(s.points,pts):p.co=(*v,1)
 o=bpy.data.objects.new(n,c);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
def reset():bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def export(n):
 bpy.ops.object.select_all(action="SELECT");bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+".glb"),export_format="GLB",use_selection=True,export_apply=True);reset()
# 01 police equipment locker, vents and lock
reset();cube("Locker carcass",(0,0,1),(.82,.62,2),D,.045);cube("Locker door",(0,-.325,1),(.74,.035,1.88),B,.025)
for z in [1.72,1.64,1.56,1.48]:cube("Vent slot",(0,-.348,z),(.28,.012,.025),S,.006)
cube("Lock plate",(.27,-.35,.95),(.07,.018,.14),S,.008);cyl("Lock cylinder",(.27,-.365,.95),.018,.018,D,16);export("police_equipment_locker")
# 02 reception counter with transaction top and privacy glass
reset();cube("Counter base",(0,0,.55),(2.4,.82,1.1),W,.06);cube("Counter worktop",(0,-.02,1.13),(2.55,.92,.12),P,.035);cube("Raised privacy screen",(0,.30,1.52),(2.35,.035,.65),GL,.012);cube("Screen cap",(0,.30,1.86),(2.4,.07,.045),S,.012);cube("Accessible lower counter",(.82,-.12,.78),(.70,.78,.55),W,.035);export("reception_counter_glass")
# 03 executive office desk with pedestal drawers
reset();cube("Desk top",(0,0,.82),(1.8,.85,.10),W,.035);cube("Left pedestal",(-.66,.05,.40),(.48,.72,.72),P,.025);cube("Right pedestal",(.66,.05,.40),(.48,.72,.72),P,.025)
for x in [-.66,.66]:
 for z in [.25,.47,.69]:cube("Drawer front",(x,-.32,z),(.43,.018,.16),W,.01);cyl("Drawer pull",(x,-.35,z),.018,.025,S,16)
for x in [-.78,.78]:cube("Desk leg",(x,.34,.40),(.07,.07,.78),D,.015)
export("executive_office_desk")
# 04 ergonomic swivel office chair
reset();cyl("Chair gas lift",(0,0,.42),.045,.65,S);cube("Seat cushion",(0,0,.78),(.58,.56,.16),D,.09);cube("Back cushion",(0,.25,1.18),(.58,.15,.72),D,.09);pipe("Armrest left",[(-.34,-.05,.84),(-.34,.18,.88),(-.34,.18,1.0)],.035,S);pipe("Armrest right",[(.34,-.05,.84),(.34,.18,.88),(.34,.18,1.0)],.035,S)
for a in range(5):
 t=a*math.tau/5;pipe("Chair caster leg",[(0,0,.22),(.30*math.cos(t),.30*math.sin(t),.16)],.025,S);cyl("Caster",(.30*math.cos(t),.30*math.sin(t),.10),.055,.07,D,20)
export("ergonomic_office_chair")
# 05 visitor waiting chair with steel sled frame
reset();cube("Seat pad",(0,0,.52),(.58,.54,.12),B,.05);cube("Back pad",(0,.23,.90),(.58,.12,.62),B,.05);pipe("Tubular sled frame",[(-.25,-.22,.10),(-.25,.22,.10),(-.25,.22,1.15)],.025,S);pipe("Tubular sled frame",[(.25,-.22,.10),(.25,.22,.10),(.25,.22,1.15)],.025,S);pipe("Front crossbar",[(-.25,-.22,.1),(.25,-.22,.1)],.025,S);export("public_waiting_chair")
# 06 metal filing cabinet four drawers
reset();cube("Cabinet shell",(0,0,.86),(.82,.62,1.72),S,.035)
for z in [.22,.62,1.02,1.42]:
 cube("Drawer face",(0,-.32,z),(.74,.025,.34),G,.015);cube("Label holder",(0,-.34,z+.08),(.18,.012,.045),D,.005);cube("Drawer handle",(0,-.35,z-.02),(.22,.025,.025),D,.008)
export("four_drawer_filing_cabinet")
# 07 modular office bookcase
reset();cube("Bookcase back",(0,.0,1.0),(1.3,.06,2),W,.02)
for x in [-.63,.63]:cube("Bookcase side",(x,0,1),(.06,.42,2),W,.02)
for z in [.08,.55,1.02,1.49,1.96]:cube("Shelf",(0,-.02,z),(1.25,.42,.06),W,.015)
for row,z in enumerate([.30,.77,1.24,1.71]):
 for i in range(5):
  x=-.48+i*.23;cube("Bound volume",(x,-.12,z),(.15,.20,.34),[B,R,M,Y,W][(i+row)%5],.012)
export("office_bookcase")
# 08 desktop monitor and stand
reset();cube("Monitor body",(0,0,1.18),(.86,.12,.58),D,.035);cube("LCD panel",(0,-.066,1.18),(.76,.012,.46),GL,.012);cube("Monitor neck",(0,.0,.82),(.08,.10,.25),S,.015);cube("Monitor base",(0,-.02,.68),(.42,.28,.045),D,.02);export("desktop_monitor")
# 09 computer keyboard
reset();cube("Keyboard case",(0,0,.10),(.72,.26,.045),D,.025)
for row in range(4):
 for col in range(13):
  x=-.31+col*.052; y=-.085+row*.052;cube("Keycap",(x,y,.128),(.041,.038,.012),S,.004)
export("office_keyboard")
# 10 workstation computer tower with front ports
reset();cube("PC chassis",(0,0,.72),(.34,.55,1.35),D,.035);cube("Front fascia",(0,-.282,.72),(.28,.018,1.25),S,.018);cube("Optical bay",(0,-.296,1.12),(.20,.012,.055),D,.006);cyl("Power button",(.09,-.30,.50),.025,.015,M,20);cube("Vent grille",(0,-.30,.32),(.20,.012,.22),D,.01)
for i in range(4):cube("Vent slot",(0,-.31,.25+i*.045),(.15,.008,.012),S,.003)
export("desktop_pc_tower")
# 11 wall clock
reset();cyl("Clock rim",(0,0,1.5),.36,.09,D,64);cyl("Clock face",(0,-.052,1.5),.30,.018,P,64)
for i in range(12):
 t=i*math.tau/12;cyl("Hour marker",(.24*math.sin(t),-.068,1.5+.24*math.cos(t)),.012,.012,D,12)
cube("Minute hand",(0,-.08,1.62),(.018,.012,.22),D,.004);cube("Hour hand",(.06,-.08,1.5),(.13,.012,.018),D,.004);export("interior_wall_clock")
# 12 notice board with framed cork and pins
reset();cube("Board frame",(0,0,1.2),(1.45,.10,1.05),W,.025);cube("Cork panel",(0,-.06,1.2),(1.30,.018,.90),mat("Cork",(.42,.22,.10),0,.9),.008)
for x,y in [(-.4,1.4),(.2,1.3),(.42,1.05)]:
 cube("Notice paper",(x,-.075,y),(.32,.012,.24),P,.005);cyl("Push pin",(x-.1,-.09,y+.07),.012,.012,R,12)
export("staff_notice_board")
# 13 hospital bed with mattress, rails, headboard and casters
reset();cube("Bed frame",(0,0,.58),(2.05,.92,.16),S,.035);cube("Mattress",(0,0,.78),(1.92,.84,.22),G,.10);cube("Headboard",(-1.0,0,1.05),(.08,.96,.72),P,.025);cube("Footboard",(1.0,0,.92),(.08,.96,.46),P,.025)
for y in [-.48,.48]:
 pipe("Safety bed rail",[( -.65,y,.78),(-.65,y,1.12),(.55,y,1.12),(.55,y,.78)],.025,S)
for x in [-.8,.8]:
 for y in [-.34,.34]:cyl("Bed caster",(x,y,.18),.07,.12,D,20)
export("hospital_patient_bed")
# 14 bedside cabinet with drawer
reset();cube("Cabinet body",(0,0,.48),(.52,.48,.88),P,.035);cube("Top",(0,0,.94),(.58,.54,.08),S,.025);cube("Drawer",(0,-.25,.70),(.44,.025,.22),G,.012);cube("Drawer pull",(0,-.28,.70),(.14,.018,.025),S,.008);cube("Lower door",(0,-.25,.36),(.44,.025,.38),G,.012);export("hospital_bedside_cabinet")
# 15 IV infusion stand with hook and caster base
reset();cyl("IV pole",(0,0,1.18),.018,2.25,S,20);cyl("Pole collar",(0,0,2.20),.04,.08,D,20)
for x in [-.18,.18]:
 pipe("IV hook",[(0,0,2.24),(x,0,2.34),(x*1.3,0,2.30)],.012,S)
for a in range(4):
 t=a*math.pi/2;pipe("IV base spoke",[(0,0,.10),(.30*math.cos(t),.30*math.sin(t),.10)],.018,S);cyl("IV caster",(.30*math.cos(t),.30*math.sin(t),.055),.045,.06,D,16)
export("medical_iv_stand")
# 16 wheelchair with large wheels and footrests
reset();cube("Wheelchair seat",(0,0,.62),(.52,.50,.09),D,.035);cube("Wheelchair back",(0,.22,.98),(.52,.09,.72),D,.035)
for x in [-.34,.34]:
 cyl("Main wheel",(x,0,.52),.34,.055,D,48,.008);cyl("Wheel hub",(x*1.08,0,.52),.10,.07,S,24)
 pipe("Wheelchair frame",[(x,0,.52),(x,-.18,.20),(x,.20,.20)],.025,S)
cube("Footrest",(0,-.28,.22),(.55,.22,.045),S,.012)
for x in [-.25,.25]:cyl("Front caster",(x,-.20,.18),.09,.04,D,24)
export("hospital_wheelchair")
# 17 emergency stretcher with handles and wheels
reset();cube("Stretcher mattress",(0,0,.72),(1.85,.58,.18),G,.07);cube("Stretcher frame",(0,0,.58),(1.92,.62,.10),S,.025)
for x in [-.78,.78]:
 for y in [-.22,.22]:cyl("Stretcher wheel",(x,y,.20),.09,.06,D,20)
 pipe("Carry handle",[(x,-.28,.58),(x-.15,-.28,.58),(x-.15,-.28,.78)],.022,S)
export("emergency_stretcher")
# 18 medical treatment trolley with trays and drawers
reset();cube("Trolley lower frame",(0,0,.55),(1.0,.58,.12),S,.025);cube("Trolley top",(0,0,1.02),(1.05,.62,.09),S,.025);cube("Lower shelf",(0,0,.38),(.92,.52,.06),G,.015)
for x in [-.42,.42]:
 for y in [-.22,.22]:cyl("Trolley caster",(x,y,.12),.065,.07,D,20)
cube("Drawer front",(0,-.30,.78),(.72,.025,.22),G,.012);cube("Drawer pull",(0,-.32,.78),(.20,.018,.025),S,.008)
export("medical_treatment_trolley")
# 19 wall-mounted fire extinguisher cabinet
reset();cube("Cabinet shell",(0,0,1.0),(.62,.18,1.15),R,.035);cube("Cabinet glass",(0,-.10,1.0),(.48,.018,.88),GL,.012);cyl("Extinguisher tank",(0,-.14,.92),.13,.55,R,32);cyl("Extinguisher neck",(0,-.14,1.25),.055,.12,S,20);pipe("Extinguisher hose",[(.12,-.14,1.25),(.22,-.15,1.15),(.20,-.15,.85)],.012,D);export("fire_extinguisher_cabinet")
# 20 security checkpoint turnstile
reset();cube("Turnstile pedestal",(0,0,.55),(.42,.42,1.1),S,.04);cyl("Rotor hub",(0,-.23,.72),.12,.18,D,32)
for a in [0,2.094,4.188]:
 t=a;pipe("Turnstile arm",[(0,-.32,.72),(.62*math.cos(t),-.32,.72+.62*math.sin(t))],.035,S)
cube("Card reader",(0,-.25,1.0),(.18,.06,.20),B,.015);cube("Reader screen",(0,-.285,1.04),(.12,.012,.07),GL,.006);export("security_turnstile")
# 21 walk-through metal detector
reset();cube("Detector left column",(-.48,0,1.12),(.16,.22,2.24),D,.04);cube("Detector right column",(.48,0,1.12),(.16,.22,2.24),D,.04);cube("Detector top",(0,0,2.18),(1.12,.22,.16),D,.035);cube("Left indicator",(-.48,-.12,1.92),(.08,.018,.12),M,.008);cube("Right indicator",(.48,-.12,1.92),(.08,.018,.12),R,.008);export("security_metal_detector")
# 22 retractable queue barrier post and belt
reset()
for x in [0,1.8]:
 cyl("Queue post",(x,0,.48),.045,.96,S,24);cyl("Post base",(x,0,.06),.18,.12,D,32);cyl("Belt head",(x,0,.88),.065,.12,D,24)
cube("Queue belt",(0.9,0,.84),(1.8,.018,.09),B,.01);export("retractable_queue_barrier")
# 23 wall mounted split air conditioner indoor unit
reset();cube("AC indoor body",(0,0,1.45),(1.15,.28,.32),P,.09);cube("AC outlet",(0,-.145,1.32),(.88,.018,.045),D,.015);cube("AC display",(.42,-.15,1.52),(.12,.012,.06),GL,.006);export("wall_split_air_conditioner")
# 24 recessed ceiling LED panel with trim
reset();cube("Light housing",(0,0,.02),(1.20,.60,.08),S,.025);cube("LED diffuser",(0,0,-.03),(1.10,.50,.025),P,.012);cube("Inner luminous area",(0,0,-.046),(.98,.40,.008),WHITE if False else G,.004);export("recessed_led_ceiling_panel")
print("WISE CITY RP batch 03: exported 24 interior and faction equipment GLBs")
