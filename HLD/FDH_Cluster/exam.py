from qgis.PyQt.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from qgis.core import QgsProject, QgsMapLayerType
from qgis.gui import QgsMapToolIdentifyFeature
from qgis.utils import iface
from PyQt5.QtCore import QEventLoop

class CustomDialog(QDialog):
    def __init__(self, layer_name):
        super().__init__(iface.mainWindow())
        self.layer_name = layer_name
        self.setup_ui()
        self.identify_tool = None
        self.selected_ids = []
        self.current_id = None
        self.result = None  

    def setup_ui(self):
        layout = QVBoxLayout()
        self.layer_name_label = QLabel(f"Layer Name: {self.layer_name}")
        self.layer_type_label = QLabel("Layer Type: Points")
        self.layer_crs_label = QLabel("Layer CRS: EPSG:4326 - WGS 84")
        self.current_id_label = QLabel("Current Selected ID: None")
        self.selected_ids_label = QLabel("Selected Point IDs: None")

        layout.addWidget(self.layer_name_label)
        layout.addWidget(self.layer_type_label)
        layout.addWidget(self.layer_crs_label)
        layout.addWidget(self.current_id_label)
        layout.addWidget(self.selected_ids_label)

        self.select_button = QPushButton("Enable Point Selection")
        self.select_button.clicked.connect(self.enable_selection)
        layout.addWidget(self.select_button)

        self.polygon_button = QPushButton("Select by Polygon")
        self.polygon_button.clicked.connect(self.enable_polygon_selection)
        layout.addWidget(self.polygon_button)

        self.add_button = QPushButton("Add Selected ID")
        self.add_button.clicked.connect(self.add_selected_id)
        layout.addWidget(self.add_button)

        self.ok_button = QPushButton("OK")
        self.ok_button.clicked.connect(self.ok_clicked)
        layout.addWidget(self.ok_button)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.cancel_clicked)
        layout.addWidget(self.cancel_button)

        self.setLayout(layout)

    def enable_selection(self):
        layer = QgsProject.instance().mapLayersByName(self.layer_name)[0]
        if layer and layer.type() == QgsMapLayerType.VectorLayer:
            self.identify_tool = QgsMapToolIdentifyFeature(iface.mapCanvas())
            self.identify_tool.setLayer(layer)
            self.identify_tool.featureIdentified.connect(self.feature_identified)
            iface.mapCanvas().setMapTool(self.identify_tool)

    def feature_identified(self, feature):
        if feature.isValid():
            self.current_id = str(feature.attribute("acl_id") if 'acl_id' in feature.fields().names() else feature.id())
            self.current_id_label.setText(f"Current Selected ID: {self.current_id}")

    def enable_polygon_selection(self):
        layer = QgsProject.instance().mapLayersByName(self.layer_name)[0]
        if layer and layer.type() == QgsMapLayerType.VectorLayer:
            iface.actionSelectPolygon().trigger()
            iface.mapCanvas().setCurrentLayer(layer)
            iface.mapCanvas().selectionChanged.connect(self.handle_polygon_selection)

    def handle_polygon_selection(self, layer):
        if layer.name() == self.layer_name:
            features = layer.selectedFeatures()
            if features:
                feature_ids = [str(feature.attribute("acl_id") if 'acl_id' in feature.fields().names() else feature.id()) for feature in features]
                self.current_id = ', '.join(feature_ids)
                self.current_id_label.setText(f"Current Selected ID: {self.current_id}")

    def add_selected_id(self):
        if self.current_id:
            new_ids = [int(fid.strip()) for fid in str(self.current_id).split(',')]
            for fid in new_ids:
                if fid not in self.selected_ids:
                    self.selected_ids.append(fid)
            self.update_selected_ids_label()
        else:
            print("No new ID to add or ID already selected")

    def update_selected_ids_label(self):
        csv_format = ', '.join(map(str, self.selected_ids)) if self.selected_ids else "None"
        self.selected_ids_label.setText(f"Selected Point IDs: {csv_format}")

    def ok_clicked(self):
        self.result = ','.join(map(str, self.selected_ids)) if self.selected_ids else 'No IDs selected'
        self.close()  

    def cancel_clicked(self):
        self.result = 'Cancelled'
        self.close() 

def open_custom_dialog(layer_name):
    dialog = CustomDialog(layer_name)
    loop = QEventLoop()  
    dialog.finished.connect(loop.quit) 
    dialog.show()
    loop.exec_() 
    return dialog.result