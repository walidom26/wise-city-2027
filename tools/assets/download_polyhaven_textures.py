#!/usr/bin/env python3
"""Collect game-oriented CC0 Poly Haven PBR texture sets for WISE CITY RP.

Downloads 1K/2K image maps into an intake-only directory. No unreviewed map is
silently wired into production scenes. Every downloaded file is checksum checked.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time, urllib.request
from pathlib import Path
from typing import Any

API = "https://api.polyhaven.com"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "textures" / "external" / "polyhaven"
UA = "WISE-CITY-RP-Asset-Intake/1.0 (Godot 4 project)"
TERMS = {
    "interior": 13, "indoor": 12, "bathroom": 12, "kitchen": 12, "bedroom": 11, "living room": 11, "office": 11, "wallpaper": 11, "plaster": 11, "ceiling": 10, "floor": 10, "carpet": 11, "parquet": 12, "wood floor": 12, "tile": 11, "tiles": 11, "marble": 10, "granite": 9, "concrete": 9, "asphalt": 5, "road": 5, "sidewalk": 5, "pavement": 5,
    "brick": 10, "plaster": 10, "wall": 8, "floor": 8, "tile": 9, "tiles": 9,
    "stone": 8, "granite": 8, "marble": 8, "gravel": 9, "curb": 10,
    "metal": 8, "steel": 9, "aluminium": 7, "aluminum": 7, "rust": 8,
    "paint": 7, "painted": 7, "glass": 7, "window": 8, "wood": 7,
    "timber": 7, "parquet": 9, "carpet": 8, "fabric": 7, "leather": 7,
    "roof": 8, "roofing": 9, "ceiling": 8, "asphalt": 12, "dirt": 6,
    "soil": 6, "grass": 5, "sand": 5, "grunge": 6, "industrial": 8,
    "warehouse": 8, "urban": 8, "building": 8, "office": 7, "kitchen": 7,
    "bathroom": 7, "concrete": 10, "paving": 10, "paver": 10,
}

def get_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))

def score(asset_id: str, meta: dict[str, Any]) -> int:
    hay = " ".join([asset_id, str(meta.get("name", "")), str(meta.get("description", "")),
                    str(meta.get("category", "")), " ".join(meta.get("tags", []) or [])]).lower()
    value = sum(weight for word, weight in TERMS.items() if word in hay)
    value += min(4, int((meta.get("download_count") or 0) / 150000))
    return value

def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("._") or "map"

def collect_maps(data: Any) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    def walk(value: Any, path: tuple[str, ...] = ()):
        if isinstance(value, dict):
            url = value.get("url")
            if isinstance(url, str) and url.startswith("https://"):
                low = url.split("?", 1)[0].lower()
                if low.endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff", ".exr")):
                    parts = [p for p in path if p]
                    found[url] = {"url": url, "md5": value.get("md5"),
                                  "name": "_".join(parts[-3:]) or url.rsplit("/",1)[-1]}
            for key, child in value.items():
                if isinstance(child, (dict, list)):
                    walk(child, path + (str(key),))
        elif isinstance(value, list):
            for i, child in enumerate(value):
                walk(child, path + (str(i),))
    walk(data)
    # Prefer 2K, otherwise 1K. Never pull 4K/8K maps into the mobile intake.
    maps = list(found.values())
    preferred = [x for x in maps if "/2k/" in x["url"].lower() or "_2k." in x["url"].lower()]
    if not preferred:
        preferred = [x for x in maps if "/1k/" in x["url"].lower() or "_1k." in x["url"].lower()]
    return preferred

def download(item: dict[str, Any], folder: Path) -> dict[str, Any]:
    url = item["url"]
    filename = safe(item.get("name") or url.rsplit("/", 1)[-1].split("?", 1)[0])
    ext = Path(url.split("?",1)[0]).suffix.lower()
    if ext and not filename.lower().endswith(ext):
        filename += ext
    dest = folder / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or dest.stat().st_size == 0:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        digest = hashlib.md5()
        with urllib.request.urlopen(req, timeout=90) as response, dest.open("wb") as stream:
            while True:
                chunk = response.read(1024*1024)
                if not chunk: break
                stream.write(chunk); digest.update(chunk)
        expected = item.get("md5")
        if expected and digest.hexdigest().lower() != str(expected).lower():
            dest.unlink(missing_ok=True)
            raise RuntimeError(f"MD5 mismatch: {dest}")
    return {"file": str(dest.relative_to(ROOT)).replace("\\","/"), "bytes": dest.stat().st_size,
            "md5": item.get("md5"), "url": url}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--min-score", type=int, default=5)
    args = ap.parse_args()
    if not 1 <= args.limit <= 500: ap.error("--limit must be 1..500")
    catalog = get_json(f"{API}/assets?type=textures")
    ranked = [(score(k,v), int(v.get("download_count") or 0), k, v)
              for k,v in catalog.items() if isinstance(v,dict) and int(v.get("type",1)) == 1]
    ranked = [x for x in ranked if x[0] >= args.min_score]
    ranked.sort(reverse=True, key=lambda x:(x[0],x[1],x[2]))
    chosen = ranked[:args.limit]
    manifest = {"schema":"wise-city-polyhaven-pbr-intake-v1","source":"Poly Haven public API",
                "license":"CC0","resolution_preference":"2K then 1K fallback",
                "intake_only":True,"texture_sets":[]}
    print(f"Relevant CC0 PBR texture sets: {len(ranked)}; selected: {len(chosen)}", flush=True)
    for i,(rank,_downloads,asset_id,meta) in enumerate(chosen,1):
        rec={"id":asset_id,"name":meta.get("name",asset_id),"category":meta.get("category",""),
             "tags":meta.get("tags",[]),"score":rank,"license":"CC0",
             "source_url":f"https://polyhaven.com/a/{asset_id}","files":[],"status":"pending"}
        try:
            files=get_json(f"{API}/files/{asset_id}")
            maps=collect_maps(files)
            folder=OUT/asset_id
            for item in maps:
                rec["files"].append(download(item,folder))
            rec["status"]="downloaded" if rec["files"] else "no_1k_or_2k_maps"
        except Exception as exc:
            rec["status"]="download_error"; rec["error"]=str(exc)
            print(f"WARNING {asset_id}: {exc}",file=sys.stderr,flush=True)
        manifest["texture_sets"].append(rec)
        print(f"[{i}/{len(chosen)}] {asset_id}: {len(rec['files'])} maps ({rec['status']})",flush=True)
        time.sleep(0.15)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"intake_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    downloaded=sum(len(x["files"]) for x in manifest["texture_sets"])
    print(f"Downloaded texture map files: {downloaded}",flush=True)
    if downloaded < 400:
        raise SystemExit(f"Only {downloaded} PBR image maps downloaded; minimum 400.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
