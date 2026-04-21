# Import required modules
from qgis.core import (QgsVectorLayer, QgsProject, 
                      QgsProcessing, QgsProcessingFeedback,QgsField,QgsFeature,QgsGeometry)
import processing
from shapely import wkt
from rtree import index
from collections import deque
from shapely.ops import unary_union
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtWidgets import QInputDialog, QLineEdit
from qgis.utils import iface
from qgis.gui import QgsMapToolIdentifyFeature 

def projectpath(fdh_layer, conduit_layer, drop_layer, house_drop_layer, highway_layer, text):
    outputs = {}
    alg_params = {
        'INPUT': fdh_layer, 
        'METHOD': 1, # Linework 
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
    }
    outputs['Fixedfdhs'] = processing.run('native:fixgeometries' ,alg_params)
    # QgsProject.instance().addMapLayer(outputs['Fixedfdhs']['OUTPUT']) 
    print("fixed fdh")
    alg_params = {
        'FIELD': 'label',
        'INPUT': outputs['Fixedfdhs']['OUTPUT'],
        'OPERATOR': 0,  
        'VALUE': text,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['ExtractByAttribute'] = processing.run('native:extractbyattribute', alg_params)
    # QgsProject.instance().addMapLayer(outputs['ExtractByAttribute']['OUTPUT']) 
    print("got fdh")
    alg_params = {
        'INPUT': conduit_layer,
        'INTERSECT': outputs['ExtractByAttribute']['OUTPUT'],
        'PREDICATE': [0],  # intersect
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['Conduit'] = processing.run('native:extractbylocation', alg_params)
    # QgsProject.instance().addMapLayer(outputs['Conduit']['OUTPUT']) 
    print("got conduit")
    alg_params = {
        'INPUT': drop_layer,
        'INTERSECT': outputs['ExtractByAttribute']['OUTPUT'],
        'PREDICATE': [0],  # intersect
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['Drop'] = processing.run('native:extractbylocation', alg_params)
    # QgsProject.instance().addMapLayer(outputs['Drop']['OUTPUT']) 
    print("got drop")
    alg_params = {
        'INPUT': house_drop_layer,
        'INTERSECT': outputs['ExtractByAttribute']['OUTPUT'],
        'PREDICATE': [0],  # intersect
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['House'] = processing.run('native:extractbylocation', alg_params)
    # QgsProject.instance().addMapLayer(outputs['House']['OUTPUT']) 
    print("got houses")
    
    alg_params = {
        'DISTANCE': QgsProperty.fromExpression('length($geometry) / 2'),
        'INPUT': outputs['Conduit']['OUTPUT'],
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['InterpolatePointOnLine'] = processing.run('native:interpolatepoint', alg_params)
    # QgsProject.instance().addMapLayer(outputs['InterpolatePointOnLine']['OUTPUT']) 
    alg_params = {
        'DISSOLVE': False,
        'DISTANCE': 2,
        'END_CAP_STYLE': 0,  # Round
        'INPUT': outputs['InterpolatePointOnLine']['OUTPUT'],
        'JOIN_STYLE': 0,  # Round
        'MITER_LIMIT': 2,
        'SEGMENTS': 5,
        'SEPARATE_DISJOINT': False,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['Buffer_points'] = processing.run('native:buffer', alg_params)
    # QgsProject.instance().addMapLayer(outputs['Buffer_points']['OUTPUT']) 
    alg_params = {
            'GRID_SIZE': None,
            'INPUT': outputs['Conduit']['OUTPUT'],
            'OVERLAY': outputs['Drop']['OUTPUT'],
            'OVERLAY_FIELDS_PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['Union'] = processing.run('native:union', alg_params)
    # QgsProject.instance().addMapLayer(outputs['Union']['OUTPUT']) 
    alg_params = {
        'BEHAVIOR': 0,
        'INPUT': outputs['Union']['OUTPUT'],
        'REFERENCE_LAYER': outputs['Union']['OUTPUT'],
        'TOLERANCE': 3,
        'OUTPUT': 'memory:'
    }
    outputs['snap'] = processing.run('native:snapgeometries', alg_params)
    # QgsProject.instance().addMapLayer(outputs['snap']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['snap']['OUTPUT'], 
        'METHOD': 1, # Linework 
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
    }
    outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
    # QgsProject.instance().addMapLayer(outputs['FixGeometries']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['FixGeometries']['OUTPUT'],
        'OUTPUT': 'memory:'
    }
    outputs['dedupe'] = processing.run('native:deleteduplicategeometries', alg_params)
    # QgsProject.instance().addMapLayer(outputs['dedupe']['OUTPUT']) 
    alg_params = {
        'FIELD': [],
        'INPUT': outputs['dedupe']['OUTPUT'],
        'SEPARATE_DISJOINT': False,
        'OUTPUT': 'memory:'
    }
    outputs['dissolve'] = processing.run('native:dissolve', alg_params)
    # QgsProject.instance().addMapLayer(outputs['dissolve']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['dissolve']['OUTPUT'],
        'OUTPUT': 'memory:'
    }
    outputs['vertices'] = processing.run('native:extractvertices', alg_params)
    # QgsProject.instance().addMapLayer(outputs['vertices']['OUTPUT']) 
    alg_params = {
        'DISSOLVE': False,
        'DISTANCE': 1e-07,
        'END_CAP_STYLE': 0,
        'INPUT': outputs['vertices']['OUTPUT'],
        'JOIN_STYLE': 1,
        'MITER_LIMIT': 1,
        'SEGMENTS': 1,
        'SEPARATE_DISJOINT': False,
        'OUTPUT': 'memory:'
    }
    outputs['buffer'] = processing.run('native:buffer', alg_params)
    # QgsProject.instance().addMapLayer(outputs['buffer']['OUTPUT']) 
    
    # alg_params = {
    #     'DESTINATION': highway_layer,
    #     'DISTANCE': None,
    #     'METHOD': 0,  # Distance to Nearest Point on feature
    #     'NEIGHBORS': 1,
    #     'SOURCE': outputs['vertices']['OUTPUT'],
    #     'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    # }
    # outputs['ShortestLineBetweenFeatures'] = processing.run('native:shortestline', alg_params)
    
    # alg_params = {
    #     'END_DISTANCE': 5,
    #     'INPUT': outputs['ShortestLineBetweenFeatures']['OUTPUT'],
    #     'START_DISTANCE': 5,
    #     'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    # }
    # outputs['ExtendLines1'] = processing.run('native:extendlines', alg_params)
    
    # alg_params = {
    #     'INPUT': outputs['dissolve']['OUTPUT'],
    #     'LINES': outputs['ExtendLines1']['OUTPUT'],
    #     'OUTPUT': 'memory:'
    # }
    # outputs['split'] = processing.run('native:splitwithlines', alg_params)
    
    alg_params = {
        'INPUT': outputs['dissolve']['OUTPUT'],
        'LINES': outputs['buffer']['OUTPUT'],
        'OUTPUT': 'memory:'
    }
    outputs['split'] = processing.run('native:splitwithlines', alg_params)
    # QgsProject.instance().addMapLayer(outputs['split']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['split']['OUTPUT'],
        'INTERSECT': highway_layer,
        'PREDICATE': [0],
        'OUTPUT': 'memory:'
    }
    outputs['extract'] = processing.run('native:extractbylocation', alg_params)
    # QgsProject.instance().addMapLayer(outputs['extract']['OUTPUT']) 
    alg_params = {
        'EXPRESSION': 'length($geometry)>60',
        'INPUT': outputs['extract']['OUTPUT'],
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['ExtractByExpressiong60'] = processing.run('native:extractbyexpression', alg_params)
    # QgsProject.instance().addMapLayer(outputs['ExtractByExpressiong60']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['ExtractByExpressiong60']['OUTPUT'],
        'LENGTH': 25,
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['SplitLinesByMaximumLength'] = processing.run('native:splitlinesbylength', alg_params)
    # QgsProject.instance().addMapLayer(outputs['SplitLinesByMaximumLength']['OUTPUT']) 
    alg_params = {
        'EXPRESSION': 'length($geometry)<=60',
        'INPUT': outputs['extract']['OUTPUT'],
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['ExtractByExpressionl60'] = processing.run('native:extractbyexpression', alg_params)
    # QgsProject.instance().addMapLayer(outputs['ExtractByExpressionl60']['OUTPUT']) 
    alg_params = {
        'INPUT': outputs['SplitLinesByMaximumLength']['OUTPUT'],
        'INTERSECT': highway_layer,
        'PREDICATE': [0],  # intersect
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['ExtractByLocationh'] = processing.run('native:extractbylocation', alg_params)
    # QgsProject.instance().addMapLayer(outputs['ExtractByLocationh']['OUTPUT']) 
    alg_params = {
        'GRID_SIZE': None,
        'INPUT': outputs['SplitLinesByMaximumLength']['OUTPUT'],
        'OVERLAY': outputs['ExtractByLocationh']['OUTPUT'],
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['DifferenceRoad'] = processing.run('native:difference', alg_params)
    # QgsProject.instance().addMapLayer(outputs['DifferenceRoad']['OUTPUT']) 
    alg_params = {
        'GRID_SIZE': None,
        'INPUT': outputs['split']['OUTPUT'],
        'OVERLAY': outputs['extract']['OUTPUT'],
        'OUTPUT': 'memory:'
    }
    outputs['difference'] = processing.run('native:difference', alg_params)
    # QgsProject.instance().addMapLayer(outputs['difference']['OUTPUT']) 
    alg_params = {
        'CRS': QgsCoordinateReferenceSystem('EPSG:2237'),
        'LAYERS': [outputs['DifferenceRoad']['OUTPUT'],outputs['difference']['OUTPUT']],
        'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
    }
    outputs['MergeVectorLayersC'] = processing.run('native:mergevectorlayers', alg_params)
    
    alg_params = {
        'CRS': QgsCoordinateReferenceSystem('EPSG:2237'),
        'LAYERS': [outputs['ExtractByExpressionl60']['OUTPUT'],outputs['ExtractByLocationh']['OUTPUT']],
        'OUTPUT': 'memory:'
    }
    outputs['MergeVectorLayersR'] = processing.run('native:mergevectorlayers', alg_params)
    
    alg_params = {
        'INPUT': outputs['MergeVectorLayersC']['OUTPUT'],
        'OUTPUT': 'memory:'
    }
    result = processing.run('native:multiparttosingleparts', alg_params)
    lines = [{'id': i+1, 'geom': f.geometry().asWkt()} for i, f in enumerate(result['OUTPUT'].getFeatures())]
    road_cross = [{'id': i+1, 'geom': f.geometry().asWkt()} for i, f in enumerate(outputs['MergeVectorLayersR']['OUTPUT'].getFeatures())]
    points = [f.geometry().asWkt() for f in outputs['Buffer_points']['OUTPUT'].getFeatures()]
    
    return lines,road_cross, points, len(lines), outputs['House']['OUTPUT']

def dissolve(lines, road_cross, points, layer, pr, type, lineid):
    visited_ids = []
    for line in road_cross:
        feature = QgsFeature()
        feature.setGeometry(QgsGeometry.fromWkt(line['geom']))
        for point_wkt in points:
            if wkt.loads(line['geom']).intersects(wkt.loads(point_wkt)):
                feature.setAttributes([0,type,'TRUE',0,0,None,None,None,None,round(wkt.loads(line['geom']).length,2),None,'12W/24W'])
                break
            else:
                feature.setAttributes([0,type,'TRUE',0,0,None,None,None,None,round(wkt.loads(line['geom']).length,2),None,'1W/2W'])
        pr.addFeature(feature)
        layer.updateExtents()
    
    for line in lines:
        if line['id'] not in visited_ids:
            geom = wkt.loads(line['geom'])
            spatial_index = index.Index()
            queue = deque()
            queue.append(line)
            visited_lines = set()
            visited_lines.add(line['id'])
            
            for idx, line in enumerate(lines):
                geom = wkt.loads(line['geom'])
                spatial_index.insert(idx, geom.bounds)
            
            while queue:
                current_feature = queue.popleft()
                if current_feature['id'] not in visited_ids:
                    current_geometry = wkt.loads(current_feature['geom'])
                    visited_ids.append(current_feature['id'])
                    intersecting_lines = set()
                    
                    for idx in spatial_index.intersection(current_geometry.bounds):
                        new_line_id = lines[idx]
                        if new_line_id['id'] not in visited_ids:
                            new_line = wkt.loads(new_line_id['geom'])
                            if current_geometry.intersects(new_line):
                                intersecting_lines.add(new_line_id['id'])
                                visited_lines.add(new_line_id['id'])
                                queue.append(new_line_id)
            
            if len(visited_lines)>1:
                dissolved_geometries = []
                for num in visited_lines:
                    for item in lines:
                        if item['id'] == num:
                            dissolved_geometries.append(wkt.loads(item['geom']))
                dissolved_geom = unary_union(dissolved_geometries) 
                feature = QgsFeature()
                feature.setGeometry(QgsGeometry.fromWkt(dissolved_geom.wkt))
                for point_wkt in points:
                    point = wkt.loads(point_wkt)  
                    if dissolved_geom.intersects(point):
                        feature.setAttributes([0,type,'FALSE',0,0,None,None,None,None,round(dissolved_geom.length, 2),None,'12W/24W'])
                        break
                    else:
                        feature.setAttributes([0,type,'FALSE',0,0,None,None,None,None,round(dissolved_geom.length, 2),None,'1W/2W'])
                pr.addFeature(feature)
                layer.updateExtents()
    
    QgsProject.instance().addMapLayer(layer)    

def getlayers(all_present):   
    if not all_present:
        conduit_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Conduit')[0]
        drop_layer = QgsProject.instance().mapLayersByName('Hexatronics Drop Conduit')[0]
        house_drop_layer = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
        outputs={}
        layers = { "FixedConduit": conduit_layer, "FixedDropConduit": drop_layer, "FixedHouseDrop": house_drop_layer } 
        for name, layer in layers.items(): 
            if not QgsProject.instance().mapLayersByName(name): 
                alg_params = { 'INPUT': layer, 
                               'METHOD': 1, 
                               'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
                              } 
                outputs[name] = processing.run('native:fixgeometries', alg_params) 
                outputs[name]['OUTPUT'].setName(name) 
                QgsProject.instance().addMapLayer(outputs[name]['OUTPUT']) 
                layers[name] = outputs[name]['OUTPUT'] 
                print(f"fixed {name.lower()}")
        return layers['FixedConduit'], layers['FixedDropConduit'], layers['FixedHouseDrop']
    else:
        conduit_layer = QgsProject.instance().mapLayersByName('FixedConduit')[0]
        drop_layer = QgsProject.instance().mapLayersByName('FixedDropConduit')[0]
        house_drop_layer = QgsProject.instance().mapLayersByName('FixedHouseDrop')[0]
        return conduit_layer, drop_layer, house_drop_layer
    
def main(label):
    fdh_areas_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
    highway_layer = QgsProject.instance().mapLayersByName('highway')[0]
    layer = QgsVectorLayer('LineString?crs=EPSG:2237', 'Project Path', 'memory')
    pr = layer.dataProvider()
    layer_names = ["FixedConduit", "FixedDropConduit", "FixedHouseDrop"]
    all_present = all(QgsProject.instance().mapLayersByName(name) for name in layer_names)
    print(all_present)
    pr.addAttributes([QgsField('ID', QVariant.Int),QgsField('TYPE', QVariant.String),QgsField('CROSSING', QVariant.String),
                    QgsField('SOURCE_ID', QVariant.Int),QgsField('TARGET_ID', QVariant.Int),QgsField('PHASE', QVariant.Int),
                    QgsField('DEPLOYMENT', QVariant.String),QgsField('IDENTIFIER', QVariant.String),QgsField('ELEMENTID', QVariant.String),
                    QgsField('LENGTH', QVariant.Double),QgsField('LENGTH+10', QVariant.Double),QgsField('DUCT_TYPE', QVariant.String)])
    layer.updateFields()
    if label:
        conduit_layer, drop_layer, house_drop_layer = getlayers(all_present)
        lines, road_cross, buffer_points, lineid, houses_layer = projectpath(fdh_areas_layer, conduit_layer, drop_layer, house_drop_layer, highway_layer, label)
        dissolve(lines, road_cross, buffer_points, layer, pr, 'UNDERGROUND', lineid)
        for line in houses_layer.getFeatures():
            feature = QgsFeature()
            feature.setGeometry(line.geometry())
            feature.setAttributes([0,'UNDERGROUND DROP','False',0,0,None,None,None,None,None,None,None])
            pr.addFeature(feature)
            layer.updateExtents()

class SelectFeatureTool(QgsMapToolIdentifyFeature): 
    def __init__(self, layer): 
        self.layer = layer 
        self.canvas = iface.mapCanvas() 
        super().__init__(self.canvas) 
        
    def canvasReleaseEvent(self, event): 
        result = self.identify(event.x(), event.y(), [self.layer], self.TopDownStopAtFirst) 
        if result: feature = result[0].mFeature 
        label = feature['label'] 
        msg_box = QMessageBox() 
        msg_box.setIcon(QMessageBox.Question) 
        msg_box.setWindowTitle('Confirm Selection') 
        msg_box.setText(f'Do you want to print the label: {label}?') 
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel) 
        result = msg_box.exec_() 
        if result == QMessageBox.Ok: 
            main(label)
            iface.mapCanvas().unsetMapTool(self)
            print("completed")
layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0] 
tool = SelectFeatureTool(layer) 
iface.mapCanvas().setMapTool(tool)