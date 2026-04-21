from qgis.core import *
from PyQt5.QtCore import QVariant
import math

class duct_no:
    
    def __init__(self):
        self.fdh_layer = QgsProject.instance().mapLayersByName("fdh")[0]  
        self.rt_layer = QgsProject.instance().mapLayersByName("tot_bore")[0]  
        self.highway_layer = QgsProject.instance().mapLayersByName("highway_rt")[0]  
        self.daps_layer = QgsProject.instance().mapLayersByName("ori_daps")[0] 
        self.add_layer = QgsProject.instance().mapLayersByName("add")[0] 
        self.drop_layer = QgsProject.instance().mapLayersByName("drop")[0] 
        self.address_layer = QgsProject.instance().mapLayersByName("Hexatronics Addresses")[0] 
        self.main_lines = []
        self.route_name = ""
        self.i = 0
        self.values = {}
        self.pairs = {}
        self.crosspairs = {}
        self.visited_daps = set()
        self.line_map = {}
        self.allpairs = {}
        self.dap_linepairs = {}
        
    def highway(self):
        field_name = "crossing"
        field_index = self.rt_layer.fields().indexFromName(field_name)
        self.rt_layer.startEditing()
        if field_index == -1:
            field = QgsField(field_name, QVariant.String)
            self.rt_layer.addAttribute(field)
            field_index = self.rt_layer.fields().indexFromName(field_name)
            
        for feature in self.rt_layer.getFeatures():
            # print(feature['ELEMENTID'])
            geom = feature.geometry()
            crossing_value = 'f'
            for highway_feature in self.highway_layer.getFeatures():
                if geom.intersects(highway_feature.geometry()) and geom.length()<=40:
                    crossing_value = 't'
                    break 
            self.values[feature] = crossing_value
            self.rt_layer.changeAttributeValue(feature.id(), field_index, crossing_value)
        self.rt_layer.commitChanges()
    
    def run(self):
        drop_feature = next(self.drop_layer.getFeatures())
        self.route_name = drop_feature['route']
        self.highway()
        fdh_feature = next(self.fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()
        visited_lines = []

        for bore in self.rt_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                if bore['crossing'] == 'f': 
                    visited_lines.append(bore)
                else:
                    visited_lines.insert(0,bore)
                self.pairs[bore] = -1

        for line in visited_lines:
            if line not in self.main_lines:
                self.main_lines.append(line)
            a,b = self.recursion(line,self.pairs[line])
   
        # for line in self.main_lines:
        #     print(line.id(),line['ELEMENTID'],line['crossing'],line['ACL_ID'],line['DUCT_ID'])
            
        # list(map(lambda item: print(f"Key: {item[0]}, Value: {item[1]['ACL_ID']}"), self.dap_linepairs.items()))
        # print("-----------")
        # list(map(lambda item: print(f"Key: {item[0]['ACL_ID']}, Value: {item[1]}"), self.pairs.items()))
        # print("-----------")
        # list(map(lambda item: print(f"Key: {item[0]}, Value: {item[1]}"), self.crosspairs.items()))
        # print("------")
        # return
        combined_list = [item for sublist in self.crosspairs.values() for item in sublist]
        self.main_lines = [item for item in self.main_lines if item.id() not in combined_list]
        # print("yesss")
        self.crossing_traversal()
        for line in self.main_lines:
            print(line.id(),line['ELEMENTID'],line['crossing'],line['ACL_ID'],line['DUCT_ID'])
        # print(len(self.main_lines))
        self.assign_no()
        self.layer_transfer()
        QgsProject.instance().removeMapLayer(self.rt_layer.id())
        QgsProject.instance().removeMapLayer(self.drop_layer.id())
        QgsProject.instance().removeMapLayer(self.daps_layer.id())
        QgsProject.instance().removeMapLayer(self.highway_layer.id())
        QgsProject.instance().removeMapLayer( self.fdh_layer.id())
        QgsProject.instance().removeMapLayer(self.add_layer.id())
        # QgsProject.instance().addMapLayer(self.add_layer)
    
    # Get the point and line layer
# add = QgsProject.instance().mapLayersByName('add')[0]
# line_layer = QgsProject.instance().mapLayersByName('rt3')[0]

# point_feature = next(add.getFeatures())
# point_geom = point_feature.geometry()
 
# # Find the closest point on the line
# min_distance = float('inf')
# closest_point = None
 
# for line_feature in line_layer.getFeatures():
#     line_geom = line_feature.geometry()
#     # Calculate the closest point on the line to our point
#     temp_closest_point = line_geom.nearestPoint(point_geom)
#     temp_distance = point_geom.distance(temp_closest_point)
#     if temp_distance < min_distance:
#         min_distance = temp_distance
#         closest_point = temp_closest_point
 
# # Now you have min_distance (shortest distance) and closest_point (point on line)
# # You can create a line between them:
# line_to_closest = QgsGeometry.fromPolylineXY([point_geom.asPoint(), closest_point.asPoint()])
# print(line_to_closest)
# layer = QgsVectorLayer("LineString?crs=EPSG:2237", "My Layer", "memory")
# feature = QgsFeature()
# feature.setGeometry(line_to_closest)
# layer.dataProvider().addFeature(feature)
# layer.dataProvider().addAttributes([QgsField("name", QVariant.String)])
# layer.updateFields()

# Add the layer to the map
# QgsProject.instance().addMapLayer(layer)
    def layer_transfer(self):
        msg_box = QMessageBox()
        msg_box.setWindowTitle(f"Confirmation")
        msg_box.setText(f"are Routr numbers okay?")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
        msg_box.setWindowModality(Qt.NonModal)
        msg_box.show()
        response = msg_box.exec_()
        if response == QMessageBox.No:
            print(f"Route Numbers not accepted")
        else:
            print(f"Route Numbers accepted")
            self.address_layer.startEditing()
            for feature in self.add_layer.getFeatures():
                feature1 = self.address_layer.getFeature(feature["fetidd"])
                # print(feature1["ACL_ID"],feature1["T_N"])
                feature1["T_N"] = feature["DUCT_ID"]
                self.address_layer.updateFeature(feature1)
            self.address_layer.commitChanges()  
     
    def assign_no(self):
        prev = -1
        no = 2
        self.add_layer.startEditing()
        if "DUCT_ID" not in [field.name() for field in self.add_layer.fields()]:
            new_field = QgsField("DUCT_ID", QVariant.String)
            self.add_layer.addAttribute(new_field)
            self.add_layer.updateFields()
        
        for line in list(reversed(self.main_lines)):
            id1 = self.dap_linepairs[line.id()]['fetid']
            id2 = self.dap_linepairs[line.id()]['fetid_2']
            if id1!= None and id1!=id2 and id1!=0:
                line1 = line
                if(line['crossing'] == 't' and prev!=-1):
                    line = prev
                pg1 = self.add_layer.getFeature(id1).geometry()
                pg2 = self.add_layer.getFeature(id2).geometry()
                temp_closest_point1 = line.geometry().nearestPoint(pg1)
                temp_closest_point2 = line.geometry().nearestPoint(pg2)
                temp_distance1 = self.dap_linepairs[line.id()].geometry().distance(temp_closest_point1)
                temp_distance2 = self.dap_linepairs[line.id()].geometry().distance(temp_closest_point2)
                line = line1
                feature1 = self.add_layer.getFeature(id1)
                feature2 = self.add_layer.getFeature(id2)
                if(temp_distance1<=temp_distance2):
                    no+=1
                    feature1["DUCT_ID"] = self.route_name + "-" +str(no)
                    no+=1
                    feature2["DUCT_ID"] = self.route_name + "-" +str(no)
                else:
                    no+=1
                    feature2["DUCT_ID"] = self.route_name + "-" +str(no)
                    no+=1
                    feature1["DUCT_ID"] = self.route_name + "-" +str(no)
                self.add_layer.updateFeature(feature1)
                self.add_layer.updateFeature(feature2)
            elif id1!=None and id1!=0:
                no+=1
                feature = self.add_layer.getFeature(id1)
                feature["DUCT_ID"] = self.route_name + "-" +str(no)
                self.add_layer.updateFeature(feature)
            prev = line
        self.add_layer.commitChanges() 
        
    def crossing_traversal(self):
        prev = self.main_lines[-1]
        c = 1
        if(prev['crossing'] == 't' and self.line_map[prev.id()]>=3 and prev.id() in self.crosspairs):
            parts = self.main_lines[-2].geometry().asMultiPolyline()
            start_point = parts[0][0]
            end_point = parts[-1][-1]
            azimuth_radians1 = start_point.azimuth(end_point)
            ori = prev
            min_diff = float("inf")
            int_lines = []
            pairs = []
            for id in self.crosspairs[prev.id()]:
                line1 = self.rt_layer.getFeature(id)
                if(line1.geometry().intersects(prev.geometry())):
                    int_lines.append(line1)
                    parts =line1.geometry().asMultiPolyline()
                    start_point = parts[0][0]
                    end_point = parts[-1][-1]
                    azimuth_radians2 = start_point.azimuth(end_point)
                    if min_diff > abs(azimuth_radians1-azimuth_radians2):
                        min_diff = abs(azimuth_radians1-azimuth_radians2)
                        ori = line1
            pairs.extend(list(reversed(self.allpairs[ori.id()])))
            pairs.append(ori.id())
            for lin in int_lines:
                if lin!=ori:
                    pairs.extend(list(reversed(self.allpairs[lin.id()])))
                    pairs.append(lin.id())
            lin = []
            for id in pairs:
                feature = self.rt_layer.getFeature(id)
                lin.append(feature)
            c+=len(lin)
            self.main_lines.extend(list(reversed(lin)))
        for line in list(reversed(self.main_lines))[c:]:
            if(line['crossing'] == 't' and self.line_map[line.id()]>=3 and line.id() in self.crosspairs):
                parts = prev.geometry().asMultiPolyline()
                start_point = parts[0][0]
                end_point = parts[-1][-1]
                azimuth_radians1 = start_point.azimuth(end_point)
                ori = line
                min_diff = float("inf")
                int_lines = []
                pairs = []
                for id in self.crosspairs[line.id()]:
                    line1 = self.rt_layer.getFeature(id)
                    if(line1.geometry().intersects(line.geometry())):
                        int_lines.append(line1)
                        parts =line1.geometry().asMultiPolyline()
                        start_point = parts[0][0]
                        end_point = parts[-1][-1]
                        azimuth_radians2 = start_point.azimuth(end_point)
                        if min_diff > abs(azimuth_radians1-azimuth_radians2):
                            min_diff = abs(azimuth_radians1-azimuth_radians2)
                            ori = line1
                
                pairs.extend(list(reversed(self.allpairs[ori.id()])))
                pairs.append(ori.id())
                for lin in int_lines:
                    if lin!=ori:
                        pairs.extend(list(reversed(self.allpairs[lin.id()])))
                        pairs.append(lin.id())
                index = self.main_lines.index(line)
                lin = []
                for id in pairs:
                    feature = self.rt_layer.getFeature(id)
                    lin.append(feature)
                self.main_lines = self.main_lines[:index+1] + list(reversed(lin)) + self.main_lines[index+1:]
            prev = line
        # for line in self.main_lines:
        #     print(line.id(),line['ELEMENTID'],line['ACL_ID'])
        
        
    def get_intersecting_lines(self, bore_line, lineno):
        intersecting_lines = []
        for bore in self.rt_layer.getFeatures():
            if bore.geometry().intersects(bore_line.geometry()) and bore not in self.main_lines:
                if lineno == -1:
                    intersecting_lines.append(bore)
                else:
                    if not bore.geometry().intersects(lineno.geometry()):
                        intersecting_lines.append(bore)
        return intersecting_lines
    
    def recursion(self,bore,lineno):
        count = 0
        for dap in self.daps_layer.getFeatures():
            if dap.geometry().intersects(bore.geometry()) and dap.id() not in self.visited_daps:
                self.visited_daps.add(dap.id())
                self.dap_linepairs[bore.id()] = dap
                if dap['fetid_count']:
                    count += dap['fetid_count']
        intersecting_lines = self.get_intersecting_lines(bore,lineno)
        
        visited_lines = []
        for bore_line in intersecting_lines:
            if bore_line['crossing'] == 'f': 
                visited_lines.append(bore_line)
                self.pairs[bore_line] = -1
            else:
                visited_lines.insert(0,bore_line)
                self.pairs[bore_line] = bore
        for line in visited_lines:
            if line not in self.main_lines:
                self.main_lines.append(line)
        
        a = []
        if intersecting_lines:
            for ele in intersecting_lines:
                a.append(ele.id())
        for lines in visited_lines:
            b,c = self.recursion(lines,self.pairs[lines])
            a.extend(b)
            count+=c
        
        if lineno != -1:
            self.crosspairs[bore.id()] = a
        self.allpairs[bore.id()] = a
        self.line_map[bore.id()] = count
        if not intersecting_lines:
            return [],count
        return a,count
        
duct = duct_no()
duct.run()