import pandas as pd
from shapely import wkb
from ortools.linear_solver import pywraplp
from sklearn.cluster import KMeans
from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util


class Run:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries = Query(schema, table, table1, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0

    def get_insert_query(self, aid, geom, streetname, fid):
        ins_qry = f"""insert into "WO7"."result12" (ACL_ID, geom, steer_name, final_cluster_id)
             values ({aid}, '{geom}', '{streetname}', {fid})"""
        return ins_qry

    def run(self):
        lstQueries = []
        data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit=True)
        print("cc")
        df = pd.DataFrame(data)
        df['geometry'] = df['geom']
        clustered_df = self.constrained_kmeans(df)
        for index, row in clustered_df.iterrows():
            lstQueries.append(self.get_insert_query(row['ACL_ID'], row['geometry'], row['street_nam'], row['final_cluster_id']))
        self.db.execute_dcls(lstQueries)
        print("done")

    def constrained_kmeans(self, df):
        n_clusters = len(df) // 90 + 1

        # Convert WKB strings to Point geometries
        df['geom'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        # Convert Point geometries to (x, y) tuples
        df['X'] = df['geom'].apply(lambda geom: geom.x)
        df['Y'] = df['geom'].apply(lambda geom: geom.y)

        # Fit KMeans to get initial centroids
        kmeans = KMeans(n_clusters=n_clusters, random_state=0)
        kmeans.fit(df[['X', 'Y']])

        # Create a solver
        solver = pywraplp.Solver.CreateSolver('SCIP')
        if not solver:
            raise Exception("Solver not created")

        # Constraints
        max_cluster_size = 90

        # Variables
        x = {}
        for i in range(len(df)):
            for j in range(n_clusters):
                x[i, j] = solver.BoolVar(f'x[{i},{j}]')

        # Objective function: minimize the sum of distances to centroids
        objective = solver.Objective()
        for i in range(len(df)):
            for j in range(n_clusters):
                distance = ((df.iloc[i]['X'] - kmeans.cluster_centers_[j][0]) ** 2 + 
                            (df.iloc[i]['Y'] - kmeans.cluster_centers_[j][1]) ** 2)
                objective.SetCoefficient(x[i, j], distance)
        objective.SetMinimization()

        # Each point must be assigned to exactly one cluster
        for i in range(len(df)):
            solver.Add(sum(x[i, j] for j in range(n_clusters)) == 1)

        # Each cluster must have at most max_cluster_size points
        for j in range(n_clusters):
            solver.Add(sum(x[i, j] for i in range(len(df))) <= max_cluster_size)

        # Solve the problem
        status = solver.Solve()
        if status != pywraplp.Solver.OPTIMAL:
            raise Exception("No optimal solution found")

        # Assign cluster ids
        for i in range(len(df)):
            for j in range(n_clusters):
                if x[i, j].solution_value() > 0.5:
                    df.at[i, 'final_cluster_id'] = j + 1  # Cluster ids start at 1

        return df
