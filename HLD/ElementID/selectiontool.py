from qgis.core import QgsProject
from qgis.PyQt.QtWidgets import QAction, QMessageBox
from qgis.gui import QgsMapToolIdentifyFeature
import sys
sys.path.append('C:/ACLTel/V1Fiber/qgis-automation/com/accolite/v1fiber/HLD/ElementID')
import traceback
import importlib
import cc 
importlib.reload(cc)
from cc import conduit

class Name:
    def __init__(self, iface):
        self.iface = iface   
        self.conduit = None  
        self.tool = None  
        self.tool1 = None
        self.drop_name = None
        self.fdh_name = None

    def run(self,model):
        drop_poly = QgsProject.instance().mapLayersByName('Drop Polygon')[0]
        self.tool1 = SelectFeatureTool1(drop_poly,model,self.iface)
        self.iface.mapCanvas().setMapTool(self.tool1)
    
    def merge_layer(self):
        tot_bore_layer = QgsProject.instance().mapLayersByName('Distribution Conduit')[0]
        drop_layer = QgsProject.instance().mapLayersByName('Drop Conduit')[0]
        fdh = QgsProject.instance().mapLayersByName('FDH')[0]
        drop_poly = QgsProject.instance().mapLayersByName('Drop Polygon')[0]
  
        if self.drop_name != None and self.fdh_name != None:
                          
            alg_params = {
                'FIELD': 'Name',
                'INPUT': fdh,
                'OPERATOR': 0,  
                'VALUE': self.fdh_name,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            fdh_layer = processing.run('native:extractbyattribute', alg_params)
            alg_params = {
                'FIELD': 'Name',
                'INPUT': tot_bore_layer,
                'OPERATOR': 0,  
                'VALUE': self.drop_name,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            dist = processing.run('native:extractbyattribute', alg_params)
            alg_params = {
                'FIELD': 'Name',
                'INPUT': drop_layer,
                'OPERATOR': 0,  
                'VALUE': self.drop_name,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            drop = processing.run('native:extractbyattribute', alg_params)   
            alg_params = {
                'CRS': None,
                'LAYERS': [dist['OUTPUT'],drop['OUTPUT']],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            merge = processing.run('native:mergevectorlayers', alg_params)

            merge['OUTPUT'].startEditing()
            fid_field = QgsField('fid', QVariant.Int)
            merge['OUTPUT'].dataProvider().addAttributes([fid_field])
            merge['OUTPUT'].updateFields()
            for feature in merge['OUTPUT'].getFeatures():
                feature['fid'] = feature.id() 
                merge['OUTPUT'].updateFeature(feature)
            merge['OUTPUT'].commitChanges()
            merge['OUTPUT'].setName('merge_bore')
            QgsProject.instance().addMapLayer(merge['OUTPUT'])
            alg_params = {
                'INPUT': merge['OUTPUT'],
                'START_DISTANCE': 5,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            extend = processing.run('native:extendlines', alg_params)

            alg_params = {
                'DISSOLVE': False,
                'DISTANCE': 1,
                'END_CAP_STYLE': 0,  
                'INPUT': extend['OUTPUT'],
                'JOIN_STYLE': 0,  
                'MITER_LIMIT': 2,
                'SEGMENTS': 5,
                'SEPARATE_DISJOINT': False,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            buffer = processing.run('native:buffer', alg_params)

            msg_box = QMessageBox()
            msg_box.setWindowTitle(f"Confirmation")
            msg_box.setText(f"Does this conduit passes through Feeder Fiber core route?")
            msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
            msg_box.setWindowModality(Qt.NonModal)
            msg_box.show()
            response = msg_box.exec_()
            self.conduit = conduit()
            if response == QMessageBox.Yes:         
                layer = QgsProject.instance().mapLayersByName('merge_bore')[0]
                self.tool = SelectFeatureTool(layer,self.conduit,buffer,fdh_layer['OUTPUT'],merge,tot_bore_layer,drop_layer,self.iface)
                self.iface.mapCanvas().setMapTool(self.tool)
            else:
                self.conduit.run(buffer['OUTPUT'],fdh_layer['OUTPUT'],merge,tot_bore_layer,drop_layer)
        else:
            print("select drop polygon")
                
class SelectFeatureTool(QgsMapToolIdentifyFeature):
    def __init__(self, layer,conduit,buffer,fdh,merge,tot_bore_layer,drop_layer,iface):
        self.layer = layer
        self.conduit = conduit
        self.buffer = buffer
        self.fdh = fdh
        self.merge = merge
        self.tot_bore_layer = tot_bore_layer
        self.drop_layer = drop_layer
        self.canvas = iface.mapCanvas()
        super().__init__(self.canvas)
    
    def canvasReleaseEvent(self, event):
        result = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst)
        if result: feature = result[0].mFeature
        label = feature.id()
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle('Confirm Selection')
        msg_box.setText(f'is Feature id is: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            self.canvas.unsetMapTool(self)
            print(label)
            self.conduit.nid = int(label)
            self.conduit.run(self.buffer['OUTPUT'],self.fdh,self.merge,self.tot_bore_layer,self.drop_layer)
            
class SelectFeatureTool1(QgsMapToolIdentifyFeature):
    def __init__(self, layer,model,iface):
        self.layer = layer
        self.model = model
        self.canvas = iface.mapCanvas()
        super().__init__(self.canvas)
    
    def canvasReleaseEvent(self, event):
        result = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst)
        if result: feature = result[0].mFeature
        label = feature['Name']
        fdh_name = feature['FDH_Name']
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setWindowTitle('Confirm Selection')
        msg_box.setText(f'is label is: {label}?')
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = msg_box.exec_()
        if result == QMessageBox.Ok:
            self.canvas.unsetMapTool(self)
            print(label)
            self.model.drop_name = label
            self.model.fdh_name = fdh_name
            self.model.merge_layer()
            
model = Name(iface)
model.run(model)