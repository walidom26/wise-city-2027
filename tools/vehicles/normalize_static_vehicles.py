"""Normalize CC0 static showroom/traffic vehicles to plausible dimensions.
The animated patrol cruiser is intentionally preserved untouched so its wheel-roll clip remains intact.
"""
import bpy, os
from mathutils import Vector
ROOT=os.path.join(os.getcwd(),"assets","models","external","cc0_vehicles","static")
OUT=os.path.join(os.getcwd(),"assets","models","generated","vehicles")
os.makedirs(OUT,exist_ok=True)
TARGET_LENGTHS={
 "black_suv":5.0,
 "yellow_taxi_cab":4.5,
 "white_ambulance":5.8,
 "red_sports_car":4.5,
 "city_transit_bus":8.0,
 "blue_pickup_truck":5.6,
 "white_electric_car":4.7,
}
def bounds(objects):
 pts=[]
 for o in objects:
  if o.type=="MESH": pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
 if not pts: raise RuntimeError("No mesh geometry")
 lo=[min(p[i] for p in pts) for i in range(3)]
 hi=[max(p[i] for p in pts) for i in range(3)]
 return lo,hi
for name,target in TARGET_LENGTHS.items():
 bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
 src=os.path.join(ROOT,name+".glb")
 if not os.path.isfile(src): raise FileNotFoundError(src)
 bpy.ops.import_scene.gltf(filepath=src)
 objs=list(bpy.context.selected_objects); meshes=[o for o in objs if o.type=="MESH"]
 lo,hi=bounds(meshes); horizontal=max(hi[0]-lo[0],hi[1]-lo[1])
 if horizontal<=0: raise RuntimeError("Invalid vehicle bounds: "+name)
 factor=target/horizontal
 for o in objs:o.scale=o.scale*factor
 bpy.context.view_layer.update()
 lo,hi=bounds(meshes);cx=(lo[0]+hi[0])/2;cy=(lo[1]+hi[1])/2
 for o in objs:o.location.x-=cx;o.location.y-=cy;o.location.z-=lo[2]
 bpy.ops.object.select_all(action="DESELECT")
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+".glb"),export_format="GLB",use_selection=True,export_apply=True)
 print("Normalized",name,"length",target,"m","scale",factor)
print("Normalized",len(TARGET_LENGTHS),"static CC0 vehicle GLBs")
