import pandas as pd
from sklearn.neighbors import NearestNeighbors
from shapely import wkb

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util

class Main3:
    def __init__(self, schema, table, db) -> None:
        self.ParcelQueries =  Query(schema, table, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        
    def get_insert_query(self, aid, geom, streetname, fid):
        ins_qry = 'insert into \"WO7\".\"result12\" (\"ACL_ID\", \"geom\",\"steer_nam\" , \"final_cluster_id\")'
        ins_qry += " values (" + str(aid) + ",'"+ str(geom) +"','" +str(streetname)+ "'," + str(fid)+")"
        return ins_qry
        
    def run(self):
        lstQueries = []
        data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        self.db.execute_dcl(self.ParcelQueries.drr(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit=True)
        print("cc")
        df = pd.DataFrame(data)
        df['geometry'] = df['geom']
        df['geometry'] = df['geometry'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        df['X'] = df['geometry'].apply(lambda geom: geom.x)
        df['Y'] = df['geometry'].apply(lambda geom: geom.y)

        # Cluster points
        df1=df
        clustered_df = self.cluster_points(df,df1)
        # Generate insert queries for clustered points
        for row, cluster_id in clustered_df:
            lstQueries.append(self.get_insert_query(row['ACL_ID'].values[0],row['geom'].values[0], row['street_nam'].values[0],cluster_id))
        # Execute insert queries
        print("insertion completed----------------------------------------------------------------")
        print(len(lstQueries))
        self.db.execute_dcls(lstQueries)
        print("done")

    def cluster_points(self, df,df1):
        lstQueries = []
        street_groups = df.groupby('street_nam')
        clustered_points = set()  # To keep track of already clustered points
        cluster_id = 0
        final_result = []
        final_clustered=[]
        j=0
        sum=0
        for street_name, group in street_groups:
            # Check if the street has less than 90 points
            if(j<1):
                if len(group) < 90:
                    # street_names=[street_name]
                    # Find nearest streets with any number of points
                    nearest_streets, clustergrp = self.find_nearest_streets(df, group,street_name, street_groups, no_of_households_included = len(group))
                    # Take points from nearest streets to form the cluster, ensuring that points are closer to either the checking street or the already clustered street.
                    cluster_points = self.take_points_from_nearest(df, clustergrp, nearest_streets, clustered_points)
                    # if(len(cluster_points)<90):
                    #     for street_nam, group1 in street_groups:
                    #         if(street_nam==nearest_streets[0]):
                    #             group=group1
                    #             break
                    #     nearest_streets, clustergrp = self.find_nearest_streets(df, group,nearest_streets[0], street_groups, no_of_households_included = len(group))
                    #     nearest_streets = [x for x in nearest_streets if x not in street_names]
                    #     cluster_points = self.take_points_from_nearest(df, cluster_points, nearest_streets, clustered_points)
                    j=j+1
                else:
                    cluster_points = group.index.tolist()
                    j=j+1
                    # Check if there are points for clustering
                    # if not cluster_points:
                    #     continue
                    
                cluster_id=cluster_id+1
                for a in cluster_points:
                    if a not in final_clustered:
                        final_result.append([a,cluster_id])
                        final_clustered.append(a)
                # print(final_result,len(final_result))
                # exit(1)
                # Update clustered_points set
                # clustered_points.update(cluster_points)
        for acl_id, cluster_id in final_result:
            ln=[]
            row = df.loc[df['ACL_ID'] == acl_id]
            ln.append(row)
            ln.append(cluster_id)
            lstQueries.append(ln)
            # if not index.empty:
            #     # Update the 'clusterid' column in df with the cluster ID
            #     df.loc[index, 'clusterid'] = cluster_id
            
        return lstQueries


    def find_nearest_streets(self, df, street_group, street_name, street_groups, no_of_households_included, max_group_possible=90):
        streets=[street_name]
        total_houses = no_of_households_included
        clustergrp=[i[0] for i in street_group[['ACL_ID']].values]
            
        # Find nearest streets with any number of points
        street_coords = street_group[['X', 'Y']].values
        nbrs = NearestNeighbors(n_neighbors=len(street_group)+1).fit(df[['X', 'Y']].values)
        distances, indices = nbrs.kneighbors(street_coords)
        # print(indices)
        breakLoop = False
        for ix in indices:
            for idx in ix:
                if breakLoop:
                    break
                new_street_name = df.iloc[idx]['street_nam']
                if(new_street_name not in streets):
                    street_points = df[df['street_nam'] == new_street_name].index.tolist()
                    total_houses += len(street_points)
                    if total_houses < 90:
                        streets.append(new_street_name)
                    else:
                        breakLoop = True
      
        return streets[1:], clustergrp

    def take_points_from_nearest(self, df, street_group, nearest_streets, clustered_points):
        cluster_points = street_group
        for street in nearest_streets:
            street_points = df[df['street_nam'] == street]['ACL_ID'].tolist()
            for point in street_points:
                if point not in clustered_points:
                    cluster_points.append(point)

        return cluster_points
