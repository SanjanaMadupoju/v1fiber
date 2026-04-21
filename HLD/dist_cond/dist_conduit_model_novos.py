from qgis.core import QgsProject, QgsFeatureRequest, QgsPointXY, QgsGeometry, QgsField, QgsFeature, QgsVectorLayer
from qgis.PyQt.QtWidgets import QInputDialog, QMessageBox
from qgis.PyQt.QtCore import QVariant
from collections import deque, defaultdict
from typing import Dict, List, Set, Tuple, Optional
import logging
from shapely import wkb
from rtree import index
from math import atan2, degrees
import random
 
class Conduit:
    def __init__(self):
        self.visited_lines = set()
        self.visited_daps = set()
        self.line_map = {}
        self.line_pairs = {}
        self.fdhlines = []
       
    def run(self, tot_bore_layer, ori_daps_layer, fdh_layer,dname):
        fdh_feature = next(fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                self.visited_lines.add(bore.id())
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                self.fdhlines.append(bore.id())
                self.recursion(bore, ori_daps_layer, tot_bore_layer)
        print(self.line_map)
        for bore in self.fdhlines:
            k = self.traversal(bore, tot_bore_layer, fdh_point)
            print(k)
        print(self.line_map)
        self.create_layer(tot_bore_layer,dname)
       
    def create_layer(self, bore_layer,dname):
        layer = QgsVectorLayer('LineString?crs=' + bore_layer.crs().authid(), 'Temp Distribution Conduit', 'memory')
        pr = layer.dataProvider()
        pr.addAttributes([QgsField('OLT_Name', QVariant.String), QgsField('Name', QVariant.String),
                          QgsField('TYPE', QVariant.String), QgsField('LENGTH', QVariant.String),
                          QgsField('From', QVariant.String), QgsField('To', QVariant.String)])
        layer.updateFields()
        layer1 = QgsVectorLayer('LineString?crs=' + bore_layer.crs().authid(), 'Temp Drop Conduit', 'memory')
        pr1 = layer1.dataProvider()
        pr1.addAttributes([QgsField('OLT_Name', QVariant.String), QgsField('Name', QVariant.String),
                           QgsField('FDA_Name', QVariant.String), QgsField('FDH_Name', QVariant.String),
                           QgsField('TYPE', QVariant.String), QgsField('LENGTH', QVariant.String),
                           QgsField('From', QVariant.String), QgsField('To', QVariant.String)])
        layer1.updateFields()
        for line in bore_layer.getFeatures():
            feature = QgsFeature()
            feature.setGeometry(line.geometry())
            if line.id() not in self.line_map:
                continue
            type = self.line_map[line.id()]
            if type > 10:
                type = 'CONDUIT-MD-24W'
                feature.setAttributes([line['OLT_Name'], dname, type, f'{round(line.geometry().length(), 2)}', '', ''])
                pr.addFeature(feature)
                layer.updateExtents()
            elif type <= 10 and type > 4:
                type = 'CONDUIT-MD-12W'
                feature.setAttributes([line['OLT_Name'], dname, type, f'{round(line.geometry().length(), 2)}', '', ''])
                pr.addFeature(feature)
                layer.updateExtents()
            elif type <= 4 and type > 2:
                type = 'CONDUIT-MD-4W'
                feature.setAttributes([line['OLT_Name'], dname, type, f'{round(line.geometry().length(), 2)}', '', ''])
                pr.addFeature(feature)
                layer.updateExtents()
            elif type > 0:
                type = 'CONDUIT-MD-2W'
                feature.setAttributes([line['OLT_Name'], dname, line['FDA_Name'], line['FDH_Name'], type, f'{round(line.geometry().length(), 2)}', '', ''])
                pr1.addFeature(feature)
                layer1.updateExtents()
        QgsProject.instance().addMapLayer(layer)
        QgsProject.instance().addMapLayer(layer1)
       
    def recursion(self, bore_line, daps_layer, tot_bore_layer):
        self.line_map[bore_line.id()] = 0
        for dap in daps_layer.getFeatures():
            if dap.geometry().intersects(bore_line.geometry()) and dap.id() not in self.visited_daps:
                self.visited_daps.add(dap.id())
                if dap['fid_count']:
                    self.line_map[bore_line.id()] += dap['fid_count']
        intersecting_lines = self.get_intersecting_lines(bore_line, tot_bore_layer)
        self.line_pairs[bore_line.id()] = []
        for line in intersecting_lines:
            self.line_pairs[bore_line.id()].append(line.id())
        if not intersecting_lines:
            return
        for line in intersecting_lines:
            self.recursion(line, daps_layer, tot_bore_layer)
           
    def get_intersecting_lines(self, bore_line, tot_bore_layer):
        intersecting_lines = []
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(bore_line.geometry()) and bore.id() not in self.visited_lines:
                intersecting_lines.append(bore)
                self.visited_lines.add(bore.id())
        return intersecting_lines
   
    def traversal(self, bore, tot_bore_layer, fdh_point):
        if len(self.line_pairs[bore]) == 0:
            return self.line_map[bore]
        count = self.line_map[bore]
        for line in self.line_pairs[bore]:
            count += self.traversal(line, tot_bore_layer, fdh_point)
        self.line_map[bore] = count
        return count
 
    def layer_transfer(self, conduit_type):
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
            if QgsProject.instance().mapLayersByName(f'{conduit_type}'):
                bore_layer = QgsProject.instance().mapLayersByName(f'{conduit_type}')[0]
                layer = QgsProject.instance().mapLayersByName(f"Temp {conduit_type}")[0]
                target_provider = bore_layer.dataProvider()
                alg_params = {
                    'FIELD_NAME': 'ID',
                    'INPUT_LAYER': bore_layer
                }
                outputs['BasicStatisticsForFields'] = processing.run('qgis:basicstatisticsforfields', alg_params)
                id = float(outputs['BasicStatisticsForFields']['MAX']) + 1.0
                print(id)
                target_fields = bore_layer.fields()
                field_names = [field.name() for field in bore_layer.fields()]
                for source_feature in layer.getFeatures():
                    new_feature = QgsFeature(target_fields)
                    new_feature.setGeometry(source_feature.geometry())
                    new_attributes = []
                    for field_name in field_names:
                        if field_name == 'ID':
                            new_attributes.append(id)
                        else:
                            new_attributes.append(source_feature[field_name])
                    new_feature.setAttributes(new_attributes)
                    target_provider.addFeatures([new_feature])
                    id+=1
                bore_layer.commitChanges()
                bore_layer.triggerRepaint()
            else:
                print(f"{conduit_type} layer not found!!!")
 
    def run_plugin(self):
        tot_bore_layer = QgsProject.instance().mapLayersByName('tot_bore')[0]
        ori_daps_layer = QgsProject.instance().mapLayersByName('ori_daps')[0]
        fdh_layer = QgsProject.instance().mapLayersByName('fdh')[0]
        tobis = QgsProject.instance().mapLayersByName('temptobis')[0]
        drop_poly = QgsProject.instance().mapLayersByName('Drop_poly')[0]
        dname = ''
        for line in drop_poly.getFeatures():
            dname = line['Name']
            break
        outputs = {}
        self.run(tot_bore_layer, ori_daps_layer, fdh_layer,dname)
        QgsProject.instance().removeMapLayer(drop_poly.id())
        
        alg_params = {
            'DESTINATION': tobis,
            'DISTANCE': 50,
            'METHOD': 0,  # Distance to Nearest Point on feature
            'NEIGHBORS': 1,
            'SOURCE': ori_daps_layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['drops'] = processing.run('native:shortestline', alg_params)
 
        QgsProject.instance().removeMapLayer(tobis.id())
        drops = QgsProject.instance().mapLayersByName('Temp Drop Conduit')[0]
        pr = drops.dataProvider()
        for line in outputs['drops']['OUTPUT'].getFeatures():
            feature = QgsFeature()
            feature.setGeometry(line.geometry())
            type = 'CONDUIT-MD-2W'
            feature.setAttributes([line['OLT_Name'], line['Name'], line['FDA_Name'], line['FDH_Name'], type, f'{round(line.geometry().length(), 2)}', '', ''])
            pr.addFeature(feature)
            drops.updateExtents()
      
        self.layer_transfer('Distribution Conduit')
        self.layer_transfer('Drop Conduit')
 
object_conduit = Conduit()
object_conduit.run_plugin()