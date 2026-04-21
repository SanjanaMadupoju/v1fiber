
from qgis.core import QgsProject, QgsFeatureRequest, QgsPointXY, QgsGeometry, QgsField
from qgis.PyQt.QtWidgets import QInputDialog, QMessageBox
from qgis.PyQt.QtCore import QVariant
from collections import deque, defaultdict
from typing import Dict, List, Set, Tuple, Optional
import logging
from shapely import wkb
from rtree import index
from math import atan2, degrees
import random

class conduit:
    def __init__(self):
        self.highway = QgsProject.instance().mapLayersByName('highway')[0]
        self.visited_lines = set()
        self.visited_daps = set()
        self.line_map = {}
        self.line_pairs = {}
        self.fdhlines = []
    
    def runconduit(self,tot_bore_layer,ori_daps_layer,fdh_layer):
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': ori_daps_layer,
            'REFERENCE_LAYER': tot_bore_layer,
            'TOLERANCE': 20,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['snapdaps'] = processing.run('native:snapgeometries', alg_params)

        alg_params = {
            'INPUT': tot_bore_layer,
            'INPUT_FIELDS': [''],
            'INTERSECT': tot_bore_layer,
            'INTERSECT_FIELDS': [''],
            'INTERSECT_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['LineIntersections'] = processing.run('native:lineintersections', alg_params)
        
        alg_params = {
            'INPUT': outputs['LineIntersections']['OUTPUT'],
            'INTERSECT': outputs['snapdaps']['OUTPUT'],
            'PREDICATE': [2],  # disjoint
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['leftdaps'] = processing.run('native:extractbylocation', alg_params)
        layer = outputs['leftdaps']['OUTPUT']
        layer.startEditing()
        # with edit(layer):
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
        outputs['DeleteDuplicateGeometries'] = processing.run('native:deleteduplicategeometries', alg_params)
        
        alg_params = {
            'DESTINATION': self.highway,
            'DISTANCE': None,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': outputs['DeleteDuplicateGeometries']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Sltdt'] = processing.run('native:shortestline', alg_params)
        
        alg_params = {
            'END_DISTANCE': 10,
            'INPUT': outputs['Sltdt']['OUTPUT'],
            'START_DISTANCE': 10,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtendLines'] = processing.run('native:extendlines', alg_params)
        
        alg_params = {
            'INPUT': tot_bore_layer,
            'LINES': outputs['ExtendLines']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
        
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['SplitWithLines']['OUTPUT'],
            'REFERENCE_LAYER':  outputs['SplitWithLines']['OUTPUT'],
            'TOLERANCE': 2,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['tot_bore'] = processing.run('native:snapgeometries', alg_params)
        
        alg_params = {
            'CRS': None,
            'LAYERS': [outputs['snapdaps']['OUTPUT'],layer],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ori_daps'] = processing.run('native:mergevectorlayers', alg_params)
        
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 1,
            'END_CAP_STYLE': 0,  # Round
            'INPUT': outputs['ori_daps']['OUTPUT'],
            'JOIN_STYLE': 0,  # Round
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['daps'] = processing.run('native:buffer', alg_params)
        
        self.run(outputs['tot_bore']['OUTPUT'],outputs['daps']['OUTPUT'],fdh_layer)
    
    def run(self,tot_bore_layer,ori_daps_layer,fdh_layer):
        QgsProject.instance().addMapLayer(tot_bore_layer)
        fdh_feature = next(fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                self.visited_lines.add(bore.id())
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                self.fdhlines.append(bore.id())
                self.recursion(bore,ori_daps_layer,tot_bore_layer)
        print(self.line_map)
        print(self.line_pairs)
        for bore in self.fdhlines:
            k = self.traversal(bore,tot_bore_layer,fdh_point)
            print(k)
        print(self.line_map)
        # QgsProject.instance().addMapLayer(tot_bore_layer)
        self.create_layer(tot_bore_layer)
        
    def create_layer(self, bore_layer):
        layer = QgsVectorLayer('LineString?crs=' + bore_layer.crs().authid(), 'Temp Distribution Conduit', 'memory')
        pr = layer.dataProvider()
        pr.addAttributes([QgsField('OLT_Name', QVariant.String),QgsField('Name', QVariant.String),
                    QgsField('TYPE', QVariant.String),QgsField('LENGTH', QVariant.String),QgsField('From', QVariant.String),QgsField('To', QVariant.String)])
        layer.updateFields()
        
        layer1 = QgsVectorLayer('LineString?crs=' + bore_layer.crs().authid(), 'Temp Drop Conduit', 'memory')
        pr1 = layer1.dataProvider()
        pr1.addAttributes([QgsField('OLT_Name', QVariant.String),QgsField('Name', QVariant.String),QgsField('FDA_Name', QVariant.String),QgsField('FDH_Name', QVariant.String),
                    QgsField('TYPE', QVariant.String),QgsField('LENGTH', QVariant.String),QgsField('From', QVariant.String),QgsField('To', QVariant.String)])
        layer1.updateFields()
        
        for line in bore_layer.getFeatures():
            feature = QgsFeature()
            feature.setGeometry(line.geometry())
            if line.id() not in self.line_map:
                continue
            type = self.line_map[line.id()]
            if type>10:
                type = 'CONDUIT-MD-24W'
                feature.setAttributes(['','',type,f'{round(line.geometry().length(),2)}','',''])
                pr.addFeature(feature)
                layer.updateExtents()
            elif type<=10 and type>2:
                type = 'CONDUIT-MD-12W'
                feature.setAttributes(['','',type,f'{round(line.geometry().length(),2)}','',''])
                pr.addFeature(feature)
                layer.updateExtents()
            elif type<=2 and type>1:
                type = 'CONDUIT-MD-2W'
                feature.setAttributes(['','','','',type,f'{round(line.geometry().length(),2)}','',''])
                pr1.addFeature(feature)
                layer1.updateExtents()
            elif type>0:
                type = 'CONDUIT-MD-1W'
                feature.setAttributes(['','','','',type,f'{round(line.geometry().length(),2)}','',''])
                pr1.addFeature(feature)
                layer1.updateExtents()
        QgsProject.instance().addMapLayer(layer)
        QgsProject.instance().addMapLayer(layer1)
    
    def recursion(self, bore_line, daps_layer,tot_bore_layer):
        self.line_map[bore_line.id()] = 0
        for dap in daps_layer.getFeatures():
            if dap.geometry().intersects(bore_line.geometry()) and dap.id() not in self.visited_daps:
                self.visited_daps.add(dap.id())
                if dap['fid_count']:
                    self.line_map[bore_line.id()] += dap['fid_count']
        intersecting_lines = self.get_intersecting_lines(bore_line,tot_bore_layer)
        self.line_pairs[bore_line.id()] = []
        for line in intersecting_lines:
            self.line_pairs[bore_line.id()].append(line.id())
        if not intersecting_lines:
            return 
        for line in intersecting_lines:
            self.recursion(line,daps_layer,tot_bore_layer)
        
    def get_intersecting_lines(self, bore_line,tot_bore_layer):
        intersecting_lines = []
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(bore_line.geometry()) and bore.id() not in self.visited_lines:
                intersecting_lines.append(bore)
                self.visited_lines.add(bore.id())
        return intersecting_lines
    
    def traversal(self,bore,tot_bore_layer,fdh_point):
        if len(self.line_pairs[bore]) == 0:
            return self.line_map[bore]
        count = self.line_map[bore]
        for line in self.line_pairs[bore]:
            count += self.traversal(line,tot_bore_layer,fdh_point) 
        self.line_map[bore] = count
        return count
        
tot_bore = QgsProject.instance().mapLayersByName('tot_bore')[0]
ori_daps_layer = QgsProject.instance().mapLayersByName('ori_daps')[0]
fdh_layer = QgsProject.instance().mapLayersByName('fdh')[0]
outputs={}

conduit = conduit()
conduit.runconduit(tot_bore,ori_daps_layer,fdh_layer)

def layer_transfer(conduit_type):
    msg_box = QMessageBox()
    msg_box.setWindowTitle(f"{conduit_type} Confirmation")
    msg_box.setText(f"Is this {conduit_type} okay?")
    msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
    msg_box.setWindowModality(Qt.NonModal)
    msg_box.show()
    response = msg_box.exec_()
    if response == QMessageBox.No:
        print(f"{conduit_type} not accepted")
    else:
        print(f"{conduit_type} accepted")
        outputs = {}
        if QgsProject.instance().mapLayersByName(f'Hexatronics {conduit_type}'):
            bore_layer = QgsProject.instance().mapLayersByName(f'Hexatronics {conduit_type}')[0]
            layer = QgsProject.instance().mapLayersByName(f"Temp {conduit_type}")[0]
            target_provider = bore_layer.dataProvider()
            alg_params = {
                'FIELD_NAME': 'ACL_ID',
                'INPUT_LAYER': bore_layer
            }
            outputs['BasicStatisticsForFields'] = processing.run('qgis:basicstatisticsforfields', alg_params)
            id=float(outputs['BasicStatisticsForFields']['MAX'])+1.0
            print(id)
            infeilds = layer.fields()
            target_fields = bore_layer.fields()
            field_names = [field.name() for field in bore_layer.fields()]
            print(field_names)
            for source_feature in layer.getFeatures():
                new_feature = QgsFeature(target_fields)
                new_feature.setGeometry(source_feature.geometry())
                new_attributes = []
                for field_name in field_names:
                    if field_name == 'ACL_ID':
                        new_attributes.append(id)
                    elif field_name not in infeilds:
                        new_attributes.append(None)
                    else:
                        new_attributes.append(source_feature[field_name])
                new_feature.setAttributes(new_attributes)
                target_provider.addFeatures([new_feature])
                id+=1
            bore_layer.commitChanges()
            bore_layer.triggerRepaint()
        else:
            print(f"{conduit_type} layer not found!!!")
layer_transfer('Distribution Conduit')
layer_transfer('Drop Conduit')