#!/usr/bin/env python3
"""Collect additional CC0 vehicle and premium glass-tower GLBs for WISE CITY RP."""
from __future__ import annotations
import concurrent.futures, json, re, time, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"assets/models/external/mint_vehicle_towers"
UA="WISE-CITY-RP-CC0-vehicle-tower-intake/1.0"
RAW="https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/categories/{}.md"
EXCLUDE=re.compile(r"cartoon|low[- ]?poly|stylized|anime|chibi|toy|voxel|blocky|pixel|fantasy|diorama|cyberpunk",re.I)
TOWER=re.compile(r"glass|skyscraper|high.?rise|tower|office|commercial|corporate|modern|facade|city|apartment|condominium|hotel|mall|hospital|university|headquarters",re.I)
TOWER_EXCLUDE=re.compile(r"low.?poly|cartoon|stylized|diorama|fantasy|wizard|temple|clock tower|eiffel|belem|galata|maiden|pisa|big ben|aztec|indus valley|cyberpunk|abandoned|ruined",re.I)

def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    with urllib.request.urlopen(req,timeout=60) as r:return r.read()

def parse(category):
    text=get(RAW.format(category)).decode("utf-8","replace")
    out=[]
    for line in text.splitlines():
        if not line.startswith("|") or "[GLB](" not in line: continue
        cols=[x.strip() for x in line.strip().strip("|").split("|")]
        if len(cols)<5:continue
        m=re.search(r"\[([^\]]+)\]\((https://mint\.gg/[^)]+)\)",cols[1])
        g=re.search(r"\[GLB\]\((https://cdn\.mint\.gg/[^)]+)\)",cols[4])
        t=re.search(r"[0-9,]+",cols[2])
        if not(m and g and t):continue
        tris=int(t.group().replace(",",""))
        if tris<9000 or tris>250000 or EXCLUDE.search(m.group(1)):continue
        slug=m.group(2).rstrip("/").split("/")[-1]
        out.append({"name":m.group(1),"slug":slug,"page_url":m.group(2),"glb_url":g.group(1),"triangles":tris,"source_category":category,"license":"CC0-1.0"})
    return out

def fetch_one(item):
    folder=OUT/item["group"]
    folder.mkdir(parents=True,exist_ok=True)
    dst=folder/(item["slug"]+".glb")
    if dst.exists() and dst.stat().st_size>1024 and dst.read_bytes()[:4]==b"glTF":
        item.update(path=str(dst.relative_to(ROOT)),bytes=dst.stat().st_size,status="already_downloaded");return item
    tmp=dst.with_suffix(".glb.part")
    for attempt in range(3):
        try:
            req=urllib.request.Request(item["glb_url"],headers={"User-Agent":UA})
            with urllib.request.urlopen(req,timeout=90) as r,tmp.open("wb") as f:
                first=r.read(4)
                if first!=b"glTF":raise ValueError("Not a GLB binary")
                f.write(first)
                while True:
                    b=r.read(1024*1024)
                    if not b:break
                    f.write(b)
            if tmp.stat().st_size<1024:raise ValueError("GLB too small")
            tmp.replace(dst);item.update(path=str(dst.relative_to(ROOT)),bytes=dst.stat().st_size,status="downloaded");return item
        except Exception as e:
            item["error"]=str(e);tmp.unlink(missing_ok=True);time.sleep(attempt+1)
    item["status"]="failed";return item

def main():
    cars=parse("cars")
    base_manifest=ROOT/"assets/models/external/mint_cc0/intake_manifest.json"
    already=set()
    if base_manifest.exists():
        try:
            base=json.loads(base_manifest.read_text(encoding="utf-8"))
            already={x.get("glb_url") for x in base.get("models",[]) if x.get("glb_url")}
        except Exception as exc: print(f"WARNING: could not read base manifest: {exc}",flush=True)
    cars=[x for x in cars if x["glb_url"] not in already]
    # Avoid a single model family: reserve a broad spread of body styles and eras.
    car_terms=["sedan","suv","sports","supercar","coupe","hatchback","pickup","truck","van","taxi","police","racing","electric","luxury","limousine","convertible","wagon","compact","muscle","roadster","rally","off-road","patrol"]
    chosen=[];seen=set()
    for term in car_terms:
        for x in cars:
            if term in x["name"].lower() and x["slug"] not in seen:
                chosen.append(x);seen.add(x["slug"]);break
    for x in cars:
        if x["slug"] not in seen:
            chosen.append(x);seen.add(x["slug"])
        if len(chosen)>=50:break
    chosen=chosen[:50]
    buildings=[x for x in parse("buildings") if x["glb_url"] not in already]
    premium=[x for x in buildings if TOWER.search(x["name"]) and not TOWER_EXCLUDE.search(x["name"])]
    # Prioritize explicitly glass high-rises, then premium office/hotel/apartment towers.
    premium.sort(key=lambda x:(0 if re.search(r"glass|skyscraper|high.?rise",x["name"],re.I) else 1, -x["triangles"], x["name"]))
    bchosen=premium[:100]
    if len(bchosen)<100:
        extra=[x for x in buildings if x["slug"] not in {z["slug"] for z in bchosen} and not TOWER_EXCLUDE.search(x["name"]) and re.search(r"building|house|hotel|mall|hospital|office|apartment|factory|school|university|station",x["name"],re.I)]
        bchosen.extend(extra[:100-len(bchosen)])
    if len(chosen)<45:raise SystemExit(f"Insufficient quality vehicle models: {len(chosen)}")
    if len(bchosen)<80:raise SystemExit(f"Insufficient quality building models: {len(bchosen)}")
    for x in chosen:x["group"]="vehicles"
    for x in bchosen:x["group"]="glass_towers_and_premium_buildings"
    selected=chosen+bchosen
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        fs=[pool.submit(fetch_one,dict(x)) for x in selected]
        for i,f in enumerate(concurrent.futures.as_completed(fs),1):
            results.append(f.result())
            if i%20==0:print(f"Downloaded {sum(x.get('status') in ('downloaded','already_downloaded') for x in results)}/{i}",flush=True)
    results.sort(key=lambda x:(x["group"],x["name"]))
    OUT.mkdir(parents=True,exist_ok=True)
    report={"schema":"wise-city-vehicle-tower-intake-v1","source":"https://github.com/mintdotgg/free-3d-models","license":"CC0-1.0","target_vehicles":50,"selected_vehicles":len(chosen),"downloaded_vehicles":sum(x.get("group")=="vehicles" and x.get("status") in ("downloaded","already_downloaded") for x in results),"target_buildings":100,"selected_buildings":len(bchosen),"downloaded_buildings":sum(x.get("group")=="glass_towers_and_premium_buildings" and x.get("status") in ("downloaded","already_downloaded") for x in results),"models":results,"notes":["The building catalogue may not contain 100 true glass skyscrapers; the manifest distinguishes the selected premium buildings from explicit glass/high-rise names.","Downloaded GLBs are intake assets and are not yet placed into playable city scenes.","Check model scale, materials, interiors, collisions, LODs and Android performance before use."]}
    (OUT/"intake_manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k.startswith(("target_","selected_","downloaded_"))},indent=2))
    if report["downloaded_vehicles"]<45 or report["downloaded_buildings"]<80:raise SystemExit("Asset intake below minimum validated counts.")
if __name__=="__main__":main()
