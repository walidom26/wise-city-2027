#!/usr/bin/env python3
"""Original WISE CITY RP architectural exterior kit. Blender -> Godot GLB."""
import bpy, os, json, math
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
OUT=os.path.join(ROOT,"assets","models","buildings","production_kit_01")
os.makedirs(OUT,exist_ok=True)

def material(n,c,metal=0,rough=.5,emission=None):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
 p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*c,1)
 p.inputs["Metallic"].default_value=metal; p.inputs["Roughness"].default_value=rough
 if emission:
  e=p.inputs.get("Emission Color") or p.inputs.get("Emission")
  s=p.inputs.get("Emission Strength")
  if e:e.default_value=(*emission,1)
  if s:s.default_value=1.4
 return m
M={
 "stone":material("Architectural warm limestone",(0.56,.53,.46),.05,.82),
 "concrete":material("Architectural fair faced concrete",(.38,.41,.42),.04,.78),
 "white":material("Porcelain facade panels",(.78,.79,.76),.16,.34),
 "dark":material("Charcoal anodized aluminium",(.035,.05,.064),.78,.28),
 "glass":material("High performance blue grey glazing",(.055,.16,.22),.35,.12),
 "blue":material("WISE civic navy",(.012,.065,.15),.48,.28),
 "silver":material("Brushed aluminium trim",(.55,.59,.6),.84,.24),
 "wood":material("Exterior thermowood",(.22,.09,.035),.04,.55),
 "roof":material("Roof membrane",(.065,.075,.08),.08,.76),
 "green":material("Landscape foliage",(.035,.19,.075),0,.86),
 "gold":material("Champagne metal accent",(.48,.29,.10),.8,.24),
 "light":material("Warm architectural LED",(.95,.68,.32),.05,.22,(1,.38,.08)),
}
def box(n,loc,dim,mat,bev=.025):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object;o.name=n;o.dimensions=dim
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if bev:
  b=o.modifiers.new("Architectural edge radius","BEVEL");b.width=bev;b.segments=3
  o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
 return o
def cyl(n,loc,r,d,mat):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=d,location=loc);o=bpy.context.object;o.name=n;o.data.materials.append(mat);return o
def sphere(n,loc,scale,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
def reset():
 bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def building(slug,label,w,d,floors,kind):
 reset(); h=floors*3.35
 wall={"civic":M["stone"],"medical":M["white"],"showroom":M["white"],"residential":M["concrete"],"retail":M["stone"],"office":M["dark"]}[kind]
 # stepped plinth, main envelope and roof parapet
 box("Recessed architectural plinth",(0,0,.35),(w+.55,d+.45,.7),M["dark"],.08)
 box("Main insulated facade envelope",(0,0,.7+h/2),(w,d,h),wall,.055)
 box("Continuous roof parapet",(0,0,.7+h+.38),(w+.22,d+.22,.76),M["dark"],.035)
 box("Roof membrane",(0,0,.7+h+.02),(w-.25,d-.25,.08),M["roof"],.02)
 # vertical facade piers and floor bands
 for z in range(1,floors):
  box("Horizontal floor slab shadow band",(0,-d/2-.035,.7+z*3.35),(w+.12,.13,.18),M["silver"],.018)
 for x in [-w/2+.25,w/2-.25]:
  box("Corner facade pier",(x,-d/2-.055,.7+h/2),(.34,.16,h-.12),M["dark"],.025)
 # front glazing modules: window frames, glazing, transoms and mullions
 cols=max(3,int(w/2.25))
 spacing=(w-1.0)/cols
 for floor in range(floors):
  zc=.7+floor*3.35+1.88
  for j in range(cols):
   x=-w/2+.5+spacing*(j+.5)
   ww=min(1.45,spacing*.70)
   box("Deep recessed window reveal",(x,-d/2-.045,zc),(ww+.16,.12,2.05),M["dark"],.025)
   box("Insulated vision glass",(x,-d/2-.116,zc),(ww,.025,1.86),M["glass"],.008)
   box("Window vertical mullion",(x,-d/2-.14,zc),(.035,.025,1.88),M["silver"],.005)
   box("Window transom",(x,-d/2-.14,zc+.35),(ww,.025,.035),M["silver"],.005)
   box("Window sill",(x,-d/2-.16,zc-1.0),(ww+.12,.12,.08),M["silver"],.012)
 # ground floor entrance: double glazed doors, side lights and canopy
 box("Entrance portal surround",(0,-d/2-.10,1.72),(2.65,.24,3.05),M["dark"],.045)
 box("Double leaf entrance glazing",(0,-d/2-.235,1.62),(2.22,.025,2.58),M["glass"],.012)
 box("Door central stile",(0,-d/2-.26,1.62),(.055,.035,2.58),M["silver"],.006)
 for x in (-.90,.90):
  box("Brushed steel door pull",(x,-d/2-.29,1.65),(.035,.04,.72),M["silver"],.012)
 box("Floating entrance canopy",(0,-d/2-.68,3.25),(3.8,1.25,.18),M["dark"],.055)
 for x in (-1.65,1.65):
  box("Canopy recessed LED",(x,-d/2-.68,3.145),(.55,.055,.025),M["light"],.01)
 # distinctive upper cornice and facade fins
 for x in [-w/2+1.0+i*2.2 for i in range(max(1,int((w-2)/2.2)))]:
  box("Vertical solar shade fin",(x,-d/2-.18,h/2+.7),(.075,.28,h-.4),M["silver"],.012)
 # generic signage plaque (no text raster; game can localize labels)
 box("Illuminated identity sign panel",(0,-d/2-.22,h+.20),(min(w*.55,5.5),.12,.48),M["blue"],.045)
 # side facade service panels
 for z in (1.0,1.35):
  box("Service access panel",(w/2+.012,0,z),(.035,.72,.26),M["silver"],.012)
 # rooftop mechanical plant screened from street
 box("Rooftop mechanical enclosure",(w*.22,0,h+.78),(w*.32,d*.42,.65),M["roof"],.04)
 for x in (-w*.12,w*.12):
  box("Rooftop ventilation grille",(x,-d*.215,h+.80),(.42,.035,.35),M["silver"],.015)
 # accessible entry ramp and handrails
 box("Accessible entry ramp",(0,-d/2-1.18,.18),(2.25,1.25,.22),M["concrete"],.035)
 for x in (-1.15,1.15):
  cyl("Ramp handrail post",(x,-d/2-1.15,.62),.035,.9,M["silver"])
  box("Ramp handrail",(x,-d/2-1.15,1.02),(.045,1.15,.045),M["silver"],.02)
 # kind-specific front features
 if kind=="medical":
  box("Emergency entrance red header",(0,-d/2-.30,3.55),(3.1,.08,.18),M["gold"],.018)
  for x in (-w/2+1.0,w/2-1.0):
   box("Medical facade wayfinding light",(x,-d/2-.14,2.7),(.20,.06,.65),M["light"],.02)
 if kind=="showroom":
  # broad double-height display glazing in right bay
  box("Showroom display window reveal",(w*.27,-d/2-.13,2.35),(w*.38,.20,4.0),M["dark"],.04)
  box("Showroom panoramic glass",(w*.27,-d/2-.245,2.35),(w*.34,.025,3.7),M["glass"],.012)
  box("Showroom fascia accent",(w*.27,-d/2-.29,4.45),(w*.39,.08,.10),M["gold"],.02)
 if kind=="residential":
  for x in (-w*.30,w*.30):
   box("Balcony slab",(x,-d/2-.62,2.4),(1.5,1.05,.12),M["concrete"],.025)
   for k in range(6):
    box("Balcony baluster",(x-.68+k*.27,-d/2-1.12,2.85),(.035,.035,.85),M["silver"],.008)
   box("Balcony top rail",(x,-d/2-1.12,3.28),(1.5,.045,.045),M["silver"],.018)
 if kind=="retail":
  for x in (-w*.31,0,w*.31):
   box("Retail illuminated shop fascia",(x,-d/2-.18,3.25),(2.5,.08,.42),M["blue"],.025)
 if kind=="office":
  for x in (-w*.28,w*.28):
   box("Vertical architectural fin",(x,-d/2-.25,h/2+.7),(.22,.20,h-.2),M["gold"],.02)
 # landscaped entrance plinth planters
 for x in (-w*.36,w*.36):
  box("Entrance landscape planter",(x,-d/2-1.15,.42),(1.05,.62,.78),M["concrete"],.09)
  for dx,dy,s in [(-.22,0,.22),(0,.05,.28),(.22,-.03,.20)]:
   sphere("Evergreen shrub",(x+dx,-d/2-1.15+dy,.9),(s,s,s*1.25),M["green"])
 bpy.ops.object.select_all(action="SELECT")
 path=os.path.join(OUT,slug+".glb")
 bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",use_selection=True,export_apply=True,export_materials="EXPORT")
 return {"id":slug,"name_en":label,"path":"res://assets/models/buildings/production_kit_01/"+slug+".glb","category":"building_exterior","license":"Original WISE CITY RP procedural geometry and materials"}
items=[
 ("wise_civic_police_admin_annex","Civic police administration annex",16,11,3,"civic"),
 ("wise_modern_medical_clinic","Modern medical clinic",17,12,3,"medical"),
 ("wise_luxury_vehicle_showroom","Luxury vehicle showroom",19,13,2,"showroom"),
 ("wise_midrise_residential_block","Mid-rise residential apartment block",18,12,5,"residential"),
 ("wise_premium_retail_pavilion","Premium retail pavilion",20,10,2,"retail"),
 ("wise_corporate_office_building","Corporate office building",16,12,4,"office"),
]
out=[]
for args in items: out.append(building(*args))
manifest={"schema":"wise-city-building-kit-v1","batch":"production-kit-01","engine_target":"Godot 4.7 glTF 2.0 GLB","count":len(out),"license":"Original procedural architectural meshes and materials for WISE CITY RP; no third-party mesh data.","status":"generated_pending_visual_review_Godot_import_collision_and_mobile_profiling","assets":out}
with open(os.path.join(OUT,"building_kit_manifest.json"),"w",encoding="utf-8") as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
print("Generated",len(out),"original architectural GLB assets")

# WISE CITY production pipeline: GLB generation is followed by container validation and Git LFS commit.

# Pipeline retry marker: building export dependency fix 2026-12-03T16:10Z
