from qgis.PyQt.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from qgis.core import QgsProject, QgsMapLayerType, QgsFeature, QgsGeometry, QgsWkbTypes
from qgis.gui import QgsMapToolIdentifyFeature, QgsRubberBand
from qgis.utils import iface
from PyQt5.QtGui import QColor
from PyQt5.QtCore import Qt, QEventLoop

class LineSelectionDialog(QDialog):
    def __init__(self):
        super().__init__(iface.mainWindow())
        self.selected_line_id = None
        self.identify_tool = None
        self.result = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        self.line_id_label = QLabel("Selected Line ID: None")
        layout.addWidget(self.line_id_label)
        self.select_button = QPushButton("Enable Line Selection")
        self.select_button.clicked.connect(self.enable_selection)
        layout.addWidget(self.select_button)
        self.ok_button = QPushButton("OK")
        self.ok_button.clicked.connect(self.accept_selection)
        layout.addWidget(self.ok_button)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject_selection)
        layout.addWidget(self.cancel_button)
        self.setLayout(layout)

    def enable_selection(self):
        layer = QgsProject.instance().mapLayersByName('DumbHexatronicStreets')[0]
        if layer and layer.type() == QgsMapLayerType.VectorLayer:
            self.identify_tool = CustomIdentifyTool(iface.mapCanvas(), layer, self)
            iface.mapCanvas().setMapTool(self.identify_tool)

    def accept_selection(self):
        self.result = self.selected_line_id
        self.cleanup()
        self.close()

    def reject_selection(self):
        self.result = None
        self.cleanup()
        self.close()

    def cleanup(self):
        if self.identify_tool:
            self.identify_tool.cleanup()
        iface.mapCanvas().unsetMapTool(self.identify_tool)
        iface.mapCanvas().refresh()

class CustomIdentifyTool(QgsMapToolIdentifyFeature):
    def __init__(self, canvas, layer, dialog):
        super().__init__(canvas)
        self.canvas = canvas
        self.layer = layer
        self.dialog = dialog
        self.rubberBand = QgsRubberBand(canvas, QgsWkbTypes.LineGeometry)
        self.rubberBand.setColor(QColor(255, 0, 0))
        self.rubberBand.setWidth(2)

    def canvasReleaseEvent(self, event):
        results = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst)
        if results:
            print(results)
            self.featureIdentified(results[0].mFeature)
        else:
            # Clear selection if no feature is identified
            self.rubberBand.reset(QgsWkbTypes.LineGeometry)
            self.dialog.selected_line_id = None
            self.dialog.line_id_label.setText("Selected Line ID: None")

    def featureIdentified(self, feature):
        if feature.isValid():
            self.rubberBand.reset(QgsWkbTypes.LineGeometry)
            geom = feature.geometry()
            if geom:
                self.rubberBand.setToGeometry(geom, self.layer)
                self.rubberBand.show()
                
            if 'lineid' in feature.fields().names():
                selected_line_id = feature.attribute("lineid")
            else:
                selected_line_id = feature.id()
            
            self.dialog.selected_line_id = selected_line_id
            self.dialog.line_id_label.setText(f"Selected Line ID: {selected_line_id}")
            
            # Refresh the canvas to show the highlight
            self.canvas.refresh()

    def deactivate(self):
        self.cleanup()
        super().deactivate()

    def cleanup(self):
        self.rubberBand.reset(QgsWkbTypes.LineGeometry)
        self.canvas.refresh()

def custom_dialog():
    dialog = LineSelectionDialog()
    loop = QEventLoop()
    dialog.finished.connect(loop.quit)
    dialog.show()
    loop.exec_()
    return dialog.result