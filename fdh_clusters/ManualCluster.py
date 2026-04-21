import pandas as pd
from shapely import wkb
from shapely.geometry import Point

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util


class Run:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries = Query(schema, table, table1, db)
        self.db = db_util()
        
    def get_insert_query(self, aid, geom, streetname, fid):
        ins_qry = f"""insert into "WO7"."result12" (ACL_ID, geom, steer_name, final_cluster_id)
                      values ({aid}, '{geom}', '{streetname}', {fid})"""
        return ins_qry
        
    def run(self):
        lstQueries = []
        data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit=True)
        
        df = pd.DataFrame(data)
        df['geometry'] = df['geom']
        
        clustered_df = self.manual_cluster(df)
  
        for index, row in clustered_df.iterrows():
            lstQueries.append(self.get_insert_query(row['ACL_ID'], row['geometry'], row['street_nam'], row['final_cluster_id']))
        self.db.execute_dcls(lstQueries)
        print("done")

    def manual_cluster(self, df):
        # Convert WKB strings to Point geometries
        df['geom'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        # Convert Point geometries to (x, y) tuples
        df['X'] = df['geom'].apply(lambda geom: geom.x)
        df['Y'] = df['geom'].apply(lambda geom: geom.y)

        cluster_id = 1
        df['final_cluster_id'] = 0

        def euclidean_distance(p1, p2):
            return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5

        while df[df['final_cluster_id'] == 0].shape[0] > 0:
            unclustered_df = df[df['final_cluster_id'] == 0]
            current_index = unclustered_df.index[0]
            cluster_points = [current_index]

            while len(cluster_points) < 90 and len(unclustered_df) > 0:
                current_point = df.loc[current_index, ['X', 'Y']].values
                distances = unclustered_df.apply(lambda row: euclidean_distance(current_point, [row['X'], row['Y']]), axis=1)
                sorted_indices = distances.nsmallest(91).index  # Get the 91 closest points
                cluster_points.extend(sorted_indices[1:91].tolist())  # Add next 90 points to the cluster
                cluster_points = list(set(cluster_points))  # Remove duplicates
                unclustered_df = unclustered_df.drop(sorted_indices[1:91])

            for idx in cluster_points[:90]:  # Ensure only 90 points are added to the cluster
                df.at[idx, 'final_cluster_id'] = cluster_id
            
            print(cluster_id, " completed")
            cluster_id += 1

        return df
