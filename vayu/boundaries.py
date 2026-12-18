"""Nanded taluka boundaries from OpenStreetMap -> GeoPackage, with validation.

    uv run vayu boundaries            # fetch (cached), build, validate, write the GeoPackage

Source: OpenStreetMap relations (district = admin_level 5, talukas = admin_level 6), fetched from the
main OSM API (`/relation/<id>/full`, a handful of light requests; the public Overpass servers were
overloaded when this was written). Raw responses are cached under data/boundaries/osm_cache/.

Licence: © OpenStreetMap contributors, ODbL 1.0. Show the attribution wherever the map is displayed;
any cleaned boundary file we publish must also be released under ODbL.

Output layers in the GeoPackage (EPSG:4326):
- talukas:  osm_id, name (official spelling), name_osm, name_mr, wikidata, area_km2, geometry
- district: the Nanded district polygon, for checks and map outlines
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import linemerge, polygonize, unary_union

OSM_API = "https://api.openstreetmap.org/api/0.6"
USER_AGENT = "vayu-drishti-prototype/0.1"
ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0"

# Spelling differences between OSM and the official list (normalised keys -> official name).
ALIASES = {
    "mahoor": "Mahur",
    "umri": "Umari",
    "deglur": "Degloor",
    "naigaonkhairgaon": "Naigaon",
    "naigaon": "Naigaon",
    "himayatnagar": "Himayatnagar",
    "kandhar": "Kandhar",
}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


def official_name(osm_name: str, official: list[str]) -> str | None:
    key = _norm(osm_name)
    by_norm = {_norm(o): o for o in official}
    if key in by_norm:
        return by_norm[key]
    if key in ALIASES and ALIASES[key] in official:
        return ALIASES[key]
    key = _norm(re.sub(r"\(.*?\)", "", osm_name))
    return by_norm.get(key) or (ALIASES.get(key) if ALIASES.get(key) in official else None)


# ---------- fetching ----------
def fetch_full(rel_id: int, cache_dir: Path, retries: int = 4) -> dict[str, Any]:
    """Relation with all member ways and nodes, from the OSM API (cached on disk)."""
    cache = cache_dir / f"relation_{rel_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    url = f"{OSM_API}/relation/{rel_id}/full.json"
    delay = 2.0
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(data))
            time.sleep(1.0)  # be gentle with the OSM API
            return data
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


# ---------- geometry ----------
def relation_geometry(data: dict[str, Any], rel_id: int) -> tuple[dict[str, str], Polygon | MultiPolygon]:
    """Assemble a boundary relation's outer/inner ways into a (multi)polygon."""
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in data["elements"] if e["type"] == "node"}
    ways = {e["id"]: e["nodes"] for e in data["elements"] if e["type"] == "way"}
    rel = next(e for e in data["elements"] if e["type"] == "relation" and e["id"] == rel_id)

    def lines(role: str) -> list[LineString]:
        out = []
        for m in rel["members"]:
            if m["type"] == "way" and m.get("role", "") == role and m["ref"] in ways:
                coords = [nodes[n] for n in ways[m["ref"]] if n in nodes]
                if len(coords) >= 2:
                    out.append(LineString(coords))
        return out

    outer = unary_union(list(polygonize(linemerge(lines("outer")))))
    inner_lines = lines("inner")
    if inner_lines:
        outer = outer.difference(unary_union(list(polygonize(linemerge(inner_lines)))))
    if outer.is_empty:
        raise ValueError(f"relation {rel_id}: outer ways did not close into a polygon")
    return rel["tags"], outer.buffer(0)


# ---------- build + validate ----------
def build(cfg: dict[str, Any], cache_dir: Path):
    import geopandas as gpd

    b = cfg["boundaries"]["osm"]
    dtags, dgeom = relation_geometry(fetch_full(b["district_relation"], cache_dir), b["district_relation"])
    district = gpd.GeoDataFrame(
        [{"osm_id": b["district_relation"], "name": dtags.get("name"), "name_mr": dtags.get("name:mr"),
          "wikidata": dtags.get("wikidata"), "source": ATTRIBUTION}],
        geometry=[dgeom], crs="EPSG:4326",
    )
    rows, geoms = [], []
    for rid in b["taluka_relations"]:
        tags, geom = relation_geometry(fetch_full(rid, cache_dir), rid)
        rows.append({
            "osm_id": rid,
            "name": official_name(tags.get("name", ""), b["official_talukas"]),
            "name_osm": tags.get("name"),
            "name_mr": tags.get("name:mr"),
            "wikidata": tags.get("wikidata"),
            "admin_level": tags.get("admin_level"),
            "source": ATTRIBUTION,
        })
        geoms.append(geom)
    talukas = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")
    utm = talukas.to_crs(32643)  # UTM 43N covers Nanded; areas in km²
    talukas["area_km2"] = (utm.area / 1e6).round(1)
    return talukas.sort_values("name").reset_index(drop=True), district


def validate(talukas, district, official: list[str]) -> dict[str, Any]:
    """Checks that the 16 talukas match the official list and tile the district. Raises on failure."""
    t = talukas.to_crs(32643)
    d = district.to_crs(32643).geometry.iloc[0]
    union = unary_union(list(t.geometry))
    overlap = sum(a.intersection(b).area for i, a in enumerate(t.geometry) for b in list(t.geometry)[i + 1:])
    report = {
        "n_talukas": len(talukas),
        "unmatched_osm_names": talukas.loc[talukas["name"].isna(), "name_osm"].tolist(),
        "missing_official": sorted(set(official) - set(talukas["name"].dropna())),
        "duplicates": talukas["name"].dropna()[talukas["name"].dropna().duplicated()].tolist(),
        "missing_marathi": talukas.loc[talukas["name_mr"].isna(), "name"].tolist(),
        "not_admin_level_6": talukas.loc[talukas["admin_level"] != "6", "name_osm"].tolist(),
        "district_km2": round(d.area / 1e6, 1),
        "talukas_km2": round(union.area / 1e6, 1),
        "coverage_pct": round(100 * union.intersection(d).area / d.area, 2),
        "outside_district_pct": round(100 * union.difference(d).area / union.area, 2),
        "overlap_pct": round(100 * overlap / d.area, 3),
        "all_valid": bool(t.geometry.is_valid.all()),
    }
    problems = [
        k for k, bad in [
            ("n_talukas", report["n_talukas"] != len(official)),
            ("unmatched_osm_names", report["unmatched_osm_names"]),
            ("missing_official", report["missing_official"]),
            ("duplicates", report["duplicates"]),
            ("not_admin_level_6", report["not_admin_level_6"]),
            ("coverage_pct", report["coverage_pct"] < 99.0),
            ("outside_district_pct", report["outside_district_pct"] > 1.0),
            ("overlap_pct", report["overlap_pct"] > 0.5),
            ("all_valid", not report["all_valid"]),
        ] if bad
    ]
    report["problems"] = problems
    if problems:
        raise ValueError(f"Boundary validation failed: {problems}\n{json.dumps(report, ensure_ascii=False, indent=2)}")
    return report


def write(talukas, district, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    talukas.to_file(path, layer="talukas", driver="GPKG")
    district.to_file(path, layer="district", driver="GPKG")


def load(path: Path):
    import geopandas as gpd

    return gpd.read_file(path, layer="talukas")
