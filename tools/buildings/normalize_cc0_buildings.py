"""Normalize sourced CC0 building GLBs to plausible real-world heights.
Blender 3.0+; input files must already exist under assets/models/external/cc0_buildings.
Outputs normalized, base-centered GLBs under assets/models/generated/buildings.
"""
import bpy, os
from mathutils import Vector

ROOT=os.path.join(os.getcwd(),"assets","models","external","cc0_buildings")
OUT=os.path.join(os.getcwd(),"assets","models","generated","buildings")
os.makedirs(OUT,exist_ok=True)
TARGET_HEIGHTS={
 "police_station":12.0,
 "hospital_building":18.0,
 "large_city_hospital":30.0,
 "apartment_tower_block":45.0,
 "concrete_parking_garage":14.0,
 "corner_cafe_building":8.0,
 "modern_office_skyscraper":60.0,
 "hotel_building":25.0,
 "industrial_factory_building":10.0,
 "corner_grocery_store":7.0,
 "shopping_mall_building":12.0,
 "supermarket_building":9.0,
 "restaurant_building":7.0,
 "airport_control_tower":55.0,
 "airport_terminal_building":14.0,
 "art_deco_skyscraper":70.0,
 "baseball_stadium":25.0,
 "brick_train_station":12.0,
 "city_block_corner_building":18.0,
 "domed_government_capitol":25.0,
 "downtown_storefront_row":10.0,
 "football_stadium":25.0,
 "glass_skyscraper_tower":80.0,
 "industrial_metal_warehouse":12.0,
 "mid_rise_office_building":35.0,
 "modern_school_building":15.0,
 "movie_theater_building":12.0,
 "neoclassical_bank_building":15.0,
 "public_library_building":14.0,
}

def bounds(objects):
    points=[]
    for obj in objects:
        if obj.type=="MESH":
            points.extend(obj.matrix_world @ Vector(c) for c in obj.bound_box)
    if not points: raise RuntimeError("Imported model contains no mesh geometry")
    mins=[min(p[i] for p in points) for i in range(3)]
    maxs=[max(p[i] for p in points) for i in range(3)]
    return mins,maxs

for name,target_z in TARGET_HEIGHTS.items():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source=os.path.join(ROOT,name+".glb")
    if not os.path.isfile(source): raise FileNotFoundError(source)
    bpy.ops.import_scene.gltf(filepath=source)
    objects=list(bpy.context.selected_objects)
    mesh_objects=[o for o in objects if o.type=="MESH"]
    mins,maxs=bounds(mesh_objects)
    current_height=maxs[2]-mins[2]
    if current_height<=0: raise RuntimeError("Invalid vertical bounds for "+name)
    factor=target_z/current_height
    for obj in objects: obj.scale=obj.scale*factor
    bpy.context.view_layer.update()
    mins,maxs=bounds(mesh_objects)
    center_x=(mins[0]+maxs[0])*0.5
    center_y=(mins[1]+maxs[1])*0.5
    for obj in objects:
        obj.location.x-=center_x
        obj.location.y-=center_y
        obj.location.z-=mins[2]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects: obj.select_set(True)
    bpy.context.view_layer.objects.active=mesh_objects[0]
    dest=os.path.join(OUT,name+".glb")
    bpy.ops.export_scene.gltf(filepath=dest,export_format="GLB",use_selection=True,export_apply=True)
    print("Normalized",name,"height",target_z,"m","uniform scale",factor)

print("Normalized",len(TARGET_HEIGHTS),"CC0 building GLBs")
