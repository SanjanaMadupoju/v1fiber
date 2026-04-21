# pre-requsites: parcel, drop_polygon, bore path, flower pot, house drops, daps layers
import time
 
class model():
    def __init__(self, label):
        self.label = label
        self.fdh_layer = QgsProject.instance().mapLayersByName('FDH polygon')[0]
        self.daps = QgsProject.instance().mapLayersByName('Duct Access Points')[0]
        self.fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        self.high = QgsProject.instance().mapLayersByName('highway')[0]
        self.x = 0
        self.y = 0
   
    def run(self):
        outputs = {}
       
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': self.high,
            'OPERATION': '',
            'TARGET_CRS': 'ProjectCrs',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tthigh'] = processing.run('native:reprojectlayer', alg_params)
       
        outputs['thigh'] = self.extract_by_expression('LineString', outputs['tthigh']['OUTPUT'], '"highway" IN (\'residential\', \'tertiary\', \'trunk\', \'primary\', \'unclassified\', \'secondary\', \'path\', \'living_street\')')
   
        alg_params = {
            'FIELD': 'Name',
            'INPUT': self.fdh_layer,
            'OPERATOR': 0,  
            'VALUE': self.label,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['fdh_poly'] = processing.run('native:extractbyattribute', alg_params)
       
        alg_params = {
            'FIELD': 'Name',
            'INPUT': self.fdh,
            'OPERATOR': 0,  
            'VALUE': self.label,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['fdh_point'] = processing.run('native:extractbyattribute', alg_params)
        for fdh in outputs['fdh_point']['OUTPUT'].getFeatures():
            point = fdh.geometry().asPoint()
            self.x = point.x()
            self.y = point.y()
       
        outputs['high'] = self.extract_by_location( 'LineString', outputs['thigh'], outputs['fdh_poly']['OUTPUT'])
        
        outputs['daps'] = self.extract_by_location( 'Point', self.daps, outputs['fdh_poly']['OUTPUT'])
       
        alg_params = {
            'INPUT': outputs['high'],
            'LINES': outputs['high'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        
        # Shortest line between features
        alg_params = {
            'DESTINATION': outputs['high'],
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['daps'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ShortestLineBetweenFeatures'] = processing.run('native:shortestline', alg_params)
 
        # Extend lines1
        alg_params = {
            'END_DISTANCE': 1,
            'INPUT': outputs['SplitWithLines']['OUTPUT'],
            'START_DISTANCE': 1,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtendLines1'] = processing.run('native:extendlines', alg_params)
 
        # Extend lines
        alg_params = {
            'END_DISTANCE': 0,
            'INPUT': outputs['ShortestLineBetweenFeatures']['OUTPUT'],
            'START_DISTANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtendLines'] = processing.run('native:extendlines', alg_params)
 
        # Offset lines
        alg_params = {
            'DISTANCE': 30,
            'INPUT': outputs['ExtendLines1']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 2,
            'SEGMENTS': 8,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
        
        # Offset lines1
        alg_params = {
            'DISTANCE': -30,
            'INPUT': outputs['ExtendLines1']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 2,
            'SEGMENTS': 8,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['OffsetLines1'] = processing.run('native:offsetline', alg_params)
       
        # Merge vector layers
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['OffsetLines']['OUTPUT'],outputs['OffsetLines1']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['MergeVectorLayers'] = processing.run('native:mergevectorlayers', alg_params)
        QgsProject.instance().addMapLayer(outputs['MergeVectorLayers']['OUTPUT'])
        # Snap geometries to layer
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['MergeVectorLayers']['OUTPUT'],
            'REFERENCE_LAYER': outputs['daps'],
            'TOLERANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
 
        # Shortest line between features1
        alg_params = {
            'DESTINATION': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['fdh_point']['OUTPUT'] ,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ShortestLineBetweenFeatures1'] = processing.run('native:shortestline', alg_params)
 
        # Extend lines23
        alg_params = {
            'END_DISTANCE': 10,
            'INPUT': outputs['ShortestLineBetweenFeatures1']['OUTPUT'],
            'START_DISTANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtendLines23'] = processing.run('native:extendlines', alg_params)
 
        # Merge vector layers1
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['SnapGeometriesToLayer']['OUTPUT'],outputs['ExtendLines23']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['MergeVectorLayers1'] = processing.run('native:mergevectorlayers', alg_params)
 
        # Dissolve
        alg_params = {
            'FIELD': [''],
            'INPUT': outputs['MergeVectorLayers1']['OUTPUT'],
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Dissolve'] = processing.run('native:dissolve', alg_params)
 
        # Shortest path (point to layer)
        alg_params = {
            'DEFAULT_DIRECTION': 2,  # Both directions
            'DEFAULT_SPEED': 50,
            'DIRECTION_FIELD': '',
            'END_POINTS': outputs['daps'],
            'INPUT': outputs['Dissolve']['OUTPUT'],
            'SPEED_FIELD': '',
            'START_POINT': f'{self.x}, {self.y}',
            'STRATEGY': 0,  # Shortest
            'TOLERANCE': 0,
            'VALUE_BACKWARD': '',
            'VALUE_BOTH': '',
            'VALUE_FORWARD': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ShortestPathPointToLayer'] = processing.run('native:shortestpathpointtolayer', alg_params)
 
        # Dissolve1
        alg_params = {
            'FIELD': [''],
            'INPUT': outputs['ShortestPathPointToLayer']['OUTPUT'],
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Dissolve1'] = processing.run('native:dissolve', alg_params)
       
        # Split with lines
        alg_params = {
            'INPUT': outputs['Dissolve1']['OUTPUT'],
            'LINES': outputs['ExtendLines']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        QgsProject.instance().addMapLayer(outputs['SplitWithLines']['OUTPUT'])
       
 
    def extract_by_location(self, layer_type, layer, intersect_layer):
        index = QgsSpatialIndex(intersect_layer.getFeatures())
        selected_features = []
 
        for feature in layer.getFeatures():
            geom = feature.geometry()
            ids = index.intersects(geom.boundingBox())  # Bounding box intersection
            for id in ids:
                intersecting_feature = intersect_layer.getFeature(id)
                if geom.intersects(intersecting_feature.geometry()):
                    selected_features.append(feature)
                    break
 
        memory_layer = QgsVectorLayer(layer_type+"?crs=" + layer.crs().authid(), "Extracted", "memory")
        data_provider = memory_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)
        memory_layer.updateFields()
        data_provider.addFeatures(selected_features)
        return memory_layer
   
    def dissolve(self, layer_type, layer):
        dissolved_geom = QgsGeometry.unaryUnion([f.geometry() for f in layer.getFeatures()])
        dissolved_layer = QgsVectorLayer(layer_type+"?crs=" + layer.crs().authid(), "Dissolved", "memory")
        data_provider = dissolved_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)
        dissolved_layer.updateFields()
        new_feature = QgsFeature()
        new_feature.setGeometry(dissolved_geom)
        first_feature = next(layer.getFeatures(), None)
        if first_feature:
            new_feature.setAttributes(first_feature.attributes())
        data_provider.addFeatures([new_feature])
        return dissolved_layer
   
    def join_by_location(self,layer_type, input_layer, join_layer,col):
        index = QgsSpatialIndex(join_layer.getFeatures())
        joined_features = []
        joined_layer = QgsVectorLayer(layer_type+"?crs=" + input_layer.crs().authid(), "Joined", "memory")
        data_provider = joined_layer.dataProvider()
        fields = input_layer.fields()
        join_field = join_layer.fields().field(col)
        fields.append(join_field)
        data_provider.addAttributes(fields)
        joined_layer.updateFields()
        for feature in input_layer.getFeatures():
            geom = feature.geometry()
            ids = index.intersects(geom.boundingBox())
            intersected = False
            for id in ids:
                join_feature = join_layer.getFeature(id)
                if geom.intersects(join_feature.geometry()):
                    new_feature = QgsFeature(feature)
                    new_feature.setAttributes(feature.attributes() + [join_feature[col]])
                    joined_features.append(new_feature)
                    intersected = True
 
            if not intersected:
                new_feature = QgsFeature(feature)
                new_feature.setAttributes(feature.attributes() + [0])
                joined_features.append(new_feature)
 
        data_provider.addFeatures(joined_features)
        return joined_layer
   
    def extract_by_expression(self, layer_type, layer, expression):
        exp = QgsExpression(expression)
        context = QgsExpressionContext()
        context.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
 
        selected_features = []
        for feature in layer.getFeatures():
            context.setFeature(feature)  # Set the current feature in the context
            if exp.evaluate(context):  # Evaluate the expression
                selected_features.append(feature)
 
        memory_layer = QgsVectorLayer(
            f"{layer_type}?crs={layer.crs().authid()}",
            "Extracted",
            "memory"
        )
        data_provider = memory_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)  # Add field definitions
        memory_layer.updateFields()
        data_provider.addFeatures(selected_features)  # Add selected features
        return memory_layer
 
class SelectFeatureTool(QgsMapToolIdentifyFeature):
    def __init__(self, layer,model_instance):
        self.layer = layer
        self.model_instance = model_instance
        self.canvas = iface.mapCanvas()
        super().__init__(self.canvas)
       
    def canvasReleaseEvent(self, event):
        result = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst)
        if result: feature = result[0].mFeature
        label = feature['Name']
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle('Confirm Selection')
        msg_box.setText(f'Do you want to print the label: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            iface.mapCanvas().unsetMapTool(self)
            self.model_instance.label = label
            self.model_instance.run()
 
model_instance = model("Default Label")
layer = QgsProject.instance().mapLayersByName('FDH polygon')[0]
tool = SelectFeatureTool(layer,model_instance)
iface.mapCanvas().setMapTool(tool)