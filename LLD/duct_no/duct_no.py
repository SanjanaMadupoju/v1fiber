from qgis.core import *
from PyQt5.QtCore import QVariant
 
class duct_no:
    
    def __init__(self):
        self.fdh_layer = QgsProject.instance().mapLayersByName("fdh")[0]
        self.rt_layer = QgsProject.instance().mapLayersByName("rt3")[0]  
        self.highway_layer = QgsProject.instance().mapLayersByName("highway_rt3")[0]  
        self.daps_layer = QgsProject.instance().mapLayersByName("pts_rt3")[0] 
        self.main_lines = []
        self.i = 0
        self.values = {}
        self.pairs = {}
        self.crosspairs = {}
        self.visited_daps = set()
        
    def highway(self):
        field_name = "crossing"
        field_index = self.rt_layer.fields().indexFromName(field_name)
        self.rt_layer.startEditing()
        if field_index == -1:
            field = QgsField(field_name, QVariant.String)
            self.rt_layer.addAttribute(field)
            field_index = self.rt_layer.fields().indexFromName(field_name)
            
        for feature in self.rt_layer.getFeatures():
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
        self.highway()
        fdh_feature = next(self.fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()
        visited_lines = []

        for bore in self.rt_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                if bore['crossing'] == 'f': 
                    self.main_lines.append(bore)
                    visited_lines.append(bore)
                else:
                    self.main_lines.insert(0,bore)
                    visited_lines.insert(0,bore)
                self.pairs[bore] = -1
        
        for line in visited_lines:
            # print(line.id(),line['ELEMENTID'])
            self.recursion(line,self.pairs[line])

        for line in self.main_lines:
            print(line.id(),line['ELEMENTID'])
            
        list(map(lambda item: print(f"Key: {item[0]}, Value: {item[1]}"), self.crosspairs.items()))
        combined_list = [item for sublist in self.crosspairs.values() for item in sublist]
        self.main_lines = [item for item in self.main_lines if item.id() not in combined_list]
        for line in self.main_lines:
            print(line.id(),line['ELEMENTID'])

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
        if bore not in self.main_lines:
            self.main_lines.append(bore)
        intersecting_lines = self.get_intersecting_lines(bore,lineno)
        
        if lineno != -1:
            inline = []
            for ele in intersecting_lines:
                inline.append(ele.id())
            self.crosspairs[bore.id()] = inline
        if not intersecting_lines:
            return 
        visited_lines = []
        for bore_line in intersecting_lines:
            if bore_line['crossing'] == 'f': 
                visited_lines.append(bore_line)
                self.pairs[bore_line] = -1
            else:
                visited_lines.insert(0,bore_line)
                self.pairs[bore_line] = bore
        # for line in visited_lines:
        #     print("visited lines",line['ELEMENTID'],line['crossing'])

        for lines in visited_lines:
            self.recursion(lines,self.pairs[lines])
        
duct = duct_no()
duct.run()