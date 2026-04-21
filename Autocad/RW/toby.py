#returns toby points
from qgis.core import (
    QgsProcessing,
)
import processing

class toby:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
    
    def run(self, fdh_layer, boundary):
        try:
            outputs = {}
            tobies = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('toby_hern')} FROM "WO7".toby_hern')
            if not tobies:
                raise Exception("Tobies Data is empty")
            layer3 = self.fun.query_to_vector_layer(tobies, "Point")
            
            # Extract by location(toby points)
            alg_params = {
                'INPUT': layer3,
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
            
            # Offset lines(2 feet from boundary)
            alg_params = {
                'DISTANCE': 2,
                'INPUT': boundary['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
            
            # Snap geometries to layer(tobies)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation']['OUTPUT'],
                'REFERENCE_LAYER': outputs['OffsetLines']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
            
            k = {"Tobies":outputs['SnapGeometriesToLayer']['OUTPUT']}
            
            return k
        except Exception as e:
            raise Exception(str(e))