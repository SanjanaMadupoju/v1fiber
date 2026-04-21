from qgis.PyQt.QtWidgets import (
    QDialog, 
    QVBoxLayout, 
    QLabel, 
    QPushButton, 
    QFileDialog, 
    QMessageBox # Add this import
)
from qgis.PyQt.QtCore import QEventLoop, Qt
from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsProject, 
    QgsVectorLayer, 
    QgsProcessingFeedback,
    QgsApplication,
    QgsProcessing,
    QgsFields,
    QgsFeature,
    QgsSymbol,
    QgsRendererCategory,
    QgsCategorizedSymbolRenderer,
    QgsFeatureRequest,
    QgsExpression
)
from qgis.utils import iface
import sys
sys.path.append('C:/ACLTel/V1Fiber/qgis-automation/com/accolite/v1fiber/HLD/FDH_Cluster')
import importlib
import random
import exam
importlib.reload(exam)
from exam import open_custom_dialog

class CustomDialog(QDialog):
    def __init__(self, result, clusterid, point_layer_name):
        super().__init__()
        self.result = None
        self.insert_path = None
        self.delete_path = None
        self.setup_ui()
        self.arr = result
        self.clusterid = clusterid
        self.point_layer_name = point_layer_name

    def setup_ui(self):
        self.setWindowTitle("Data Management")
        # self.setWindowModality(Qt.ApplicationModal)
        self.setWindowModality(Qt.WindowModal)
        self.resize(300, 200)

        layout = QVBoxLayout()

        # Buttons
        insert_btn = QPushButton("Insert")
        delete_btn = QPushButton("Delete")
        ok_btn = QPushButton("OK")

        # Connect buttons to methods
        insert_btn.clicked.connect(self.on_insert)
        delete_btn.clicked.connect(self.on_delete)
        ok_btn.clicked.connect(self.on_ok)

        # Add widgets to layout
        layout.addWidget(insert_btn)
        layout.addWidget(delete_btn)
        layout.addWidget(ok_btn)

        self.setLayout(layout)
        self.hide()  # Initially hide the dialog

    def on_insert(self):
        print("Inserted:")
        
        self.hide()
        msg_box = QMessageBox()
        msg_box.setWindowTitle("Insertion of Points")
        msg_box.setText("do you want to insert points?")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
        msg_box.setWindowModality(Qt.NonModal)
        msg_box.show()
        response = msg_box.exec_()
        if response == QMessageBox.Yes:
            status = open_custom_dialog(f"{self.point_layer_name}")
            insert = status.split(",")
            print(insert)
            if not (insert[0] == 'Cancelled'):
                self.get_insert_query(insert, self.clusterid)
                for a in insert:
                    self.arr.append(int(a))
        self.show()
    
    def get_insert_query(self, acl_ids, fid):
        acl_ids_str = ', '.join(map(str, acl_ids))
        layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0]  
        slayer = QgsProject.instance().mapLayersByName(f"{self.point_layer_name}")[0]  
        target_provider = layer.dataProvider()
        layer.startEditing()
        features_to_add = []
        request = QgsFeatureRequest(QgsExpression(f'"acl_id" IN ({acl_ids_str})'))
        for source_feature in slayer.getFeatures(request):
            new_feature = QgsFeature()
            new_feature.setGeometry(source_feature.geometry()) 
            attributes = source_feature.attributes() 
            attributes.append(fid)  
            new_feature.setAttributes(attributes)
            features_to_add.append(new_feature)
        if features_to_add:
            target_provider.addFeatures(features_to_add)
            layer.updateExtents()
        layer.commitChanges()
        layer.triggerRepaint()
        self.update_layer_categorization(layer)
    
    def delete_points(self, fid, name):
        acl_ids_str = ', '.join(map(str, fid))
        layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0] 
        layer.startEditing()
        target_provider = layer.dataProvider()
        features_to_delete = []
        request = QgsFeatureRequest(QgsExpression(f'"acl_id" IN ({acl_ids_str})'))
        for source_feature in layer.getFeatures(request):
            features_to_delete.append(source_feature.id())
        if features_to_delete:
            target_provider.deleteFeatures(features_to_delete)
            layer.updateExtents() 
        layer.commitChanges()
        layer.triggerRepaint() 
        self.update_layer_categorization(layer)

    def update_layer_categorization(self, layer):
        unique_fids = set(feature['fid'] for feature in layer.getFeatures())
        
        categories = []
        
        for fid in unique_fids:
            symbol = QgsSymbol.defaultSymbol(layer.geometryType())
            color = QColor(
                random.randint(0, 255), 
                random.randint(0, 255), 
                random.randint(0, 255)
            )
            symbol.setColor(color)
            
            category = QgsRendererCategory(fid, symbol, str(fid))
            categories.append(category)
        
        # Create and set the new categorized renderer
        renderer = QgsCategorizedSymbolRenderer('fid', categories)
        layer.setRenderer(renderer)
        
        layer.triggerRepaint()
        iface.layerTreeView().refreshLayerSymbology(layer.id())
    
    def on_delete(self):
        print("Deleted:")
        # Hide current dialog
        self.hide()
        
        msg_box = QMessageBox()
        msg_box.setWindowTitle("Deletion of Points")
        msg_box.setText("do you want to delete points?")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
        msg_box.setWindowModality(Qt.NonModal)
        
        # Show the message box
        response = msg_box.exec_()
        if response == QMessageBox.Yes:
            status = open_custom_dialog("FDHClusterPoints")
            if not (status[0]=='Cancelled'):
                delete = status.split(",")
                result_layer = self.delete_points(delete, "acl_id")
                for a in delete:
                    # result_layer = self.delete_points(a, "acl_id")
                    self.arr.remove(int(a))
        self.show()

    def on_ok(self):
        print("Completed")
        self.result = {
            'insert_path': self.insert_path,
            'delete_path': self.delete_path,
            'arr' : self.arr
        }
        self.accept()

def open_custom_dialogg(result, clusterid, point_layer_name):
    dialog = CustomDialog(result,clusterid, point_layer_name)
    loop = QEventLoop()
    dialog.finished.connect(loop.quit)
    dialog.show()
    loop.exec_()
    return dialog.result

def your_method(layer_name, result, clusterid, point_layer_name):
    
    resultt = open_custom_dialogg(result,clusterid, point_layer_name)
    if resultt:
        # Process the selected paths
        insert_path = resultt.get('insert_path')
        delete_path = resultt.get('delete_path')
        arr = resultt.get('arr')
        
        if insert_path:
            print(f"Insert file selected: {insert_path}")
        
        if delete_path:
            print(f"Delete file selected: {delete_path}")
        if arr:
            print(f'arr is {arr}')
        
        print("Next step")
        return arr
    else:
        print("Dialog cancelled")
        return None