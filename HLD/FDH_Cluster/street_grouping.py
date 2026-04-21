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
import random
from qgis.utils import iface
import os
import sys
sys.path.append('C:/ACLTel/V1Fiber/qgis-automation/com/accolite/v1fiber/HLD/FDH_Cluster')
import importlib
import exam
import CustomLayerPropertiesDialog
import middlebox
importlib.reload(exam)
importlib.reload(CustomLayerPropertiesDialog)
importlib.reload(middlebox)
from exam import open_custom_dialog
from CustomLayerPropertiesDialog import custom_dialog
from middlebox import your_method
class street_grouping:
    def __init__(self):
        self.cluster_counter = 1
        self.total_clusters = 0
        self.x = 0
        self.visited_ids = []
        self.cluster_id = 0
        self.color={}
    
    # extract_by_expression(self, layer_type, layer, expression)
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
            street_names = set()
            for idx, feature in enumerate(outputs['SplitWithLines']['OUTPUT'].getFeatures(), start=1):
                new_feature = QgsFeature(fields)
                geom = feature.geometry()
                name = feature["name"] if "name" in feature.fields().names() else None
                street_names.add(name)
                new_feature.setGeometry(geom)
                new_feature.setAttributes([name, idx,None,0])
                target_provider.addFeature(new_feature)
            street_list = list(street_names)
    
            target_index = QgsSpatialIndex(target_layer.getFeatures())
            target_features = {f.id(): f for f in target_layer.getFeatures()}
            
            BATCH_SIZE = 100
            results = {}
            
            for street in street_list:
                st = street.lower().replace("'", r"\'")
                
                target_params = {
                    'EXPRESSION': f'lower("name") = \'{st}\'',
                    'INPUT': target_layer,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                source_params = {
                    'EXPRESSION': f'lower("fullstreet") = \'{st}\'',
                    'INPUT': source_point_layer,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                
                target_output = processing.run('native:extractbyexpression', target_params)
                source_output = processing.run('native:extractbyexpression', source_params)
                
                join_params = {
                    'DISCARD_NONMATCHING': False,
                    'FIELDS_TO_COPY': ['lineid'],
                    'INPUT': source_output['OUTPUT'],
                    'INPUT_2': target_output['OUTPUT'],
                    'MAX_DISTANCE': None,
                    'NEIGHBORS': 1,
                    'PREFIX': '',
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                
                joined = processing.run('native:joinbynearest', join_params)
                
                for point in joined['OUTPUT'].getFeatures():
                    lineid = point["lineid"]
                    acl_id = point["acl_id"]
                    if lineid not in results:
                        results[lineid] = []
                    if str(acl_id) not in results[lineid]:  
                        results[lineid].append(str(acl_id))
            
            with edit(target_layer):
                for line in target_layer.getFeatures():
                    lineid = line["lineid"]
                    if lineid in results:
                        point_ids = results[lineid]
                        line["acl_ids"] = ",".join(point_ids)
                        line['point_count'] = len(point_ids)
                        target_layer.updateFeature(line)

            QgsProject.instance().addMapLayer(target_layer)
            return target_layer
        else:
            return None
        
    # def linewithpoints(self, source_point_layer):
    #     outputs = {}
    #     source_layer = QgsProject.instance().mapLayersByName("highway")[0]
    #     if source_layer:
    #         alg_params = {
    #             'EXPRESSION': '"highway" IN (\'residential\', \'tertiary\', \'trunk\', \'primary\', \'unclassified\', \'secondary\', \'path\', \'living_street\')  \r\n',
    #             'INPUT': source_layer,
    #             'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
    #         }
    #         outputs['ExtractByExpression'] = processing.run('native:extractbyexpression', alg_params)
            
    #         alg_params = {
    #             'INPUT': outputs['ExtractByExpression']['OUTPUT'],
    #             'LINES': outputs['ExtractByExpression']['OUTPUT'],
    #             'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    #         }
    #         outputs['SplitWithLines'] = processing.run('native:splitwithlines', alg_params)
            
    #         fields = QgsFields()
    #         fields.append(QgsField("name", QVariant.String))
    #         fields.append(QgsField("lineid", QVariant.Int))
    #         fields.append(QgsField("acl_ids", QVariant.String))
    #         fields.append(QgsField("point_count", QVariant.Int))
    #         target_layer = QgsVectorLayer(
    #             "LineString?crs=" + outputs['SplitWithLines']['OUTPUT'].crs().authid(), 
    #             "DumbHexatronicStreets", 
    #             "memory"
    #         )
    #         target_provider = target_layer.dataProvider()
    #         target_provider.addAttributes(fields)
    #         target_layer.updateFields()
    #         street_names = set()
    #         for idx, feature in enumerate(outputs['SplitWithLines']['OUTPUT'].getFeatures(), start=1):
    #             new_feature = QgsFeature(fields)
                
    #             # Extract the geometry and name
    #             geom = feature.geometry()
    #             name = feature["name"] if "name" in feature.fields().names() else None
    #             street_names.add(name)
    #             new_feature.setGeometry(geom)
    #             new_feature.setAttributes([name, idx,None,0])
    #             target_provider.addFeature(new_feature)
    #         for street in street_names:
    #             st = street.lower().replace("'",r"\'")
    #             print(f'lower( "name" ) = \'{st}\'\r\n')
    #             print(f'lower( "fullstreet" ) = \'{st}\'\r\n')
    #             alg_params = {
    #                 'EXPRESSION': f'lower( "name" ) = \'{st}\'\r\n',
    #                 'INPUT': target_layer,
    #                 'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    #             }
    #             outputs['ExtractByExpression'] = processing.run('native:extractbyexpression', alg_params)
    #             alg_params = {
    #                 'EXPRESSION': f'lower( "fullstreet" ) = \'{st}\'\r\n',
    #                 'INPUT': source_point_layer,
    #                 'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    #             }
    #             outputs['ExtractByExpression1'] = processing.run('native:extractbyexpression', alg_params)
                
    #             # Join attributes by nearest
    #             alg_params = {
    #                 'DISCARD_NONMATCHING': False,
    #                 'FIELDS_TO_COPY': ['lineid'],
    #                 'INPUT': outputs['ExtractByExpression1']['OUTPUT'],
    #                 'INPUT_2': outputs['ExtractByExpression']['OUTPUT'],
    #                 'MAX_DISTANCE': None,
    #                 'NEIGHBORS': 1,
    #                 'PREFIX': '',
    #                 'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    #             }
    #             outputs['JoinAttributesByNearest'] = processing.run('native:joinbynearest', alg_params)
    #             line_points = {}
    #             for point in outputs['JoinAttributesByNearest']['OUTPUT'].getFeatures():
    #                 lineid = point["lineid"]
    #                 acl_id = point["acl_id"]
    #                 if lineid not in line_points:
    #                     line_points[lineid] = []
    #                 line_points[lineid].append(str(acl_id))

    #             with edit(target_layer):
    #                 for line in target_layer.getFeatures():
    #                     lineid = line["lineid"]
    #                     if lineid in line_points:
    #                         line["acl_ids"] = ",".join(line_points[lineid])
    #                         line['point_count'] = len(line_points[lineid])
    #                         target_layer.updateFeature(line)
    #         QgsProject.instance().addMapLayer(target_layer)
    #         return target_layer
    #     else:
    #         return None
    
    # def extract_by_expression(self, layer_type, layer, expression):
    #     exp = QgsExpression(expression)
    #     context = QgsExpressionContext()
    #     context.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(layer))

    #     selected_features = [feat for feat in layer.getFeatures() if exp.evaluate(context.setFeature(feat))]

    #     memory_layer = QgsVectorLayer(
    #         f"{layer_type}?crs={layer.crs().authid()}",
    #         "Extracted",
    #         "memory"
    #     )
    #     data_provider = memory_layer.dataProvider()
    #     data_provider.addAttributes(layer.fields()) 
    #     memory_layer.updateFields()
    #     data_provider.addFeatures(selected_features)  
    #     return memory_layer
    
    def cluster_points(self, df, result_layer, source_layer, parcel_layer, point_layer_name):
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
                self.get_insert_query(cluster_points, self.cluster_id, source_layer)
                for a in cluster_points:
                    result.append(a)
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
                    result = your_method("FDHClusterPoints",result,self.cluster_id, point_layer_name)
                    for a in result:
                        df = self.remove_acl_id(df, a)
                    self.drawPolygon(parcel_layer, self.cluster_id)
            else:
                break
            if (df[1].values == 0).all():
                break
        print("completed")
        
    def drawPolygon(self, parcel_layer, id):
        outputs = {}
        cluster_layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0]
        alg_params = {
            'EXPRESSION': f'"fid" = \'{id}\'\r\n',
            'INPUT': cluster_layer,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        }
        outputs['ExtractByExpression'] = processing.run('native:extractbyexpression', alg_params)
        alg_params = {
            'INPUT': parcel_layer,
            'INTERSECT': outputs['ExtractByExpression']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
        alg_params = {
            'DISSOLVE': True,
            'DISTANCE': 197,
            'END_CAP_STYLE': 2,  # Square
            'INPUT': outputs['ExtractByLocation']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 1,
            'SEGMENTS': 1,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Buffer'] = processing.run('native:buffer', alg_params)
        alg_params = {
            'DISSOLVE': True,
            'DISTANCE': -197,
            'END_CAP_STYLE': 2,  # Square
            'INPUT': outputs['Buffer']['OUTPUT'],
            'JOIN_STYLE': 1,  # Miter
            'MITER_LIMIT': 1,
            'SEGMENTS': 1,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Buffer'] = processing.run('native:buffer', alg_params)
        layer = QgsProject.instance().mapLayersByName("FDH_polygon")[0]
        layer.startEditing()
        buffer_feature = next(outputs['Buffer']['OUTPUT'].getFeatures(), None)
        if buffer_feature:
            new_feature = QgsFeature()
            new_feature.setGeometry(buffer_feature.geometry())
            layer.dataProvider().addFeature(new_feature)
            layer.updateExtents()
            layer.commitChanges()
                
        # QgsProject.instance().addMapLayer(outputs['Buffer']['OUTPUT']) 
    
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
        # df = df.drop(rows_to_delete)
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
        self.update_layer_categorization(layer)
        
    def get_insert_query(self, acl_ids, fid, point_layer):
        acl_ids_str = ', '.join(map(str, acl_ids))
        layer = QgsProject.instance().mapLayersByName("FDHClusterPoints")[0]  
        slayer = point_layer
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
        
    def update_layer_categorization(self, layer):
        unique_fids = set(feature['fid'] for feature in layer.getFeatures())
        
        categories = []
        
        for fid in unique_fids:
            symbol = QgsSymbol.defaultSymbol(layer.geometryType())
            # Generate a random color
            color = QColor(
                random.randint(0, 255), 
                random.randint(0, 255), 
                random.randint(0, 255)
            )
            symbol.setColor(color)
            
            # Create a category
            category = QgsRendererCategory(fid, symbol, str(fid))
            categories.append(category)
        
        # Create and set the new categorized renderer
        renderer = QgsCategorizedSymbolRenderer('fid', categories)
        layer.setRenderer(renderer)
        
        # Refresh the layer
        layer.triggerRepaint()
        iface.layerTreeView().refreshLayerSymbology(layer.id())

    def take_points_from_nearest(self, df, nearest_lines, clustered_points):
        cluster_points = []
        for line in nearest_lines:
            cluster_points.append(df[df[0] == line][2].tolist())
        numbers = []

        # Iterate over each inner list
        for sublist in cluster_points:
            for item in sublist:
                if item is not None and item:
                    print("items are :",item)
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
                            
            intersecting_lines = list(dict.fromkeys(l1+l2))# 107->24,464->5, 465
            for new_line_id in intersecting_lines:
                line_points = df[df[0] == new_line_id][1].values[0]
                new_total_houses = total_houses + line_points
                if new_total_houses <= max_group_possible:
                    if new_line_id not in visited_ids:
                        q.put(new_line_id)
                        total_houses = new_total_houses
                        visited_ids.append(new_line_id)
                        visited_lines.append(new_line_id)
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
        name, ok = QInputDialog.getText(None, "Enter Details", "Please enter Adresses Point layer name:")
        if ok and name.strip():
            source_point_layer = QgsProject.instance().mapLayersByName(f"{name.strip()}")[0]
            name1, ok1 = QInputDialog.getText(None, "Enter Details", "Please enter Parcel layer name:")
            if ok1 and name1.strip():
                parcel_layer = QgsProject.instance().mapLayersByName(f"{name1.strip()}")[0]
                polygon_layer = QgsVectorLayer("Polygon?crs="+parcel_layer.crs().authid(), 'FDH_polygon', 'memory')
                QgsProject.instance().addMapLayer(polygon_layer)
                print("yessss")
                if not street_layer:
                    print("too lines")
                    # self.linewithpoints(source_point_layer)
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
                    extra_field = QgsField("fid", QVariant.Int) 
                    target_provider.addAttributes([extra_field])
                    target_layer.updateFields()
                    QgsProject.instance().addMapLayer(target_layer)
                    lines = [(f["lineid"], f["point_count"] if isinstance(f["point_count"], int) else 0, f["acl_ids"] if isinstance (f["acl_ids"] , str) else None,f.geometry().asWkt()) for f in street_lines.getFeatures()]
                    df = pd.DataFrame(lines)
                    self.cluster_points(df,target_layer, source_point_layer, parcel_layer, name.strip())
                else:
                    print("check if highway and point layer is present")
            else:
                print("enter Parcel layer name!")
        else:
            print("enter Address layer name!")
        
street_group = street_grouping()
street_group.run()