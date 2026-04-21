# imports the parcel boundaries
import geopandas as gpd
import PyQt5.QtCore
from qgis.core import (
    QgsProcessing,
    QgsVectorFileWriter
)
import PyQt5
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms
import processing
from pyautocad import Autocad
import tempfile
import os

class House:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
        self.acad = Autocad(create_if_not_exists=True)
        
    def run(self, fdh_layer):
        outputs={}
        print("getting houses data")
        houses_layer = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {self.fun.get_Columns('building_footprints_hern','WO7')} FROM "WO7".building_footprints_hern')
        layer = self.fun.query_to_vector_layer(houses_layer, "Polygon")
        # Extract by location(houses)
        alg_params = {
            'INPUT': layer,
            'INTERSECT': fdh_layer['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params) 
        # gets fdh boundary
        alg_params = {
            'INPUT': outputs['ExtractByLocation']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Boundary'] = processing.run('native:boundary', alg_params)
        house_layer = outputs['Boundary']['OUTPUT']
        with tempfile.TemporaryDirectory() as temp_dir:
            qgis_shapefile = os.path.join(temp_dir, "Houses.shp")
            try:
                doc = self.acad.doc
                QgsVectorFileWriter.writeAsVectorFormat(house_layer, qgis_shapefile, 'UTF-8', driverName='ESRI Shapefile')
                qgis_shapefile = qgis_shapefile.replace('\\', '/')
                doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile}" "N" "P")\n')
                print("sent")
            except Exception as e:
                print(f"An error occurred: {str(e)}")
                print("Make sure AutoCAD is running and you have necessary permissions.")