import bpy, math, os
from mathutils import Vector
OUT = os.path.join(os.getcwd(), "assets", "models", "vehicles")
os.makedirs(OUT, exist_ok=True)

def mat(name, color, metallic=0.0, rough=.4, emission=None, alpha=1.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,alpha); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,alpha)
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=rough
    if emission:
        p.inputs["Emission Color"].default_value=(*emission,1)
        p.inputs["Emission Strength"].default_value=.7
    if alpha<1:
        m.surface_render_method="DITHERED"
    return m

PAINT=mat("Automotive pearlescent paint",(.035,.095,.19),.82,.22)
GLASS=mat("Smoked laminated glass",(.018,.045,.06),.28,.12)
TRIM=mat("Satin graphite trim",(.012,.016,.022),.42,.29)
RUBBER=mat("Tire rubber",(.009,.011,.014),0,.9)
ALLOY=mat("Machined alloy",(.55,.61,.68),.94,.19)
LED=mat("Cool white LED",(.82,.92,1),.1,.13,(.7,.82,1))
RED=mat("Rear LED",(.55,.012,.018),.1,.2,(.35,.003,.006))
INTERIOR=mat("Interior leather",(.035,.025,.022),.05,.62)

def clear_scene():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    for d in bpy.data.meshes:
        if d.users==0: bpy.data.meshes.remove(d)

def mesh_obj(name, verts, faces, material, smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(material); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return ob

def bevel_box(name, loc, scale, material, bevel=.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Precision edge radii","BEVEL"); mod.width=bevel; mod.segments=3
        mod2=o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def loft_body(name, length, width, height, material, stations=None):
    if stations is None:
        stations=[(-length*.5,width*.38,.44,.94),(-length*.43,width*.47,.4,1.1),(-length*.25,width*.5,.39,1.15),(length*.25,width*.5,.39,1.15),(length*.43,width*.47,.42,1.08),(length*.5,width*.38,.48,.94)]
    n=48; verts=[]; faces=[]
    for z,w,lo,hi in stations:
        for j in range(n):
            a=2*math.pi*j/n
            verts.append((w*math.cos(a),lo+(hi-lo)*(math.sin(a)+1)*.5,z))
    for r in range(len(stations)-1):
        for j in range(n):
            a=r*n+j;b=r*n+(j+1)%n;c=(r+1)*n+(j+1)%n;d=(r+1)*n+j
            faces.append((a,b,c,d))
    return mesh_obj(name,verts,faces,material)

def cylinder(name, loc, radius, depth, material, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=(0,math.pi/2,0))
    o=bpy.context.object;o.name=name;o.data.materials.append(material)
    bevel=o.modifiers.new("Rounded tire shoulders","BEVEL");bevel.width=.025;bevel.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    for p in o.data.polygons:p.use_smooth=True
    return o

def window_panel(name, coords):
    return mesh_obj(name,coords,[(0,1,2,3)],GLASS,False)

def make_vehicle(identifier, length, width, height, paint, wheel_r, suv=False, coupe=False):
    clear_scene()
    bodymat=mat(identifier+" body paint",paint,.84,.2)
    loft_body("Continuous sculpted body shell",length,width,height,bodymat)
    # roof and cabin are tapered loft surfaces with sloping A/C pillars
    z0=-length*.27; z1=length*.26; roof=height*.87
    cabin_st=[(z0,width*.34,.99,roof*.91),(z0*.42,width*.37,1.02,roof),(z1*.48,width*.35,1.02,roof),(z1,width*.29,.98,roof*.88)]
    loft_body("Tapered passenger cabin",length*.53,width*.72,height,bodymat,cabin_st)
    # laminated front/rear windshields
    window_panel("Panoramic front windshield",[(-width*.31,1.03,z0+.04),(width*.31,1.03,z0+.04),(width*.275,roof*.87,-length*.105),(-width*.275,roof*.87,-length*.105)])
    window_panel("Rear windshield",[(-width*.265,roof*.86,length*.105),(width*.265,roof*.86,length*.105),(width*.25,1.0,z1-.035),(-width*.25,1.0,z1-.035)])
    for side in (-1,1):
        x=side*width*.365
        window_panel("Front side glazing",[(x,1.035,-length*.235),(x,1.035,-length*.035),(side*width*.335,roof*.91,-length*.07),(side*width*.315,roof*.88,-length*.205)])
        window_panel("Rear side glazing",[(x,1.035,-length*.005),(x,1.035,length*.205),(side*width*.29,roof*.86,length*.18),(side*width*.33,roof*.90,length*.015)])
        bevel_box("Window lower chrome belt",(side*width*.49,.89,0),(.018,.018,length*.43),ALLOY,.006)
        bevel_box("Side mirror",(side*width*.49,1.13,-length*.22),(.16,.09,.19),TRIM,.035)
        for z in (-length*.31,length*.31):
            cylinder("Radial performance tire",(side*width*.47,wheel_r,z),wheel_r,.2,RUBBER)
            cylinder("Forged alloy wheel",(side*(width*.47+.105),wheel_r,z),wheel_r*.57,.025,ALLOY)
            cylinder("Wheel hub",(side*(width*.47+.125),wheel_r,z),wheel_r*.19,.03,TRIM,32)
            for k in range(10):
                a=2*math.pi*k/10
                bevel_box("Forged wheel spoke",(side*(width*.47+.14),wheel_r+math.cos(a)*wheel_r*.31,z+math.sin(a)*wheel_r*.31),(.018,.035,.11),ALLOY,.009)
        # door handles, shut lines and lower side sill
        for z in (-length*.12,length*.12):
            bevel_box("Flush door handle",(side*width*.50,.92,z),(.025,.025,.13),ALLOY,.012)
        bevel_box("Lower aero sill",(side*width*.47,.48,0),(.075,.10,length*.62),TRIM,.035)
    # front fascia: grille, split intakes, light blades, lower splitter
    bevel_box("Front dark grille",(0,.66,-length*.495),(width*.43,.16,.045),TRIM,.035)
    bevel_box("Lower front splitter",(0,.49,-length*.49),(width*.75,.055,.16),TRIM,.025)
    for side in (-1,1):
        bevel_box("LED headlamp blade",(side*width*.32,.86,-length*.50),(.30,.07,.045),LED,.025)
        bevel_box("Front intake",(side*width*.32,.62,-length*.49),(.24,.075,.04),TRIM,.02)
        bevel_box("Rear LED signature",(side*width*.32,.80,length*.495),(.30,.085,.04),RED,.025)
        cylinder("Exhaust outlet",(side*width*.29,.50,length*.49),.047,.08,ALLOY,24)
    # hood creases and roof details
    for side in (-1,1):
        bevel_box("Hood character line",(side*width*.22,1.075,-length*.37),(.018,.012,length*.20),ALLOY,.006)
    bevel_box("Roof panoramic trim",(0,roof+.012,.02),(width*.46,.012,length*.31),TRIM,.006)
    # interior visible through glazing
    for z in (-.13,.12):
        for side in (-1,1):
            bevel_box("Leather seat base",(side*width*.16,.79,z),(.22,.12,.20),INTERIOR,.04)
            bevel_box("Leather seat back",(side*width*.16,.94,z-.065),(.22,.25,.07),INTERIOR,.04)
    bevel_box("Dashboard",(0,.88,-length*.19),(width*.54,.09,.12),TRIM,.025)
    # stable origin and export
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,identifier+".glb"),export_format="GLB",use_selection=True,export_apply=True)
    print("EXPORTED",identifier)

fleet=[
 ("wise_executive_sedan",4.95,1.88,1.48,(.035,.095,.19),.36,False,False),
 ("wise_luxury_suv",4.82,1.98,1.78,(.12,.15,.17),.40,True,False),
 ("wise_gt_coupe",4.55,1.94,1.34,(.48,.055,.035),.35,False,True),
]
for spec in fleet: make_vehicle(*spec)
