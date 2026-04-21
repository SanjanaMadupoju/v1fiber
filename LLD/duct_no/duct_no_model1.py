class model():
    def __init__(self, label):
        self.label = label
        self.fdh_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
        self.daps = QgsProject.instance().mapLayersByName('Hexatronics Toby Box')[0]
        self.fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        self.high = QgsProject.instance().mapLayersByName('highway')[0]
        self.address =  QgsProject.instance().mapLayersByName('Hexatronics Addresses')[0]
        self.house_drops = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        self.dist_cond = QgsProject.instance().mapLayersByName('Hexatronics Distribution Conduit')[0]
        self.dp_cond = QgsProject.instance().mapLayersByName('Hexatronics Drop Conduit')[0]
        self.dp_boun = QgsProject.instance().mapLayersByName('Hexatronics Drop Boundaries')[0]
 
    def run(self):
        outputs = {}
        
        drop_layer = QgsVectorLayer("MultiPolygon?crs=" + self.dp_boun.crs().authid(), "Joined", "memory")
        drop_layer.startEditing()
        data_provider = drop_layer.dataProvider()
        new_field = QgsField("route", QVariant.String)
        drop_layer.addAttribute(new_field)
        drop_layer.updateFields()
        drop_layer.commitChanges()
        new_feature = QgsFeature()
        new_feature.setGeometry(self.label.geometry())  
        rtnum = self.label['DA_ID']  
        rtnum = "R" + str(rtnum)[-1]  
        new_feature.setAttributes([rtnum])  
        data_provider.addFeatures([new_feature])
        drop_layer.commitChanges()
        drop_layer.triggerRepaint()
        drop_layer.setName('drop')
        QgsProject.instance().addMapLayer(drop_layer)

        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': self.high,
            'OPERATION': '',
            'TARGET_CRS': 'ProjectCrs',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['high'] = processing.run('native:reprojectlayer', alg_params)
        outputs['high']['OUTPUT'].setName('highway_rt')
        QgsProject.instance().addMapLayer(outputs['high']['OUTPUT'])
        
        alg_params = {
            'INPUT': self.daps,
            'INTERSECT': drop_layer,
            'PREDICATE': [0],  # contain
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tobis'] = processing.run('native:extractbylocation', alg_params)
        
        outputs['tobis']['OUTPUT'].startEditing()
        field_index = outputs['tobis']['OUTPUT'].fields().indexOf('deployment')
        outputs['tobis']['OUTPUT'].dataProvider().changeAttributeValues({feature.id(): {field_index: None} for feature in outputs['tobis']['OUTPUT'].getFeatures()})
        outputs['tobis']['OUTPUT'].commitChanges()
        # QgsProject.instance().addMapLayer(outputs['tobis']['OUTPUT'])

        if "fetidd" not in [field.name() for field in self.address.fields()]:
            self.address.startEditing()
            new_field = QgsField("fetidd", QVariant.Int)
            self.address.addAttribute(new_field)
            self.address.updateFields()
            
            for feature in self.address.getFeatures():
                feature['fetidd'] = feature.id()
                self.address.updateFeature(feature)
            self.address.commitChanges()
    
        alg_params = {
            'INPUT': self.address,
            'INTERSECT': drop_layer,
            'PREDICATE': [0],  # contain
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['add'] = processing.run('native:extractbylocation', alg_params)
        outputs['add'] = outputs['add']['OUTPUT']
        outputs['add'].setName('add')
        
        outputs['add'].startEditing()
        new_field = QgsField("fetid", QVariant.Int)
        outputs['add'].addAttribute(new_field)
        outputs['add'].updateFields()
       
        for feature in outputs['add'].getFeatures():
            feature['fetid'] = feature.id()
            outputs['add'].updateFeature(feature)
        outputs['add'].commitChanges()
        QgsProject.instance().addMapLayer(outputs['add'])
        
        t_layer = QgsVectorLayer("Point?crs=" + self.fdh_layer.crs().authid(), "Joined", "memory")
        data_provider = t_layer.dataProvider()
        new_feature = QgsFeature(next(outputs['tobis']['OUTPUT'].getFeatures(), None))
        data_provider.addFeatures([new_feature])
        outputs['fdh_poly'] = self.extract_by_location( 'MultiPolygon', self.fdh_layer, t_layer)
       
        alg_params = {
            'INPUT': self.dp_cond,
            'INTERSECT': drop_layer,
            'PREDICATE': [0],  # contain
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['dp_cond'] = processing.run('native:extractbylocation', alg_params)
        outputs['dp_cond'] = outputs['dp_cond']['OUTPUT']
        # QgsProject.instance().addMapLayer(outputs['dp_cond'])
       
        alg_params = {
            'INPUT': self.dist_cond,
            'INTERSECT': outputs['fdh_poly'],
            'PREDICATE': [0],  # contain
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['dist_cond'] = processing.run('native:extractbylocation', alg_params)
        outputs['dist_cond'] = outputs['dist_cond']['OUTPUT']
       
        outputs['fdh_point'] = self.extract_by_location( 'Point', self.fdh, outputs['fdh_poly'])
        outputs['fdh_point'].setName('fdh')
        QgsProject.instance().addMapLayer(outputs['fdh_point'])
       
        rtnum= self.label['DA_ID']
        rtnum ="RT" + rtnum[-1] + "%"
       
        alg_params = {
        'EXPRESSION': f'"ELEMENTID" LIKE \'{rtnum}\'',
        'INPUT':outputs['dist_cond'] ,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['dist_cond'] = processing.run('native:extractbyexpression', alg_params)
       
        # Merge vector layers
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['dp_cond'],outputs['dist_cond']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['rt'] = processing.run('native:mergevectorlayers', alg_params)
        outputs['rt']['OUTPUT'].setName('tot_bore')
        QgsProject.instance().addMapLayer(outputs['rt']['OUTPUT'])
       
        alg_params = {
            'INPUT': outputs['rt']['OUTPUT'],
            'INPUT_FIELDS': [''],
            'INTERSECT': outputs['rt']['OUTPUT'],
            'INTERSECT_FIELDS': [''],
            'INTERSECT_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['LineIntersections'] = processing.run('native:lineintersections', alg_params)
       
        alg_params = {
            'INPUT': outputs['LineIntersections']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['DeleteDuplicateGeometries'] = processing.run('native:deleteduplicategeometries', alg_params)
       
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 1,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['DeleteDuplicateGeometries']['OUTPUT'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['dl'] = processing.run('native:buffer', alg_params)
       
        alg_params = {
            'INPUT': outputs['tobis']['OUTPUT'],
            'INTERSECT': outputs['dl']['OUTPUT'],
            'PREDICATE': [2],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['nonintertobi'] = processing.run('native:extractbylocation', alg_params)
       
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['DeleteDuplicateGeometries']['OUTPUT'],outputs['nonintertobi']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tobis'] = processing.run('native:mergevectorlayers', alg_params)
       
        outputs['tobis']['OUTPUT'].startEditing()
        for feature in outputs['tobis']['OUTPUT'].getFeatures():
            feature['ACL_ID'] = feature.id()
            outputs['tobis']['OUTPUT'].updateFeature(feature)
        outputs['tobis']['OUTPUT'].commitChanges()
       
        outputs['drops'] = self.join_by_location("LineString", self.house_drops, outputs['add'], 'fetid')
       
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'INPUT': outputs['tobis']['OUTPUT'],
            'JOIN': outputs['drops'],
            'JOIN_FIELDS': ['fetid'],
            'PREDICATE': [0],  # intersect
            'SUMMARIES': [0],  # count
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tobis'] = processing.run('native:joinbylocationsummary', alg_params)
       
        outputs['tobis'] = self.join_by_location("Point", outputs['tobis']['OUTPUT'], outputs['drops'], 'fetid')
       
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'FIELD': 'ACL_ID',
            'FIELDS_TO_COPY': ['fetid'],
            'FIELD_2': 'ACL_ID',
            'INPUT': outputs['tobis'],
            'INPUT_2': outputs['tobis'],
            'METHOD': 1,  # Take attributes of the first matching feature only (one-to-one)
            'PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['t1'] = processing.run('native:joinattributestable', alg_params)
       
        alg_params = {
        'EXPRESSION': '"fetid" != "fetid_2"',
        'INPUT':outputs['t1']['OUTPUT'] ,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['t2'] = processing.run('native:extractbyexpression', alg_params)
       
        alg_params = {
            'INPUT': outputs['t1']['OUTPUT'],
            'INTERSECT': outputs['t2']['OUTPUT'],
            'PREDICATE': [2],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['t3'] = processing.run('native:extractbylocation', alg_params)
       
        # Merge vector layers
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['t2']['OUTPUT'],outputs['t3']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['pts_rt'] = processing.run('native:mergevectorlayers', alg_params)
        outputs['pts_rt']['OUTPUT'].setName('ori_daps')
        QgsProject.instance().addMapLayer(outputs['pts_rt']['OUTPUT'])
       
       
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
        msg_box.setText(f'Do you want to continue with {label['DA_ID']}?')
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