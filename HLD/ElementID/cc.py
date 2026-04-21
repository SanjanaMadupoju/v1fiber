from qgis.core import QgsProject, QgsFeatureRequest, QgsPointXY, QgsGeometry, QgsField
from qgis.PyQt.QtWidgets import QInputDialog, QMessageBox
from qgis.PyQt.QtCore import QVariant
from itertools import islice

class conduit:
    def __init__(self):
        self.visited_lines = set()
        self.visited_daps = set()
        self.line_map = {}
        self.line_pairs = {}
        self.fdhlines = []
        self.nid = None
        self.impid = 0
        self.expairs = {}
    
    def run(self,tot_bore_layer, fdh_layer,merge,bore_layer,drop_layer):
        fdh_feature = next(fdh_layer.getFeatures())
        fdh_point = fdh_feature.geometry()
        pri_line = []
        stack = []
        count = 0
        scount = 0
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(fdh_point):
                if bore['TYPE'] == 'CONDUIT-MD-24W':
                    pri_line.insert(0,bore.id())
                elif bore['TYPE'] == 'CONDUIT-MD-2W':
                    stack.append(bore.id())
                    count+=1
                    scount+=1
                else:
                    pri_line.append(bore.id())
                self.visited_lines.add(bore.id())
        i = 0
        pri_line.sort(key=lambda bid: (
            {'CONDUIT-MD-24W': 1, 'CONDUIT-MD-12W': 2, 'CONDUIT-MD-4W': 3}.get(tot_bore_layer.getFeature(bid)['TYPE'], 4)
        ))
        for line in pri_line:
            print("fdh line: ",line)
            feature = tot_bore_layer.getFeature(line)
            if line not in self.line_pairs:
                self.line_pairs[line] = feature['TYPE']
            count = self.recursion(feature,tot_bore_layer,i,stack,count,scount)
        print(self.line_pairs)
        print(self.impid)
        result1 = None
        if self.nid is not None:
            result1 = self.insert_map_based_on_condition(self.line_pairs, self.impid, self.expairs)
            print(result1)
        else:
            result1 = self.line_pairs
        self.update_layer(tot_bore_layer,result1)
        source_data = {f['fid']: f['Name'] for f in tot_bore_layer.getFeatures()}
        merge['OUTPUT'].startEditing()
        for feature in merge['OUTPUT'].getFeatures():
            fid = feature['fid']
            if fid in source_data:
                feature['Name'] = source_data[fid]
                merge['OUTPUT'].updateFeature(feature)

        merge['OUTPUT'].commitChanges()
        self.update_name(drop_layer, merge['OUTPUT'])
        self.update_name(bore_layer, merge['OUTPUT'])
        
    def update_name(self,target_layer, source_layer):
        source_features = {f.geometry().asWkt(): f['Name'] for f in source_layer.getFeatures()}
        target_layer.startEditing()
        for feature in target_layer.getFeatures():
            geom_wkt = feature.geometry().asWkt()
            if geom_wkt in source_features:
                feature['Name'] = source_features[geom_wkt]
                target_layer.updateFeature(feature)
        target_layer.commitChanges()
        
    def insert_map_based_on_condition(self,original_map, key, new_map, target_value='CONDUIT-MD-24W'):
        items = list(original_map.items())
        insert_index = None
        if original_map.get(key) == target_value:
            for i, (k, v) in enumerate(items):
                if k == key:
                    for j in range(i + 1, len(items)):
                        if items[j][1] != target_value:
                            insert_index = j
                            break
                    break
        else:
            insert_index = next(i for i, (k, v) in enumerate(items) if k == key)

        if insert_index is None:
            insert_index = len(items)

        new_items = items[:insert_index] + list(new_map.items()) + items[insert_index:]
        return dict(new_items)
     
    def update_layer(self, tot_bore_layer,result1):
        tot_bore_layer.startEditing()
        first_key = next(iter(result1))  
        firsttype_value = result1[first_key]
        feature = tot_bore_layer.getFeature(first_key)
        first_value = feature['Name']
        c=0
        for key, value in islice(result1.items(), 1, None):
            print(key, value)
            feature = tot_bore_layer.getFeature(key)
            if value == firsttype_value and value != 'CONDUIT-MD-2W':
                if c==0:
                    feature['Name'] = f'{first_value}'
                else:
                    feature['Name'] = f'{first_value}{c}'
            else:
                c += 1
                feature['Name'] = f'{first_value}{c}'
                firsttype_value = feature['TYPE']
            tot_bore_layer.updateFeature(feature)
        tot_bore_layer.commitChanges()
    
    def recursion(self, bore_line,tot_bore_layer,i,stack,count,scount):
        i+=1
        if bore_line.id() not in self.line_pairs:
            self.line_pairs[bore_line.id()] = bore_line['TYPE']
        print("recur line: ",bore_line.id())
        intersecting_lines = self.get_intersecting_lines(bore_line,tot_bore_layer)  
        req = []
        rst=[]
        for line in intersecting_lines:
            if line['TYPE'] == 'CONDUIT-MD-2W':
                stack.append(line.id())
                rst.append(line.id())
                count+=1
            else:
                req.append(line)
        if self.nid is not None:
            for line in req:
                if line.id() == self.nid:
                    self.impid = req[0].id()
        for line in req:
            count = self.recursion(line,tot_bore_layer,i,stack,count,scount)
        print("rst ",rst)
        features = [tot_bore_layer.getFeature(fid) for fid in rst]
        sorted_lines = sorted(features, key=lambda line: line.geometry().length(), reverse=True)
        for line in sorted_lines:
            if line.id() not in self.line_pairs:
                self.line_pairs[line.id()] = line['TYPE']
        if self.nid is not None:
            if (bore_line.id() == self.nid):
                print("imppppp")
                if bore_line.id() in self.line_pairs:
                    start_index = list(self.line_pairs.keys()).index(bore_line.id())
                    self.expairs = dict(list(self.line_pairs.items())[start_index:])
                print(self.expairs)
        if not req:
            return count
        return 0
    
    def get_intersecting_lines(self, bore_line,tot_bore_layer):
        intersecting_lines = []
        for bore in tot_bore_layer.getFeatures():
            if bore.geometry().intersects(bore_line.geometry()) and bore.id() not in self.visited_lines:
                if bore['TYPE'] == 'CONDUIT-MD-24W':
                    intersecting_lines.insert(0,bore)
                else:
                    intersecting_lines.append(bore)
                self.visited_lines.add(bore.id())
        intersecting_lines.sort(key=lambda bore: (
            {'CONDUIT-MD-24W': 1, 'CONDUIT-MD-12W': 2, 'CONDUIT-MD-4W': 3}.get(bore['TYPE'], 4)
        ))
        return intersecting_lines