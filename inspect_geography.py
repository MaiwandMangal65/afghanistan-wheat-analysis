r"""Check the downloaded boundary and NASA grids without changing input files.

Run with: .\venv\Scripts\python.exe .\inspect_geography.py
The JSON printed to the terminal makes the geographical report reproducible.
"""

import hashlib
import json
from itertools import product
from math import ceil, floor, isclose
from pathlib import Path

import geopandas as gpd
from pyproj import CRS, Geod
from shapely import Point, box, get_num_coordinates, union_all
from shapely.geometry import shape
from shapely.prepared import prep
from shapely.validation import explain_validity

from inspect_data import DATA_FILES, read_dataset


ROOT = Path(__file__).resolve().parent
BOUNDARY_FILE = ROOT / "data/boundaries/afghanistan.geojson"
METADATA_FILE = ROOT / "data/boundaries/afghanistan_source_metadata.json"

# NASA documents MERRA-2's native spacing and origin. Cell edges are halfway
# between neighbouring centres. These are derived footprints, not new source data.
LAT_STEP = 0.5
LON_STEP = 0.625
METADATA_URL = "https://www.geoboundaries.org/api/gb80/gbOpen/AFG/ADM0/"


def file_hash(path):
    """A matching SHA-256 fingerprint means the bytes have not changed."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cell_at(latitude, longitude):
    """Build an in-memory rectangle around one native grid centre."""
    return box(
        longitude - LON_STEP / 2,
        latitude - LAT_STEP / 2,
        longitude + LON_STEP / 2,
        latitude + LAT_STEP / 2,
    )


def area_km2(geometry):
    """Use an equal-area projection; square degrees are not physical areas."""
    projected = gpd.GeoSeries([geometry], crs="EPSG:4326").to_crs("EPSG:6933")
    return float(projected.area.iloc[0] / 1_000_000)


def required_grid_centres(country):
    """Find all native cells with a positive-area intersection with Afghanistan."""
    west, south, east, north = country.bounds
    # Search beyond the boundary by half a cell, including centres outside it.
    lat_start = floor((south - LAT_STEP / 2 + 90) / LAT_STEP)
    lat_end = ceil((north + LAT_STEP / 2 + 90) / LAT_STEP)
    lon_start = floor((west - LON_STEP / 2 + 180) / LON_STEP)
    lon_end = ceil((east + LON_STEP / 2 + 180) / LON_STEP)
    latitudes = [-90 + index * LAT_STEP for index in range(lat_start, lat_end + 1)]
    longitudes = [-180 + index * LON_STEP for index in range(lon_start, lon_end + 1)]

    required = set()
    for latitude, longitude in product(latitudes, longitudes):
        intersection = country.intersection(cell_at(latitude, longitude))
        # Only test whether area is positive here; physical areas use area_km2.
        if intersection.area > 0:
            required.add((latitude, longitude))
    return required


def main():
    # Fingerprint all source inputs before any inspection.
    input_paths = [ROOT / "data" / name for name in DATA_FILES]
    input_paths += [BOUNDARY_FILE, METADATA_FILE]
    before = {path: file_hash(path) for path in input_paths}

    source = json.loads(METADATA_FILE.read_text(encoding="utf-8-sig"))
    raw_geojson = json.loads(BOUNDARY_FILE.read_text(encoding="utf-8-sig"))
    boundary = gpd.read_file(BOUNDARY_FILE)
    if source["boundaryISO"] != "AFG" or source["boundaryType"] != "ADM0":
        raise ValueError("The source metadata does not identify Afghanistan ADM0.")
    if len(boundary) != 1 or raw_geojson["type"] != "FeatureCollection":
        raise ValueError("Expected one national boundary feature.")
    properties = raw_geojson["features"][0]["properties"]
    if any(properties.get(key) != value for key, value in {
        "shapeName": "Afghanistan", "shapeISO": "AFG",
        "shapeGroup": "AFG", "shapeType": "ADM0",
    }.items()):
        raise ValueError("The GeoJSON feature has unexpected country identifiers.")
    if boundary.crs is None or not CRS(boundary.crs).equals(
        CRS.from_epsg(4326), ignore_axis_order=True
    ):
        raise ValueError("Expected WGS84 geographic boundary coordinates.")

    country = boundary.geometry.iloc[0]
    if country is None or country.is_empty or not country.is_valid:
        raise ValueError("The national geometry is missing, empty, or invalid.")
    if country.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Expected a polygonal national boundary.")
    raw_geometry = shape(raw_geojson["features"][0]["geometry"])
    if not raw_geometry.equals_exact(country, 0):
        raise ValueError("The geometry reader changed the downloaded coordinates.")
    prepared_country = prep(country)
    country_area = area_km2(country)
    required = required_grid_centres(country)

    result = {
        "metadata_api": METADATA_URL,
        "boundary": {
            "source_metadata": source,
            "feature_count": len(boundary),
            "feature_properties": properties,
            "geojson_crs": raw_geojson.get("crs"),
            "geopandas_crs": str(boundary.crs),
            "geometry_type": country.geom_type,
            "is_empty": bool(country.is_empty),
            "is_valid": bool(country.is_valid),
            "validity_reason": explain_validity(country),
            "coordinate_count": int(get_num_coordinates(country)),
            "raw_geojson_coordinate_count": int(get_num_coordinates(raw_geometry)),
            "raw_and_loaded_geometries_equal": True,
            "source_reported_vertex_count": int(source["maxVertices"]),
            "source_vertex_count_matches_file": int(source["maxVertices"]) == int(get_num_coordinates(country)),
            "interior_ring_count": sum(
                len(polygon.interiors)
                for polygon in ([country] if country.geom_type == "Polygon" else country.geoms)
            ),
            "bounds_west_south_east_north": list(country.bounds),
            "equal_area_epsg6933_km2": country_area,
            "geodesic_wgs84_km2": abs(
                Geod(ellps="WGS84").geometry_area_perimeter(country)[0]
            ) / 1_000_000,
            "sha256": before[BOUNDARY_FILE],
        },
        "datasets": {},
        "regional_matches": {},
    }
    coordinate_sets = {}
    year_coordinate_sets = {}

    # Inspect each CSV independently. No measurement tables are joined.
    for region in ["eastern", "western"]:
        for variable in ["temperature", "rainfall"]:
            name = f"{region}_{variable}.csv"
            data, metadata = read_dataset(ROOT / "data" / name)
            if not metadata:
                raise ValueError(f"Missing NASA metadata: {name}")
            if data[["YEAR", "LAT", "LON"]].isna().any().any():
                raise ValueError(f"Missing year or coordinate: {name}")
            if not data.LAT.between(-90, 90).all() or not data.LON.between(-180, 180).all():
                raise ValueError(f"Coordinates outside geographic degree ranges: {name}")
            centres = set(data[["LAT", "LON"]].itertuples(index=False, name=None))
            keys = set(data[["YEAR", "LAT", "LON"]].itertuples(index=False, name=None))
            coordinate_sets[name] = centres
            year_coordinate_sets[name] = keys
            latitudes = sorted({lat for lat, lon in centres})
            longitudes = sorted({lon for lat, lon in centres})

            # Check both spacing and alignment to the documented native lattice.
            aligned = all(
                isclose((lat + 90) / LAT_STEP, round((lat + 90) / LAT_STEP))
                and isclose((lon + 180) / LON_STEP, round((lon + 180) / LON_STEP))
                for lat, lon in centres
            )
            regular_spacing = all(
                isclose(right - left, step)
                for values, step in [(latitudes, LAT_STEP), (longitudes, LON_STEP)]
                for left, right in zip(values, values[1:])
            )
            if not aligned or not regular_spacing:
                raise ValueError(f"Unexpected native grid alignment or spacing: {name}")

            inside = {
                (lat, lon) for lat, lon in centres
                if prepared_country.contains(Point(lon, lat))
            }
            on_border = {
                (lat, lon) for lat, lon in centres
                if prepared_country.covers(Point(lon, lat)) and (lat, lon) not in inside
            }
            footprint = union_all([cell_at(lat, lon) for lat, lon in centres])
            inconsistent_years = []
            for year, group in data.groupby("YEAR"):
                year_centres = set(group[["LAT", "LON"]].itertuples(index=False, name=None))
                if year_centres != centres:
                    inconsistent_years.append(int(year))

            result["datasets"][name] = {
                "rows": len(data),
                "years": [int(data.YEAR.min()), int(data.YEAR.max())],
                "distinct_years": int(data.YEAR.nunique()),
                "unique_points": len(centres),
                "inside": len(inside),
                "on_boundary": len(on_border),
                "outside": len(centres - inside - on_border),
                "cells_intersecting_country": len(centres & required),
                "outside_centre_cells_intersecting_country": len((centres & required) - inside - on_border),
                "repeated_year_coordinate_keys": len(data) - len(keys),
                "latitude_range": [latitudes[0], latitudes[-1]],
                "longitude_range": [longitudes[0], longitudes[-1]],
                "distinct_latitudes": len(latitudes),
                "distinct_longitudes": len(longitudes),
                "complete_rectangular_lattice": centres == set(product(latitudes, longitudes)),
                "native_lattice_aligned": aligned,
                "regular_spacing": regular_spacing,
                "same_coordinates_every_year": not inconsistent_years,
                "inconsistent_years": inconsistent_years,
                "footprint_bounds": list(footprint.bounds),
                "country_area_covered_percent": area_km2(country.intersection(footprint)) / country_area * 100,
            }

        temperature = f"{region}_temperature.csv"
        rainfall = f"{region}_rainfall.csv"
        result["regional_matches"][region] = {
            "coordinate_sets_equal": coordinate_sets[temperature] == coordinate_sets[rainfall],
            "temperature_only_points": len(coordinate_sets[temperature] - coordinate_sets[rainfall]),
            "rainfall_only_points": len(coordinate_sets[rainfall] - coordinate_sets[temperature]),
            "year_coordinate_sets_equal": year_coordinate_sets[temperature] == year_coordinate_sets[rainfall],
        }

    # A set union audits geographical coverage, without merging climate values.
    result["combined_by_variable"] = {}
    for variable in ["temperature", "rainfall"]:
        east = coordinate_sets[f"eastern_{variable}.csv"]
        west = coordinate_sets[f"western_{variable}.csv"]
        centres = east | west
        footprint = union_all([cell_at(lat, lon) for lat, lon in centres])
        inside = sum(prepared_country.contains(Point(lon, lat)) for lat, lon in centres)
        covered_points = sum(prepared_country.covers(Point(lon, lat)) for lat, lon in centres)
        uncovered = country.difference(footprint)
        result["combined_by_variable"][variable] = {
            "unique_points": len(centres),
            "inside": int(inside),
            "on_boundary": int(covered_points - inside),
            "outside": len(centres) - int(covered_points),
            "shared_east_west_points": len(east & west),
            "required_intersecting_native_cells": len(required),
            "missing_required_cells": [list(pair) for pair in sorted(required - centres)],
            "footprint_bounds": list(footprint.bounds),
            "footprint_covers_country": bool(footprint.covers(country)),
            "uncovered_geometry_empty": bool(uncovered.is_empty),
            "uncovered_area_km2": area_km2(uncovered),
            "country_area_covered_percent": area_km2(country.intersection(footprint)) / country_area * 100,
        }

    # Finally verify byte-for-byte preservation, including the downloaded sources.
    if any(file_hash(path) != before[path] for path in input_paths):
        raise RuntimeError("An input file changed during the geographical inspection.")
    result["csv_sha256"] = {name: before[ROOT / "data" / name] for name in DATA_FILES}
    result["source_metadata_sha256"] = before[METADATA_FILE]
    result["all_input_hashes_unchanged"] = True
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
