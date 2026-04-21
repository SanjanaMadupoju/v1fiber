#returns the bore line data
from qgis.core import (
    QgsProcessing,
)
import processing

class bore_line:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
    
    def run(self, fdh_layer, boundary):
        try:
            outputs = {}
            conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('cond_hern')} FROM "WO7".cond_hern')
            if not conduits:
                raise Exception("Bore line Data is empty")
            layer2 = self.fun.query_to_vector_layer(conduits, "MultiLineString") 
            
            # fix geometries of conduit
            alg_params = {
                'INPUT': layer2, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
            
            # Extract by location(gets conduit which intersect the given fdh)
            alg_params = {
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'INTERSECT': fdh_layer['OUTPUT'],
                'PREDICATE': [0],  # intersect
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
            
            # Offset lines(4 feet away from boundary)
            alg_params = {
                'DISTANCE': 4,
                'INPUT': boundary['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
            
            # Simplify(offset)
            alg_params = {
                'INPUT': outputs['OffsetLines']['OUTPUT'],
                'METHOD': 0,  # Distance (Douglas-Peucker)
                'TOLERANCE': 5,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Simplify'] = processing.run('native:simplifygeometries', alg_params)
            
            # Snap geometries to layer(bore)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation']['OUTPUT'],
                'REFERENCE_LAYER': outputs['Simplify']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
            
            k = {"Conduit":outputs['SnapGeometriesToLayer']['OUTPUT']}
            
            return k
        
        except Exception as e:
            raise Exception(str(e))