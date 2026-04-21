from qgis.core import QgsProject, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsField,QgsVectorLayer
from PyQt5.QtCore import QVariant
from qgis.core import QgsProject, QgsExpressionContext, QgsExpressionContextUtils
import os
from pathlib import Path
#in shell pip install xlsxwriter
import xlsxwriter
from xlsxwriter.exceptions import FileCreateError

class v1fiberBOM:
    
    def __init__(self):
        pass 
    
    def calculate_length(self,layer_name, cable_types,worksheet,wrap_center_format,row):
        layer = QgsProject.instance().mapLayersByName(layer_name)[0]
        for idx, cable_type in enumerate(cable_types, start=1):
            total_length = 0.0
            filtered_features = layer.getFeatures(f'"type" = \'{cable_type}\'')
            for feature in filtered_features:
                length = float(feature['length']) if isinstance(feature['length'], (int, float, str)) else 0.0
                total_length += float(length)
            worksheet.write(row, 4, round(total_length, 2), wrap_center_format)
            row += 1
        return row

    def count(self,iterator, worksheet, wrap_center_format,row):
        geom_count = sum(1 for _ in iterator)
        worksheet.write(row, 4, geom_count,wrap_center_format)
        row+=1
        return row

    def calculate_quantity(self):
        try:
            home_dir = Path.home()
            downloads_path = str(home_dir / "Downloads").replace('\\', '/')
            workbook = xlsxwriter.Workbook(f'{downloads_path}/bom.xlsx')
            # workbook = xlsxwriter.Workbook('C:/Users/madupoju.sanjana/Documents/fiber_lengths.xlsx')
            worksheet = workbook.add_worksheet()
            headers = ['Architecture', 'DA ID', 'HLD Item','BOM Item','QTY','UoM','Municipality','Material Cost','ALT_Material_Cost','ALT_Labor_Cost','ALT_Engineering_Cost','ALT_Total_Cost','ALT_Item_Total']
            header_format = workbook.add_format({'bold': True, 'font_size': 16,'bg_color': '#FFC000','font_color': '#FFFFFF', 'align': 'center', 'valign': 'vcenter'})
            for col, header in enumerate(headers):
                worksheet.write(0, col, header, header_format)
            wrap_center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
            worksheet.set_row(0, 20)
            worksheet.set_column('A:A', 20)
            worksheet.set_column('B:B', 10)
            worksheet.set_column('C:C', 60)
            worksheet.set_column('D:D', 75)
            worksheet.set_column('E:E', 25)
            worksheet.set_column('G:G', 20)
            hld_item = ['Cable 12F (Stingray)','Cable 48F (Loose-tube)','Cable 96F (Loose-tube)','Cable 144F (Ribbonized)','Cable 288F (Ribbonized)','Closure (Channel G5)','Duct Branch Location (Drop)','Drop box (Underground Access Point)','Duct Branch Location (Distro)','Duct: Conventional (size 1.25) - Feeder','Duct: Conventional (size 1.5) - Feeder','Duct: Conventional (size 2) - Feeder',
                        'Duct: Microduct Bundle (size 1) - 1-Way Microduct Bank','Duct: Microduct Bundle (size 2) - 2-Way Microduct Bank','Duct: Microduct Bundle (size 12) - 12-Way Microduct Bank','Duct: Microduct Bundle (size 24) - 24-Way Microduct Bank','Handhole (30x48x36)','Handhole (24x36x24)','Handhole (17x30x24)','Handhole (13x24x18)','Micro Duct Connector',
                        'Primary Cabinet (Splitter Enclosure)','Splitter (1:32 LCPE)','Feeder/Distribution Trench (Crossing) (Variable)','Feeder/Distribution Trench (Variable)','Drop Trench (Crossing) (Variable)','Drop Trench (Variable)','Trench (Crossing) (Variable)','Trench (Variable)','Pole (Existing)'
                        ]
            bom_item = ['Hexatronic-MC-Underground Cable, Stingray, 12F','Hexatronic-MC-Underground Cable, Loose-tube, 48F','Hexatronic-MC-Underground Cable, Loose-tube, 96F','Hexatronic-MC-Underground Cable, Ribbonized, 144F','Hexatronic-MC-Underground Cable, Ribbonized, 288F','Hexatronic-MC-Channel G5 Enclosure','Hexatronic-MC-Toby 2 Box','Hexatronic-MC-Duct Access Point (Drop)',
                        'Hexatronic-MC-Duct Access Point (Branch)','Hexatronic-MC-Conduit, 1.25"','Hexatronic-MC-Conduit, 1.50"' ,'Hexatronic-MC-Conduit, 2.00"' ,'Hexatronic-MC-Conduit, 1-Way Microduct Bank','Hexatronic-MC-Conduit, 2-Way Microduct Bank','Hexatronic-MC-Conduit, 12-Way Microduct Bank','Hexatronic-MC-Conduit, 24-Way Microduct Bank','Hexatronic-MC-Handhole, 30"x48"x36"','Hexatronic-MC-Handhole, 24"x36"x24"',
                        'Hexatronic-MC-Handhole, 17"x30"x24"','Hexatronic-MC-Handhole, 13"x24"x18"','Hexatronic-MC-Microduct Connector','Hexatronic-MC-Hexatronics (FOSC-B),(FOSC-C) Splitter Enclosure','Hexatronic-MC-Splitter Card, 1x32','Hexatronic-MC-Feeder & Distribution Public ROW Trench/Bore, Street Crossing','Hexatronic-MC-Feeder & Distribution Public ROW Trench/Bore',
                        'Hexatronic-MC-Drop Public ROW Trench/Bore, Street Crossing','Hexatronic-MC-Drop Public ROW Trench/Bore','Public ROW Trench/Bore, Street Crossing','Public ROW Trench/Bore','Hexatronic-MC-Pole',
                        ]
            UOM = ['FT','FT','FT','FT','FT','EA','EA','EA','EA','FT','FT','FT','FT','FT','FT','FT','EA','EA','EA','EA','EA','EA','EA','FT','FT','FT','FT','FT','FT','EA']
            name, ok = QInputDialog.getText(None, "Enter Details", "Please enter DA ID:")
            if not ok:
                print("enter DA ID")
                return 
            name1, ok1 = QInputDialog.getText(None, "Enter Details", "Please enter Municipality name:")
            if not ok1:
                print("enter muncipality name")
                return 
            for i in range(1,31):
                worksheet.write(i, 0, "Hexatronics",wrap_center_format)
                worksheet.write(i, 1, name.strip(),wrap_center_format)
                worksheet.write(i, 2, hld_item[i-1],wrap_center_format)
                worksheet.write(i, 3, bom_item[i-1],wrap_center_format)
                worksheet.write(i, 5, UOM[i-1],wrap_center_format)
                worksheet.write(i, 6, name1.strip(),wrap_center_format)
            row = 1
            cable_types = ['UCABLE-S12','UCABLE-LT-48','UCABLE-LT-96','UCABLE-R-144','UCABLE-R-288']
            row = self.calculate_length("Hexatronics Feeder Fiber",cable_types,worksheet,wrap_center_format,row)
            for layers in ["Hexatronics Project Closures","Hexatronics Toby Box"]:
                layer = QgsProject.instance().mapLayersByName(layers)[0]
                iterator = layer.getFeatures()
                row = self.count(iterator, worksheet, wrap_center_format,row)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Duct Access Points")[0]
            types = ['DAP-DROP','DAP-BRANCH']
            for idx, type in enumerate(types, start=1):
                filtered_features = layer.getFeatures(f'"type" = \'{type}\'')
                row = self.count(filtered_features, worksheet, wrap_center_format,row)
            cable_types = ['CONDUIT-125','CONDUIT-150','CONDUIT-200']
            row = self.calculate_length("Hexatronics Feeder Conduit",cable_types,worksheet,wrap_center_format,row)
            cable_types = ['CONDUIT-MD-1W','CONDUIT-MD-2W']
            row = self.calculate_length("Hexatronics Drop Conduit",cable_types,worksheet,wrap_center_format,row)
            cable_types = ['CONDUIT-MD-12W','CONDUIT-MD-24W']
            row = self.calculate_length("Hexatronics Distribution Conduit",cable_types,worksheet,wrap_center_format,row)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Access Structures")[0]
            types = ['Handhole, 30"x48"x36"','Handhole, 24"x36"x24"','Handhole, 17"x30"x24"','Handhole, 13"x24"x18"']
            for idx, type in enumerate(types, start=1):
                filtered_features = layer.getFeatures(f'"type" = \'{type}\'')
                row = self.count(filtered_features, worksheet, wrap_center_format,row)
            layer = QgsProject.instance().mapLayersByName("FDH")[0]
            iterator = layer.getFeatures()
            geom_count1 = sum(1 for _ in iterator)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Drop Conduit")[0]
            filtered_features = layer.getFeatures(f'"type" = \'CONDUIT-MD-1W\'')
            total_length1=sum(1 for _ in filtered_features)
            filtered_features = layer.getFeatures(f'"type" = \'CONDUIT-MD-2W\'')
            total_length2 = sum(1 for _ in filtered_features)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Duct Access Points")[0]
            filtered_features = layer.getFeatures(f'"type" = \'DAP-BRANCH\'')
            geom_count2 = sum(1 for _ in filtered_features)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Nokia Equipment Boundaries")[0]
            filtered_features = layer.getFeatures()
            total_length3 = 0.0
            for feature in filtered_features:
                length = float(feature['HOMECOUNT']) if isinstance(feature['HOMECOUNT'], (int, float, str)) else 0.0
                total_length3 += float(length)
            geom_count = 0.0
            geom_count = (geom_count1*96)+(total_length1*2)+(total_length2*4)+(geom_count2*12)+total_length3
            worksheet.write(row, 4, geom_count,wrap_center_format)
            row+=1
            layer = QgsProject.instance().mapLayersByName("Hexatronics Project Closures")[0]
            iterator = layer.getFeatures(f'"type" = \'FOSC-B\' OR "type" = \'FOSC-C\'')
            row = self.count(iterator, worksheet, wrap_center_format,row)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Splitters")[0]
            iterator = layer.getFeatures(f'"type" = \'SPLITTER-1X32\'')
            row = self.count(iterator, worksheet, wrap_center_format,row)
            layer = QgsProject.instance().mapLayersByName("Hexatronics Feeder Conduit")[0]
            total_length = 0.0
            for feature in layer.getFeatures():
                length = float(feature['length']) if isinstance(feature['length'], (int, float, str)) else 0.0
                total_length += float(length)
            print(total_length)
            rem = total_length/10
            worksheet.write(row, 4, round(rem, 2), wrap_center_format)
            row += 1
            worksheet.write(row, 4, round((total_length-rem), 2), wrap_center_format)
            row += 1
            #here
            total_length = 0.0
            layer = QgsProject.instance().mapLayersByName("Hexatronics Drop Conduit")[0]
            for feature in layer.getFeatures():
                length = float(feature['length']) if isinstance(feature['length'], (int, float, str)) else 0.0
                total_length += float(length)
            print(total_length)
            rem = total_length/10
            worksheet.write(row, 4, round(rem, 2), wrap_center_format)
            row += 1
            worksheet.write(row, 4, round((total_length-rem), 2), wrap_center_format)
            row += 1
            layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Conduit")[0]
            for feature in layer.getFeatures():
                length = float(feature['length']) if isinstance(feature['length'], (int, float, str)) else 0.0
                total_length += float(length)
            print(total_length)
            rem = total_length/10
            worksheet.write(row, 4, round(rem, 2), wrap_center_format)
            row += 1
            worksheet.write(row, 4, round((total_length-rem), 2), wrap_center_format)
            row += 1
            layer = QgsProject.instance().mapLayersByName("Hexatronics Access Structures")[0]
            iterator = layer.getFeatures(f'"type" = \'POLE\'')
            row = self.count(iterator, worksheet, wrap_center_format,row)
            workbook.close()
        except FileCreateError as e:
            if "[Errno 13] Permission denied" in str(e):
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Warning)
                msg.setText("Cannot save the Excel file because it is open.")
                msg.setInformativeText("Please close the Excel file and try again.")
                msg.setWindowTitle("File Access Error")
                msg.exec_()
            else:
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Critical)
                msg.setText("Error creating Excel file")
                msg.setInformativeText(str(e))
                msg.setWindowTitle("Error")
                msg.exec_()
        except Exception as e:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Critical)
            msg.setText("An unexpected error occurred")
            msg.setInformativeText(str(e))
            msg.setWindowTitle("Error")
            msg.exec_()
    
bom = v1fiberBOM()
bom.calculate_quantity()