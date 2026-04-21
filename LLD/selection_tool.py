

class SelectFeatures():
    def __init__(self, label):
        self.label = label
        self.fdh_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
        self.outputs = {}
        # self.tobis = QgsProject.instance().mapLayersByName('Hexatronics Toby Box')[0]
        # self.fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        # self.house_drops = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        # self.drop_conduit = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        # self.dist_conduit = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        # self.daps = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        # self.access_structures = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
    
    def run(self):
        layers = QgsProject.instance().mapLayers().values()
        hexatronic_layers = set()
        for layer in layers:
            layer_name = layer.name().lower()  # Convert to lowercase for case-insensitive comparison
            if ("hexatronic" in layer_name or ("cabinet" in layer_name or "fdh" in layer_name)) and "areas" not in layer_name:
                hexatronic_layers.add(layer)
                
        # print(f"Found {len(hexatronic_layers)} matching layers:")
        # for layer in hexatronic_layers:
        #     print(f"{layer.name()}")
        
        alg_params = {
        'FIELD': 'label',
        'INPUT': self.fdh_layer,
        'OPERATOR': 0,
        'VALUE': self.label,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['ExtractByAttribute'] = processing.run('native:extractbyattribute', alg_params)
        distribution_areas = self.outputs['ExtractByAttribute']['OUTPUT']
        
        if not distribution_areas:
            print("Hexatronic distribution areas layer not found")
        else:
            print(f"Using distribution areas layer: {distribution_areas.name()}")
            root = QgsProject.instance().layerTreeRoot()
            fdh_group = QgsLayerTreeGroup(self.label)
            # root.addChildNode(fdh_group)
            root.insertChildNode(0, fdh_group)
            
            for source_layer in hexatronic_layers:
                
                result = processing.run("native:extractbylocation", {
                    'INPUT': source_layer,
                    'PREDICATE': [6],  # 0 = intersect
                    'INTERSECT': distribution_areas,
                    'OUTPUT':  QgsProcessing.TEMPORARY_OUTPUT
                })
                
                # Get the output layer
                extracted_layer = result['OUTPUT']
                
                # Skip if no features were extracted
                if extracted_layer.featureCount() == 0:
                    continue
                
                # Add a prefix to indicate this is an extracted layer
                extracted_name = f"{source_layer.name()}_copy"
                extracted_layer.setName(extracted_name)
                
                renderer = source_layer.renderer().clone()
                extracted_layer.setRenderer(renderer)
                
                # Add the layer to the project under the area group
                QgsProject.instance().addMapLayer(extracted_layer, False)
                fdh_group.addLayer(extracted_layer)
                
                print(f"Added extracted layer: {extracted_name} with {extracted_layer.featureCount()} features")

class SelectFeatureTool(QgsMapToolIdentifyFeature):
    def __init__(self, layer,model_instance):
        self.layer = layer
        self.model_instance = model_instance
        self.canvas = iface.mapCanvas()
        super().__init__(self.canvas)

    def canvasReleaseEvent(self, event):
        result = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst)
        if result: feature = result[0].mFeature
        label = feature['label']
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle('Confirm Selection')
        msg_box.setText(f'Do you want to proceed with the label: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            iface.mapCanvas().unsetMapTool(self)
            self.model_instance.label = label
            self.model_instance.run()

model_instance = SelectFeatures("Default Label")
layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
tool = SelectFeatureTool(layer,model_instance)
iface.mapCanvas().setMapTool(tool)