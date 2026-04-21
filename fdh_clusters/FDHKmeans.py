import pandas as pd
from shapely import wkb
from sklearn.cluster import KMeans
from sklearn.neighbors import NearestNeighbors

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util


class Run:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries =  Query(schema, table, table1, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        
    def get_insert_query(self, aid, geom,streetname,fid):
        ins_qry = f"""insert into "WO7"."result12" (ACL_ID, geom, steer_name, final_cluster_id)
             values ({aid}, '{geom}', '{streetname}', {fid})"""
        return ins_qry
        
    def run(self):
        lstQueries=[]
        data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(),is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(),is_commit=True)
        print("cc")
        df = pd.DataFrame(data)
        df['geometry'] = df['geom']
        # for a in df.iterrows():
        #     print(a)
        clustered_df = self.knn_cluster(df)
        # print(clustered_df['geometry'])
        # exit(1)
        for index,row in clustered_df.iterrows():
            lstQueries.append(self.get_insert_query(row['ACL_ID'], row['geometry'], row['street_nam'], row['final_cluster_id']))
        self.db.execute_dcls(lstQueries)
        print("done")

    def knn_cluster(self,df):
        n_clusters = len(df) // 90 + 1
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=0)
        dfs = []
        cluster_counter = 1

        # Convert WKB strings to Point geometries
        df['geom'] = df['geom'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        # Convert Point geometries to (x, y) tuples
        df['X'] = df['geom'].apply(lambda geom: geom.x)
        df['Y'] = df['geom'].apply(lambda geom: geom.y)
        
        # Fit KMeans to get centroids
        kmeans.fit(df[['X', 'Y']])
        # Find nearest neighbors for each centroid
        neigh = NearestNeighbors(n_neighbors=90)
        neigh.fit(kmeans.cluster_centers_)

        for i in range(len(df)):
            # Assign cluster id to each point based on the index of the cluster
            cluster_id = cluster_counter + (i // 90)
            df.at[i, 'final_cluster_id'] = cluster_id

        return df
    
#     def calculate_distance(point1, point2):
#         return np.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
#     n_samples = len(df)
#     cluster_id = 0
#     assigned_clusters = -np.ones(n_samples, dtype=int)
    
#     for i in range(n_samples):
#         if assigned_clusters[i] == -1:  # Unassigned point
#             cluster_id += 1
#             distances = [calculate_distance(coords[i], coords[j]) for j in range(n_samples)]
#             nearest_indices = np.argsort(distances)[:90]  # Get the indices of the 90 nearest points
#             for index in nearest_indices:
#                 if assigned_clusters[index] == -1:
#                     assigned_clusters[index] = cluster_id
    
#     df['final_cluster_id'] = assigned_clusters
#     return df

# # Example usage with a sample DataFrame
# data = [
#     {'ACL_ID': 1, 'geom': '0101000020E6100000CDCCCCCCCCCC28406666666666A64640', 'street_nam': 'Street1'},
#     {'ACL_ID': 2, 'geom': '0101000020E610000033333333333327406666666666664640', 'street_nam': 'Street2'},
#     {'ACL_ID': 3, 'geom': '0101000020E6100000CDCCCCCCCCCC26406666666666E64640', 'street_nam': 'Street3'},
#     # Add more mock data as needed
# ]

# df = pd.DataFrame(data)
# clustered_df = knn_cluster(df)
# print(clustered_df)
