#returns duct access points
from qgis.core import (
    QgsProcessing,
)
import processing

class dap:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
    
    def run(self, fdh_layer, boundary):
        try:
            outputs = {}
            daps = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('duct_hern')} FROM "WO7".duct_hern')
            if not daps:
                raise Exception("Dap Data is empty")
            layer4 = self.fun.query_to_vector_layer(daps, "Point") 
            
            # Extract by location(dap points)
            alg_params = {
                'INPUT': layer4,
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation4'] = processing.run('native:extractbylocation', alg_params)
            
            # Offset lines(4 feet away from boundary)
            alg_params = {
                'DISTANCE': 4,
                'INPUT': boundary['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines1'] = processing.run('native:offsetline', alg_params)
            
            # Snap geometries to layer(dap points)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation4']['OUTPUT'],
                'REFERENCE_LAYER': outputs['OffsetLines1']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)

            k = {"Duct":outputs['SnapGeometriesToLayer']['OUTPUT']}
            
            return k
        
        except Exception as e:
            raise Exception(str(e))