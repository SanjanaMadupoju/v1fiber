import processing
import sys
import os
from qgis.core import QgsApplication, QgsProcessingRegistry
from processing.core.Processing import Processing
QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  # Adjust the path based on your QGIS installation
qgs = QgsApplication([], False)
qgs.initQgis()
Processing.initialize()

# Check for QuickOSM algorithms
for alg in qgs.processingRegistry().algorithms():
    print(alg.id())

# Check if the specific "quickosm:downloadosmdataextentquery" algorithm is available
algorithm_id = "quickosm:downloadosmdataextentquery"
if QgsApplication.processingRegistry().algorithmById(algorithm_id):
    print(f"The algorithm '{algorithm_id}' is available.")
else:
    print(f"The algorithm '{algorithm_id}' is NOT available.")

# Exit QGIS Application
qgs.exitQgis()



# from qgis import processing
# from qgis.core import (
#     QgsApplication
# )
# result=processing.run("quickosm:downloadosmdataextentquery", {
#     'KEY':'highway',
#     'VALUE':'',
#     'EXTENT':'1193019.500000000,1202637.875000000,1075310.000000000,1087647.000000000 [EPSG:2237]',
#     'TIMEOUT':25,
#     'SERVER':'https://overpass-api.de/api/interpreter',
#     'FILE':'TEMPORARY_OUTPUT'
# })
# output_layer = result['OUTPUT_LINES']

# QgsProject.instance().addMapLayer(output_layer)