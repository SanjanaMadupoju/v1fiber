#imports the address data
from qgis.core import (
    QgsProcessing,
)
import processing
from pyautocad import Autocad, APoint

class address:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
        self.acad = Autocad(create_if_not_exists=True)
    
    def run(self, fdh_layer):
        try:
            outputs = {}
            self.acad.doc.SendCommand(f'(command "_-MapImport" "SHP" "C:/Users/madupoju.sanjana/Documents/Addresses/Addresses.shp" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
            print("getting address data")
            address = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('Hexatronics_Addresses','LLD-WO6')} FROM "LLD-WO6"."Hexatronics_Addresses"')
            drop_boundaries = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('Hexatronics_Drop_Boundaries','LLD-WO6')} FROM "LLD-WO6"."Hexatronics_Drop_Boundaries"')
            layer = self.fun.query_to_vector_layer(address, "Point") 
            layer1 = self.fun.query_to_vector_layer(drop_boundaries, "Polygon") 
            
            # Extract by location(dap points)
            alg_params = {
                'INPUT': layer,
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Addresses'] = processing.run('native:extractbylocation', alg_params)
            
            alg_params = {
                'INPUT': layer1, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['Drop'] = processing.run('native:fixgeometries' ,alg_params)
            
            # Centroids
            alg_params = {
                'ALL_PARTS': True,
                'INPUT': outputs['Drop']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Centroids'] = processing.run('native:centroids', alg_params)
            
            alg_params = {
                'INPUT': outputs['Centroids']['OUTPUT'],
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractCentroids'] = processing.run('native:extractbylocation', alg_params)
            
            # Extract by location
            alg_params = {
                'INPUT': outputs['Drop']['OUTPUT'],
                'INTERSECT': outputs['ExtractCentroids']['OUTPUT'],
                'PREDICATE': [1],  # contain
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractedDrop'] = processing.run('native:extractbylocation', alg_params)
            
            for drop_boun in outputs['ExtractedDrop']['OUTPUT'].getFeatures():
                drop_boun_geom = {}
                drop_boun_geom['geom']=drop_boun.geometry().asWkt()
                attribute_values = drop_boun.attributes()
                temp_layer = self.fun.query_to_vector_layer([drop_boun_geom], "Polygon")
    
                alg_params = {
                    'INPUT': outputs['Addresses']['OUTPUT'],
                    'INTERSECT': temp_layer,
                    'PREDICATE': [0],  # intersect
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['ExtractedAddress'] = processing.run('native:extractbylocation', alg_params)
                for feature in outputs['ExtractedAddress']['OUTPUT'].getFeatures():
                    geom = feature.geometry().asPoint()
                    insertion_point1 = APoint(geom.x()-7, geom.y())
                    attribute_value = feature.attributes()
                    addresses_nu = attribute_value[12]
                    route_no = str(attribute_values[8])
                    route = f'ROUTE#:{route_no[-1]}'
                    text = self.acad.model.AddText(str(addresses_nu), insertion_point1, 4)
                    text.Color = 0 
                    insertion_point2 = APoint(geom.x()-7, geom.y()- 5)
                    text = self.acad.model.AddText(str(route),insertion_point2,4)
                    text.Color = 0 
                    route = f'DUCT#:'
                    insertion_point3 = APoint(geom.x()-7, geom.y()- 10)
                    text = self.acad.model.AddText(str(route),insertion_point3,4)
                    text.Color = 0 
            print("fineeeddd")
            alg_params = {
                'INPUT': outputs['Addresses']['OUTPUT'],
                'INTERSECT': outputs['Drop']['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractLoc'] = processing.run('native:extractbylocation', alg_params)
            
            # Difference
            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outputs['Addresses']['OUTPUT'],
                'OVERLAY': outputs['ExtractLoc']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Difference'] = processing.run('native:difference', alg_params)
            for feature in outputs['Difference']['OUTPUT'].getFeatures():
                geom = feature.geometry()
                print(geom)
                if geom.isNull():
                    continue
                else:
                    geom = feature.geometry().asPoint()
                    insertion_point1 = APoint(geom.x()-7, geom.y())
                    attribute_value = feature.attributes()
                    addresses_nu = attribute_value[12]
                    route = f'ROUTE#:'
                    text = self.acad.model.AddText(str(addresses_nu), insertion_point1, 4)
                    text.Color = 0 
                    insertion_point2 = APoint(geom.x()-7, geom.y()- 5)
                    text = self.acad.model.AddText(str(route),insertion_point2,4)
                    text.Color = 0 
                    route = f'DUCT#:'
                    insertion_point3 = APoint(geom.x()-7, geom.y()- 10)
                    text = self.acad.model.AddText(str(route),insertion_point3,4)
                    text.Color = 0 

        except Exception as e:
            raise Exception(str(e))