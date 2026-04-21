#main file
from qgis.core import (
    QgsApplication,
    QgsProcessing
)
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms
import processing

from com.accolite.v1fiber.utils.db_util import db_util
from com.accolite.v1fiber.utils.db_util_production import db_util_production
from com.accolite.v1fiber.C_DW.House_Boundaries.common_functions import common_functions
from com.accolite.v1fiber.C_DW.House_Boundaries.House import House
from com.accolite.v1fiber.C_DW.House_Boundaries.address import address

# '''
# Author : accolite - Madupoju Sanjana
# description : imports parcels and address data into AutoCAD 
# '''
class basemap:
    
    def __init__(self) :
        self.db=db_util()
        self.dbp=db_util_production()
        self.fun=common_functions(self.db,self.dbp)
        self.house = House(self.db, self.fun)
        self.address = address(self.dbp, self.fun)
    
    def run(self):
        try: 
            print("enter fdh number")
            number = input()
            if number.isnumeric():
                # change the label name
                fdh = self.db.execute_query(f'SELECT ST_AsText(geom) AS geom, {self.fun.get_Columns('fdhs_hern','WO7')} FROM "WO7".fdhs_hern') 
                # print(fdh)
                if not fdh:
                    raise Exception("Data is empty")
                layer1 = self.fun.query_to_vector_layer(fdh, "Polygon")
                
                QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
                qgs = QgsApplication([], False)
                qgs.initQgis()
                Processing.initialize()
                qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
                
                outputs = {}
                
                alg_params = {
                    'INPUT': layer1, 
                    'METHOD': 1, # Linework 
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
                }
                outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
                
                self.house.run(outputs['FixGeometries'])
                # self.address.run(outputs['FixGeometries'])
                qgs.exitQgis()
            else:
                print("enter valid number")
                
        except Exception as e:
            print(f"An error occurred: {str(e)}")