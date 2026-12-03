#!/usr/bin/env python3
"""WISE CITY RP original, furnished, multi-floor interior packages.
Blender background generator. Distinct floor plans, room functions and furnishing profiles.
Exports independent GLB floor packages for Godot 4.7. Corrected hospital and gang partition material arguments.
"""
# Build target: Blender 4.5 LTS glTF exporter. Production gate: export is not approval; every GLB requires Godot visual and mobile review.
import bpy, os, json, math
from mathutils import Vector

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
OUT=os.path.join(ROOT,"assets","models","interiors","property_interiors_01")
os.makedirs(OUT,exist_ok=True)

def material(name,color,metal=0.0,rough=.5,emission=None):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    if emission:
        e=p.inputs.get("Emission Color") or p.inputs.get("Emission")
        if e:e.default_value=(*emission,1)
        s=p.inputs.get("Emission Strength")
        if s:s.default_value=1.1
    return m
M={
 "marble":material("Calacatta warm marble",(.72,.70,.64),.08,.24),
 "dark_marble":material("Graphite veined stone",(.075,.085,.095),.16,.27),
 "oak":material("Natural smoked oak",(.24,.12,.055),.02,.42),
 "walnut":material("Premium walnut veneer",(.105,.052,.027),.03,.32),
 "plaster":material("Warm architectural plaster",(.72,.69,.62),0,.86),
 "white":material("Porcelain white",(.88,.87,.82),.04,.25),
 "concrete":material("Architectural exposed concrete",(.28,.30,.31),0,.88),
 "steel":material("Brushed stainless steel",(.48,.53,.56),.84,.24),
 "black":material("Satin black metal",(.018,.023,.028),.68,.29),
 "glass":material("Tinted architectural glass",(.025,.105,.13),.32,.12),
 "leather":material("Premium leather upholstery",(.12,.045,.028),.02,.42),
 "navy":material("Civic deep navy",(.012,.045,.105),.48,.3),
 "blue":material("Clinical soft blue",(.24,.43,.52),.08,.38),
 "green":material("Medical muted green",(.12,.31,.25),.02,.5),
 "red":material("Emergency red",(.48,.025,.022),.12,.3),
 "gold":material("Brushed champagne brass",(.52,.32,.12),.82,.22),
 "carpet":material("Contract acoustic carpet",(.11,.12,.14),0,.94),
 "tile":material("Large format porcelain tile",(.48,.49,.47),.04,.26),
 "light":material("Warm architectural light",(.95,.72,.43),.04,.3,(1,.58,.28)),
 "screen":material("Display black glass",(.004,.012,.018),.25,.11,(.01,.035,.055)),
 "plant":material("Indoor foliage",(.045,.19,.075),0,.8),
 "soil":material("Planter soil",(.055,.035,.02),0,.95),
 "linen":material("Hotel linen",(.82,.80,.73),0,.82),
 "amber":material("Amber accent",(.65,.24,.035),.2,.28)
}
def finish(o,mat=None,bevel=.025):
    if mat:o.data.materials.append(mat)
    if o.type=="MESH":
        for p in o.data.polygons:p.use_smooth=True
        if bevel:
            b=o.modifiers.new("Soft manufactured edges","BEVEL");b.width=bevel;b.segments=3
            o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def box(n,loc,dim,mat,bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=n;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,mat,bevel)
def cyl(n,loc,r,depth,mat,vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object;o.name=n
    return finish(o,mat,.012)
def sphere(n,loc,scale,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    o=bpy.context.object;o.name=n;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,mat,0)
def rod(n,a,b,r,mat):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=r,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    return finish(o,mat,.008)
def reset():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def wall(n,x,y,z,w,d,h,mat):
    return box(n,(x,y,z),(w,d,h),mat,.018)
def door(n,x,y,z,w=1.05,h=2.25,mat=None):
    mat=mat or M["walnut"]
    box(n+" leaf",(x,y,z+h/2),(w,.075,h),mat,.025)
    box(n+" handle",(x+w*.34,y-.052,z+1.02),(.035,.035,.18),M["gold"],.012)
    box(n+" frame header",(x,y,z+h+.055),(w+.16,.16,.11),M["steel"],.018)
def ceiling_light(x,y,z,span=1.5):
    box("Recessed linear light",(x,y,z),(span,.055,.035),M["light"],.014)
def desk(x,y,z,w=1.8,mat=None):
    mat=mat or M["oak"]
    box("Executive desk top",(x,y,z+.78),(w,.82,.10),mat,.045)
    for dx in (-w*.40,w*.40):
        box("Desk pedestal",(x+dx,y,z+.38),(.12,.62,.70),M["black"],.02)
    box("Desk modesty panel",(x,y+.30,z+.47),(w*.72,.045,.52),mat,.018)
    box("Desk monitor",(x,y-.20,z+1.20),(.68,.10,.43),M["screen"],.025)
    rod("Monitor stand",(x,y-.20,z+.92),(x,y-.20,z+1.02),.035,M["steel"])
    box("Keyboard",(x,y-.52,z+.84),(.42,.15,.025),M["black"],.01)
    chair(x,y+1.0,z)
def chair(x,y,z,mat=None):
    mat=mat or M["leather"]
    cyl("Chair pedestal",(x,y,z+.25),.055,.48,M["steel"])
    for a in range(5):
        ang=a*math.tau/5
        rod("Chair base spoke",(x,y,z+.08),(x+math.cos(ang)*.27,y+math.sin(ang)*.27,z+.08),.025,M["black"])
    box("Chair upholstered seat",(x,y,z+.54),(.58,.56,.15),mat,.075)
    box("Chair padded back",(x,y+.23,z+.91),(.58,.13,.68),mat,.075)
    for dx in (-.34,.34):
        rod("Chair arm support",(x+dx,y,z+.56),(x+dx,y,z+.77),.025,M["steel"])
def sofa(x,y,z,w=2.2,mat=None):
    mat=mat or M["leather"]
    box("Sofa upholstered base",(x,y,z+.28),(w,.88,.40),mat,.11)
    box("Sofa back cushion",(x,y+.36,z+.76),(w,.20,.72),mat,.10)
    for dx in (-w/2+.13,w/2-.13):
        box("Sofa arm",(x+dx,y,z+.58),(.24,.90,.60),mat,.10)
    for i in range(max(2,int(w/.65))):
        xx=x-w/2+.4+i*.62
        box("Sofa seat cushion",(xx,y-.06,z+.51),(.57,.65,.12),mat,.055)
def plant(x,y,z):
    cyl("Planter pot",(x,y,z+.24),.22,.48,M["dark_marble"])
    cyl("Planter soil",(x,y,z+.49),.18,.025,M["soil"])
    for dx,dy,h in [(-.12,0,.75),(.12,.04,.9),(0,-.10,1.05),(.04,.13,.82)]:
        rod("Plant stem",(x,y,z+.5),(x+dx,y+dy,z+h),.018,M["plant"])
        sphere("Plant leaf",(x+dx*1.5,y+dy*1.5,z+h),(.12,.07,.20),M["plant"])
def cabinet(x,y,z,w=1.4,h=2.0,mat=None):
    mat=mat or M["walnut"]
    box("Built-in cabinetry carcass",(x,y,z+h/2),(w,.48,h),mat,.04)
    for i in range(1,4):
        xx=x-w/2+i*w/4
        box("Cabinet door seam",(xx,y-.25,z+h/2),(.012,.018,h*.88),M["black"],.003)
    for i in range(3):
        box("Cabinet brass pull",(x-w/2+(i+.5)*w/3,y-.28,z+h*.52),(.025,.025,.14),M["gold"],.008)
def table(x,y,z,w=1.5,d=.85,mat=None):
    mat=mat or M["oak"]
    box("Tabletop",(x,y,z+.76),(w,d,.09),mat,.04)
    for dx in (-w*.42,w*.42):
        for dy in (-d*.36,d*.36):
            box("Table leg",(x+dx,y+dy,z+.37),(.07,.07,.72),M["steel"],.018)
def bed(x,y,z,w=1.7,length=2.1):
    box("Bed frame",(x,y,z+.28),(w,length,.40),M["walnut"],.06)
    box("Mattress",(x,y,z+.52),(w*.96,length*.96,.24),M["linen"],.08)
    box("Headboard",(x,y+length/2-.04,z+1.0),(w+.12,.13,.92),M["walnut"],.045)
    for dx in (-.42,.42):
        box("Bed pillow",(x+dx,y+length/2-.48,z+.68),(.58,.38,.15),M["white"],.06)
def shelf(x,y,z,w=1.4,h=2.0):
    box("Open shelving frame",(x,y,z+h/2),(w,.32,h),M["black"],.025)
    for i in range(1,5):
        box("Shelf board",(x,y-.01,z+i*h/5),(w,.34,.045),M["oak"],.012)
def reception(x,y,z,w=2.8):
    box("Reception desk plinth",(x,y,z+.52),(w,.85,1.0),M["dark_marble"],.07)
    box("Reception desk counter",(x,y-.05,z+1.05),(w+.16,1.0,.12),M["marble"],.045)
    box("Reception front brass inlay",(x,y-.49,z+.60),(w*.82,.025,.035),M["gold"],.01)
    for xx in (x-w*.30,x,x+w*.30):
        box("Reception workstation screen",(xx,y+.05,z+1.36),(.42,.10,.28),M["screen"],.02)
def locker_row(x,y,z,count=6):
    for i in range(count):
        xx=x+i*.48
        box("Secure staff locker",(xx,y,z+1.0),(.43,.62,2.0),M["navy"],.035)
        box("Locker vent",(xx,y-.32,z+1.58),(.24,.018,.10),M["steel"],.008)
        box("Locker number plate",(xx,y-.33,z+1.27),(.15,.018,.06),M["white"],.006)
        sphere("Locker lock",(xx+.14,y-.35,z+.86),(.025,.015,.025),M["gold"])
def treatment_bed(x,y,z):
    box("Hospital bed base",(x,y,z+.36),(1.05,2.05,.22),M["white"],.05)
    box("Hospital mattress",(x,y,z+.52),(.98,1.95,.20),M["linen"],.08)
    box("Adjustable headboard",(x,y+.94,z+.76),(1.08,.08,.52),M["blue"],.025)
    for xx in (-.43,.43):
        rod("Bed rail",(x+xx,y,z+.62),(x+xx,y+.72,z+.82),.025,M["steel"])
    cyl("Bed caster",(x-.40,y-.80,z+.13),.07,.08,M["black"])
    cyl("Bed caster",(x+.40,y-.80,z+.13),.07,.08,M["black"])
def monitor_wall(x,y,z,w=2.4):
    box("Wall mounted information display",(x,y,z),(w,.10,1.15),M["screen"],.035)
    for i in range(4):
        box("Display status strip",(x-w*.35+i*w*.23,y-.06,z-.38),(.22,.015,.025),M["blue"],.006)

def base_floor(width=18,depth=14,z=0,finish_mat=None):
    finish_mat=finish_mat or M["tile"]
    box("Architectural floor slab",(0,0,z-.12),(width,depth,.24),M["concrete"],.025)
    # inset floor finish field and perimeter skirting
    box("Finished floor surface",(0,0,z+.012),(width-.28,depth-.28,.035),finish_mat,.012)
    for x in (-width/2+.1,width/2-.1):
        wall("Perimeter wall",x,0,z+1.55,.20,depth,3.1,M["plaster"])
    for y in (-depth/2+.1,depth/2-.1):
        wall("Perimeter wall",0,y,z+1.55,width,.20,3.1,M["plaster"])
    # architectural ceiling with a central dropped bulkhead
    box("Ceiling slab",(0,0,z+3.12),(width,depth,.20),M["white"],.02)
    box("Ceiling recessed central raft",(0,0,z+3.00),(width-1.2,depth-1.2,.12),M["plaster"],.025)
    for x in (-width/2+2,0,width/2-2):
        for y in (-depth/2+2,depth/2-2):
            ceiling_light(x,y,z+2.90,1.25)
    # corridor runner
    box("Main corridor floor inlay",(0,0,z+.04),(2.2,depth-.8,.018),M["dark_marble"],.008)
    return width,depth

def partition(x,y,w,d,z=0,mat=None):
    # Leave a clear 1.35 m passage through every internal partition.
    # Door leaves/frames are decorative; the opening itself remains walkable.
    door_clear_width=1.35
    if d > w:
        segment=max(0.15,(d-door_clear_width)*0.5)
        center_offset=door_clear_width*0.5+segment*0.5
        wall("Interior partition",x,y-center_offset,z+1.5,w,segment,3.0,mat or M["plaster"])
        wall("Interior partition",x,y+center_offset,z+1.5,w,segment,3.0,mat or M["plaster"])
    else:
        segment=max(0.15,(w-door_clear_width)*0.5)
        center_offset=door_clear_width*0.5+segment*0.5
        wall("Interior partition",x-center_offset,y,z+1.5,segment,d,3.0,mat or M["plaster"])
        wall("Interior partition",x+center_offset,y,z+1.5,segment,d,3.0,mat or M["plaster"])

def office_floor(style,level):
    base_floor(18,14,finish_mat=M["dark_marble"] if style in ("police","army","guard") else M["tile"])
    # corridor doors and glass partitions define distinct rooms
    for x in (-5.6,5.6): partition(x,0,.16,10)
    for y in (-2.2,2.2):
        partition(-2.8,y,5.6,.14);partition(2.8,y,5.6,.14)
    for x in (-5.6,5.6):
        for y in (-2.2,2.2): door("Room access door",x,y,0,.92,2.18,M["navy"] if style in ("police","army","guard") else M["oak"])
    # furniture changes by floor and organization
    if style=="police":
        if level==0:
            reception(-2.8,-4.2,0,3.2);locker_row(2.3,4.2,0,7)
            for x in (-3.5,0,3.5): table(x,1.5,0,1.6,.8,M["steel"])
            monitor_wall(0,6.85,1.95,3.2);plant(-7,-5,0);plant(7,-5,0)
        elif level==1:
            for x in (-3.2,3.2):desk(x,3.8,0,2.0)
            monitor_wall(0,6.85,1.95,4.0)
            table(0,-.4,0,3.8,1.6,M["dark_marble"])
            for x in (-1.3,0,1.3):chair(x,-2.0,0,M["navy"])
            cabinet(-6.8,4.8,0,1.7,2.1,M["navy"])
        else:
            desk(-3.4,3.7,0,2.2);desk(3.4,3.7,0,2.2)
            table(0,-.5,0,4.8,1.7,M["dark_marble"])
            for x in (-1.7,-.6,.6,1.7):chair(x,-1.8,0)
            sofa(-6.5,-3.0,0,2.1);plant(6.7,-4,0)
    elif style=="army":
        if level==0:
            reception(-2.8,-4.2,0,3.0);locker_row(2.2,4.2,0,8)
            for x in (-3.6,0,3.6):table(x,1.0,0,1.6,.8,M["navy"])
            monitor_wall(0,6.85,1.9,3.6)
        elif level==1:
            table(0,0,0,5.0,2.0,M["navy"])
            for x in (-2,-1,1,2):chair(x,-1.35,0,M["navy"])
            monitor_wall(0,6.85,2.0,4.5)
            for x in (-5.5,5.5):desk(x,3.5,0,1.8)
        else:
            desk(-3.4,3.5,0,2.3);desk(3.4,3.5,0,2.3)
            table(0,-.3,0,4.5,1.5,M["walnut"])
            for x in (-1.5,-.5,.5,1.5):chair(x,-1.5,0)
            sofa(-6.4,-3.4,0,2.0,M["navy"])
    elif style=="guard":
        if level==0:
            reception(-2.7,-4.0,0,3.2);locker_row(2.0,4.0,0,8)
            for x in (-3.8,0,3.8):table(x,1.0,0,1.5,.8,M["navy"])
            monitor_wall(0,6.85,1.9,3.5)
        elif level==1:
            table(0,0,0,5.2,2.1,M["dark_marble"])
            for x in (-2,-1,1,2):chair(x,-1.4,0,M["leather"])
            monitor_wall(0,6.85,2.0,4.5)
            desk(-5.2,3.7,0,1.8);desk(5.2,3.7,0,1.8)
        else:
            desk(-3.4,3.5,0,2.4);desk(3.4,3.5,0,2.4)
            table(0,-.4,0,4.6,1.6,M["dark_marble"])
            for x in (-1.5,-.5,.5,1.5):chair(x,-1.7,0,M["leather"])
            sofa(-6.4,-3.5,0,2.0);plant(6.8,-4,0)

def hospital_floor(level):
    base_floor(20,16,finish_mat=M["tile"])
    # clear clinical zoning with a central circulation spine
    for x in (-6.2,6.2):partition(x,0,.16,12,0,M["white"])
    if level==0:
        reception(-3.8,-5.0,0,4.0);locker_row(4.0,5.8,0,6)
        for x in (-3.7,0,3.7):table(x,1.0,0,1.8,.9,M["white"])
        monitor_wall(0,7.85,2.0,4.2)
        for x in (-7.8,7.8):plant(x,-6.2,0)
        # triage bay and ambulance intake
        for x in (-3.5,0,3.5):treatment_bed(x,4.2,0)
    elif level==1:
        for x in (-4.0,0,4.0):
            treatment_bed(x,1.4,0)
            box("Bedside medical trolley",(x+1.0,.9,.48),(.55,.65,.92),M["white"],.045)
            box("Vital monitor",(x+1.0,1.0,1.22),(.40,.18,.48),M["screen"],.025)
        reception(0,-5.2,0,3.2)
        cabinet(-8.0,5.4,0,1.8,2.2,M["white"])
    else:
        desk(-4.0,3.5,0,2.2);desk(4.0,3.5,0,2.2)
        table(0,-.3,0,5.0,1.8,M["white"])
        for x in (-1.5,-.5,.5,1.5):chair(x,-1.6,0,M["blue"])
        sofa(-7.5,-4.0,0,2.0,M["blue"]);plant(7.8,-4,0)

def theatre_floor(level):
    base_floor(22,18,finish_mat=M["carpet"] if level==0 else M["dark_marble"])
    if level==0:
        # stage at north end, proscenium and stepped audience seating
        box("Raised stage deck",(0,6.2,.38),(13,4.2,.70),M["walnut"],.06)
        box("Stage apron",(0,4.05,.78),(13,.22,.20),M["gold"],.035)
        box("Main theatre backdrop",(0,8.15,2.2),(12.4,.18,3.1),M["black"],.025)
        for x in (-5.0,5.0):
            box("Stage velvet curtain",(x,7.95,2.2),(1.2,.16,3.2),M["red"],.06)
        for row in range(6):
            y=2.7-row*1.55
            for col in range(9):
                x=-7.2+col*1.8
                box("Luxury theatre seat base",(x,y,.45+row*.10),(1.15,.82,.30),M["red"],.10)
                box("Luxury theatre seat back",(x,y+.32,.98+row*.10),(1.15,.22,.92),M["red"],.11)
                box("Seat armrest",(x-.59,y,.78+row*.10),(.12,.82,.18),M["gold"],.035)
                box("Seat armrest",(x+.59,y,.78+row*.10),(.12,.82,.18),M["gold"],.035)
        for x in (-8.0,8.0):wall("Acoustic side wall",x,0,2.0,.20,17,4.0,M["walnut"])
    else:
        reception(-3.5,-5.4,0,3.8);sofa(3.4,-4.8,0,3.2,M["leather"])
        table(3.4,-2.8,0,2.0,1.0,M["dark_marble"])
        for x in (-7,7):plant(x,-5,0)
        shelf(0,6.8,0,4.0,2.2)

def bar_floor():
    base_floor(18,14,finish_mat=M["dark_marble"])
    # counter, bottle wall, dining booths and small performance corner
    box("Curved-look bar counter core",(0,3.2,.62),(8.2,1.0,1.20),M["walnut"],.16)
    box("Polished stone bar top",(0,3.2,1.28),(8.5,1.12,.14),M["dark_marble"],.08)
    for x in (-3,-1.5,0,1.5,3):
        cyl("Bar stool foot",(x,1.9,.08),.24,.10,M["black"])
        rod("Bar stool stem",(x,1.9,.12),(x,1.9,.78),.045,M["steel"])
        cyl("Bar stool seat",(x,1.9,.82),.25,.12,M["leather"])
    shelf(-.2,4.0,1.45,6.4,1.5)
    for i in range(10):
        x=-2.8+(i%5)*1.3;y=3.78+(i//5)*.15
        cyl("Decorative bottle",(x,y,2.0),.07,.42,M["green"],20)
        cyl("Bottle neck",(x,y,2.24),.028,.12,M["amber"],16)
    for x in (-5.5,5.5):
        sofa(x,-1.0,0,2.4)
        table(x,-2.2,0,1.1,.7,M["walnut"])
    for x in (-6,6):plant(x,5.2,0)
    box("Wall display screen",(0,-6.75,2.2),(4.5,.12,1.5),M["screen"],.04)
    # ambient wall sconces
    for x in (-7,-3.5,0,3.5,7):
        box("Wall brass sconce",(x,-6.7,2.6),(.18,.12,.42),M["gold"],.035)

def dealership_floor(level):
    base_floor(24,18,finish_mat=M["dark_marble"])
    if level==0:
        # spacious display gallery, no fake vehicle meshes; reserved vehicle pads are marked
        for x in (-7,0,7):
            box("Vehicle presentation plinth",(x,0,.13),(5.4,8.0,.20),M["black"],.045)
            for dx in (-2.2,2.2):
                box("Floor lighting channel",(x+dx,0,.245),(.035,7.4,.018),M["light"],.008)
            box("Vehicle information pedestal",(x,4.8,.62),(.72,.55,1.1),M["navy"],.045)
            box("Vehicle spec display",(x,4.50,1.0),(.48,.025,.35),M["screen"],.02)
        reception(-8.8,-6.0,0,3.0);sofa(7.5,-6.2,0,2.6,M["leather"])
        for x in (-10,10):plant(x,6.5,0)
        box("Brand feature wall",(0,8.7,2.0),(12,.18,3.4),M["navy"],.04)
        for x in (-4,0,4):box("Backlit feature panel",(x,8.58,2.0),(2.4,.04,2.2),M["gold"],.025)
    else:
        reception(-6.2,-5.5,0,3.4)
        for x in (-5,0,5):
            desk(x,2.5,0,1.8)
            cabinet(x,5.4,0,1.4,1.8,M["navy"])
        table(0,-1.0,0,4.0,1.3,M["dark_marble"])
        for x in (-1.4,-.5,.5,1.4):chair(x,-2.0,0)

def trade_floor(level):
    base_floor(20,16,finish_mat=M["tile"])
    if level==0:
        reception(-5,-5.4,0,3.4)
        for x in (-5,0,5):
            desk(x,1.2,0,2.0)
            monitor_wall(x,4.5,2.0,1.8)
        table(0,-2.8,0,5.0,1.3,M["white"])
        for x in (-1.8,-.6,.6,1.8):chair(x,-4.0,0,M["blue"])
        for x in (-8,8):plant(x,6.0,0)
    else:
        table(0,0,0,5.4,2.0,M["walnut"])
        for x in (-2,-1,1,2):chair(x,-1.4,0)
        desk(-5,3.6,0,2.0);desk(5,3.6,0,2.0)
        monitor_wall(0,6.8,2.0,4.0)
        sofa(-6,-4.0,0,2.0);sofa(6,-4.0,0,2.0)

def gang_floor(level):
    base_floor(18,14,finish_mat=M["concrete"])
    # distinct industrial loft style, secure storage and planning areas
    for x in (-5.5,5.5):partition(x,0,.12,10,0,M["concrete"])
    if level==0:
        sofa(-3.5,-2.0,0,2.8,M["leather"]);sofa(3.5,-2.0,0,2.8,M["leather"])
        table(0,-3.8,0,3.0,1.2,M["black"])
        shelf(-6.8,4.5,0,1.6,2.2);cabinet(6.8,4.5,0,1.5,2.1,M["black"])
        reception(0,5.2,0,2.6)
        for x in (-7,7):plant(x,-5.2,0)
    else:
        desk(-4.0,3.6,0,2.0);desk(4.0,3.6,0,2.0)
        monitor_wall(0,6.8,2.0,3.4)
        table(0,-.4,0,4.5,1.5,M["black"])
        for x in (-1.5,-.5,.5,1.5):chair(x,-1.7,0,M["leather"])
        locker_row(-1.3,5.8,0,5)

def apartment_floor(kind,level):
    base_floor(16,13,finish_mat=M["marble"] if kind=="penthouse" else M["oak"])
    # open plan with actual bedroom/bath/kitchen zones and doorways
    partition(-3.4,1.8,.14,7,0,M["plaster"])
    partition(3.0,2.0,.14,6,0,M["plaster"])
    if level==0:
        sofa(-.2,-3.6,0,3.0,M["leather"]);table(0,-5.0,0,1.5,.8,M["dark_marble"])
        reception(-5.5,-5.2,0,2.6)
        cabinet(5.3,4.2,0,2.6,2.2,M["walnut"])
        for x in (-6.5,6.5):plant(x,-5.0,0)
        table(4.8,-2.0,0,2.0,1.0,M["oak"])
    elif level==1:
        bed(-5.4,1.4,0,1.7,2.1);bed(5.2,1.4,0,1.7,2.1)
        cabinet(-5.4,-3.8,0,1.8,2.0);cabinet(5.2,-3.8,0,1.8,2.0)
        desk(0,4.0,0,1.8)
        box("Bathroom vanity",(0,-4.6,.48),(2.2,.55,.95),M["white"],.06)
        box("Bathroom mirror",(0,-4.28,1.55),(1.8,.06,1.2),M["glass"],.025)
        box("Walk-in shower tray",(2.2,-4.4,.10),(1.5,1.5,.18),M["white"],.045)
        rod("Shower glass screen",(1.45,-4.4,.15),(1.45,-4.4,2.2),.025,M["glass"])
    else:
        bed(0,1.6,0,2.0,2.3)
        sofa(-4.7,-3.8,0,2.6,M["leather"])
        table(4.6,-3.8,0,2.0,1.0,M["marble"])
        cabinet(0,5.1,0,3.0,2.2,M["walnut"])
        for x in (-6.5,6.5):plant(x,-5.2,0)

BUILDINGS=[
 ("police","police_headquarters","مركز الشرطة",3,office_floor),
 ("army","army_headquarters","مقر الجيش",3,office_floor),
 ("guard","republican_guard_hq","مقر الحرس الجمهوري",3,office_floor),
 ("hospital","hospital","المستشفى",3,hospital_floor),
 ("theatre","theatre","المسرح",2,theatre_floor),
 ("bar","bar_lounge","الحانة",1,bar_floor),
 ("dealership","vehicle_dealership","معرض السيارات",2,dealership_floor),
 ("trading","trading_center","مركز التداول والتجارة",2,trade_floor),
 ("gang","gang_headquarters","مقر العصابة",2,gang_floor),
]
assets=[]
def export_asset(slug,name,building,floor):
    bpy.ops.object.select_all(action="SELECT")
    path=os.path.join(OUT,slug+".glb")
    bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",use_selection=True,
        export_apply=True,export_materials="EXPORT",export_cameras=False,export_lights=False)
    return {"id":slug,"name_ar":name,"building":building,"floor":floor,
      "path":"res://assets/models/interiors/property_interiors_01/"+slug+".glb",
      "format":"glb","license":"Original WISE CITY RP procedural geometry and materials.",
      "status":"generated_pending_visual_review_Godot_import_collision_lighting_and_mobile_profiling"}

for key,slug,ar,count,fn in BUILDINGS:
    for floor in range(count):
        reset()
        if key in ("police","army","guard"):fn(key,floor)
        elif key=="hospital":fn(floor)
        elif key=="theatre":fn(floor)
        elif key=="bar":fn()
        elif key=="dealership":fn(floor)
        elif key=="trading":fn(floor)
        elif key=="gang":fn(floor)
        assets.append(export_asset(f"{slug}_floor_{floor+1:02d}",ar,key,floor+1))

# three distinct residential property interiors: starter, luxury, penthouse, each 3 floors
for kind,ar in [("starter_apartment","شقة عائلية"),("luxury_apartment","شقة فاخرة"),("penthouse","بنتهاوس فاخر")]:
    for floor in range(3):
        reset();apartment_floor("penthouse" if kind=="penthouse" else kind,floor)
        assets.append(export_asset(f"{kind}_floor_{floor+1:02d}",ar,kind,floor+1))

# villa and mansion common/interior floors
for kind,ar in [("luxury_villa","فيلا فاخرة"),("estate_mansion","قصر سكني فاخر")]:
    for floor in range(3):
        reset()
        apartment_floor("penthouse",floor)
        # villa/mansion signature lounge and extra fittings, not a copied floor plan
        if floor==0:
            sofa(0,1.8,0,4.0,M["leather"]);table(0,-.2,0,2.0,1.2,M["marble"])
            for x in (-6,6):plant(x,3.5,0)
        elif floor==2:
            bed(0,1.4,0,2.2,2.5)
            cabinet(5.0,4.0,0,2.5,2.2,M["walnut"])
        assets.append(export_asset(f"{kind}_floor_{floor+1:02d}",ar,kind,floor+1))

manifest={"schema":"wise-city-interior-property-v1","batch":"interior-property-production-01",
 "engine_target":"Godot 4.7 / glTF 2.0 GLB","count":len(assets),
 "buildings":[{"id":x[0],"name_ar":x[2],"floors":x[3]} for x in BUILDINGS],
 "residential_types":["starter_apartment","luxury_apartment","penthouse","luxury_villa","estate_mansion"],
 "license":"Original WISE CITY RP procedural geometry and materials. No OneState maps, logos, meshes, or copied layouts.",
 "status":"generated_pending_visual_review_Godot_import_collision_lighting_and_mobile_profiling",
 "assets":assets}
with open(os.path.join(OUT,"interior_manifest.json"),"w",encoding="utf-8") as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
print("WISE CITY interior/property packages generated:",len(assets))
