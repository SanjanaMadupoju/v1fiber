# pre-requsites: parcel, drop_polygon, bore path, flower pot, house drops, daps layers
import time

class model():
    def __init__(self, label):
        self.label = label
        self.fdh_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
        self.daps = QgsProject.instance().mapLayersByName('Hexatronics Toby Box')[0]
        self.fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        self.high = QgsProject.instance().mapLayersByName('highway')[0]
        self.house_drops = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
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
        
        drop_layer = QgsVectorLayer("MultiPolygon?crs=" + self.fdh_layer.crs().authid(), "Joined", "memory")
        data_provider = drop_layer.dataProvider()
        new_feature = QgsFeature(self.label)
        data_provider.addFeatures([new_feature])
        # QgsProject.instance().addMapLayer(drop_layer)
        
        outputs['daps'] = self.extract_by_location( 'Point', self.daps, drop_layer)
        # outputs['House_dp'] = self.extract_by_expression('LineString', self.house_drops, "intersects($geometry, aggregate('tlayer', 'collect', $geometry))AND NOT touches($geometry, aggregate('tlayer', 'collect', $geometry))")
        
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'INPUT': outputs['daps'],
            'JOIN': self.house_drops,
            'JOIN_FIELDS': ['fid'],
            'PREDICATE': [0],  # intersect
            'SUMMARIES': [0],  # count
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['daps'] = processing.run('native:joinbylocationsummary', alg_params)
        outputs['daps']=outputs['daps']['OUTPUT']
        QgsProject.instance().addMapLayer(outputs['daps'])
        
        outputs['fdh_poly'] = self.extract_by_location( 'MultiPolygon', self.fdh_layer, outputs['daps'])
        # QgsProject.instance().addMapLayer(outputs['fdh_poly'])
        
        outputs['fdh_point'] = self.extract_by_location( 'Point', self.fdh, outputs['fdh_poly'])
       
        for fdh in outputs['fdh_point'].getFeatures():
            point = fdh.geometry().asPoint()
            self.x = point.x()
            self.y = point.y()
        
        outputs['high'] = self.extract_by_location('LineString', outputs['thigh'], outputs['fdh_poly'])
        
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
            'END_DISTANCE': 15,
            'INPUT': outputs['SplitWithLines']['OUTPUT'],
            'START_DISTANCE': 15,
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
 
        # Snap geometries to layer
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['ExtendLines1']['OUTPUT'],
            'REFERENCE_LAYER': outputs['ExtendLines1']['OUTPUT'],
            'TOLERANCE': 3,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
 
        # Offset lines
        alg_params = {
            'DISTANCE': 12,
            'INPUT': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 2,
            'SEGMENTS': 8,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
 
        # Offset lines1
        alg_params = {
            'DISTANCE': -12,
            'INPUT': outputs['SnapGeometriesToLayer']['OUTPUT'],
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
        
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['MergeVectorLayers']['OUTPUT'],
            'REFERENCE_LAYER': outputs['MergeVectorLayers']['OUTPUT'],
            'TOLERANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
 
        # Snap geometries to layer
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'REFERENCE_LAYER': outputs['daps'],
            'TOLERANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
        
        alg_params = {
            'INPUT': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'INPUT_FIELDS': [''],
            'INTERSECT': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'INTERSECT_FIELDS': [''],
            'INTERSECT_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['LineIntersections'] = processing.run('native:lineintersections', alg_params)
        QgsProject.instance().addMapLayer(outputs['LineIntersections']['OUTPUT'])
        layer=outputs['LineIntersections']['OUTPUT']
        layer.startEditing()
        if 'fid_count' not in [field.name() for field in layer.fields()]:
            new_field = QgsField('fid_count', QVariant.Int)
            layer.addAttribute(new_field)
            layer.updateFields()
        for feature in layer.getFeatures():
            feature['fid_count'] = 0
            layer.updateFeature(feature)
        layer.updateExtents()
        layer.commitChanges()
        QgsProject.instance().addMapLayer(layer)
        
        alg_params = {
            'INPUT': layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['LineIntersections'] = processing.run('native:deleteduplicategeometries', alg_params)
        
        # Shortest line between features1
        alg_params = {
            'DESTINATION': outputs['SnapGeometriesToLayer']['OUTPUT'],
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['fdh_point'] ,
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
        
        outputs['inter_daps'] = self.extract_by_location( 'Point', outputs['LineIntersections']['OUTPUT'] ,outputs['ShortestPathPointToLayer']['OUTPUT'], )
        
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['daps'],outputs['inter_daps']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['daps'] = processing.run('native:mergevectorlayers', alg_params)
        outputs['daps']['OUTPUT'].setName('ori_daps')
        QgsProject.instance().addMapLayer(outputs['daps']['OUTPUT'])
        
        # Shortest path (point to layer)
        alg_params = {
            'DEFAULT_DIRECTION': 2,  # Both directions
            'DEFAULT_SPEED': 50,
            'DIRECTION_FIELD': '',
            'END_POINTS': outputs['daps']['OUTPUT'],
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
        
        # QgsProject.instance().addMapLayer(outputs['ShortestPathPointToLayer']['OUTPUT'])
        layer = outputs['ShortestPathPointToLayer']['OUTPUT']
        overlapping_groups = []
        for feature in layer.getFeatures():  
            geom = feature.geometry()
            overlapping_features = [feature.id()]
            for other_feature in layer.getFeatures():
                if other_feature.id() != feature.id():
                    other_geom = other_feature.geometry()
                    if geom.within(other_geom) or other_geom.within(geom):
                        overlapping_features.append(other_feature.id())
            if len(overlapping_features) > 1:
                overlapping_groups.append(sorted(overlapping_features))
        print(overlapping_groups)
        output_layer = QgsVectorLayer('MultiLineString?crs=' + layer.crs().authid(), "Difference Results", "memory")
        provider = output_layer.dataProvider()
        provider.addAttributes(layer.fields()) 
        output_layer.updateFields()
        for olist in overlapping_groups:
            filtered_features = [feature for feature in layer.getFeatures() if feature.id() in olist]
            features = sorted(filtered_features, key=lambda f: f.geometry().length(), reverse=True)
            smallest_feature = features[-1]
            new_smallest_feature = QgsFeature(smallest_feature)
            new_smallest_feature.setGeometry(smallest_feature.geometry())
            provider.addFeature(new_smallest_feature)
            diff_geom = features[0].geometry() 
            for i in range(1, len(features)):
                next_geom = features[i].geometry()
                diff_result = diff_geom.difference(next_geom)
                if not diff_result.isEmpty():
                    new_feature = features[i]
                    new_feature.setGeometry(diff_result)
                    provider.addFeature(new_feature)
                diff_geom = next_geom
                
        
        alg_params = {
            'INPUT': output_layer,
            'INTERSECT': outputs['daps']['OUTPUT'],
            'PREDICATE': [1],  # contain
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['torem'] = processing.run('native:extractbylocation', alg_params)
        
        output_layer.startEditing()
        layer2_geometries = [f.geometry() for f in outputs['torem']['OUTPUT'].getFeatures()]
        features_to_remove = []
        for feature in output_layer.getFeatures():
            for geom in layer2_geometries:
                if feature.geometry().equals(geom):
                    features_to_remove.append(feature.id())
                    break 

        output_layer.deleteFeatures(features_to_remove)
        output_layer.commitChanges()
        output_layer.triggerRepaint()
        
        alg_params = {
            'INPUT': output_layer,
            'LINES': output_layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        
        output_layer = outputs['SplitWithLines']['OUTPUT']
        
        alg_params = {
            'INPUT': output_layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['DeleteDuplicateGeometries'] = processing.run('native:deleteduplicategeometries', alg_params)
        outputs['DeleteDuplicateGeometries']['OUTPUT'].setName('tot_bore')
        QgsProject.instance().addMapLayer(outputs['DeleteDuplicateGeometries']['OUTPUT'])
        
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 1,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['fdh_point'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['fdh_point'] = processing.run('native:buffer', alg_params)
        outputs['fdh_point']=outputs['fdh_point']['OUTPUT']
        outputs['fdh_point'].setName('fdh')
        QgsProject.instance().addMapLayer(outputs['fdh_point'])
        
 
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
        label = feature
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
layer = QgsProject.instance().mapLayersByName('Hexatronics Drop Boundaries')[0]
tool = SelectFeatureTool(layer,model_instance)
iface.mapCanvas().setMapTool(tool)