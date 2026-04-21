#imports the all data in autocad
from qgis.core import (
    QgsVectorFileWriter
)
import tempfile
import os
from pyautocad import Autocad

class import_dwg:
    
    def __init__(self) :
        self.acad = Autocad(create_if_not_exists=True)
    
    def run(self, map):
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
                exit()
                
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