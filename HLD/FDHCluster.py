import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index
import queue
from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsWkbTypes,
    QgsVectorFileWriter
)
import tempfile
from qgis.analysis import QgsNativeAlgorithms
import PyQt5
import processing
from processing.core.Processing import Processing

from com.accolite.v1fiber.HLD.SQLQuery import SQLQuery
from com.accolite.v1fiber.utils.db_util import db_util

class Main3:
    def __init__(self, schema, table, table1, db) -> None:
        self.ParcelQueries =  SQLQuery(schema, table, table1, db)
        self.db = db_util()
        self.cluster_counter = 1
        self.total_clusters = 0
        self.x = 0
        self.visited_ids=[]
 
    def query_to_vector_layer(self, rows, geom_type):
        layer = QgsVectorLayer(f'{geom_type}?crs=EPSG:2237', "parcels", "memory")
        provider = layer.dataProvider()
        
        if rows:
            fields = []
            for key in rows[0].keys():
                if key != 'geom':  
                    fields.append(QgsField(key, PyQt5.QtCore.QVariant.String))
            
            fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))
            provider.addAttributes(fields)
            layer.updateFields()
        
            for row in rows:
                feature = QgsFeature()
                feature.setGeometry(QgsGeometry.fromWkt(row['geom']))
                attributes = []
                for key in row.keys() :
                    if key != 'geom':
                        if row[key]!= None:
                            attributes.append(str(row[key]))
                        else:
                            attributes.append(row[key])
                feature.setAttributes(attributes)
                provider.addFeature(feature)
        
        return layer
        
    def run(self):
        # self.db.execute_dcl(self.ParcelQueries.DeleteStreets(), is_commit = True)
   
        # QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        # qgs = QgsApplication([], False)
        # qgs.initQgis()
        # Processing.initialize()
        # qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        
        # outputs ={}
        # conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, acl_id,name FROM "WO7".fdhstreetline')
        # layer = self.query_to_vector_layer(conduits, "LineString") 
        # alg_params = {
        #     'INPUT': layer,
        #     'LINES': layer,
        #     'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        # }
        # outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        # self.db.execute_dcl(f'drop table if exists \"WO7\".split_streetlines', is_commit=True)
        # self.db.execute_dcl(f'CREATE TABLE \"WO7\".split_streetlines(geom geometry(GEOMETRY, 4326), acl_id numeric, name text)', is_commit=True) 
        # for feature in outputs['SplitWithLines']['OUTPUT'].getFeatures():
        #         geom = feature.geometry()
        #         attribute_value = feature.attributes()
        
        #         if not geom:
        #             print("Invalid geometry found.")
        #             continue
                    
        #         elif geom.wkbType() == QgsWkbTypes.MultiLineString:
        #             wkt_geom = geom.asWkt()
        #             self.db.execute_dcl(f"INSERT INTO \"WO7\".split_streetlines (geom,acl_id,name) VALUES (ST_SetSRID(ST_GeomFromText('{wkt_geom}'),4326), {attribute_value[0]}, '{attribute_value[1]}')", is_commit=True)
                    
        #         elif geom.wkbType() == QgsWkbTypes.LineString:
        #             wkt_geom = geom.asWkt()
        #             self.db.execute_dcl(f"INSERT INTO \"WO7\".split_streetlines (geom,acl_id,name) VALUES (ST_SetSRID(ST_GeomFromText('{wkt_geom}'),4326) , {attribute_value[0]},'{attribute_value[1]}')", is_commit=True)
                    
        #         else:
        #             print(f"Unsupported geometry type: {geom.wkbType()}")

        # self.db.execute_dcl(self.ParcelQueries.AddLineid(), is_commit=True)
       
        # street_names = self.db.execute_query(f'select name, geom from "WO7".FDHStreetLine')
        # df1 = pd.DataFrame(street_names)
        # streets = df1['name'].values
        # streets = [s.lower() if s is not None else None for s in streets]
        # data = self.db.execute_query(f'select * from "WO7".glendale1 where geom is not Null')
        # df = pd.DataFrame(data)
        # df['full_street'] = df['full_street'].str.lower() 
        # street_groups = df.groupby('full_street')
        # self.db.execute_dcl(self.ParcelQueries.CreateTable(), is_commit = True)
        # for index, row in street_groups:
        #     if index.lower() in streets:
        #         print("there")
        #         aclids = row['id'].values
        #         self.db.execute_dcl(self.ParcelQueries.PointsToLine(index, aclids), is_commit = True)  
         
        # self.db.execute_dcl(self.ParcelQueries.ExtraLines(), is_commit = True)
        # self.db.execute_dcl(f"""
        #                     drop table if exists "WO7".result23_copy;
        #                     create table "WO7".result23_copy as(
        #                         select * from "WO7"."result23"
        #                     )
        #                     """,is_commit = True)
        # self.db.execute_dcl(self.ParcelQueries.CreateTable(),is_commit = True)
        self.db.execute_dcl(self.ParcelQueries.result(), is_commit = True)
        data = self.db.execute_query(f"""
                            select * from "WO7".result23_copy
                            """)
        df = pd.DataFrame(data)
        df['geometry1'] = df['linegeom']
        df['geometry1'] = df['geometry1'].apply(lambda x: wkb.loads(bytes.fromhex(x)))
        
        self.cluster_points(df)
    
    def cluster_points(self, df):
        lstQueries = []
        clustered_points = set()  # To keep track of already clustered points
        cluster_id = 0
        final_result = []
        final_clustered=[]
        j=0
        while not df.empty:
            print("------------------------------------")
            print(final_clustered)
            j=j+1
            if j == 10:
                exit()
            print("enter line no.")
            self.x= int(input())
            self.visited_ids.append(self.x)
            first_row = df.loc[df['lineid'] == self.x]
            no_of_households_included = first_row['point_count'].values[0]
            nearest_lines, total_houses = self.find_nearest_streets(df, self.x, no_of_households_included ,self.visited_ids)
            cluster_id=cluster_id+1
            cluster_points = self.take_points_from_nearest(df, nearest_lines, clustered_points)
            result = []
            for a in cluster_points:
                    self.db.execute_dcl(self.ParcelQueries.get_insert_query(a, cluster_id),is_commit = True)
                    final_result.append([a,cluster_id])
                    final_clustered.append(a)
                    result.append(a)
                    
            print("is this cluster okay (y/n)")
            ans = input()
            if ans == 'n':
                self.db.execute_dcl(f'delete from \"WO7\".\"FDHClusterPoints\" where fid = {cluster_id}', is_commit = True)
                cluster_id = cluster_id -1
                print(self.visited_ids)
                self.visited_ids = [item for item in self.visited_ids if item not in nearest_lines]
                final_clustered = [item for item in final_clustered if item not in nearest_lines]
                print(self.visited_ids)
            else:
                print("do you want to delete points(y/n)")
                ans1 = input()
                if ans1 == 'y':
                    print("enter the ids in csv format")
                    csv = input()
                    delete = csv.split(",")
                    for a in delete:
                        self.db.execute_dcl(f'delete from \"WO7\".\"FDHClusterPoints\" where id ={a}', is_commit = True)
                        result.remove(int(a))
                print("do you want to add points(y/n)")
                ans1 = input()
                if ans1== 'y':
                    print("enter the ids in csv format")
                    csv = input()
                    print(csv)
                    insert = csv.split(",")
                    for a in insert:
                        self.db.execute_dcl(self.ParcelQueries.get_insert_query(a, cluster_id),is_commit = True)
                        result.append(int(a))
                print(len(df))
                for a in result:
                    df = self.remove_acl_id(df, a)
            print(len(df))
            
    def find_nearest_streets(self, df, lineid, no_of_households_included, visited_ids, max_group_possible=90):
        def recursive_search(current_lineid, visited_lines, total_houses, visited_ids, q):
            if total_houses >= max_group_possible:
                return visited_lines, total_houses

            current_line = LineString(df[df['lineid'] == current_lineid]['geometry1'].values[0])
            l1 = []
            l2 = []
            
            for idx in spatial_index.intersection(current_line.bounds):
                new_line_id = df.iloc[idx]['lineid']
                if new_line_id not in visited_lines:
                    new_line = LineString(df[df['lineid'] == new_line_id]['geometry1'].values[0])
                    if current_line.intersects(new_line):
                        if df[df['lineid'] == new_line_id]['point_count'].values[0]!=0:
                            l1.append(new_line_id)
                        else:
                            l2.append(new_line_id)

            intersecting_lines = list(dict.fromkeys(l1+l2))
                      
            # if current_lineid == 13:
            #     print(intersecting_lines)
            #     exit()
            
            for new_line_id in intersecting_lines:
                line_points = df[df['lineid'] == new_line_id]['point_count'].values[0]
                new_total_houses = total_houses + line_points
                if new_total_houses > max_group_possible:
                    return visited_lines, total_houses
                else:
                    total_houses = new_total_houses
                    
                if new_line_id not in visited_ids:
                    q.put(new_line_id)
                    visited_ids.append(new_line_id)
                    visited_lines.append(new_line_id)
                    if total_houses >= max_group_possible:
                        break
                    
            # if current_lineid == 566:
            #     print(total_houses)
            #     print(visited_lines)
            #     exit()
                   
            if q.empty():
                return visited_lines, total_houses
            ele = q.get()
            # if current_lineid == 478:
            #     print(ele, visited_lines, total_houses, visited_ids)
            #     exit()
            visited_lines, total_houses = recursive_search(ele, visited_lines, total_houses, visited_ids, q)
            return visited_lines, total_houses
            
        q = queue.Queue()
        spatial_index = index.Index()
        for idx, row in df.iterrows():
            spatial_index.insert(idx, LineString(row['geometry1']).bounds)

        visited_lines = [lineid]
        total_houses = no_of_households_included

        visited_lines, total_houses = recursive_search(lineid, visited_lines, total_houses, visited_ids, q)
        return visited_lines, total_houses
    
    def take_points_from_nearest(self, df, nearest_lines, clustered_points):
        cluster_points = []
        for line in nearest_lines:
            cluster_points.append(df[df['lineid'] == line]['acl_ids'].tolist())
        numbers = []

        # Iterate over each inner list
        for sublist in cluster_points:
            for item in sublist:
                if item is not None:
                    numbers.extend(map(int, item.split(',')))
        print("numbers are",numbers)
        return numbers
    
    def remove_acl_id(self, df, acl_id_to_remove):
        acl_id_to_remove = str(acl_id_to_remove)
        rows_to_delete = []
        def process_row(row):
            if row['acl_ids']!=None:
                acl_ids = row['acl_ids'].split(',')
                if acl_id_to_remove in acl_ids:
                    acl_ids.remove(acl_id_to_remove)
                    row['acl_ids'] = ','.join(acl_ids)
                    row['point_count'] -= 1
                    
                    # If point_count becomes 0 from 1, mark this row for deletion
                    if row['point_count'] == 0 and row.name not in rows_to_delete:
                        rows_to_delete.append(row.name)
            
            return row
        
        # Apply the function to each row
        df = df.apply(process_row, axis=1)
        
        # Remove the rows that were marked for deletion
        df = df.drop(rows_to_delete)
        
        # Reset the index if needed
        df = df.reset_index(drop=True)
        
        return df