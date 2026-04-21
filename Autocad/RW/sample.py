import geopandas as gpd
import PyQt5.QtCore
from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsCoordinateReferenceSystem,
    QgsWkbTypes,
    QgsVectorFileWriter,
    QgsProcessingAlgorithm
)
from qgis.analysis import QgsNativeAlgorithms
import PyQt5
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms
import processing

class sample:
    
    def __init__(self, db, fun):
        self.db=db
        self.fun = fun
        
    def run(self, fdh_layer):
        outputs={}
        houses_layer = QgsVectorLayer("C:/Users/madupoju.sanjana/Documents/example_building_footprints.geojson", "houses", "ogr")
        provider = houses_layer.dataProvider()
        if not houses_layer.isValid():
            print("Houses layer failed to load!")
        else:
            print(f"Number of features: {houses_layer.featureCount()}")
            # Get features directly from houses layer
        fields = []
        for i in range(houses_layer.featureCount()):
            fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))
        houses_layer.dataProvider().addAttributes(fields)
        houses_layer.updateFields()
        for row in houses_layer.getFeatures():
            feature = QgsFeature()
            geom = feature.geometry().asWkt()
            feature.setGeometry(QgsGeometry.fromWkt(row))
            feature.setAttributes([row])
            houses_layer.dataProvider().addFeature(feature)
        alg_params = {
            'INPUT': houses_layer,
            'INTERSECT': fdh_layer['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
        for feature in outputs['ExtractByLocation']['OUTPUT'].getFeatures():
            geom = feature.geometry()
            print(geom)
            exit()
        # result = model.processAlgorithm(params, QgsProcessingContext(), QgsProcessingFeedback())
        print(houses_layer)
        exit()