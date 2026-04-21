# gives the houses polygon within given coordinates
import pandas as pd
import geopandas as gpd
from shapely import geometry
import mercantile
from tqdm import tqdm
import os
import tempfile

# '''
# Author : accolite - Madupoju Sanjana
# description : generates the house polygons in specified location and converts it into geojson file.
# '''

# Geometry copied from https://geojson.io
# change the coordinates for required location hern16
            # [-82.5349786877798977, 28.5466325085940369],
            # [-82.5349786877798977, 28.5010146480187316],
            # [-82.4806325000909055, 28.5010146480187316],
            # [-82.4806325000909055, 28.5466325085940369],
            # [-82.5349786877798977, 28.5466325085940369]
            # hern 02
            # [-82.61898, 28.45975],
            # [-82.59474, 28.42992],
            # [-82.56207, 28.47139],
            # [-82.55470, 28.43069],
            # [-82.61898, 28.45975],
aoi_geom = {
    "coordinates": [
        [
            [-81.50525,28.18758],
            [-81.49454,28.18755],
            [-81.49531,28.17875],
            [-81.50528,28.17889],
            [-81.50525,28.18758]
        ]
    ],
    "type": "Polygon",
}
aoi_shape = geometry.shape(aoi_geom)
minx, miny, maxx, maxy = aoi_shape.bounds

# change the path to where the file has to be saved
output_fn = r"C:\Users\MadupojuSanjana\Documents\example_building_footprints.geojson"

quad_keys = set()
for tile in list(mercantile.tiles(minx, miny, maxx, maxy, zooms=9)):
    quad_keys.add(mercantile.quadkey(tile))
quad_keys = list(quad_keys)
print(f"The input area spans {len(quad_keys)} tiles: {quad_keys}")
# "https://minedbuildings.blob.core.windows.net/global-buildings/dataset-links.csv"
df = pd.read_csv(
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv", dtype=str
)

idx = 0
combined_gdf = gpd.GeoDataFrame()

# change the directory path
save_dir = r'C:\Users\MadupojuSanjana\Documents'

with tempfile.TemporaryDirectory(dir=save_dir) as tmpdir:
    print(f"Temporary directory created: {tmpdir}")

    tmp_fns = []
    for quad_key in tqdm(quad_keys):
        rows = df[df["QuadKey"] == quad_key]
        if rows.shape[0] == 1:
            url = rows.iloc[0]["Url"]

            df2 = pd.read_json(url, lines=True)
            df2["geometry"] = df2["geometry"].apply(geometry.shape)

            gdf = gpd.GeoDataFrame(df2, crs=4326)
            fn = os.path.join(tmpdir, f"{quad_key}.geojson")
            tmp_fns.append(fn)
            if not os.path.exists(fn):
                gdf.to_file(fn, driver="GeoJSON")
        elif rows.shape[0] > 1:
            raise ValueError(f"Multiple rows found for QuadKey: {quad_key}")
        else:
            print(f"Warning: QuadKey not found in dataset: {quad_key}")
            continue  # Skip missing QuadKeys

    for fn in tmp_fns:
        gdf = gpd.read_file(fn)  
        gdf = gdf[gdf.geometry.within(aoi_shape)] 
        gdf['id'] = range(idx, idx + len(gdf))  
        idx += len(gdf)
        combined_gdf = pd.concat([combined_gdf, gdf], ignore_index=True)

combined_gdf = combined_gdf.to_crs('EPSG:4326')
combined_gdf.to_file(output_fn, driver='GeoJSON')
print(f"Output saved to {output_fn}")