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
        self.cluster_counter = 0
        self.total_clusters = 0
        self.max_cluster_size = 90
        self.eps = 300
        self.min_samples = 5
        self.current_label = 0

    def cluster_points(self, df):
        # Convert to GeoDataFrame
        # gdf = self.convert_to_geodataframe(point_data)
        print("in 2...")
        df = pd.DataFrame(df)
        df['geometry'] = df['geom']
    
        # Convert WKB hex strings to Shapely geometries
        df['geom'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)) if isinstance(x, str) else x)

        # Function to extract the first point from a MultiPoint
        def extract_first_point(geom):
            if geom.geom_type == 'MultiPoint' and len(geom.geoms) > 0:
                return geom.geoms[0]  # Return the first point in the MultiPoint
            elif geom.geom_type == 'Point':
                return geom  # If it's already a Point, return as-is
            else:
                return None  # Handle other cases if needed

        # Apply the function to extract the first point (if it's a MultiPoint)
        df['geom'] = df['geom'].apply(extract_first_point)

        # Extract X and Y coordinates
        df['X'] = df['geom'].apply(lambda geom: geom.x if geom else None)
        df['Y'] = df['geom'].apply(lambda geom: geom.y if geom else None)
        
        print("in 3...")
        # Perform DBSCAN clustering
        dbscan = DBSCAN(eps=self.eps, min_samples=self.min_samples)
        df['cluster'] = dbscan.fit_predict(df[['X', 'Y']])
        # Remove noise points
        df = df[df['cluster'] != -1]
        # Check for the first DBSCAN cluster
        unique_clusters = df['cluster'].unique()
        lstQueries = []
        for cluster_id in unique_clusters:
            print(cluster_id)
            self.current_label += 1
            cluster_points = df[df['cluster'] == cluster_id]
            sub_clusters = self.constrained_kmeans(cluster_points)
            for index, row in sub_clusters.iterrows():
                lstQueries.append(self.get_insert_query(row['id'], row['geometry'], row['finalcluster']))
        self.db.execute_dcls(lstQueries)

    def convert_to_geodataframe(self, data):
        df = pd.DataFrame(data)
        df['geometry'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        print("in 1...")
        return gpd.GeoDataFrame(df, geometry='geometry')

    def constrained_kmeans(self, df, max_cluster_size=90):
        print("in constrained kmeans")
        df = df.copy()
        a=0
        n_points = len(df)
        n_clusters = n_points // max_cluster_size + 1

        # Initialize centroids using regular K-Means
        kmeans = KMeans(n_clusters=n_clusters, random_state=0)
        kmeans.fit(df[['X', 'Y']])
        centroids = kmeans.cluster_centers_

        # Create solver
        solver = pywraplp.Solver.CreateSolver('SCIP')
        if not solver:
            raise Exception("Solver not created")

        # Variables
        x = {}
        for i in range(n_points):
            for j in range(n_clusters):
                x[i, j] = solver.BoolVar(f'x[{i},{j}]')

        # Objective: minimize total distance
        objective = solver.Objective()
        for i in range(n_points):
            for j in range(n_clusters):
                dist = np.sum((df.iloc[i][['X', 'Y']] - centroids[j])**2)
                objective.SetCoefficient(x[i, j], dist)
        objective.SetMinimization()

        # Constraint: each point assigned to exactly one cluster
        for i in range(n_points):
            solver.Add(solver.Sum(x[i, j] for j in range(n_clusters)) == 1)

        # Constraint: cluster size limit
        for j in range(n_clusters):
            solver.Add(solver.Sum(x[i, j] for i in range(n_points)) <= max_cluster_size)

        # Solve
        status = solver.Solve()
        if status != pywraplp.Solver.OPTIMAL:
            raise Exception("No optimal solution found")

        # Assign cluster IDs
        cluster_assignments = np.zeros(n_points, dtype=int)
        for i in range(n_points):
            for j in range(n_clusters):
                if x[i, j].solution_value() > 0.5:
                    cluster_assignments[i] = j  
        a = cluster_assignments + 1   
        df.loc[:, 'finalcluster'] = a + self.cluster_counter
        self.cluster_counter += max(a)
   
        return df
        
    def run(self):
        point_data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit=True)
        # Perform clustering
        self.cluster_points(point_data)
        print("Clustering completed and results inserted into database.")

    def get_insert_query(self, aid, geom, fid):
        ins_qry = f"""INSERT INTO "WO7"."result12" (ACL_ID, geom, final_cluster_id)
            VALUES ({aid}, '{geom}', {fid})"""
        return ins_qry