#!/usr/bin/env python3
import os, struct, sys
root="assets/models/vehicles"
names=["wise_executive_sedan.glb","wise_luxury_suv.glb","wise_gt_coupe.glb"]
bad=[]
for name in names:
 p=os.path.join(root,name)
 if not os.path.isfile(p): bad.append(f"missing {p}"); continue
 with open(p,"rb") as f: h=f.read(12)
 if len(h)!=12 or h[:4]!=b"glTF": bad.append(f"invalid GLB header {p}"); continue
 version,size=struct.unpack("<II",h[4:12])
 actual=os.path.getsize(p)
 if version!=2 or size!=actual: bad.append(f"invalid GLB v{version} declared={size} actual={actual}")
 else: print(f"PASS {p}: {actual} bytes")
if bad:
 print("\n".join("ERROR "+x for x in bad)); sys.exit(1)
