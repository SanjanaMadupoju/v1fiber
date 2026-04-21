# pre-requsites: parcel, drop_polygon, bore path, flower pot, house drops, daps layers
import time
from qgis.core import *
from PyQt5.QtCore import QVariant
class model():
   
   
    def __init__(self, label,fdhlabel):
        self.label = label
        self.fdhlabel = fdhlabel
        self.parcel_layer =  QgsProject.instance().mapLayersByName('maricopa-county-arizona-parcels')[0]
        self.drop_poly_layer = QgsProject.instance().mapLayersByName('Drop Polygon')[0]
        self.bore_path = QgsProject.instance().mapLayersByName('Bore path')[0]
        self.tobis = QgsProject.instance().mapLayersByName('Flower Pot')[0]
        self.house_drops = QgsProject.instance().mapLayersByName('House Drops')[0]
        self.daps = QgsProject.instance().mapLayersByName('Duct Access Points')[0]
        self.fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        self.x = 0
        self.y = 0
   
    def run(self):
        outputs = {}
        # outputs['In_par'] = self.extract_by_location("Polygon",self.parcel_layer, self.drop_poly_layer)
        alg_params = {
            'FIELD': 'Name',
            'INPUT': self.drop_poly_layer,
            'OPERATOR': 0,  
            'VALUE': self.label,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['drop_poly'] = processing.run('native:extractbyattribute', alg_params)
       
        alg_params = {
            'FIELD': 'Name',
            'INPUT': self.fdh,
            'OPERATOR': 0,  
            'VALUE': self.fdhlabel,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['fdh'] = processing.run('native:extractbyattribute', alg_params)
        outputs['fdh']['OUTPUT'].setName('fdh')
        QgsProject.instance().addMapLayer(outputs['fdh']['OUTPUT'])
       
        for fdh in outputs['fdh']['OUTPUT'].getFeatures():
            point = fdh.geometry().asPoint()
            self.x = point.x()
            self.y = point.y()
       
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 40,
            'END_CAP_STYLE': 2,  # Square
            'INPUT': outputs['drop_poly']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Drop_poly'] = processing.run('native:buffer', alg_params)
        outputs['Drop_poly']['OUTPUT'].setName('Drop_poly') 
        QgsProject.instance().addMapLayer(outputs['Drop_poly']['OUTPUT'])
       
        outputs['Temp_bore1'] = self.extract_by_location("LineString",self.bore_path, outputs['Drop_poly']['OUTPUT'])
 
        outputs['Tobis'] = self.extract_by_location("Point",self.tobis, outputs['Drop_poly']['OUTPUT'])
 
        outputs['Tobis'].setName('temptobis')
        QgsProject.instance().addMapLayer(outputs['Tobis'])
        
        outputs['drop_poly']['OUTPUT'].setName('tlayer')
        QgsProject.instance().addMapLayer(outputs['drop_poly']['OUTPUT'])
        outputs['House_dp'] = self.extract_by_expression('LineString', self.house_drops, "intersects($geometry, aggregate('tlayer', 'collect', $geometry))AND NOT touches($geometry, aggregate('tlayer', 'collect', $geometry))")
       
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'INPUT': outputs['Tobis'],
            'JOIN': outputs['House_dp'],
            'JOIN_FIELDS': [''],
            'PREDICATE': [0],  # intersect
            'SUMMARIES': [0],  # count
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Jtobis'] = processing.run('native:joinbylocationsummary', alg_params)
       
        layer = QgsProject.instance().mapLayersByName('tlayer')[0]
        QgsProject.instance().removeMapLayer(layer.id())
 
        outputs['Dtemp_bore1'] = self.dissolve("LineString",outputs['Temp_bore1'])
       
        alg_params = {
            'DESTINATION': outputs['Dtemp_bore1'],
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['Tobis'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Sltdt'] = processing.run('native:shortestline', alg_params)
 
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 7,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['Sltdt']['OUTPUT'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Bsltdt'] = processing.run('native:buffer', alg_params)
 
        alg_params = {
            'END_DISTANCE': 5,
            'INPUT': outputs['Dtemp_bore1'],
            'START_DISTANCE': 5,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Exdtemp_bore1'] = processing.run('native:extendlines', alg_params)
 
        outputs['J_buf_sl'] = self.join_by_location("Polygon", outputs['Bsltdt']['OUTPUT'], outputs['Jtobis']['OUTPUT'],'fid_count')
        outputs['Temp_daps1'] = self.extract_by_location("Point",self.daps, outputs['Dtemp_bore1'])
 
        alg_params = {
            'INPUT': outputs['Bsltdt']['OUTPUT'],
            'INTERSECT': outputs['Temp_daps1'],
            'PREDICATE': [2],  # disjoint
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Dsltdt'] = processing.run('native:extractbylocation', alg_params)
 
        outputs['Dapsltdt'] = self.extract_by_location("LineString",outputs['Sltdt']['OUTPUT'], outputs['Dsltdt']['OUTPUT'])
 
        alg_params = {
            'END_DISTANCE': 5,
            'INPUT': outputs['Dapsltdt'],
            'START_DISTANCE': 0,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Exdapsltdt'] = processing.run('native:extendlines', alg_params)
 
        alg_params = {
            'INPUT': outputs['Exdapsltdt']['OUTPUT'],
            'INPUT_FIELDS': [''],
            'INTERSECT': outputs['Exdtemp_bore1']['OUTPUT'],
            'INTERSECT_FIELDS': [''],
            'INTERSECT_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Temp_daps2'] = processing.run('native:lineintersections', alg_params)
 
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['Temp_daps1'],outputs['Temp_daps2']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Temp_daps'] = processing.run('native:mergevectorlayers', alg_params)
       
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 0.0001,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['Temp_daps']['OUTPUT'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Btemp_daps'] = processing.run('native:buffer', alg_params)
 
        alg_params = {
            'DESTINATION': self.parcel_layer,
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['Temp_daps']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Sldp'] = processing.run('native:shortestline', alg_params)
 
        alg_params = {
            'END_DISTANCE': 0,
            'INPUT': outputs['Sldp']['OUTPUT'],
            'START_DISTANCE': 5,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Exsldp'] = processing.run('native:extendlines', alg_params)
       
        alg_params = {
            'DEFAULT_DIRECTION': 2,  # Both directions
            'DEFAULT_SPEED': 50,
            'DIRECTION_FIELD': '',
            'END_POINTS': outputs['Temp_daps']['OUTPUT'],
            'INPUT': self.bore_path,
            'SPEED_FIELD': '',
            'START_POINT': f'{self.x}, {self.y}',
            'STRATEGY': 0,  # Shortest
            'TOLERANCE': 0,
            'VALUE_BACKWARD': '',
            'VALUE_BOTH': '',
            'VALUE_FORWARD': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['TSp'] = processing.run('native:shortestpathpointtolayer', alg_params)
        
        layer = outputs['TSp']['OUTPUT']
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
            'INPUT': outputs['Temp_daps']['OUTPUT'],
            'INTERSECT': output_layer,
            'PREDICATE': [6],  
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tempy_daps'] = processing.run('native:extractbylocation', alg_params)
        
        alg_params = {
            'INPUT': output_layer,
            'INTERSECT': outputs['Temp_daps']['OUTPUT'],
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
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['DeleteDuplicateGeometries'] = processing.run('native:deleteduplicategeometries', alg_params)
       
        alg_params = {
            'INPUT': outputs['DeleteDuplicateGeometries']['OUTPUT'],
            'INTERSECT': outputs['Drop_poly']['OUTPUT'],
            'PREDICATE': [6],  # are within
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['In_bore'] = processing.run('native:extractbylocation', alg_params)
 
        outputs['Reqbtemp_daps'] = self.extract_by_location("Polygon",outputs['Btemp_daps']['OUTPUT'], outputs['In_bore']['OUTPUT'])
 
        outputs['Daps'] = self.extract_by_location("Point",outputs['Temp_daps']['OUTPUT'], outputs['Reqbtemp_daps'])
           
        alg_params = {
            'DEFAULT_DIRECTION': 2,  # Both directions
            'DEFAULT_SPEED': 50,
            'DIRECTION_FIELD': '',
            'END_POINTS': outputs['Daps'],
            'INPUT': self.bore_path,
            'SPEED_FIELD': '',
            'START_POINT': f'{self.x}, {self.y}',
            'STRATEGY': 0,  # Shortest
            'TOLERANCE': 0,
            'VALUE_BACKWARD': '',
            'VALUE_BOTH': '',
            'VALUE_FORWARD': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Sp'] = processing.run('native:shortestpathpointtolayer', alg_params)
 
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'INPUT': outputs['In_bore']['OUTPUT'],
            'JOIN': outputs['Reqbtemp_daps'],
            'JOIN_FIELDS': [''],
            'PREDICATE': [0],  # intersect
            'SUMMARIES': [0],  # count
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Jin_bore'] = processing.run('native:joinbylocationsummary', alg_params)
        
        outputs['Rin_bore'] = self.extract_by_expression('LineString', outputs['Jin_bore']['OUTPUT'], '"X_count" > 1')
 
        outputs['Pori_daps'] = self.join_by_location("Point", outputs['Daps'], outputs['J_buf_sl'],'fid_count')
   
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 0.0001,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['Pori_daps'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['temp_Ori_daps'] = processing.run('native:buffer', alg_params)
       
        alg_params = {
            'FIELDS': ['Name'],
            'INPUT': outputs['temp_Ori_daps']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ttemp_Ori_daps'] = processing.run('native:removeduplicatesbyattribute', alg_params)
       
        outputs['Ori_daps'] = self.extract_by_expression('Polygon', outputs['ttemp_Ori_daps']['OUTPUT'], 'not ("TYPE" = \'DAP-DROP\' and  "fid_count" = 0)')
        outputs['Ori_daps'].setName('ori_daps') 
        QgsProject.instance().addMapLayer(outputs['Ori_daps'])
 
        outputs['Drin_bore'] = self.dissolve("LineString",outputs['Rin_bore'])
 
        alg_params = {
            'INPUT': outputs['Sp']['OUTPUT'],
            'INTERSECT': outputs['Drin_bore'],
            'PREDICATE': [4],  # touch
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Strt_lines'] = processing.run('native:extractbylocation', alg_params)
 
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['Rin_bore'],outputs['Strt_lines']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Tot_bore'] = processing.run('native:mergevectorlayers', alg_params)
        outputs['Tot_bore']['OUTPUT'].setName('tot_bore')
        QgsProject.instance().addMapLayer(outputs['Tot_bore']['OUTPUT'])
        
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
        fdh_label = feature['FDH_Name']
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle('Confirm Selection')
        msg_box.setText(f'Do you want to print the label: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            iface.mapCanvas().unsetMapTool(self)
            self.model_instance.label = label
            self.model_instance.fdhlabel = fdh_label
            self.model_instance.run()
           
model_instance = model("Default Label","Default fdh")
layer = QgsProject.instance().mapLayersByName('Drop Polygon')[0]
tool = SelectFeatureTool(layer,model_instance)
iface.mapCanvas().setMapTool(tool)