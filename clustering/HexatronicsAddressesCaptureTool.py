"""
Model exported as python.
Name : Hexatronics Addresses Capture Tool
Group : Hexatronics Data Capturing Tools
With QGIS : 33403
"""

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterVectorLayer
from qgis.core import QgsProcessingParameterFeatureSink
import processing


class HexatronicsAddressesCaptureTool(QgsProcessingAlgorithm):

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer('please_select_layer_target_polygonaddress_list_layer', 'Please Select layer Target Polygon-Address List Layer', types=[QgsProcessing.TypeVectorPoint], defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('HexatronicsAddresses', 'Hexatronics Addresses', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, supportsAppend=True, defaultValue=None))

    def processAlgorithm(self, parameters, context, model_feedback):
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(2, model_feedback)
        results = {}
        outputs = {}

        # Refactor fields
        alg_params = {
            'FIELDS_MAPPING': [{'alias': '','comment': '','expression': '"AGG_ID"','length': 255,'name': 'AGG_ID','precision': 0,'sub_type': 0,'type': 2,'type_name': 'integer'},{'alias': '','comment': '','expression': '"HOMECOUNT"','length': 255,'name': 'HOMECOUNT','precision': 0,'sub_type': 0,'type': 2,'type_name': 'integer'},{'alias': '','comment': '','expression': '"DA ID"','length': 255,'name': 'DA ID','precision': 0,'sub_type': 0,'type': 2,'type_name': 'integer'},{'alias': '','comment': '','expression': 'bldg_des','length': 254,'name': 'IDENTIFIER','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"State"','length': 254,'name': 'State','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"ZipCode"','length': 254,'name': 'ZipCode','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'concat("add_number",\' \',title("streetname"),\', \',title("city"),\', \',"state",\' \',"zipcode",\', USA\')','length': 254,'name': 'FullAddr','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"objectid"','length': 254,'name': 'objectid','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"globalid"','length': 254,'name': 'globalid','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"City"','length': 254,'name': 'City','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'addresskey','length': 254,'name': 'address_ke','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'add_number','length': 254,'name': 'address_nu','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'streetname','length': 254,'name': 'street_nam','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'unit_des','length': 254,'name': 'unit_desig','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'unit_num','length': 254,'name': 'unit_numbe','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'Parent','length': 254,'name': 'parent_key','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'prop_type','length': 254,'name': 'property_t','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'resbus','length': 254,'name': 'resbus','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'genealogy','length': 254,'name': 'genealogy','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'bldg_des','length': 254,'name': 'building_d','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'polyid','length': 254,'name': 'PolyID','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': '"DEPLOYMENT"','length': 255,'name': 'DEPLOYMENT','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'cluster_id\n','length': 255,'name': 'ID','precision': 0,'sub_type': 0,'type': 2,'type_name': 'integer'},{'alias': '','comment': '','expression': '"DEMAND"','length': 20,'name': 'DEMAND','precision': 0,'sub_type': 0,'type': 10,'type_name': 'text'},{'alias': '','comment': '','expression': 'Lon','length': 20,'name': 'Longitude','precision': 10,'sub_type': 0,'type': 6,'type_name': 'double precision'},{'alias': '','comment': '','expression': 'Lat','length': 20,'name': 'Latitude','precision': 10,'sub_type': 0,'type': 6,'type_name': 'double precision'}],
            'INPUT': parameters['please_select_layer_target_polygonaddress_list_layer'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['RefactorFields'] = processing.run('native:refactorfields', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # Reproject layer
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': outputs['RefactorFields']['OUTPUT'],
            'OPERATION': '',
            'TARGET_CRS': 'ProjectCrs',
            'OUTPUT': parameters['HexatronicsAddresses']
        }
        outputs['ReprojectLayer'] = processing.run('native:reprojectlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['HexatronicsAddresses'] = outputs['ReprojectLayer']['OUTPUT']
        return results

    def name(self):
        return 'Hexatronics Addresses Capture Tool'

    def displayName(self):
        return 'Hexatronics Addresses Capture Tool'

    def group(self):
        return 'Hexatronics Data Capturing Tools'

    def groupId(self):
        return 'Hexatronics Data Capturing Tools'

    def createInstance(self):
        return HexatronicsAddressesCaptureTool()
