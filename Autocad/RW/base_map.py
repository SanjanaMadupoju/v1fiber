#main file
from qgis.core import (
    QgsApplication,
    QgsProcessing
)
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms
import processing

from com.accolite.v1fiber.utils.db_util import db_util
from com.accolite.v1fiber.RW.common_functions import common_functions
from com.accolite.v1fiber.RW.rw import rw
from com.accolite.v1fiber.RW.import_dwg import import_dwg
from com.accolite.v1fiber.RW.toby import toby
from com.accolite.v1fiber.RW.bore_line import bore_line
from com.accolite.v1fiber.RW.dap import dap
from com.accolite.v1fiber.RW.sample import sample

# '''
# Author : accolite - Madupoju Sanjana
# description : Automates the conversion of boundary lines to Right of Way (R/W) lines and 
#               imports parcels, bore line, Toby, and DAP points into AutoCAD 
# '''
class base_map:
    
    def __init__(self) :
        self.db=db_util()
        self.fun=common_functions(self.db)
        self.rw = rw(self.db, self.fun)
        self.dwg = import_dwg()
        self.toby = toby(self.db, self.fun)
        self.bore = bore_line(self.db, self.fun)
        self.dap = dap(self.db, self.fun)
        # self.sample=sample(self.db,self.fun)
    
    def run(self):
        try: 
            print("enter fdh number")
            number = input()
            if number.isnumeric():
                # change the label name
                fdh = self.db.execute_query(f'SELECT ST_AsText(geom) AS geom, {self.fun.get_Columns('fdhs_hern')} FROM "WO7".fdhs_hern where label = \'HERN0016_FDH-{number}\'') 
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
                # gets fdh boundary
                alg_params = {
                    'INPUT': outputs['FixGeometries']['OUTPUT'],
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['Boundary'] = processing.run('native:boundary', alg_params)

                map, boundary = self.rw.run(outputs['FixGeometries'])
                map["FDH_Bou"] =  outputs['Boundary']['OUTPUT']
                map.update(self.bore.run(outputs['FixGeometries'], boundary))
                map.update(self.toby.run(outputs['FixGeometries'], boundary))
                map.update(self.dap.run(outputs['FixGeometries'], boundary))
                
                self.dwg.run(map)
                qgs.exitQgis()
            else:
                print("enter valid number")
                
        except Exception as e:
            print(f"An error occurred: {str(e)}")