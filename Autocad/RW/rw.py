#returns the boundary and parcel data
from qgis.core import (
    QgsProcessing
)
import processing

class rw:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
    
    def run(self, fdh_layer):
        try:
            outputs = {}
            rows = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('Hern_0016')} FROM "WO7"."Hern_0016"') 
            if not rows:
                raise Exception("Parcel data is empty")
            layer = self.fun.query_to_vector_layer(rows, "Polygon") 
            
            # fix geometries of parcels
            alg_params = {
                    'INPUT': layer, 
                    'METHOD': 1, # Linework 
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
            
            # Centroids
            alg_params = {
                'ALL_PARTS': True,
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Centroids'] = processing.run('native:centroids', alg_params)
            
            # Extract by location(centroids)
            alg_params = {
                'INPUT': outputs['Centroids']['OUTPUT'],
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [6],  # are within
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
            
            # Extract by location(parcels)
            alg_params = {
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'INTERSECT': outputs['ExtractByLocation']['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation1'] = processing.run('native:extractbylocation', alg_params)
            
            # Converts Polygons to lines(parcels)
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
            
            # gets the internal parcels excluding the bounadary
            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outputs['PolygonsToLines']['OUTPUT'],
                'OVERLAY': outputs['Boundary']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Difference'] = processing.run('native:difference', alg_params)
            
            # MultipartToSingleparts
            alg_params = {
                'INPUT': outputs['Boundary']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['MultipartToSingleparts'] = processing.run('native:multiparttosingleparts', alg_params)
            
            # Difference (to get outer parcels)
            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OVERLAY': outputs['ExtractByLocation1']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Difference1'] = processing.run('native:difference', alg_params)
            
            # converting outer parcels to line
            alg_params = {
                'INPUT': outputs['Difference1']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['PolygonsToLines1'] = processing.run('native:polygonstolines', alg_params)    
            
            k = {"Boundaries":outputs['MultipartToSingleparts']['OUTPUT'], 
                    "Parcels":outputs['Difference']['OUTPUT'], 
                    "Diff":outputs['PolygonsToLines1']['OUTPUT']}
            
            return k, outputs['Boundary']
        
        except Exception as e:
            raise Exception(str(e))