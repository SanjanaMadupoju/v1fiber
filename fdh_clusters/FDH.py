import pandas as pd
import numpy as np
from shapely import wkb
from ortools.linear_solver import pywraplp
from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.dbo.SQLQuery import SQLQuery as Pq
from com.accolite.v1fiber.utils.db_util import db_util
import geopandas as gpd
from sklearn.cluster import DBSCAN, KMeans
from scipy.spatial import cKDTree
from sklearn.neighbors import NearestNeighbors
from sklearn.neighbors import KDTree

class Run:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries = Query(schema, table, table1, db)
        self.Pq = Pq(schema)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        self.max_cluster_size = 90
        self.eps = 1000
        self.min_samples = 2
        self.current_label = 0

    def cluster_points(self, point_data):
        # Convert to GeoDataFrame
        gdf = self.convert_to_geodataframe(point_data)
        print("in 2...")
        # Extract coordinates for clustering
        coords = np.vstack((gdf.geometry.x, gdf.geometry.y)).T
        print("in 3...")
        # Perform DBSCAN clustering
        dbscan = DBSCAN(eps=self.eps, min_samples=self.min_samples)
        gdf['cluster'] = dbscan.fit_predict(coords)
        print("in 4...")
        # Remove noise points
        gdf = gdf[gdf['cluster'] != -1]
        gdf['finalcluster']=-1
        # Check for the first DBSCAN cluster
        unique_clusters = gdf['cluster'].unique()
        for cluster_id in unique_clusters:
            self.current_label += 1
            cluster_points = gdf[gdf['cluster'] == cluster_id]
            sub_clusters = self.constrained_kmeans(cluster_points)
            gdf.loc[cluster_points.index, 'finalcluster'] = sub_clusters

        return gdf

    def convert_to_geodataframe(self, data):
        df = pd.DataFrame(data)
        df['geometry'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        print("in 1...")
        return gpd.GeoDataFrame(df, geometry='geometry')

    def constrained_kmeans(self, gdf):
        print("in 6...")
        coords = np.vstack((gdf.geometry.x, gdf.geometry.y)).T
        
        # Use KDTree for efficient nearest neighbor queries
        tree = KDTree(coords)

        # Find the right bottom corner point
        start_index = np.argmax(coords[:, 0] - coords[:, 1])
        
        refined_labels = np.zeros(len(coords), dtype=int)
        unassigned_mask = np.ones(len(coords), dtype=bool)

        while np.sum(unassigned_mask) > 0:
            if np.sum(unassigned_mask) <= self.max_cluster_size:
                # Assign all remaining points to the last cluster
                refined_labels[unassigned_mask] = self.current_label
                break

            # Find the nearest unassigned point to the start point
            distances, indices = tree.query(coords[start_index].reshape(1, -1), k=len(coords))
            center_index = next(idx for idx in indices[0] if unassigned_mask[idx])

            # Grow cluster around the center point
            cluster_indices = []
            for idx in indices[0]:
                if unassigned_mask[idx]:
                    cluster_indices.append(idx)
                    if len(cluster_indices) == self.max_cluster_size:
                        break

            # Assign the cluster
            refined_labels[cluster_indices] = self.current_label
            unassigned_mask[cluster_indices] = False
            self.current_label += 1

            # Update start_index to be the farthest point in the cluster from the center
            if np.sum(unassigned_mask) > 0:
                cluster_coords = coords[cluster_indices]
                farthest_point_index = np.argmax(np.sum((cluster_coords - coords[center_index])**2, axis=1))
                start_index = cluster_indices[farthest_point_index]

        return refined_labels
        
    def run(self):
        point_data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit=True)
        # Perform clustering
        clustered_data = self.cluster_points(point_data)
        print("in 7...")
        # Insert results into database
        insert_queries = []
        for _, row in clustered_data.iterrows():
            print("ins")
            insert_query = self.get_insert_query(
                row['ACL_ID'],
                row['geom'],
                row['finalcluster']
            )
            insert_queries.append(insert_query)

        # Execute insert queries
        self.db.execute_dcls(insert_queries)
        print("Clustering completed and results inserted into database.")

    def get_insert_query(self, aid, geom, fid):
        ins_qry = f"""INSERT INTO "WO7"."result12" (ACL_ID, geom, final_cluster_id)
            VALUES ({aid}, '{geom}', {fid})"""
        return ins_qry