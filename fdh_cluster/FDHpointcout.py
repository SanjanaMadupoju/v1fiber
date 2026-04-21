import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util


class Main3:
    def __init__(self, schema, table, db) -> None:
        self.ParcelQueries =  Query(schema, table, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        
    def get_insert_query(self, aid, geom, streetname, fid):
        ins_qry = 'insert into \"WO7\".\"FDHClusterPoints\" (\"ACL_ID\", \"geom\",\"steer_nam\" , \"final_cluster_id\")'
        ins_qry += " values (" + str(aid) + ",'"+ str(geom) +"','" +str(streetname)+ "'," + str(fid)+")"
        return ins_qry
        
    def run(self):
        lstQueries = []
        # self.db.execute_dcl(self.ParcelQueries.MultiToSingle(), is_commit=True)
        # self.db.execute_dcl(self.ParcelQueries.CopyTableDumb(), is_commit=True)
        data = self.db.execute_query(self.ParcelQueries.DumpTable())
        self.db.execute_dcl(self.ParcelQueries.CreateTable(), is_commit=True)
        print("cc")
        df = pd.DataFrame(data)
        # df['geometry'] = df['geom']
        # df['geometry'] = df['geometry'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        # df['X'] = df['geometry'].apply(lambda geom: geom.x)
        # df['Y'] = df['geometry'].apply(lambda geom: geom.y)
        df['geometry1'] = df['geom']
        df['geometry1'] = df['geometry1'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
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
        clustered_points = set()  # To keep track of already clustered points
        cluster_id = 0
        visited_ids=[]
        final_result = []
        final_clustered=[]
        j=0
        sum=0
        for lineid, group in df.iterrows():
            if(j<2):
                if lineid not in visited_ids:
                    visited_ids.append(lineid)
                    if group['point_count'] < 90 and group['point_count']!=0:
                        print(j,"-----------------------------")
                        no_of_households_included = group['point_count']
                        nearest_lines, total_houses, clustergrp = self.find_nearest_streets(df, group,group['lineid'], no_of_households_included ,visited_ids)
                        print(nearest_lines)
                        print(total_houses)
                        print(clustergrp)
                        exit(1)

    def find_nearest_streets(self, df, point_group, lineid, no_of_households_included, visited_ids, max_group_possible=90):
        def recursive_search(current_lineid, visited_lines, total_houses, visited_ids):
            if total_houses >= max_group_possible:
                return visited_lines, total_houses

            current_line = LineString(df[df['lineid'] == current_lineid]['geometry1'].values[0])
            intersecting_lines = set()

            for idx in spatial_index.intersection(current_line.bounds):
                new_line_id = df.iloc[idx]['lineid']
                if new_line_id not in visited_lines:
                    new_line = LineString(df[df['lineid'] == new_line_id]['geometry1'].values[0])
                    if current_line.intersects(new_line):
                        intersecting_lines.add(new_line_id)
                        
            for new_line_id in intersecting_lines:
                line_points = df[df['lineid'] == new_line_id]['point_count'].values
                new_total_houses = total_houses + len(line_points)
                if new_total_houses > max_group_possible:
                    return visited_lines, total_houses
                
                if new_line_id not in visited_ids:
                    visited_ids.append(new_line_id)
                    visited_lines.append(new_line_id)
                    visited_lines, total_houses = recursive_search(new_line_id, visited_lines, new_total_houses, visited_ids)
                    if total_houses >= max_group_possible:
                        break

            return visited_lines, total_houses

        initial_line = LineString(df[df['lineid'] == lineid]['geometry1'].values[0])
        clustergrp = list(map(int,point_group['acl_ids'].split(',')))
        # Create a spatial index
        spatial_index = index.Index()
        for idx, row in df.iterrows():
            spatial_index.insert(idx, LineString(row['geometry1']).bounds)
        visited_lines = [lineid]
        total_houses = no_of_households_included
        # Start recursive search from the initial line
        visited_lines, total_houses = recursive_search(lineid, visited_lines, total_houses, visited_ids)
        print(visited_lines)
        exit(1)
        return visited_lines[1:], total_houses, clustergrp


    def take_points_from_nearest(self, df, line_group, nearest_lines, clustered_points):
        print(line_group, nearest_lines, clustered_points)
        cluster_points = line_group
        for line in nearest_lines:
            line_points = df[df['lineid'] == line]['ACL_ID'].tolist()
            for point in line_points:
                if point not in clustered_points:
                    cluster_points.append(point)
                    
        return cluster_points
