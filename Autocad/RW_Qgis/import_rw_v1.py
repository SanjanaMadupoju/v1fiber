from qgis.core import (
    QgsApplication,
    QgsProcessing,
    QgsVectorFileWriter,
    QgsProject
)
from processing.core.Processing import Processing
from qgis.analysis import QgsNativeAlgorithms
import processing
import tempfile
import os
from pyautocad import Autocad

# '''
# Author : accolite - Madupoju Sanjana
# description : Automates the conversion of boundary lines to Right of Way (R/W) lines and 
#               imports parcels, bore line, Toby, and DAP points into AutoCAD 
# '''
class base_map:
    
    def __init__(self,label) :
        self.label = label
        self.acad = Autocad(create_if_not_exists=True)
    
    def run(self):
        try: 
            fdh_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
            parcel_layer = QgsProject.instance().mapLayersByName('hern')[0]
            fdh = self.extract_by_expression('Polygon', fdh_layer, f'"label"  = \'{self.label}\'')
            conduit_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Conduit')[0]
            tobis_layer = QgsProject.instance().mapLayersByName('Hexatronics Toby Box')[0]
            duct_layer = QgsProject.instance().mapLayersByName('Hexatronics Duct Access Points')[0]
            if not fdh:
                raise Exception("Data is empty")
            outputs = {}
            
            alg_params = {
                'INPUT': fdh, 
                'METHOD': 1, 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['Fdh'] = processing.run('native:fixgeometries' ,alg_params)
            alg_params = {
                'INPUT': outputs['Fdh']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['fdhboundary'] = processing.run('native:boundary', alg_params)
            # QgsProject.instance().addMapLayer(outputs['fdhboundary']['OUTPUT'])
            if not parcel_layer:
                raise Exception("Parcel data is empty")
            alg_params = {
                'INPUT': parcel_layer, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
            alg_params = {
                'CONVERT_CURVED_GEOMETRIES': False,
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OPERATION': '',
                'TARGET_CRS': 'ProjectCrs',
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['FixGeometries'] = processing.run('native:reprojectlayer', alg_params)
            alg_params = {
                'ALL_PARTS': True,
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Centroids'] = processing.run('native:centroids', alg_params)
            alg_params = {
                'CONVERT_CURVED_GEOMETRIES': False,
                'INPUT': outputs['Centroids']['OUTPUT'],
                'OPERATION': '',
                'TARGET_CRS': 'ProjectCrs',
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['cen'] = processing.run('native:reprojectlayer', alg_params)
            outputs['ExtractByLocation'] = self.extract_by_location('Point', outputs['cen']['OUTPUT'], outputs['Fdh']['OUTPUT'])
            outputs['ExtractByLocation1'] = self.extract_by_location('Polygon', outputs['FixGeometries']['OUTPUT'], outputs['ExtractByLocation'])
            alg_params = {
                'INPUT': outputs['ExtractByLocation1'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['PolygonsToLines'] = processing.run('native:polygonstolines', alg_params)
            outputs['Dissolve'] = self.dissolve('Polygon', outputs['ExtractByLocation1'])
            alg_params = {
                'INPUT': outputs['Dissolve'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['parcelBoundary'] = processing.run('native:boundary', alg_params)

            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outputs['PolygonsToLines']['OUTPUT'],
                'OVERLAY': outputs['parcelBoundary']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['parcelbou'] = processing.run('native:difference', alg_params)
            
            alg_params = {
                'INPUT': outputs['parcelBoundary']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['dissbou'] = processing.run('native:multiparttosingleparts', alg_params)
            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OVERLAY': outputs['ExtractByLocation1'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Difference1'] = processing.run('native:difference', alg_params)
        
            alg_params = {
                'INPUT': outputs['Difference1']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['outerbou'] = processing.run('native:polygonstolines', alg_params)  
            # QgsProject.instance().addMapLayer(outputs['outerbou']['OUTPUT'])
            # QgsProject.instance().addMapLayer(outputs['dissbou']['OUTPUT'])
            # QgsProject.instance().addMapLayer(outputs['parcelbou']['OUTPUT'])
            map = {}
            map["Boundaries"] = outputs['dissbou']['OUTPUT']
            map["Parcels"] = outputs['parcelbou']['OUTPUT']
            map["Diff"] = outputs['outerbou']['OUTPUT']
            map["FDH_Bou"] = outputs['fdhboundary']['OUTPUT']
            alg_params = {
                'INPUT': conduit_layer, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
            }
            outputs['FixGeometries'] = processing.run('native:fixgeometries' ,alg_params)
            outputs['ExtractByLocation1'] = self.extract_by_location('MultiLineString', outputs['FixGeometries']['OUTPUT'], outputs['Fdh']['OUTPUT'])
            alg_params = {
                'DISTANCE': 8,
                'INPUT': outputs['parcelBoundary']['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines1'] = processing.run('native:offsetline', alg_params)
            alg_params = {
                'INPUT': outputs['OffsetLines1']['OUTPUT'],
                'METHOD': 0,  # Distance (Douglas-Peucker)
                'TOLERANCE': 5,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['Simplify'] = processing.run('native:simplifygeometries', alg_params)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation1'],
                'REFERENCE_LAYER': outputs['Simplify']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['conduit'] = processing.run('native:snapgeometries', alg_params)
            # QgsProject.instance().addMapLayer(outputs['conduit']['OUTPUT'])
            map["Conduit"] = outputs['conduit']['OUTPUT']
            outputs['ExtractByLocation1'] = self.extract_by_location('Point',tobis_layer, outputs['Fdh']['OUTPUT'])
            alg_params = {
                'DISTANCE': 6,
                'INPUT': outputs['parcelBoundary']['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation1'],
                'REFERENCE_LAYER': outputs['OffsetLines']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['tobis'] = processing.run('native:snapgeometries', alg_params)
            # QgsProject.instance().addMapLayer(outputs['tobis']['OUTPUT'])
            map["Tobies"] = outputs['tobis']['OUTPUT']
            outputs['ExtractByLocation1'] = self.extract_by_location('Point',duct_layer, outputs['Fdh']['OUTPUT'])
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': outputs['ExtractByLocation1'],
                'REFERENCE_LAYER': outputs['OffsetLines1']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['daps'] = processing.run('native:snapgeometries', alg_params)
            # QgsProject.instance().addMapLayer(outputs['daps']['OUTPUT'])
            map["Duct"] = outputs['daps']['OUTPUT']
            self.import_dwg(map)
            # self.dwg.run(map)
            # qgs.exitQgis()
              
        except Exception as e:
            print(f"An error occurred: {str(e)}")
    
    def dissolve(self, layer_type, layer):
        dissolved_geom = QgsGeometry.unaryUnion([f.geometry() for f in layer.getFeatures()])
        dissolved_layer = QgsVectorLayer(layer_type+"?crs=" + layer.crs().authid(), "Dissolved", "memory")
        data_provider = dissolved_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)
        dissolved_layer.updateFields()
        new_feature = QgsFeature()
        new_feature.setGeometry(dissolved_geom)
        first_feature = next(layer.getFeatures(), None)
        if first_feature:
            new_feature.setAttributes(first_feature.attributes())
        data_provider.addFeatures([new_feature])
        return dissolved_layer
        
    def extract_by_expression(self, layer_type, layer, expression):
        exp = QgsExpression(expression)
        context = QgsExpressionContext()
        context.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(layer))

        selected_features = []
        for feature in layer.getFeatures():
            context.setFeature(feature)  # Set the current feature in the context
            if exp.evaluate(context):  # Evaluate the expression
                selected_features.append(feature)

        memory_layer = QgsVectorLayer(
            f"{layer_type}?crs={layer.crs().authid()}",
            "Extracted",
            "memory"
        )
        data_provider = memory_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)  # Add field definitions
        memory_layer.updateFields()
        data_provider.addFeatures(selected_features)  # Add selected features
        return memory_layer
    
    def extract_by_location(self, layer_type, layer, intersect_layer):
        index = QgsSpatialIndex(intersect_layer.getFeatures())
        selected_features = []
 
        for feature in layer.getFeatures():
            geom = feature.geometry()
            ids = index.intersects(geom.boundingBox())  # Bounding box intersection
            for id in ids:
                intersecting_feature = intersect_layer.getFeature(id)
                if geom.intersects(intersecting_feature.geometry()):
                    selected_features.append(feature)
                    break
        memory_layer = QgsVectorLayer(layer_type+"?crs=" + layer.crs().authid(), "Extracted", "memory")
        data_provider = memory_layer.dataProvider()
        fields = layer.fields()
        data_provider.addAttributes(fields)
        memory_layer.updateFields()
        data_provider.addFeatures(selected_features)
        return memory_layer
    
    def import_dwg(self,map):
        with tempfile.TemporaryDirectory() as temp_dir:
            list = []
            for i, ele in enumerate(map, start=1):
                file = os.path.join(temp_dir, f"{ele}.shp")
                writer = QgsVectorFileWriter.writeAsVectorFormat(map[ele], file, 'UTF-8', driverName='ESRI Shapefile')
                if writer[0] != QgsVectorFileWriter.NoError:
                    print(f"Error occurred while saving shapefile: {writer}")
                file = file.replace('\\', '/')
                list.append(file)

            print("Shapefile saved successfully.")
                
            if not self.acad:
                print("Failed to connect to any version of AutoCAD or AutoCAD Map 3D")
                # exit()
                
            try:
                doc = self.acad.doc

                if os.path.exists(list[0]) and os.path.exists(list[1]):
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[1]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'((command "_.CHANGE" (ssget "X" \'((8 . "Parcels"))) "" "P" "LA" "Property Line"))\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Property Line"))) "" "P" "S" "0.7")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[0]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Boundaries"))) "" "P" "LA" "Right Of Way")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Right Of Way"))) "" "P" "S" "0.9")\n\n')
                    doc.SendCommand(f'(command "._zoom" "e")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[2]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[3]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "FDH_Bou"))) "" "P" "LA" "FDH Boundary")\n\n')
                    doc.SendCommand(f'(command "_.PEDIT" "M" (ssget "X" \'((8 . "FDH Boundary"))) "" "W" 8 "")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[4]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Conduit"))) "" "P" "LA" "BORE")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "LT" "BORE _LINE")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "S" "0.05")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[5]}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "TOBY BOX" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Tobies"))) "" "P" "LA" "Hexatronics_Toby_Box")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[6]}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "DAP (HAND DIG)" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Duct"))) "" "P" "LA" "Hexatronics_Duct_Access_P")\n\n')
                    doc.SendCommand(f'(command "_.LTSCALE" "20")\n')
                        # doc.SendCommand(f'(load "{lisp_file}")\n')
                        # doc.SendCommand(f'(c:MapImportShapefile "{qgis_shapefile1}" "{qgis_shapefile2}")\n')
                    print("Please check AutoCAD to ensure the import was successful.")
                    print("Script execution completed.")
                else:
                    print("Shapefiles not found!")

            except Exception as e:
                print(f"An error occurred: {str(e)}")
                print("Make sure AutoCAD is running and you have necessary permissions.")

class SelectFeatureTool(QgsMapToolIdentifyFeature):
    def __init__(self, layer,model_instance):
        self.layer = layer
        self.model_instance = model_instance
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
            iface.mapCanvas().unsetMapTool(self)
            self.model_instance.label = label
            self.model_instance.run()
           
model_instance = base_map("Default Label")
layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
tool = SelectFeatureTool(layer,model_instance)
iface.mapCanvas().setMapTool(tool)           