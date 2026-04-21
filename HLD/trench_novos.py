class Trench():
    def __init__(self, name):
        self.name = name
        self.outputs = {}
        self.tobis = QgsProject.instance().mapLayersByName('Flower Pot')[0]
        self.bore_path = QgsProject.instance().mapLayersByName('Bore path')[0]
        self.daps = QgsProject.instance().mapLayersByName('Duct Access Points')[0]
        self.fdh_layer = QgsProject.instance().mapLayersByName('FDH polygon')[0]
       
       
    def get_user_input(self, prompt):
        """Get area label input from user"""
        dialog = QInputDialog()
        dialog.setWindowTitle("Input")
        dialog.setLabelText(prompt)
        dialog.setInputMode(QInputDialog.TextInput)
        input_value = dialog.textValue() if dialog.exec_() else None
        return input_value
   
    def run(self,):
        alg_params = {
            'DESTINATION': self.bore_path,
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': self.tobis,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['Sl1'] = processing.run('native:shortestline', alg_params)
 
        # fsl1
        alg_params = {
            'INPUT': self.outputs['Sl1']['OUTPUT'],
            'METHOD': 1,  # Structure
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['Fsl1'] = processing.run('native:fixgeometries', alg_params)
 
        # Buffer
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 5,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': self.outputs['Fsl1']['OUTPUT'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['Buffer'] = processing.run('native:buffer', alg_params)
 
        # bExtend lines
        alg_params = {
            'END_DISTANCE': 10,
            'INPUT': self.bore_path,
            'START_DISTANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['BextendLines'] = processing.run('native:extendlines', alg_params)
 
        # Extract by location
        alg_params = {
            'INPUT': self.outputs['Buffer']['OUTPUT'],
            'INTERSECT': self.daps,
            'PREDICATE': [2],  # disjoint
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
 
        # diff
        alg_params = {
            'INPUT': self.outputs['Fsl1']['OUTPUT'],
            'INTERSECT': self.outputs['ExtractByLocation']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['Diff'] = processing.run('native:extractbylocation', alg_params)
       
        # sExtend lines
        alg_params = {
            'END_DISTANCE': 10,
            'INPUT': self.outputs['Diff']['OUTPUT'],
            'START_DISTANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['SextendLines'] = processing.run('native:extendlines', alg_params)
 
        # Line intersections
        alg_params = {
            'INPUT': self.outputs['BextendLines']['OUTPUT'],
            'INPUT_FIELDS': [''],
            'INTERSECT': self.outputs['SextendLines']['OUTPUT'],
            'INTERSECT_FIELDS': [''],
            'INTERSECT_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['LineIntersections'] = processing.run('native:lineintersections', alg_params)
 
        # Merge vector layers
        alg_params = {
            'CRS': None,
            'LAYERS': [self.daps, self.outputs['LineIntersections']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['MergeVectorLayers'] = processing.run('native:mergevectorlayers', alg_params)
 
        # Shortest line between features
        alg_params = {
            'DESTINATION': self.outputs['MergeVectorLayers']['OUTPUT'],
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': self.tobis,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['ShortestLineBetweenFeatures'] = processing.run('native:shortestline', alg_params)
        self.outputs['ShortestLineBetweenFeatures']['OUTPUT'].setName('temp trench')
        QgsProject.instance().addMapLayer( self.outputs['ShortestLineBetweenFeatures']['OUTPUT'])
       
    def runFdh(self,):
        #extract by location
        alg_params = {
        'FIELD': 'Name',
        'INPUT': self.fdh_layer,
        'OPERATOR': 0,
        'VALUE': self.name,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['ExtractByAttribute'] = processing.run('native:extractbyattribute', alg_params)
        base_layer = self.outputs['ExtractByAttribute']['OUTPUT']
       
        alg_params = {
            'INPUT': self.tobis,
            'INTERSECT': base_layer,
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['exe'] = processing.run('native:extractbylocation', alg_params)
        self.tobis = self.outputs['exe']['OUTPUT']
       
        # Extract by location
        alg_params = {
            'INPUT': self.daps,
            'INTERSECT': base_layer,
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        self.outputs['exe1'] = processing.run('native:extractbylocation', alg_params)
        self.daps = self.outputs['exe1']['OUTPUT']
        self.run()
 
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
        msg_box.setText(f'Do you want to work on the fdh: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            iface.mapCanvas().unsetMapTool(self)
            self.model_instance.name = label
            self.model_instance.runFdh()
 
model_instance = Trench("Default Label")
options = ["FDH", "OLT"]
selected_option, ok = QInputDialog.getItem(
    None, "Select Layer Type", "What do you want to work on?", options, 0, False
)
if ok and selected_option:
    if selected_option == "FDH":
        layer = QgsProject.instance().mapLayersByName('FDH polygon')[0]
        tool = SelectFeatureTool(layer,model_instance)
        iface.mapCanvas().setMapTool(tool)
       
    elif selected_option == "OLT":
        model_instance.run()