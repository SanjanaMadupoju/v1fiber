from qgis.core import (
    QgsProject, 
    QgsVectorLayer, 
    QgsProcessingFeedback,
    QgsApplication,
    QgsProcessing,
    QgsFields,
    QgsFeature
)
import pandas as pd
import processing
from shapely.geometry import LineString
import queue
from rtree import index
from shapely import wkt

import sys
sys.path.append('C:/ACLTel/V1Fiber/qgis-automation/com/accolite/v1fiber/HLD')
import importlib
import exam
import CustomLayerPropertiesDialog
importlib.reload(exam)
importlib.reload(CustomLayerPropertiesDialog)
from exam import open_custom_dialog
from CustomLayerPropertiesDialog import custom_dialog
class street_grouping:
    def __init__(self):
        self.cluster_counter = 1
        self.total_clusters = 0
        self.x = 0
        self.visited_ids = []
        self.cluster_id = 0
    
    def linewithpoints(self, source_point_layer):
        outputs = {}
        source_layer = QgsProject.instance().mapLayersByName("highway")[0]
        if source_layer:
            alg_params = {
                'EXPRESSION': '"highway" IN (\'residential\', \'tertiary\', \'trunk\', \'primary\', \'unclassified\', \'secondary\', \'path\', \'living_street\')  \r\n',
                'INPUT': source_layer,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['ExtractByExpression'] = processing.run('native:extractbyexpression', alg_params)
            alg_params = {
                'INPUT': outputs['ExtractByExpression']['OUTPUT'],
                'LINES': outputs['ExtractByExpression']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
            fields = QgsFields()
            fields.append(QgsField("name", QVariant.String))
            fields.append(QgsField("lineid", QVariant.Int))
            fields.append(QgsField("acl_ids", QVariant.String))
            fields.append(QgsField("point_count", QVariant.Int))
            target_layer = QgsVectorLayer(
                "LineString?crs=" + outputs['SplitWithLines']['OUTPUT'].crs().authid(), 
                "DumbHexatronicStreets", 
                "memory"
            )
            target_provider = target_layer.dataProvider()
            target_provider.addAttributes(fields)
            target_layer.updateFields()
            street_names = []
            for idx, feature in enumerate(outputs['SplitWithLines']['OUTPUT'].getFeatures(), start=1):
                new_feature = QgsFeature(fields)
                
                # Extract the geometry and name
                geom = feature.geometry()
                name = feature["name"] if "name" in feature.fields().names() else None
                if name not in street_names:
                    street_names.append(name)
                new_feature.setGeometry(geom)
                new_feature.setAttributes([name, idx,None,0])
                target_provider.addFeature(new_feature)
            for street in street_names:
                alg_params = {
                    'EXPRESSION': f'"name" = \'{street}\'\r\n',
                    'INPUT': target_layer,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['ExtractByExpression'] = processing.run('native:extractbyexpression', alg_params)
                alg_params = {
                    'EXPRESSION': f'"full_street" = \'{street}\'\r\n',
                    'INPUT': source_point_layer,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['ExtractByExpression1'] = processing.run('native:extractbyexpression', alg_params)
                # Join attributes by nearest
                alg_params = {
                    'DISCARD_NONMATCHING': False,
                    'FIELDS_TO_COPY': ['lineid'],
                    'INPUT': outputs['ExtractByExpression1']['OUTPUT'],
                    'INPUT_2': outputs['ExtractByExpression']['OUTPUT'],
                    'MAX_DISTANCE': None,
                    'NEIGHBORS': 1,
                    'PREFIX': '',
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                outputs['JoinAttributesByNearest'] = processing.run('native:joinbynearest', alg_params)
                line_points = {}
                for point in outputs['JoinAttributesByNearest']['OUTPUT'].getFeatures():
                    lineid = point["lineid"]
                    acl_id = point["acl_id"]
                    if lineid not in line_points:
                        line_points[lineid] = []
                    line_points[lineid].append(str(acl_id))

                with edit(target_layer):
                    for line in target_layer.getFeatures():
                        lineid = line["lineid"]
                        if lineid in line_points:
                            line["acl_ids"] = ",".join(line_points[lineid])
                            line['point_count'] = len(line_points[lineid])
                            target_layer.updateFeature(line)
            QgsProject.instance().addMapLayer(target_layer)
            return target_layer
        else:
            return None
    
    def cluster_points(self, df, result_layer, source_layer):
        clustered_points = set()  # To keep track of already clustered points
        while not df.empty:
            print("------------------------------------")
            user_input = custom_dialog()
            # user_input, ok = QInputDialog.getInt(None, "Input Required", "Enter Line Number:")
            if user_input != None:
                self.visited_ids.append(user_input)
                first_row = df.loc[df[0] == user_input]
                no_of_households_included = first_row[1].values[0]
                nearest_lines, total_houses = self.find_nearest_streets(df, user_input, no_of_households_included ,self.visited_ids)
                self.cluster_id = self.cluster_id + 1
                cluster_points = self.take_points_from_nearest(df, nearest_lines, clustered_points)
                print(cluster_points)
                result = []
                print("inserting...")
                self.get_insert_query(cluster_points, self.cluster_id)
                for a in cluster_points:
                    result.append(a)
                # result.extend(cluster_points)
                print("inserted")
                msg_box = QMessageBox()
                msg_box.setWindowTitle("Cluster Confirmation")
                msg_box.setText("Is this cluster okay?")
                msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
                msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
                msg_box.setWindowModality(Qt.NonModal)
                msg_box.show()
                response = msg_box.exec_()
                if response == QMessageBox.No:
                    print("Cluster not accepted")
                    self.delete_points(self.cluster_id, "fid")
                    self.cluster_id = self.cluster_id - 1
                    self.visited_ids = [item for item in self.visited_ids if item not in nearest_lines]
                else:
                    print("Cluster accepted")
                    msg_box = QMessageBox()
                    msg_box.setWindowTitle("Deletion of Points")
                    msg_box.setText("do you want to delete points?")
                    msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
                    msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
                    msg_box.setWindowModality(Qt.NonModal)
                    msg_box.show()
                    response = msg_box.exec_()
                    if response == QMessageBox.Yes:
                        status = open_custom_dialog("FDHClusterPoints")
                        delete = status.split(",")
                        for a in delete:
                            result_layer = self.delete_points(a, "acl_id")
                            result.remove(int(a))
                    msg_box = QMessageBox()
                    msg_box.setWindowTitle("Insertion of Points")
                    msg_box.setText("do you want to insert points?")
                    msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
                    msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
                    msg_box.setWindowModality(Qt.NonModal)
                    msg_box.show()
                    response = msg_box.exec_()
                    if response == QMessageBox.Yes:
                        status = open_custom_dialog("glendale1")
                        insert = status.split(",")
                        self.get_insert_query(insert, self.cluster_id)
                        for a in insert:
                            result.append(int(a))
                    for a in result:
                        df = self.remove_acl_id(df, a)
            else:
                break
            if (df[1].values == 0).all():
                break
        print("completed")
    
    def remove_acl_id(self, df, acl_id_to_remove):
        acl_id_to_remove = str(acl_id_to_remove)
        rows_to_delete = []
        def process_row(row):
            if row[2]!=None:
                acl_ids = row[2].split(',')
                if acl_id_to_remove in acl_ids:
                    acl_ids.remove(acl_id_to_remove)
                    row[2] = ','.join(acl_ids)
                    row[1] -= 1
                    
                    # If point_count becomes 0 from 1, mark this row for deletion
                    if row[1] == 0 and row.name not in rows_to_delete:
                        rows_to_delete.append(row.name)
            
            return row
        df = df.apply(process_row, axis=1)
        df = df.drop(rows_to_delete)
        df = df.reset_index(drop=True)
        
        return df
         
    def delete_points(self, fid, name):
        layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0]  # Replace with your actual layer name
        layer.startEditing()
        for feature in layer.getFeatures():
            if type(feature[f'{name}']) != type(fid):
                fid = int(fid)
            if feature[f'{name}'] == fid:
                layer.dataProvider().deleteFeatures([feature.id()])
                layer.updateExtents()
        layer.commitChanges()
        layer.triggerRepaint()
        
    def get_insert_query(self, acl_ids, fid):
        acl_ids_str = ', '.join(map(str, acl_ids))
        layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0]  
        slayer = QgsProject.instance().mapLayersByName("glendale1")[0]  # Replace with your actual layer name
        target_provider = layer.dataProvider()
        layer.startEditing()
        features_to_add = []
        request = QgsFeatureRequest(QgsExpression(f'"acl_id" IN ({acl_ids_str})'))
        for source_feature in slayer.getFeatures(request):
            new_feature = QgsFeature()
            new_feature.setGeometry(source_feature.geometry())  # Copy geometry
            attributes = source_feature.attributes()  # Copy attributes
            attributes.append(fid)  # Add the fid value
            new_feature.setAttributes(attributes)
            features_to_add.append(new_feature)
        if features_to_add:
            target_provider.addFeatures(features_to_add)
            layer.updateExtents()
        layer.commitChanges()
        layer.triggerRepaint()

    def take_points_from_nearest(self, df, nearest_lines, clustered_points):
        cluster_points = []
        for line in nearest_lines:
            cluster_points.append(df[df[0] == line][2].tolist())
        numbers = []

        # Iterate over each inner list
        for sublist in cluster_points:
            for item in sublist:
                if item is not None:
                    numbers.extend(map(int, item.split(',')))
                    
        return numbers
          
    def find_nearest_streets(self, df, lineid, no_of_households_included, visited_ids, max_group_possible=90):
        def recursive_search(current_lineid, visited_lines, total_houses, visited_ids, q):
            if total_houses >= max_group_possible:
                return visited_lines, total_houses
            
            current_line = wkt.loads(df[df[0] == current_lineid][3].values[0]) 
            l1 = []
            l2 = []
            
            for idx in spatial_index.intersection(current_line.bounds):
                new_line_id = df.iloc[idx][0]
                if new_line_id not in visited_lines:
                    new_line = wkt.loads(df[df[0] == new_line_id][3].values[0])
                    if current_line.intersects(new_line):
                        if df[df[0] == new_line_id][1].values[0]!=0:
                            l1.append(new_line_id)
                        else:
                            l2.append(new_line_id)
                            
            intersecting_lines = list(dict.fromkeys(l1+l2))
            
            for new_line_id in intersecting_lines:
                line_points = df[df[0] == new_line_id][1].values[0]
                new_total_houses = total_houses + line_points
                if new_total_houses > max_group_possible:
                    print("queue elements are")
                    if not q.empty():
                        ele2 = q.get()
                        print("queue elements is ",ele2)
                        visited_lines, total_houses = recursive_search(ele2, visited_lines, total_houses, visited_ids, q)
                        return visited_lines, total_houses
                    else:
                        print("queue got empty")
                    return visited_lines, total_houses
                else:
                    total_houses = new_total_houses
                
                if new_line_id not in visited_ids:
                    q.put(new_line_id)
                    visited_ids.append(new_line_id)
                    visited_lines.append(new_line_id)
                    if total_houses >= max_group_possible:
                        print("total houses are: ", total_houses)
                        print("queue ele are:")
                        while not q.empty():
                            print(q.get())
                        break
            if q.empty():
                return visited_lines, total_houses
            ele = q.get()
            visited_lines, total_houses = recursive_search(ele, visited_lines, total_houses, visited_ids, q)
            
            return visited_lines, total_houses
        
        q = queue.Queue()
        spatial_index = index.Index()
        for idx, row in df.iterrows():
            geom = wkt.loads(row[3])
            spatial_index.insert(idx, geom.bounds)

        visited_lines = [lineid]
        total_houses = no_of_households_included

        visited_lines, total_houses = recursive_search(lineid, visited_lines, total_houses, visited_ids, q)
        
        return visited_lines, total_houses
    
    def run(self):
        street_layer = QgsProject.instance().mapLayersByName('DumbHexatronicStreets')
        source_point_layer = QgsProject.instance().mapLayersByName("glendale1")[0]
        if not street_layer:
            street_lines = self.linewithpoints(source_point_layer)
        else:
            street_lines = QgsProject.instance().mapLayersByName('DumbHexatronicStreets')[0]
        if street_lines:
            target_layer = QgsVectorLayer(
                "Point?crs=" + source_point_layer.crs().authid(), 
                "FDHClusterPoints", 
                "memory"
            )
            target_provider = target_layer.dataProvider()
            target_provider.addAttributes(source_point_layer.fields().toList())
            extra_field = QgsField("fid", QVariant.Int)  # Adjust type as needed
            target_provider.addAttributes([extra_field])
            target_layer.updateFields()
            QgsProject.instance().addMapLayer(target_layer)
            lines = [(f["lineid"], f["point_count"] if isinstance(f["point_count"], int) else 0, f["acl_ids"] if isinstance (f["acl_ids"] , str) else None,f.geometry().asWkt()) for f in street_lines.getFeatures()]
            df = pd.DataFrame(lines)
            self.cluster_points(df,target_layer, source_point_layer)
        else:
            print("check if highway and point layer is present")
        
street_group = street_grouping()
street_group.run()