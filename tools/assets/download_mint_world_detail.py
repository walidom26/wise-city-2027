#!/usr/bin/env python3
"""Download a second 600-model realistic-world CC0 batch for WISE CITY RP.

Adds natural environments, landscaping, transport infrastructure, aircraft,
boats, rail vehicles, sports/recreation, tools, food props and street detail.
This is an intake pack: no downloaded model is silently inserted into gameplay.
"""
from __future__ import annotations
import concurrent.futures, json, re, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/models/external/mint_world_detail"
RAW = "https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/categories/{}.md"
UA = "WISE-CITY-RP-CC0-world-detail-intake/1.0"
CATEGORIES = [
    ("trees", 80), ("plants", 50), ("rocks-nature", 70),
    ("garden-outdoor", 70), ("aircraft", 50), ("boats", 50),
    ("trains-transit", 50), ("sports", 40), ("tools", 50),
    ("food", 40), ("street-props", 100),
]
EXCLUDE = re.compile(r"cartoon|low[- ]?poly|stylized|anime|chibi|toy|voxel|blocky|pixel|fantasy|sci[- ]?fi|diorama|cyberpunk|minecraft", re.I)
MIN_TRIANGLES, MAX_TRIANGLES = 3000, 180000
INFRA_TERMS = ("bridge", "tunnel", "overpass", "underpass", "highway", "motorway", "road", "street", "traffic light", "streetlight", "guardrail", "road sign", "runway", "pier", "harbor", "port", "barrier", "bollard", "curb", "sidewalk", "crosswalk", "toll")

def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    with urllib.request.urlopen(req,timeout=60) as r:return r.read()

def parse(category):
    body=get(RAW.format(category)).decode("utf-8","replace")
    out=[]
    for line in body.splitlines():
        if not line.startswith("|") or "[GLB](" not in line: continue
        cols=[x.strip() for x in line.strip().strip("|").split("|")]
        if len(cols)<5: continue
        model=re.search(r"\[([^\]]+)\]\((https://mint\.gg/[^)]+)\)",cols[1])
        glb=re.search(r"\[GLB\]\((https://cdn\.mint\.gg/[^)]+)\)",cols[4])
        tri=re.search(r"[0-9,]+",cols[2])
        if not(model and glb and tri): continue
        triangles=int(tri.group().replace(",",""))
        name=model.group(1).strip()
        if EXCLUDE.search(name) or not MIN_TRIANGLES<=triangles<=MAX_TRIANGLES: continue
        slug=model.group(2).rstrip("/").split("/")[-1]
        out.append({"category":category,"name":name,"slug":slug,"page_url":model.group(2),
                    "glb_url":glb.group(1),"triangles":triangles,"license":"CC0-1.0"})
    return out

def download(item):
    folder=OUT/item["category"];folder.mkdir(parents=True,exist_ok=True)
    dst=folder/(item["slug"]+".glb")
    if dst.exists() and dst.stat().st_size>1024 and dst.read_bytes()[:4]==b"glTF":
        item.update(path=str(dst.relative_to(ROOT)),bytes=dst.stat().st_size,status="already_downloaded")
        return item
    tmp=dst.with_suffix(".glb.part")
    for attempt in range(3):
        try:
            req=urllib.request.Request(item["glb_url"],headers={"User-Agent":UA})
            with urllib.request.urlopen(req,timeout=90) as r,tmp.open("wb") as f:
                first=r.read(4)
                if first!=b"glTF": raise ValueError("Not a GLB binary")
                f.write(first)
                while True:
                    chunk=r.read(1024*1024)
                    if not chunk: break
                    f.write(chunk)
            if tmp.stat().st_size<=1024: raise ValueError("GLB too small")
            tmp.replace(dst)
            item.update(path=str(dst.relative_to(ROOT)),bytes=dst.stat().st_size,status="downloaded")
            return item
        except Exception as exc:
            item["error"]=str(exc);tmp.unlink(missing_ok=True);time.sleep(attempt+1)
    item["status"]="failed"
    return item

def main():
    existing=set()
    for path in [ROOT/"assets/models/external/mint_cc0/intake_manifest.json",
                 ROOT/"assets/models/external/mint_vehicle_towers/intake_manifest.json"]:
        if path.exists():
            try:
                data=json.loads(path.read_text(encoding="utf-8"))
                existing.update(x.get("glb_url") for x in data.get("models",[]) if x.get("glb_url"))
            except Exception as exc: print(f"WARNING reading {path}: {exc}",flush=True)
    selected=[];seen=set(existing)
    for category,quota in CATEGORIES:
        try: candidates=parse(category)
        except Exception as exc:
            print(f"WARNING category {category}: {exc}",flush=True);continue
        if category == "street-props":
            candidates.sort(key=lambda item: (sum(term in item["name"].lower() for term in INFRA_TERMS), item["triangles"]), reverse=True)
        count=0
        for item in candidates:
            if item["glb_url"] in seen: continue
            seen.add(item["glb_url"]);selected.append(item);count+=1
            if count>=quota: break
        print(f"{category}: selected {count}/{quota} quality-filtered models",flush=True)
    if len(selected)<450:
        raise SystemExit(f"Only {len(selected)} unique quality models available; minimum 450.")
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures=[pool.submit(download,dict(x)) for x in selected]
        for i,future in enumerate(concurrent.futures.as_completed(futures),1):
            results.append(future.result())
            if i%25==0 or i==len(futures):
                good=sum(x.get("status") in ("downloaded","already_downloaded") for x in results)
                print(f"World detail models: {good}/{i}",flush=True)
    results.sort(key=lambda x:(x["category"],x["name"]))
    OUT.mkdir(parents=True,exist_ok=True)
    report={"schema":"wise-city-world-detail-cc0-intake-v1","source":"Mint free 3D models catalogue",
            "license":"CC0-1.0","target_models":600,"selected_models":len(selected),
            "downloaded_models":sum(x.get("status") in ("downloaded","already_downloaded") for x in results),
            "failed_models":sum(x.get("status")=="failed" for x in results),
            "category_targets":dict(CATEGORIES),"infrastructure_search_terms":list(INFRA_TERMS),
            "infrastructure_named_models":[x for x in results if x.get("category")=="street-props" and any(term in x.get("name","").lower() for term in INFRA_TERMS)],
            "models":results,
            "limitations":["Models are static intake assets, not automatically placed in playable scenes.",
                           "Visual review, scale, materials, collisions, LOD and Android performance checks remain required."]}
    (OUT/"intake_manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k.endswith("_models")},indent=2),flush=True)
    if report["downloaded_models"]<450:
        raise SystemExit("World detail intake below 450 validated GLBs.")
if __name__=="__main__": main()

# The workflow validates this intake independently before packaging the expanded asset bundle.
