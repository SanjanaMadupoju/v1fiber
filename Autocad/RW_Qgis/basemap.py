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
    
    def __init__(self) :
        self.acad = Autocad(create_if_not_exists=True)
        self.parcel_layer = ""
    
    def run(self):
        try: 
            name, ok = QInputDialog.getText(None, "Enter Details", "Please enter parcel layer name:")
            if ok and name.strip():
                name = name.strip()
                self.parcel_layer = QgsProject.instance().mapLayersByName(f'{name}')[0]
            else:
                print("enter parcel name")
                return
            olt_layer = QgsProject.instance().mapLayersByName('Hexatronics Nokia Equipment Boundaries')[0]
            conduit_layer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Conduit')[0]
            tobis_layer = QgsProject.instance().mapLayersByName('Hexatronics Toby Box')[0]
            duct_layer = QgsProject.instance().mapLayersByName('Hexatronics Duct Access Points')[0]
            drop_layer = QgsProject.instance().mapLayersByName('Hexatronics House Drops')[0]
            add_layer = QgsProject.instance().mapLayersByName('Hexatronics Addresses')[0]
            outputs = {}
        
            if not self.parcel_layer:
                raise Exception("Parcel data is empty")
            
            alg_params = {
                'INPUT': self.parcel_layer,
                'INTERSECT': olt_layer,
                'PREDICATE': [0],  
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['add'] = processing.run('native:extractbylocation', alg_params)
            
            # alg_params = {
            #     'CONVERT_CURVED_GEOMETRIES': False,
            #     'INPUT': outputs['add']['OUTPUT'],
            #     'OPERATION': '',
            #     'TARGET_CRS': 'ProjectCrs',
            #     'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            # }
            # outputs['FixGeometries'] = processing.run('native:reprojectlayer', alg_params)
            outputs['FixGeometries'] = outputs['add']
            
            alg_params = {
                'INPUT': outputs['FixGeometries']['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['PolygonsToLines'] = processing.run('native:polygonstolines', alg_params)
    
            outputs['Dissolve'] = self.dissolve('Polygon', outputs['FixGeometries']['OUTPUT'])
            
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
         
            map = {}
            map["Boundaries"] = outputs['dissbou']['OUTPUT']
            map["Parcels"] = outputs['parcelbou']['OUTPUT']
    
            alg_params = {
                'DISTANCE': 4,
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
                'INPUT': conduit_layer,
                'REFERENCE_LAYER': outputs['Simplify']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['conduit'] = processing.run('native:snapgeometries', alg_params)
            
            map["Conduit"] = outputs['conduit']['OUTPUT']
            alg_params = {
                'DISTANCE': 2,
                'INPUT': outputs['parcelBoundary']['OUTPUT'],
                'JOIN_STYLE': 2,  # Bevel
                'MITER_LIMIT': 2,
                'SEGMENTS': 8,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': tobis_layer,
                'REFERENCE_LAYER': outputs['OffsetLines']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['tobis'] = processing.run('native:snapgeometries', alg_params)
           
            map["Tobies"] = outputs['tobis']['OUTPUT']
            alg_params = {
                'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
                'INPUT': duct_layer,
                'REFERENCE_LAYER': outputs['OffsetLines1']['OUTPUT'],
                'TOLERANCE': 30,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outputs['daps'] = processing.run('native:snapgeometries', alg_params)
            
            map["Duct"] = outputs['daps']['OUTPUT']
            map['Drop'] = drop_layer
            map['Add'] = add_layer
            self.import_dwg(map)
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
        print("importing dwg file")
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
                
            try:
                doc = self.acad.doc

                if os.path.exists(list[0]) and os.path.exists(list[1]):
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[1]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'((command "_.CHANGE" (ssget "X" \'((8 . "Parcels"))) "" "P" "LA" "Property Line"))\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Property Line"))) "" "P" "S" "0.7")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[0]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "._PEDIT" "M" (ssget "X" \'((0 . "LINE") (8 . "Property Line"))) "" "Y" "J" "" "")\n\n')
                    doc.SendCommand(f'(command "._PEDIT" "M" (ssget "X" \'((0 . "LWPOLYLINE") (8 . "Property Line"))) "" "L" "ON" "")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Boundaries"))) "" "P" "LA" "Right Of Way")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Right Of Way"))) "" "P" "S" "0.9")\n\n')
                    doc.SendCommand(f'(command "._zoom" "e")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[2]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Conduit"))) "" "P" "LA" "BORE")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "LT" "BORE _LINE")\n\n')
                    doc.SendCommand(f'(command "._PEDIT" "M" (ssget "X" \'((0 . "LINE") (8 . "BORE"))) "" "")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "S" "0.05")\n\n')
                    doc.SendCommand(f'(command "._PEDIT" "M" (ssget "X" \'((8 . "BORE"))) "" "W" "0.5" "")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[3]}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "TOBY BOX" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Tobies"))) "" "P" "LA" "Hexatronics_Toby_Box")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[4]}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "DAP (HAND DIG)" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Duct"))) "" "P" "LA" "Hexatronics_Duct_Access_P")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[5]}" "N" "Layer" "A" "D" "C" "P" "proceed")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{list[6]}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "Address point" "P" "proceed")\n\n')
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

model_instance = base_map()
model_instance.run()        