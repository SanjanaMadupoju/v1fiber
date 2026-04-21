from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsWkbTypes,
    QgsVectorFileWriter
)
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms

from com.accolite.v1fiber.utils.db_util import db_util

class base_map:
    
    def __init__(self) :
        self.db=db_util()
    
    def run():
        outputs = {}
        
        # Qgis setup
        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        
        print("enter fdh number")
        number = input()
        
    def get_Columns(self, name):
        column_names = self.db.execute_query(self.getColumns(f'{name}'))
        filtered_column_names = [
            f'"{col["column_name"]}"' 
            if any(char.isupper() for char in col["column_name"]) or ' ' in col["column_name"] or not col["column_name"].isalnum()
            else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom']
        ]
        column_list = ', '.join(filtered_column_names)
        return column_list
    
    def getColumns(self, table_name):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'WO7' AND table_name = '{table_name}'
            """
        )