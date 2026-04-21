from qgis.core import *
from collections import defaultdict
import re

# Load layers
class daisy_chain():
    
    def __init__(self):
        self.live_12 = 0
        self.con_live = 0
        self.equipment_layer = QgsProject.instance().mapLayersByName("Equipment")[0]
        self.line_layer = QgsProject.instance().mapLayersByName("Fiber_Cable")[0]
        
    def main(self):
        olt_roots = [f for f in self.equipment_layer.getFeatures() if f['TYPE'].upper() == 'OLT-FX4']
        self.equipment_layer.startEditing()
        for olt_root in olt_roots:
            print(olt_root)
            self.traverse(olt_root['ELEMENTID'])
        self.equipment_layer.commitChanges()
            
    def traverse(self,f):
        if f == '':
            return
        temp = []
        for e in self.line_layer.getFeatures():
            if e['FROM'] == f:
                temp.append(e)
        if len(temp) == 0:
            return
        temp.sort(key=lambda feature: int(re.findall(r'\d+', feature['label'].split("DEAD", 1)[0].strip()[:-1])[-1]) if len(feature['label'].split("DEAD", 1)) == 2 else -1)
        for fea in temp:
            num = fea['IDENTIFIER'].split(',')[-1][:-1]
            if num.strip() in ('48','12') and fea['TO'].startswith('HSE'):
                if num.strip() == '48':
                    self.live_12 += 1
                    self.con_live = 1
                else:
                    self.con_live += 1
                filtered_feature1 = self.equipment_layer.getFeatures(f"\"ELEMENTID\" = '{fea['TO']}'")
                print(filtered_feature1)
                for filtered_feature in filtered_feature1:
                    filtered_feature['DaisyChain'] = f'{self.live_12}.{self.con_live}'
                    self.equipment_layer.updateFeature(filtered_feature)
                    print(fea['FROM'],fea['TO'],f'{self.live_12}.{self.con_live}')
            self.traverse(fea['TO'])
        
obj = daisy_chain()
obj.main()