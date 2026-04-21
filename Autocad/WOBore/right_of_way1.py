# creation of boundary and parcels and push it into db.
from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsCoordinateReferenceSystem,
    QgsWkbTypes,
    QgsVectorFileWriter
)
import tempfile
from qgis.analysis import QgsNativeAlgorithms
import PyQt5
import processing
from processing.core.Processing import Processing
from com.accolite.v1fiber.utils.db_util import db_util
import win32com.client
import time
import os
 
 
class right_of_way:
    def __init__(self):
        self.db=db_util()
        self.table_name=""
 
    def run(self):
        self.process_algorithm()

    
    def query_to_vector_layer(self, rows):
        # Initialize the layer with the correct geometry type and CRS
        layer = QgsVectorLayer("Polygon?crs=EPSG:2237", "parcels", "memory")
        
        # Get the data provider
        provider = layer.dataProvider()
        
        # Define fields based on the first row (assuming all rows have the same structure)
        if rows:
            fields = []
            for key in rows[0].keys():
                if key != 'geom':  # Exclude geometry from attributes
                    fields.append(QgsField(key, PyQt5.QtCore.QVariant.String))
            
            # Add geometry field if needed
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
                feature.setAttributes(attributes)
                provider.addFeature(feature)
        
        return layer

    
    # connects to autocad
    def try_connect_autocad(self, prog_id):
        try:
            return win32com.client.Dispatch(prog_id)
        except:
            return None
        
    def getColumns(self, table_name):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'WO7' AND table_name = '{table_name}'
            """
        )
        
    def convert_to_string(self, value, dt):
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
        
    def process_algorithm(self):
        outputs = {}
        
        # Qgis setup
        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        
        # gets the geometry from database
        column_names = self.db.execute_query(self.getColumns('Hern_0016'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom'] 
        ]
        column_list = ', '.join(filtered_column_names)
        rows = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list} FROM \"WO7\".\"Hern_0016\"') 
        column_names = self.db.execute_query(self.getColumns('fdhs_hern'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom'] 
        ]
        column_list1 = ', '.join(filtered_column_names) 
        fdhs = self.db.execute_query(f'SELECT ST_AsText(geom) AS geom, {column_list1} FROM "WO7".fdhs_hern') 
        
        layer = self.query_to_vector_layer(rows) 
        print("Layer Created----")
        alg_params = {
                'INPUT': layer, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
        outputs['FixGeometries1'] = processing.run('native:fixgeometries' ,alg_params)
        for fdh in fdhs:
            row = []
            row.append(fdh)
            layer1 = self.query_to_vector_layer(row)
            
            alg_params = {
                'INPUT': layer1, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['FixGeometries2'] = processing.run('native:fixgeometries' ,alg_params)
            
            for feature in layer1.getFeatures():
                attribute_value = feature.attributes()
                self.table_name = attribute_value[5]

            # Centroids
            alg_params = {
                'ALL_PARTS': True,
                'INPUT': outputs['FixGeometries1']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Centroids'] = processing.run('native:centroids', alg_params)
            
            # Extract by location
            alg_params = {
                'INPUT': outputs['Centroids']['OUTPUT'],
                'INTERSECT': outputs['FixGeometries2']['OUTPUT'],
                'PREDICATE': [6],  # are within
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
            
            # Extract by location
            alg_params = {
                'INPUT': outputs['FixGeometries1']['OUTPUT'],
                'INTERSECT': outputs['ExtractByLocation']['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation1'] = processing.run('native:extractbylocation', alg_params)
            
            # Converts Polygons to lines
            alg_params = {
                'INPUT': outputs['ExtractByLocation1']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['PolygonsToLines'] = processing.run('native:polygonstolines', alg_params)
            
            # dissolve the polygons
            alg_params = {
                'FIELD': [''],
                'INPUT': outputs['ExtractByLocation1']['OUTPUT'],
                'SEPARATE_DISJOINT': False,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Dissolve'] = processing.run('native:dissolve', alg_params)
            
            # gets the boundary of dissolved parcels
            alg_params = {
                'INPUT': outputs['Dissolve']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Boundary'] = processing.run('native:boundary', alg_params)
        
            boundary_layer = outputs['Boundary']['OUTPUT']
            parcel_layer = outputs['PolygonsToLines']['OUTPUT']
            
            self.db.execute_dcl(f'drop table if exists \"AUTOMATION\".\"boundary_{self.table_name}\"', is_commit=True)
            self.db.execute_dcl(f'drop table if exists \"AUTOMATION\".\"parcels_{self.table_name}\"', is_commit=True)
            self.db.execute_dcl(f'CREATE TABLE \"AUTOMATION\".\"boundary_{self.table_name}\" AS SELECT * FROM \"WO7\".\"Hern_0016\" WHERE 1=0', is_commit=True) 
            self.db.execute_dcl(f"CREATE TABLE \"AUTOMATION\".\"parcels_{self.table_name}\" AS SELECT * FROM \"WO7\".\"Hern_0016\" WHERE 1=0", is_commit=True) 
            self.db.execute_dcl(f"ALTER TABLE \"AUTOMATION\".\"boundary_{self.table_name}\" DROP COLUMN geom", is_commit= True)
            self.db.execute_dcl(f"ALTER TABLE \"AUTOMATION\".\"parcels_{self.table_name}\" DROP COLUMN geom", is_commit= True)
            self.db.execute_dcl(f"ALTER TABLE \"AUTOMATION\".\"boundary_{self.table_name}\" ADD COLUMN geom geometry", is_commit= True)
            self.db.execute_dcl(f"ALTER TABLE \"AUTOMATION\".\"parcels_{self.table_name}\" ADD COLUMN geom geometry", is_commit= True)
            dty= self.db.execute_query(f"SELECT data_type FROM information_schema.columns WHERE table_name = 'parcels_{self.table_name}' AND table_schema = 'AUTOMATION'")
            filtered_dty_names = [
                col["data_type"] for col in dty
            ]
            # self.db.execute_dcl("CREATE TABLE \"WO7\".demo_dissolved_parcels(geom geometry)", is_commit=True) 
            for feature in outputs['Boundary']['OUTPUT'].getFeatures():
                geom = feature.geometry()
                attribute_value = feature.attributes()
                
                formatted_values = [self.convert_to_string(attribute_value[i], filtered_dty_names[i]) for i in range(len(attribute_value)-1)]
 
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
                    
                elif geom.wkbType() == QgsWkbTypes.MultiLineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"AUTOMATION\".\"boundary_{self.table_name}\" (geom,{column_list}) VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
                elif geom.wkbType() == QgsWkbTypes.LineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"AUTOMATION\".\"boundary_{self.table_name}\" (geom, {column_list}) VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
                else:
                    print(f"Unsupported geometry type: {geom.wkbType()}")
                    
            for feature in outputs['PolygonsToLines']['OUTPUT'].getFeatures():
                geom = feature.geometry()
                attribute_value = feature.attributes()
                
                formatted_values = [self.convert_to_string(attribute_value[i], filtered_dty_names[i]) for i in range(len(attribute_value)-1)]
 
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
                    
                elif geom.wkbType() == QgsWkbTypes.MultiLineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"AUTOMATION\".\"parcels_{self.table_name}\" (geom,{column_list}) VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
                elif geom.wkbType() == QgsWkbTypes.LineString:
                    wkt_geom = geom.asWkt()
                    self.db.execute_dcl(f"INSERT INTO \"AUTOMATION\".\"parcels_{self.table_name}\" (geom,{column_list}) VALUES (ST_GeomFromText('{wkt_geom}'), {value_list})", is_commit=True)
                    
                else:
                    print(f"Unsupported geometry type: {geom.wkbType()}")