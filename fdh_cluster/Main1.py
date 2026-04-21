import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util

class Main3:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries =  Query(schema, table, table1, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        
    def get_insert_query(self, aid, geom, streetname, fid):
        ins_qry = 'insert into \"WO7\".\"FDHClusterPoints\" (\"ACL_ID\", \"geom\",\"steer_nam\" , \"final_cluster_id\")'
        ins_qry += " values (" + str(aid) + ",'"+ str(geom) +"','" +str(streetname)+ "'," + str(fid)+")"
        return ins_qry
        
    def run(self):
        lstQueries = []
        self.db.execute_dcl(self.ParcelQueries.MultiToSingle(), is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.getPoints(), is_commit=True)
        # self.db.execute_dcl(self.ParcelQueries.CopyTable(), is_commit=True)
        data = self.db.execute_query(self.ParcelQueries.prepare_input_data())
        # self.db.execute_dcl(self.ParcelQueries.CreateTable(), is_commit=True)
        print("cc")
        df = pd.DataFrame(data)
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
        df['geometry1'] = df['linegeom']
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
        street_groups = df.groupby('lineid')
        clustered_points = set()  # To keep track of already clustered points
        cluster_id = 0
        visited_ids=[]
        final_result = []
        final_clustered=[]
        j=0
        sum=0
        for lineid, group in street_groups:
            if(j<2):
                if lineid not in visited_ids:
                    visited_ids.append(lineid)
                    if len(group) < 90:
                        print(j,"-----------------------------")
                        no_of_households_included = len(group)
                        nearest_lines, total_houses, clustergrp = self.find_nearest_streets(df, group,lineid, street_groups, no_of_households_included ,visited_ids)
                        print(nearest_lines)
                        print(total_houses)
                        print(clustergrp)
                        # exit(1)
                        print(visited_ids)
                        cluster_points = self.take_points_from_nearest(df, clustergrp, nearest_lines, clustered_points)
                        j+=1
                    else:
                        cluster_points = df[df['lineid'] == lineid]['ACL_ID'].tolist()
                        j+=1
                if not cluster_points:
                    continue
                cluster_id=cluster_id+1
                for a in cluster_points:
                    if a not in final_clustered:
                        final_result.append([a,cluster_id])
                        final_clustered.append(a)
        for acl_id, cluster_id in final_result:
            ln=[]
            row = df.loc[df['ACL_ID'] == acl_id]
            ln.append(row)
            ln.append(cluster_id)
            lstQueries.append(ln)

        return lstQueries

    def find_nearest_streets(self, df, point_group, lineid, street_groups, no_of_households_included, visited_ids, max_group_possible=90):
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
                line_points = df[df['lineid'] == new_line_id].index.tolist()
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
        clustergrp = [i[0] for i in point_group[['ACL_ID']].values]

        # Create a spatial index
        spatial_index = index.Index()
        for idx, row in df.iterrows():
            spatial_index.insert(idx, LineString(row['geometry1']).bounds)

        visited_lines = [lineid]
        total_houses = no_of_households_included

        # Start recursive search from the initial line
        visited_lines, total_houses = recursive_search(lineid, visited_lines, total_houses, visited_ids)
        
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