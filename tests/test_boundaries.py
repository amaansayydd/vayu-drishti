"""Offline tests for the OSM boundary builder (no network): tiny hand-made OSM relations."""

import json

import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from vayu.alert.aggregate import unit_masks_3d, unit_probabilities, unit_stat
from vayu.boundaries import official_name, relation_geometry, validate

OFFICIAL = ["Nanded", "Mahur", "Umari", "Degloor", "Naigaon", "Himayatnagar"]


def _osm(rel_id, outer_ways, inner_ways=(), tags=None):
    """OSM-API-style JSON: ways given as coordinate lists; outer rings may be split across ways."""
    elements, nid, wid, members = [], 1, 100, []
    for role, ways in (("outer", outer_ways), ("inner", inner_ways)):
        for coords in ways:
            ids = []
            for lon, lat in coords:
                elements.append({"type": "node", "id": nid, "lon": lon, "lat": lat})
                ids.append(nid)
                nid += 1
            elements.append({"type": "way", "id": wid, "nodes": ids})
            members.append({"type": "way", "ref": wid, "role": role})
            wid += 1
    elements.append({"type": "relation", "id": rel_id, "tags": tags or {}, "members": members})
    return {"elements": elements}


def test_official_name_aliases():
    assert official_name("Mahoor", OFFICIAL) == "Mahur"
    assert official_name("Umri", OFFICIAL) == "Umari"
    assert official_name("Deglur", OFFICIAL) == "Degloor"
    assert official_name("Naigaon (Khairgaon)", OFFICIAL) == "Naigaon"
    assert official_name("Himayat Nagar", OFFICIAL) == "Himayatnagar"
    assert official_name("Nowhere", OFFICIAL) is None


def test_relation_geometry_joins_split_ways_and_cuts_holes():
    # Unit square split into two open ways (shared end nodes duplicated, as coordinates match), with a hole.
    outer = [[(0, 0), (1, 0), (1, 1)], [(1, 1), (0, 1), (0, 0)]]
    inner = [[(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6), (0.4, 0.4)]]
    tags, geom = relation_geometry(_osm(7, outer, inner, {"name": "X"}), 7)
    assert tags["name"] == "X"
    assert geom.area == pytest.approx(1.0 - 0.04)


def test_relation_geometry_rejects_open_ring():
    with pytest.raises(ValueError):
        relation_geometry(_osm(8, [[(0, 0), (1, 0), (1, 1)]]), 8)


def _tiles(names):
    rows = [{"name": n, "name_osm": n, "name_mr": "म", "admin_level": "6"} for n in names]
    geoms = [box(77 + 0.1 * i, 19, 77.1 + 0.1 * i, 19.1) for i in range(len(names))]
    t = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")
    d = gpd.GeoDataFrame([{"name": "D"}], geometry=[box(77, 19, 77 + 0.1 * len(names), 19.1)], crs="EPSG:4326")
    return t, d


def test_validate_passes_and_catches_problems():
    names = ["Nanded", "Mahur", "Umari"]
    t, d = _tiles(names)
    rep = validate(t, d, names)
    assert rep["coverage_pct"] == pytest.approx(100.0, abs=0.1) and rep["problems"] == []
    with pytest.raises(ValueError, match="missing_official"):
        validate(t.iloc[:2], d, names)


def test_unit_masks_3d_gives_small_units_a_cell():
    lon = np.arange(77.0, 77.5, 0.125)
    lat = np.arange(19.0, 19.5, 0.125)
    big = box(77.0, 19.0, 77.5, 19.5)
    tiny = box(77.2, 19.2, 77.21, 19.21)   # far smaller than a grid cell: no cell centre inside
    gdf = gpd.GeoDataFrame({"name": ["big", "tiny"]}, geometry=[big.difference(tiny), tiny], crs="EPSG:4326")
    m = unit_masks_3d(gdf, lon, lat)
    assert m.shape == (2, lat.size, lon.size) and m[1].sum() == 1 and m[0].sum() >= 9
    flags = np.zeros((4, lat.size, lon.size), bool)
    flags[:2][:, m[1]] = True
    assert unit_probabilities(flags, m, 2).tolist() == [0.5, 0.5]
    assert unit_stat(np.where(m[1], 9.0, 1.0), m, 2, "max").tolist() == [9.0, 9.0]
