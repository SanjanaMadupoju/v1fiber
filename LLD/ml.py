from qgis.core import *
import PyQt5
from PyQt5.QtCore import QVariant
import math
import csv

class main():
    
    def __init__(self):
        pass
        
    def query_to_vector_layer(self, rows, geom_type):
        layer = QgsVectorLayer(f'{geom_type}?crs=EPSG:2237', "parcels", "memory")
       
        provider = layer.dataProvider()
        
        # Define fields based on the first row (assuming all rows have the same structure)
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
                            
                feature.setAttributes(attributes)
                provider.addFeature(feature)
        
        return layer
    
    def run(self):
        outputs = {}
        highway_layer = QgsProject.instance().mapLayersByName('highway')[0]
        drop_layer = QgsProject.instance().mapLayersByName('Hexatronics Drop Boundaries')[0]
        dist_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Conduit')[0]
        
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': highway_layer,
            'OPERATION': '',
            'TARGET_CRS': QgsCoordinateReferenceSystem('EPSG:2237'),
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectLayer'] = processing.run('native:reprojectlayer', alg_params)
        highway_layer = outputs['ReprojectLayer']['OUTPUT']
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': drop_layer,
            'OPERATION': '',
            'TARGET_CRS': QgsCoordinateReferenceSystem('EPSG:2237'),
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectLayer'] = processing.run('native:reprojectlayer', alg_params)
        drop_layer = outputs['ReprojectLayer']['OUTPUT']
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': dist_layer,
            'OPERATION': '',
            'TARGET_CRS': QgsCoordinateReferenceSystem('EPSG:2237'),
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectLayer'] = processing.run('native:reprojectlayer', alg_params)
        dist_layer = outputs['ReprojectLayer']['OUTPUT']
        
        alg_params = {
            'BEHAVIOR': 0,
            'INPUT': dist_layer,
            'REFERENCE_LAYER': dist_layer,
            'TOLERANCE': 3,
            'OUTPUT': 'memory:'
        }
        outputs['snap'] = processing.run('native:snapgeometries', alg_params)
        
        alg_params = {
            'FIELD': [],
            'INPUT': outputs['snap']['OUTPUT'],
            'SEPARATE_DISJOINT': False,
            'OUTPUT': 'memory:'
        }
        outputs['dissolve'] = processing.run('native:dissolve', alg_params)
        
        csv_path = "C:/Users/MadupojuSanjana/Downloads/conduit_data.csv"
        
        with open(csv_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["road_length_ft", "conduit_length_ft"])
            for drop in drop_layer.getFeatures():
                drop_boun_geom = {}
                drop_boun_geom['geom']=drop.geometry().asWkt()
                temp_layer = self.query_to_vector_layer([drop_boun_geom], "Polygon")
                
                alg_params = {
                    'DISSOLVE': False,
                    'DISTANCE': 10,
                    'END_CAP_STYLE': 0,  # Round
                    'INPUT': temp_layer,
                    'JOIN_STYLE': 0,  # Round
                    'MITER_LIMIT': 2,
                    'SEGMENTS': 5,
                    'SEPARATE_DISJOINT': False,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['Buffer'] = processing.run('native:buffer', alg_params)
            
                alg_params = {
                    'INPUT': highway_layer,
                    'OVERLAY': outputs['Buffer']['OUTPUT'],
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['Clip'] = processing.run('native:clip', alg_params)
                total_length = 0.0
                for feature in outputs['Clip']['OUTPUT'].getFeatures():
                    length = feature.geometry().length()
                    total_length += length
                total_length = 2*round(total_length,2)
                
                alg_params = {
                    'INPUT': outputs['dissolve']['OUTPUT'],
                    'OVERLAY': outputs['Buffer']['OUTPUT'],
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['Clip'] = processing.run('native:clip', alg_params)
                total_length1 = 0.0
                for feature in outputs['Clip']['OUTPUT'].getFeatures():
                    length = feature.geometry().length()
                    total_length1 += length
                total_length1 = round(total_length1,2)
                writer.writerow([total_length, total_length1])
        print("done")
        
            
model_inst = main()
model_inst.run()