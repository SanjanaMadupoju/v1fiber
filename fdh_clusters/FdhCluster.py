import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index
import queue

from com.accolite.v1fiber.fdh_cluster.Query import Query
from com.accolite.v1fiber.utils.db_util import db_util
from com.accolite.v1fiber.dbo.Street import Street
from com.accolite.v1fiber.dbo.StreetHouseHoldMapping import StreetHouseHoldMapping
from com.accolite.v1fiber.dbo.SQLQuery import SQLQuery

class FdhCluster:
    def __init__(self, schema, table, table1, db) -> None:
        self.street = Street(schema)
        self.street_household_mapping = StreetHouseHoldMapping(schema)
        # self.ParcelQueries =  Query(schema, table, table1, db)
        self.db = db_util()
        self.sqlQueries =  SQLQuery(schema)
        self.cluster_counter = 1
        self.total_clusters = 0
        
    def get_insert_query(self, aid, geom, fid):
        ins_qry = 'insert into \"WO7\".\"FDHClusterPoints\" (\"ACL_ID\", \"geom\", \"final_cluster_id\")'
        ins_qry += " values (" + str(aid) + ",'"+ str(geom) +"'," + str(fid)+")"
        return ins_qry

    # def cluster_streets(self, df,df1):
        
    def run(self):
        # self.street.createStreetDumps()

        # get street household mapping
        self.street_household_mapping.getStreetWiseHouseHolds()
        self.db.execute_dcl(self.sqlQueries.result(),is_commit=True)
        # DumbHexatronicStreets left outer join street_household_mapping on lineid and populate, point_count, acl_ids
        # self.street_household_mapping.updateStreets()

        # cluster logic on the above table data
        self.run2()

            
    def run2(self):
        data = self.db.execute_query(self.sqlQueries.prepare_input_data())
        data1 = self.db.execute_query(self.sqlQueries.getPointData())
        df = pd.DataFrame(data)
        df1=pd.DataFrame(data1)
        df['geometry'] = df['linegeom']
        df['geometry'] = df['geometry'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        clustered_df = self.cluster_points(df,df1)
        lstQueries=[]
        # Generate insert queries for clustered points
        for row, cluster_id in clustered_df:
            lstQueries.append(self.get_insert_query(row['ACL_ID'].values[0],row['geom'].values[0], cluster_id))
        # Execute insert queries
        print("insertion completed----------------------------------------------------------------")
        # print(len(lstQueries))
        self.db.execute_dcls(lstQueries)
        print("done")

    def cluster_points(self, df, df1):
        lstQueries = []
        visited_lines = []  
        clustered_points = set()# To keep track of already clustered points
        cluster_id = 0
        visited_ids=[]
        cluster_points=[]
        final_result = []
        final_clustered=[]
        j=0
        sum=0
        for lineid, group in df.iterrows():
            if(j<5):
                if group['lineid'] not in visited_ids:
                    if group['point_count'] < 90 and group['point_count']!=0:
                        visited_ids.append(group['lineid']) # 9
                        print(j,"-----------------------------")
                        no_of_households_included = group['point_count']
                        queue1 = queue.Queue()
                        print("lineid : ",group['lineid'])
                        nearest_lines, total_houses, clustergrp = self.find_nearest_streets(df, group, group['lineid'], no_of_households_included ,visited_ids, queue1)
                        print(nearest_lines)
                        print(total_houses)
                        # print(clustergrp)
                        # exit(1)
                        print(visited_ids)
                        cluster_points = self.take_points_from_nearest(df, clustergrp, nearest_lines, clustered_points)
                        j+=1
                    elif group['point_count']==0:
                        continue
                    else:
                        cluster_points = df[df['lineid'] == lineid]['acl_ids'].tolist()
                        # print(cluster_points)
                        # exit(1)
                        cluster_points = list(map(int, cluster_points[0].split(',')))
                        j+=1
                    if not cluster_points:
                        continue
                    cluster_id=cluster_id+1
                    for a in cluster_points:
                        if a not in final_clustered:
                            final_result.append([a,cluster_id])
                            final_clustered.append(a)
                    # if j==3:
                    #     print(final_result)
                # else:
                #     break
                
        # print(final_result)
        for acl_id, cluster_id in final_result:
            ln=[]
            row = df1.loc[df1['ACL_ID'] == acl_id]
            ln.append(row)
            ln.append(cluster_id)
            lstQueries.append(ln)
            
        return lstQueries

    def find_nearest_streets(self, df, point_group, lineid, no_of_households_included, visited_ids, queue1, max_group_possible = 90):
        queue1.put(lineid)# 9
        clustergrp = list(map(int, point_group['acl_ids'].split(',')))
        visited_lines = [lineid] # 9
        total_houses = no_of_households_included   # 1
        # Create a spatial index
        spatial_index = index.Index()
        for idx, row in df.iterrows():
            spatial_index.insert(idx, LineString(row['geometry']).bounds)

        while not queue1.empty() and total_houses < max_group_possible:
            current_lineid = queue1.get()
            current_line = LineString(df[df['lineid'] == current_lineid]['geometry'].values[0])
            
            intersecting_lines = []
            # Find intersecting lines
            for idx in spatial_index.intersection(current_line.bounds):
                new_line_id = df.iloc[idx]['lineid']
                if new_line_id not in visited_ids:
                    new_line = LineString(df[df['lineid'] == new_line_id]['geometry'].values[0])
                    if current_line.intersects(new_line):
                        intersecting_lines.append(new_line_id)
                        
            for new_line_id in intersecting_lines:
                if new_line_id not in visited_ids:
                    new_line = LineString(df[df['lineid'] == new_line_id]['geometry'].values[0])
                    if current_line.intersects(new_line):
                        line_points = df[df['lineid'] == new_line_id]['point_count'].values[0]
                        
                        # Update the total number of houses if it doesn't exceed the max limit
                        if total_houses + line_points <= max_group_possible:
                            queue1.put(new_line_id)
                            visited_ids.append(new_line_id)
                            if line_points != 0:
                                visited_lines.append(new_line_id)
                                total_houses += line_points
                        else:
                            queue1.get()
                # a+=1
                            # return visited_lines[1:], total_houses, clustergrp

        clustergrp = list(map(int, point_group['acl_ids'].split(',')))
        
        return visited_lines, total_houses, clustergrp


    def take_points_from_nearest(self, df, line_group, nearest_lines, clustered_points):
        # print(line_group, nearest_lines, clustered_points)
        cluster_points = line_group
        for line in nearest_lines:
            line_points = df[df['lineid'] == line]['acl_ids'].values
            # line_points[0]+=',4056'
            line_points = list(map(int,line_points[0].split(',')))
            for point in line_points:
                if point not in clustered_points:
                    cluster_points.append(point)
                   
        return cluster_points
