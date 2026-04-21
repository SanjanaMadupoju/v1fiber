import sys
import PyQt5.QtCore
from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsCoordinateReferenceSystem,
    QgsWkbTypes,
    QgsVectorFileWriter,
    QgsProcessingAlgorithm
)
from qgis.analysis import QgsNativeAlgorithms
import PyQt5
import os
from com.accolite.v1fiber.utils.db_util import db_util
import binascii
import QuickOSM
# Set up the QGIS applicati
import processing
from processing.core.Processing import Processing

class ShapeFile:
    
    def __init__(self):
        self.db=db_util()
        
    def run1(self):
        # SQL Query to Fetch Parcels
        input_layer_name = "\"WO7\".parcels_test_copy"  # Replace with your table name
        cur=self.db.execute_query(f"SELECT * FROM {input_layer_name}")
        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  # Adjust the path based on your QGIS installation
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        for alg in QgsApplication.processingRegistry().algorithms():
            print(f"{alg.id()}: {alg.displayName()}")
        exit(1)
        # Dissolve Parcels Using QGIS Processing Algorithm
        dissolved_layer = processing.run(
            'native:dissolve',  # Or use another algorithm if suitable
            {
                'INPUT': cur,
                'FIELD': 'dissolve_field',  # Replace with the field to dissolve by
                'OUTPUT': 'memory:'  # Output to memory layer
            }
        )
        print(dissolved_layer['OUTPUT'])
        exit(1)
        # Save Dissolved Output to PostgreSQL
        self.db.execute_dcl("drop table \"WO7\".sahaja_dissolved_parcels; create table \"WO7\".sahaja_dissolved_parcels")
        output_layer_name = "\"WO7\".sahaja_dissolved_parcels"  # Replace with your desired table name
        processing.run(
            "native:savefeatures",
            {
                'INPUT': dissolved_layer['OUTPUT'],
                'OUTPUT': f'ogr:dbname=\'{conn.info.dbname}\' host={conn.info.host} port={conn.info.port} user=\'{conn.info.user}\' password=\'{conn.info.password}\' sslmode=disable table=\"{output_layer_name}\" (geom)'
            }
        )
        
        cur.close()
        conn.close()
    
    def run(self):
        self.process_algorithm()

    # def query_to_vector_layer(self, rows): 
    #     layer = QgsVectorLayer("Polygon?crs=EPSG:2237", "parcels", "memory") 
    #     fields = [] 
    #     for i, row in enumerate(rows):
    #         fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))
    #     layer.dataProvider().addAttributes(fields) 
    #     layer.updateFields() 
    #     for i, row in enumerate(rows):
    #         feature = QgsFeature()
    #         feature.setGeometry(QgsGeometry.fromWkt(row['geom']))
    #         # print(QgsGeometry.fromWkt(row['geom']))
    #         # exit(1)
    #         feature.setAttributes([row['geom']])
    #         layer.dataProvider().addFeature(feature)
    #     return layer 
    
    def query_to_vector_layer(self, rows):
        # Initialize the layer with the correct geometry type and CRS
        layer = QgsVectorLayer("Polygon?crs=EPSG:2237", "parcels", "memory")
        
        # Get the data provider
        provider = layer.dataProvider()
    
        if rows:
            fields = []
            for key in rows[0].keys():
                if key != 'geom':  # Exclude geometry from attributes
                    fields.append(QgsField(key, PyQt5.QtCore.QVariant.String))
                    
            fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))
            
            provider.addAttributes(fields)
            layer.updateFields()
            
            # Add features to the layer
            for row in rows:
                feature = QgsFeature()
                # Set geometry from WKT
                feature.setGeometry(QgsGeometry.fromWkt(row['geom']))
                # Set attributes (excluding the geometry)
                attributes = []
                for key in row.keys() :
                    if key != 'geom':
                        if row[key]!= None:
                            attributes.append(str(row[key]))
                        else:
                            attributes.append(row[key])
                # attributes = [str(row[key]) for key in row.keys() if key != 'geom']
                # print(attributes)
                # exit()
                feature.setAttributes(attributes)
                provider.addFeature(feature)
                
            # for feature in layer.getFeatures():
            #     geom = feature.geometry().asWkt()  # Get the geometry as WKT
            #     attrs = feature.attributes()        # Get the list of attributes
            #     print("Geometry:", geom)
            #     print("Attributes:", attrs)
            # exit()
        
        return layer
    
    def getColumns(self):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'WO7' AND table_name = 'Hern_0016'
            """
        )

    def process_algorithm(self): 
        outputs = {}
        column_names = self.db.execute_query(self.getColumns())
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom'] 
        ]
        column_list = ', '.join(filtered_column_names)
        rows = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list} FROM \"WO7\".\"Hern_0016\"') 
        # print(rows)
        # exit()
        # rows = self.db.execute_query("SELECT ST_AsText(geom) as geom, \"ACL_ID\" FROM \"WO7\".Hern_0016") 
        layer = self.query_to_vector_layer(rows) 
        alg_params = {
            'INPUT': layer, 
            'METHOD': 1, # Linework 
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        }
        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params) 
        alg_params = {
            'FIELD': [''], 
            'INPUT': outputs['FixGeometries']['OUTPUT'], 
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        } 
        outputs['Dissolve']  = processing.run('native:dissolve', alg_params) 
        alg_params = {
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['PolygonsToLines'] = processing.run('native:polygonstolines', alg_params)
        self.db.execute_dcl("drop table if exists \"WO7\".demo_dissolved_parcels", is_commit=True)
        self.db.execute_dcl("CREATE TABLE \"WO7\".demo_dissolved_parcels AS SELECT * FROM \"WO7\".\"Hern_0016\" WHERE 1=0", is_commit=True) 
        self.db.execute_dcl("ALTER TABLE \"WO7\".demo_dissolved_parcels DROP COLUMN geom", is_commit= True)
        self.db.execute_dcl("ALTER TABLE \"WO7\".demo_dissolved_parcels ADD COLUMN geom geometry", is_commit= True)
        dty= self.db.execute_query("SELECT data_type FROM information_schema.columns WHERE table_name = 'demo_dissolved_parcels' AND table_schema = 'WO7'")
        filtered_dty_names = [
            col["data_type"] for col in dty
        ]
        # self.db.execute_dcl("CREATE TABLE \"WO7\".demo_dissolved_parcels(geom geometry, \"ACL_ID\" integer)", is_commit=True) 
        print(outputs['PolygonsToLines']['OUTPUT'].getFeatures())
        for feature in outputs['PolygonsToLines']['OUTPUT'].getFeatures():
            geom = feature.geometry()
            attribute_value = feature.attributes()

            def convert_to_string(value, dt):
                if isinstance(value, PyQt5.QtCore.QVariant):
                    value = value if not value.isNull() else None
                
                if value is None:
                    return 'NULL'
                
                if dt in ['character varying', 'text']:
                    value = value.replace("'", "''")
                    return f"'{value}'"  # Add single quotes for strings

                # Handle numeric types
                if dt in ['integer', 'bigint', 'numeric', 'real', 'double precision']:
                    return str(value)  # No quotes for numbers

                # Handle date and timestamp types
                if dt in ['date', 'timestamp', 'timestamp with time zone']:
                    return f"'{value}'"
                
                return f'"{value}"'

            # Convert all values to strings directly without checking for isupper
            formatted_values = [convert_to_string(attribute_value[i], filtered_dty_names[i]) for i in range(len(attribute_value)-1)]
 
            # print(formatted_values)
            # exit()
            value_list = ', '.join(formatted_values)

            if not geom:
                print("Invalid geometry found.")
                continue
 
            # Transform geometry to SRID 2237 if necessary
            if layer.crs().authid() != 'EPSG:2237':
                target_crs = QgsCoordinateReferenceSystem('EPSG:2237')
                geom.transform(target_crs)
 
            # Convert MultiPolygon to Polygon
            if geom.wkbType() == QgsWkbTypes.MultiPolygon:
                multi_geom = geom.asMultiPolygon()
                for polygon in multi_geom:
                    single_geom = QgsGeometry.fromPolygonXY(polygon)
                    wkt_geom = single_geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"WO7\".demo_dissolved_parcels (geom,\"ACL_ID\") VALUES (ST_GeomFromText('{wkt_geom}', 2237), {attribute_value[0]})", is_commit=True)
                    print(f"Inserted geometry: {wkt_geom}")
 
            elif geom.wkbType() == QgsWkbTypes.Polygon:
                wkt_geom = geom.asWkt()
                self.db.execute_dcl(f"INSERT INTO \"WO7\".demo_dissolved_parcels (geom,\"ACL_ID\") VALUES (ST_GeomFromText('{wkt_geom}', 2237), {attribute_value[0]})", is_commit=True)
                print(f"Inserted geometry: {wkt_geom}")
                
            elif geom.wkbType() == QgsWkbTypes.MultiLineString:
                wkt_geom = geom.asWkt()
                self.db.execute_dcl(f"INSERT INTO \"WO7\".demo_dissolved_parcels (geom,{column_list}) VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
            elif geom.wkbType() == QgsWkbTypes.LineString:
                wkt_geom = geom.asWkt()
                self.db.execute_dcl(f"INSERT INTO \"WO7\".demo_dissolved_parcels (geom,\"ACL_ID\") VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
            else:
                print(f"Unsupported geometry type: {geom.wkbType()}")
                
        # dissolved_layer = outputs['Dissolve']['OUTPUT']
        # output_shapefile = r"C:\Users\madupoju.sanjana\Documents\parcel_test\demo_dissolved_parcels.shp"  # Replace with your desired output path
        # writer = QgsVectorFileWriter.writeAsVectorFormat(dissolved_layer, output_shapefile, 'UTF-8', driverName='ESRI Shapefile')
        
        # if writer[0] != QgsVectorFileWriter.NoError:
        #     print(f"Error occurred while saving shapefile: {writer}")

        # print("Shapefile saved successfully.")

        qgs.exitQgis()