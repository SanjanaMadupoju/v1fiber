from qgis.core import *
from PyQt5.QtCore import QVariant
import math
import re

class duct_no:
    
    def __init__(self):
        self.fdh_layer = QgsProject.instance().mapLayersByName("fdh")[0]  
        self.rt_layer = QgsProject.instance().mapLayersByName("tot_bore")[0]  
        # self.drop_layer = QgsProject.instance().mapLayersByName("drop")[0]  
        self.daps_layer = QgsProject.instance().mapLayersByName("ori_daps")[0] 
        self.add_layer = QgsProject.instance().mapLayersByName("add")[0] 
        self.main_lines = []
        self.i = 0
        self.values = {}
        self.pairs = {}
        self.crosspairs = {}
        self.visited_bore = set()
        self.drop_name = set()
        self.line_map = {}
        self.allpairs = {}
        self.dap_linepairs = {}
        
    def run(self):
        fdh_feature = next(self.fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()

        for bore in self.rt_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                self.visited_bore.add(bore)
                self.recursion(bore)
        
        def sort(s):
            match = re.search(r'(\d+)$', s['Name'])
            return int(match.group(1)) if match else float('inf')
        sorted_names = sorted(self.drop_name, key = sort)
        reverse_dappairs = {val:k for k,v in self.dap_linepairs.items() for val in v}
        list(map(lambda item: print(f"Key: {item[0]['ID']}, Value: {item[1]}"), reverse_dappairs.items()))
        # self.crossing_traversal(sorted_names,reverse_dappairs)
        
    def crossing_traversal(self,names,linepairs):
        for name in names:
            print(linepairs[name])
            break
     
    def assign_no(self):
        prev = -1
        no = 2
        self.add_layer.startEditing()
        if "DUCT_ID" not in [field.name() for field in self.add_layer.fields()]:
            new_field = QgsField("DUCT_ID", QVariant.Int)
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
                    feature1["DUCT_ID"] = no
                    no+=1
                    feature2["DUCT_ID"] = no
                else:
                    no+=1
                    feature2["DUCT_ID"] = no
                    no+=1
                    feature1["DUCT_ID"] = no
                self.add_layer.updateFeature(feature1)
                self.add_layer.updateFeature(feature2)
            elif id1!=None and id1!=0:
                no+=1
                feature = self.add_layer.getFeature(id1)
                feature["DUCT_ID"] = no
                self.add_layer.updateFeature(feature)
            prev = line
        self.add_layer.commitChanges() 
        
    def get_intersecting_lines(self, bore_line):
        intersecting_lines = []
        for bore in self.rt_layer.getFeatures():
            if bore.geometry().intersects(bore_line.geometry()) and bore not in self.visited_bore:
                intersecting_lines.append(bore)
        return intersecting_lines
    
    def recursion(self,bore):
        visited_lines = self.get_intersecting_lines(bore)
        if not visited_lines:
            return
        answer = []
        recur = []
        for line in visited_lines:
            if line['TYPE'] == 'CONDUIT-MD-2W':
                self.drop_name.add(line)
                # self.drop_name.add(line['Name'])
                answer.append(line)
            else:
                recur.append(line)
            self.visited_bore.add(line)
        self.dap_linepairs[bore] = answer
        # print("line-----",bore['ID'],"  ")
        # for line in answer:
        #     print(line['ID'])
        # print("-------------------------------")
        for line in recur:
            self.recursion(line)
        
duct = duct_no()
duct.run()