# for non overlapping  r/w lines for single fdh and aligned points and lines on offset
from qgis.core import (
    QgsApplication,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsProcessing,
    QgsField,
    QgsWkbTypes,
    QgsVectorFileWriter
)
import tempfile
from qgis.analysis import QgsNativeAlgorithms
import PyQt5
import processing
from processing.core.Processing import Processing
from com.accolite.v1fiber.utils.db_util import db_util
import win32com.client
import time
import os
 
 
class NonOverlappingRW:
    def __init__(self):
        self.db=db_util()
 
    def run(self):
        self.process_algorithm()

    def query_to_vector_layer(self, rows, geom_type):
        # Initialize the layer with the correct geometry type and CRS
        layer = QgsVectorLayer(f'{geom_type}?crs=EPSG:2237', "parcels", "memory")
        
        # Get the data provider
        provider = layer.dataProvider()
        
        # Define fields based on the first row (assuming all rows have the same structure)
        if rows:
            fields = []
            for key in rows[0].keys():
                if key != 'geom':  # Exclude geometry from attributes
                    fields.append(QgsField(key, PyQt5.QtCore.QVariant.String))
            
            # Add geometry field if needed
            fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))
            
            provider.addAttributes(fields)
            layer.updateFields()
        
            # Add features to the layer
            for row in rows:
                feature = QgsFeature()
                # Set geometry from WKT
                feature.setGeometry(QgsGeometry.fromWkt(row['geom']))
                # Set attributes (excluding the geometry)
                attributes = []
                for key in row.keys() :
                    if key != 'geom':
                        if row[key]!= None:
                            attributes.append(str(row[key]))
                        else:
                            attributes.append(row[key])
                feature.setAttributes(attributes)
                provider.addFeature(feature)
        
        return layer
    
    # connects to autocad
    def try_connect_autocad(self, prog_id):
        try:
            return win32com.client.Dispatch(prog_id)
        except:
            return None
        
    def getColumns(self, table_name):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'WO7' AND table_name = '{table_name}'
            """
        )
        
    def convert_to_string(self, value, dt):
                    if isinstance(value, PyQt5.QtCore.QVariant):
                        value = value if not value.isNull() else None
                    
                    if value is None:
                        return 'NULL'
                    
                    if dt in ['character varying', 'text']:
                        value = value.replace("'", "''")
                        return f"'{value}'"  # Add single quotes for strings

                    # Handle numeric types
                    if dt in ['integer', 'bigint', 'numeric', 'real', 'double precision']:
                        return str(value)  # No quotes for numbers

                    # Handle date and timestamp types
                    if dt in ['date', 'timestamp', 'timestamp with time zone']:
                        return f"'{value}'"
                    
                    return f'"{value}"'
        
    def process_algorithm(self):
        outputs = {}
        
        # Qgis setup
        QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.34.6", True)  
        qgs = QgsApplication([], False)
        qgs.initQgis()
        Processing.initialize()
        qgs.processingRegistry().addProvider(QgsNativeAlgorithms())
        
        print("enter fdh number")
        number = input()
        
         # gets the geometry from database
        column_names = self.db.execute_query(self.getColumns('Hern_0016'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom'] 
        ]
        column_list = ', '.join(filtered_column_names)
        rows = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list} FROM \"WO7\".\"Hern_0016\"') 
        layer = self.query_to_vector_layer(rows, "Polygon") 
        
        column_names = self.db.execute_query(self.getColumns('fdhs_hern'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom'] 
        ]
        column_list1 = ', '.join(filtered_column_names) 
        fdh = self.db.execute_query(f'SELECT ST_AsText(geom) AS geom, {column_list1} FROM "WO7".fdhs_hern where label = \'HERN0016_FDH-{number}\'') 
        layer1 = self.query_to_vector_layer(fdh, "Polygon")
        
        column_names = self.db.execute_query(self.getColumns('cond_hern'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in (['geom', 'length+10'])
        ]
        column_list = ', '.join(filtered_column_names)
        conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list}, "length+10" FROM "WO7".cond_hern')
        layer2 = self.query_to_vector_layer(conduits, "MultiLineString") 
        
        column_names = self.db.execute_query(self.getColumns('toby_hern'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) else col["column_name"]
            for col in column_names
            if col['column_name'] not in (['geom', 'da id'])
        ]
        column_list = ', '.join(filtered_column_names)
        conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list}, "da id" FROM "WO7".toby_hern')
        layer3 = self.query_to_vector_layer(conduits, "Point")
        
        column_names = self.db.execute_query(self.getColumns('duct_hern'))
        filtered_column_names = [
            f'"{col["column_name"]}"' if any(char.isupper() for char in col["column_name"]) or ' ' in col["column_name"] else col["column_name"]
            for col in column_names
            if col['column_name'] not in ['geom']
        ]
        column_list = ', '.join(filtered_column_names)
        conduits = self.db.execute_query(f'SELECT ST_AsText(geom) as geom, {column_list} FROM "WO7".duct_hern')
        layer4 = self.query_to_vector_layer(conduits, "Point") 
        
        print("Layer Created----")
        
        # fix geometries of parcels
        alg_params = {
                'INPUT': layer, 
                'METHOD': 1, # Linework 
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        }
        outputs['FixGeometries1'] = processing.run('native:fixgeometries' ,alg_params)
          
        # fix geometries of fdh
        alg_params = {
            'INPUT': layer1, 
            'METHOD': 1, # Linework 
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        }
        outputs['FixGeometries2'] = processing.run('native:fixgeometries' ,alg_params)
        
        # fix geometries of conduit
        alg_params = {
            'INPUT': layer2, 
            'METHOD': 1, # Linework 
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT 
        }
        outputs['FixGeometries3'] = processing.run('native:fixgeometries' ,alg_params)
        
        for feature in layer1.getFeatures():
            attribute_value = feature.attributes()
            self.table_name = attribute_value[5]
            
        # generating Centroids of parcels
        alg_params = {
            'ALL_PARTS': True,
            'INPUT': outputs['FixGeometries1']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Centroids'] = processing.run('native:centroids', alg_params)
        
        # Extract by location(centroids)
        alg_params = {
            'INPUT': outputs['Centroids']['OUTPUT'],
            'INTERSECT': outputs['FixGeometries2']['OUTPUT'],
            'PREDICATE': [6],  # are within
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation'] = processing.run('native:extractbylocation', alg_params)
        
        # Extract by location(parcels)
        alg_params = {
            'INPUT': outputs['FixGeometries1']['OUTPUT'],
            'INTERSECT': outputs['ExtractByLocation']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation1'] = processing.run('native:extractbylocation', alg_params)

        # Converts Polygons to lines(parcels)
        alg_params = {
            'INPUT': outputs['ExtractByLocation1']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['PolygonsToLines'] = processing.run('native:polygonstolines', alg_params)
        
        # dissolve the polygons
        alg_params = {
            'FIELD': [''],
            'INPUT': outputs['ExtractByLocation1']['OUTPUT'],
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Dissolve'] = processing.run('native:dissolve', alg_params)
        
        # gets the boundary of dissolved parcels
        alg_params = {
            'INPUT': outputs['Dissolve']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Boundary'] = processing.run('native:boundary', alg_params)
        
        # gets the internal parcels excluding the bounadary
        alg_params = {
            'GRID_SIZE': None,
            'INPUT': outputs['PolygonsToLines']['OUTPUT'],
            'OVERLAY': outputs['Boundary']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Difference'] = processing.run('native:difference', alg_params)

        # MultipartToSingleparts
        alg_params = {
            'INPUT': outputs['Boundary']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['MultipartToSingleparts'] = processing.run('native:multiparttosingleparts', alg_params)
        
        # Difference (to get outer parcels)
        alg_params = {
            'GRID_SIZE': None,
            'INPUT': outputs['FixGeometries1']['OUTPUT'],
            'OVERLAY': outputs['ExtractByLocation1']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Difference1'] = processing.run('native:difference', alg_params)
        
        # converting outer parcels to line
        alg_params = {
            'INPUT': outputs['Difference1']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['PolygonsToLines1'] = processing.run('native:polygonstolines', alg_params)
        
        # gets fdh boundary
        alg_params = {
            'INPUT': outputs['FixGeometries2']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Boundary1'] = processing.run('native:boundary', alg_params)
        
        # Extract by location(gets conduit which intersect the given fdh)
        alg_params = {
            'INPUT': outputs['FixGeometries3']['OUTPUT'],
            'INTERSECT': outputs['FixGeometries2']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation2'] = processing.run('native:extractbylocation', alg_params)
        
        # Offset lines(4 feet away from boundary)
        alg_params = {
            'DISTANCE': 4,
            'INPUT': outputs['Boundary']['OUTPUT'],
            'JOIN_STYLE': 2,  # Bevel
            'MITER_LIMIT': 2,
            'SEGMENTS': 8,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['OffsetLines1'] = processing.run('native:offsetline', alg_params)
        
        # Simplify(offset)
        alg_params = {
            'INPUT': outputs['OffsetLines1']['OUTPUT'],
            'METHOD': 0,  # Distance (Douglas-Peucker)
            'TOLERANCE': 5,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Simplify'] = processing.run('native:simplifygeometries', alg_params)

        # Snap geometries to layer(bore)
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['ExtractByLocation2']['OUTPUT'],
            'REFERENCE_LAYER': outputs['Simplify']['OUTPUT'],
            'TOLERANCE': 30,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer1'] = processing.run('native:snapgeometries', alg_params)
        
        # Extract by location(toby points)
        alg_params = {
            'INPUT': layer3,
            'INTERSECT': outputs['FixGeometries2']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation3'] = processing.run('native:extractbylocation', alg_params)
        
        # Offset lines(2 feet from boundary)
        alg_params = {
            'DISTANCE': 2,
            'INPUT': outputs['Boundary']['OUTPUT'],
            'JOIN_STYLE': 2,  # Bevel
            'MITER_LIMIT': 2,
            'SEGMENTS': 8,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['OffsetLines'] = processing.run('native:offsetline', alg_params)
        
        # Snap geometries to layer(tobies)
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['ExtractByLocation3']['OUTPUT'],
            'REFERENCE_LAYER': outputs['OffsetLines']['OUTPUT'],
            'TOLERANCE': 30,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer'] = processing.run('native:snapgeometries', alg_params)
        
        # Extract by location(dap points)
        alg_params = {
            'INPUT': layer4,
            'INTERSECT': outputs['FixGeometries2']['OUTPUT'],
            'PREDICATE': [0],  # intersect
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ExtractByLocation4'] = processing.run('native:extractbylocation', alg_params)
        
        # Snap geometries to layer(dap points)
        alg_params = {
            'BEHAVIOR': 0,  # Prefer aligning nodes, insert extra vertices where required
            'INPUT': outputs['ExtractByLocation4']['OUTPUT'],
            'REFERENCE_LAYER': outputs['OffsetLines1']['OUTPUT'],
            'TOLERANCE': 30,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SnapGeometriesToLayer2'] = processing.run('native:snapgeometries', alg_params)

        boundary_layer = outputs['MultipartToSingleparts']['OUTPUT']
        parcel_layer = outputs['Difference']['OUTPUT']
        diff_layer = outputs['PolygonsToLines1']['OUTPUT']
        fdh_boundary = outputs['Boundary1']['OUTPUT']
        dist_conduit = outputs['SnapGeometriesToLayer1']['OUTPUT']
        toby_box = outputs['SnapGeometriesToLayer']['OUTPUT']
        duct_point = outputs['SnapGeometriesToLayer2']['OUTPUT']
        
        # creates the temporary directory
        with tempfile.TemporaryDirectory() as temp_dir:
            qgis_shapefile1 = os.path.join(temp_dir, "Boundaries.shp")
            qgis_shapefile2 = os.path.join(temp_dir, "Parcels.shp")
            qgis_shapefile3 = os.path.join(temp_dir, "Diff.shp")
            qgis_shapefile4 = os.path.join(temp_dir, "FDH_Bou.shp")
            qgis_shapefile5 = os.path.join(temp_dir, "Conduit.shp")
            qgis_shapefile6 = os.path.join(temp_dir, "Toby.shp")
            qgis_shapefile7 = os.path.join(temp_dir, "Duct.shp")
            
            # writes the data into shapefile
            writer = QgsVectorFileWriter.writeAsVectorFormat(boundary_layer, qgis_shapefile1, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(parcel_layer, qgis_shapefile2, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(diff_layer, qgis_shapefile3, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(fdh_boundary, qgis_shapefile4, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(dist_conduit, qgis_shapefile5, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(toby_box, qgis_shapefile6, 'UTF-8', driverName='ESRI Shapefile')
            QgsVectorFileWriter.writeAsVectorFormat(duct_point, qgis_shapefile7, 'UTF-8', driverName='ESRI Shapefile')
            
            if writer[0] != QgsVectorFileWriter.NoError:
                print(f"Error occurred while saving shapefile: {writer}")

            print("Shapefile saved successfully.")
            
            # List of ProgIDs to try
            autocad_ids = [
                "AutoCAD.Application.24",  # AutoCAD 2024
                "AutoCAD.Application.23",  # AutoCAD 2023
                "AutoCAD.Application.22",  # AutoCAD 2022
                "AutoCAD.Application",     # Generic AutoCAD
                "MapApplication.Application.24",  # Map 3D 2024
                "MapApplication.Application.23",  # Map 3D 2023
                "MapApplication.Application.22",  # Map 3D 2022
                "MapApplication.Application"      # Generic Map 3D
            ]

            acad = None
            
            # connects to the autocad
            for prog_id in autocad_ids:
                acad = self.try_connect_autocad(prog_id)
                if acad:
                    print(f"Connected using: {prog_id}")
                    break
                
            if not acad:
                print("Failed to connect to any version of AutoCAD or AutoCAD Map 3D")
                exit()
                
            try:
                # Try to get the active document, if none exists, create a new one
                try:
                    doc = acad.ActiveDocument
                except:
                    doc = acad.Documents.Add()
                    time.sleep(2)  # Give AutoCAD a moment to create the document

                # Make sure we have a document
                if doc is None:
                    raise Exception("Failed to get or create an AutoCAD document")

                # Import the shapefile into AutoCAD Map 3D
                if os.path.exists(qgis_shapefile1) and os.path.exists(qgis_shapefile2):
                    qgis_shapefile1 = qgis_shapefile1.replace('\\', '/')
                    qgis_shapefile2 = qgis_shapefile2.replace('\\', '/')
                    qgis_shapefile3 = qgis_shapefile3.replace('\\', '/')
                    qgis_shapefile4 = qgis_shapefile4.replace('\\', '/')
                    qgis_shapefile5 = qgis_shapefile5.replace('\\', '/')
                    qgis_shapefile6 = qgis_shapefile6.replace('\\', '/')
                    qgis_shapefile7 = qgis_shapefile7.replace('\\', '/')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile2}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'((command "_.CHANGE" (ssget "X" \'((8 . "Parcels"))) "" "P" "LA" "Property Line"))\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Property Line"))) "" "P" "S" "0.7")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile1}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Boundaries"))) "" "P" "LA" "Right Of Way")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Right Of Way"))) "" "P" "S" "0.9")\n\n')
                    doc.SendCommand(f'(command "._zoom" "e")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile3}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile4}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile5}" "N" "Layer" "A" "D" "C" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "FDH_Bou"))) "" "P" "LA" "FDH Boundary")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Conduit"))) "" "P" "LA" "BORE")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "LT" "BORE _LINE")\n\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "BORE"))) "" "P" "S" "0.05")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile6}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "TOBY BOX" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Toby"))) "" "P" "LA" "Hexatronics_Toby_Box")\n\n')
                    doc.SendCommand(f'(command "_-MapImport" "SHP" "{qgis_shapefile7}" "N" "Layer" "A" "D" "C" "P" "L" "A" "T" "DAP (HAND DIG)" "P" "proceed")\n')
                    doc.SendCommand(f'(command "_.CHANGE" (ssget "X" \'((8 . "Duct"))) "" "P" "LA" "Hexatronics_Duct_Access_P")\n\n')
                    doc.SendCommand(f'(command "_.LTSCALE" "20")\n')
                        # doc.SendCommand(f'(load "{lisp_file}")\n')
                        # doc.SendCommand(f'(c:MapImportShapefile "{qgis_shapefile1}" "{qgis_shapefile2}")\n')
                    print("Please check AutoCAD to ensure the import was successful.")

                else:
                    print("Shapefiles not found!")

            except Exception as e:
                print(f"An error occurred: {str(e)}")
                print("Make sure AutoCAD is running and you have necessary permissions.")

            print("Script execution completed.")
            
        qgs.exitQgis()