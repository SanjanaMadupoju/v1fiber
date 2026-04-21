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
class Cluster:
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
        # fdhstreetline is highway and created with primary key acl_id
        self.db.execute_dcl(f""" delete from "WO7".fdhstreetline
                where highway not in('residential', 'tertiary', 'trunk', 'primary', 'unclassified', 'secondary', 'path', 'living_street')
            """, is_commit = True)

        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        
        outputs ={}
        conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, acl_id,name FROM "WO7".fdhstreetline')
        layer = self.query_to_vector_layer(conduits, "LineString") 
        alg_params = {
            'INPUT': layer,
            'LINES': layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        self.db.execute_dcl(f'drop table if exists \"WO7\".split_streetlines', is_commit=True)
        # copy of fdhsteetlines
        self.db.execute_dcl(f'CREATE TABLE \"WO7\".split_streetlines(geom geometry(GEOMETRY, 4326), acl_id numeric, name text)', is_commit=True) 
        for feature in outputs['SplitWithLines']['OUTPUT'].getFeatures():
                geom = feature.geometry()
                attribute_value = feature.attributes()
        
                if not geom:
                    print("Invalid geometry found.")
                    continue
                    
                elif geom.wkbType() == QgsWkbTypes.MultiLineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"WO7\".split_streetlines (geom,acl_id,name) VALUES (ST_SetSRID(ST_GeomFromText('{wkt_geom}'),4326), {attribute_value[0]}, '{attribute_value[1]}')", is_commit=True)
                    
                elif geom.wkbType() == QgsWkbTypes.LineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"WO7\".split_streetlines (geom,acl_id,name) VALUES (ST_SetSRID(ST_GeomFromText('{wkt_geom}'),4326) , {attribute_value[0]},'{attribute_value[1]}')", is_commit=True)
                    
                else:
                    print(f"Unsupported geometry type: {geom.wkbType()}")
    
        #  assigns lineid to steets data
        self.db.execute_dcl(f"""
                            DROP TABLE IF EXISTS \"WO7\".\"DumbHexatronicStreets\";
            create table \"WO7\".\"DumbHexatronicStreets\" as
            SELECT
                geom as linegeom,
                name,
                ROW_NUMBER() OVER (ORDER BY geom) AS lineid
            FROM
               (
                select *
                from \"WO7\".split_streetlines
                ) as dissolved
                            """, is_commit=True)
      
        self.db.execute_dcl(f"""
            DROP TABLE IF EXISTS "WO7"."result23";
                CREATE TABLE "WO7"."result23" (
                    lineid INTEGER,
                    point_count INTEGER,
                    acl_ids TEXT, -- Storing ACL_IDs as a comma-separated string
                    linegeom geometry
                );
            """, is_commit = True)
  
        street_names = self.db.execute_query(f'select name, geom from "WO7".FDHStreetLine')
        df1 = pd.DataFrame(street_names)
        streets = df1['name'].values
        streets = [s.lower() if s is not None else None for s in streets]
        data = self.db.execute_query(f'select * from "WO7".glendale1 where geom is not Null')
        df = pd.DataFrame(data)
        # change column name as per street address column name
        df['full_street'] = df['full_street'].str.lower() 
        street_groups = df.groupby('full_street')
        for index, row in street_groups:
            if index.lower() in streets:
                print("there")
                aclids = row['acl_id'].values
                self.db.execute_dcl(self.PointsToLine(index, aclids), is_commit = True)  
            else:
                print("no--------------------------------------------------------------------------")
     
        self.db.execute_dcl(f"""
            INSERT INTO "WO7"."result23" (lineid, point_count, acl_ids, linegeom)
            SELECT
                s.lineid,
                0 AS point_count,          
                NULL AS acl_ids,           
                s.linegeom
            FROM
                "WO7"."DumbHexatronicStreets" s
            WHERE
                s.lineid NOT IN (SELECT lineid FROM "WO7"."result23");
            """, is_commit = True)
        
        self.db.execute_dcl(f"""
                            drop table if exists "WO7".result23_copy;
                            create table "WO7".result23_copy as(
                                select * from "WO7"."result23"
                            )
                            """,is_commit = True)
    
    # adds nearest points to lines
    def PointsToLine(self, street_name, aclids):
        aclids = ', '.join(map(str, aclids))
        return(
            f"""
            WITH aclid_list AS (
                SELECT unnest(ARRAY[{aclids}]) AS "ACL_ID"
            ),
            normalized_streets AS (
                SELECT 
                    *
                FROM 
                    "WO7"."DumbHexatronicStreets"
                where Lower(name) = lower('{street_name}')
            ),
            normalized_addresses AS(
                select g.* from "WO7".glendale1 g inner join aclid_list acl ON g.acl_id = acl."ACL_ID"
            ),
            matched_streets AS (
                SELECT 
                    a.acl_id AS "ACL_ID",
                    s.lineid,
                    s.linegeom,
                    ST_Distance(ST_Transform(a.geom, 3857), ST_Transform(s.linegeom, 3857)) AS distance
                FROM 
                    normalized_addresses a
                CROSS JOIN 
                    normalized_streets s
            ),
            nearest_points_ranked AS (
                SELECT
                    np."ACL_ID",
                    np.lineid,
                    np.linegeom,
                    np.distance,
                    ROW_NUMBER() OVER (PARTITION BY np."ACL_ID" ORDER BY np.distance) AS rnk
                FROM
                    matched_streets np
            ),
            nearest_point_counts AS(
                SELECT
                    lineid,
                    COUNT("ACL_ID") AS point_count,
                    array_to_string(array_agg("ACL_ID"), ',') AS acl_ids, -- Aggregate ACL_IDs into a comma-separated string
                    linegeom
                FROM
                    nearest_points_ranked
                WHERE
                    rnk = 1 -- Keep only the nearest point for each ACL_ID
                GROUP BY
                    lineid, linegeom
            )
                
            INSERT INTO "WO7"."result23" (lineid, point_count, acl_ids, linegeom)
            SELECT
                lineid,
                point_count,
                acl_ids,
                linegeom
            FROM
                nearest_point_counts;

            DROP TABLE IF EXISTS nearest_point_counts;
            """
        )
        