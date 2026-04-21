from qgis.core import QgsProject, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsField,QgsVectorLayer
from PyQt5.QtCore import QVariant
from qgis.core import QgsProject, QgsExpressionContext, QgsExpressionContextUtils
import os
from pathlib import Path
#in shell pip install xlsxwriter
import xlsxwriter
from xlsxwriter.exceptions import FileCreateError

class NovosBOM:
    
    def __init__(self):
        pass 
    
    def calculate_length(self,layer_name, cable_types,worksheet,wrap_center_format,row,col):
        layer = QgsProject.instance().mapLayersByName(layer_name)[0]
        for idx, cable_type in enumerate(cable_types, start=1):
            total_length = 0.0
            filtered_features = layer.getFeatures(f'{col} = \'{cable_type}\'')
            for feature in filtered_features:
                length = float(feature['Length']) if isinstance(feature['Length'], (int, float, str)) else 0.0
                total_length += float(length)
            worksheet.write(row, 4, round(total_length, 2), wrap_center_format)
            row += 1
        return row

    def count(self,iterator, worksheet, wrap_center_format,row):
        geom_count = sum(1 for _ in iterator)
        worksheet.write(row, 4, geom_count,wrap_center_format)
        row+=1
        return row

    def create_worksheet(self,workbook,headers):
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True, 'font_size': 14,'bg_color': '#A8A8A8', 'align': 'center', 'valign': 'vcenter','border': 1})
        main_header_format = workbook.add_format({'bold': True, 'font_size': 14,'bg_color': '#CFCFCE', 'align': 'center', 'valign': 'vcenter'})
        for col, header in enumerate(headers):
            worksheet.write(1, col+1, '', main_header_format)
            worksheet.write(1, 3, 'Bill of Materials', main_header_format)
        for col, header in enumerate(headers):
            worksheet.write(2, col+1, header, header_format)
        return worksheet,header_format

    def common_qty(self,worksheet,wrap_center_format,opt,workbook,header_format):
        row = 3
        cable_types = ["UNDERGROUND"]
        row = self.calculate_length("Bore path", cable_types,worksheet,wrap_center_format,row,"type")
        cable_types = ['CONDUIT-MD-24W','CONDUIT-MD-12W','CONDUIT-MD-4W']
        row = self.calculate_length("Distribution Conduit", cable_types,worksheet,wrap_center_format,row,"type")
        cable_types = ['CONDUIT-MD-2W']
        row = self.calculate_length("Drop Conduit", cable_types,worksheet,wrap_center_format,row,"type")
        if opt == "hld":
            cable_types = ['4" Conduit','2" Conduit']
        else:
            cable_types = ['2" Conduit']
        row = self.calculate_length("Core conduit", cable_types,worksheet,wrap_center_format,row,"Size")
        layer = QgsProject.instance().mapLayersByName("Handholes")[0]
        types = ['Handhole, 24"x36"x36"','Handhole, 13"x24"x15"']
        for idx, cable_type in enumerate(types, start=1):
            filtered_features = layer.getFeatures(f'"TYPE" = \'{cable_type}\'')
            row = self.count(filtered_features, worksheet, wrap_center_format,row)
        layer = QgsProject.instance().mapLayersByName("Flower Pot")[0]
        filtered_features = layer.getFeatures()
        row = self.count(filtered_features, worksheet, wrap_center_format,row)
        layer = QgsProject.instance().mapLayersByName("Duct Access Points")[0]
        filtered_features = layer.getFeatures()
        row = self.count(filtered_features, worksheet, wrap_center_format,row)
        worksheet.write(row, 4, 0,wrap_center_format)
        row+=1
        for i in range(2):
            layer = QgsProject.instance().mapLayersByName("FDH")[0]
            filtered_features = layer.getFeatures(f'"TYPE" = \'FDH-96F\'')
            row = self.count(filtered_features, worksheet, wrap_center_format,row)
        layer = QgsProject.instance().mapLayersByName("Splitters")[0]
        filtered_features = layer.getFeatures()
        total_length = 0
        for feature in filtered_features:
            length = feature['NO_SP_1_32'] if feature['NO_SP_1_32'] else 0
            total_length += length
        print(total_length)
        worksheet.write(row, 4, total_length,wrap_center_format)
        row+=1
        layer = QgsProject.instance().mapLayersByName("Splice Closure")[0]
        filtered_features = layer.getFeatures(f'"TYPE" = \'FOSC\'')
        row = self.count(filtered_features, worksheet, wrap_center_format,row)
        cable_types = ['12ct','24ct']
        row = self.calculate_length("FDH Feeder Fiber Route", cable_types,worksheet,wrap_center_format,row,"type")
        worksheet.write(row, 4, 0,wrap_center_format)
        row+=1
        cable_types = ['144ct','288ct']
        row = self.calculate_length("Fiber Core Route", cable_types,worksheet,wrap_center_format,row,"type")
        worksheet.write(row, 4, 0, wrap_center_format)
        row +=1
        row+=1
        for i in range(1,6):
            worksheet.write(row, i, "",header_format)
        row+=1
        worksheet.write(row, 1, "Demand",header_format)
        worksheet.write(row, 2, "Demand Point",header_format)
        worksheet.write(row, 3, "Number of customers",header_format)
        worksheet.write(row, 5, "each",header_format)
        layer = QgsProject.instance().mapLayersByName("Addresses")[0]
        filtered_features = layer.getFeatures()
        row = self.count(filtered_features, worksheet, wrap_center_format,row)
        workbook.close()

    def calculate_quantity(self):
        try:
            options = ["HLD", "LLD"]
            selected_option, ok = QInputDialog.getItem(
                None, "Select Layer Type", "What do you want to work?", options, 0, False
            )
            if ok and selected_option:
                home_dir = Path.home()
                downloads_path = str(home_dir / "Downloads").replace('\\', '/')
                headers = ['Type', 'Size', 'Description','QTY','Unit'] 
                hld_item = ['Span','Conduit - Distribution','Conduit - Distribution','Conduit - Distribution','Conduit - Distribution','Conduit - Backhaul','Hand Hole','Hand Hole','Hand Hole','DAP','Toby Box',
                            'Equipment','Equipment','Equipment','Splice Closure','Fiber Optic Cable','Fiber Optic Cable','Fiber Optic Cable','Fiber Optic Cable','Fiber Optic Cable','Fiber Optic Cable'
                            ]
                size= ['Span','7/3.5','7/3.5','7/3.5','7/3.5','2"','24x36x36','13x24x15','5x8x12','2x4x3','4x8x12','FDH','Swing Arm','Splitter','FOSC',12,24,72,144,288,12]
                bom_item = ['Linear Span Footage','24 way Direct Buried Microduct','12 way Direct Buried Microduct','4 way Direct Buried Microduct','2 way Direct Buried Microduct',
                            '2" HDPE Conduit','Hexatronic Handhole 24x36x36','Hexatronic Handhole 13x24x15','Hexatronic Handhole Toby Box','Duct Access Point','Subscriber Underground Access Chamber',
                            'Fiber Distribution Hub - 96 output ports','Fiber Distribution Hub - Swing Arm','1x32 Fiber Optic Splitter Module','FOSC','12ct Viper High Performance Air Blown Fiber','24ct Viper High Performance Air Blown Fiber',
                            '72ct Viper High Performance Air Blown Fiber','144ct Viper High Performance Air Blown Fiber','288ct Viper High Performance Air Blown Fiber','12ct Stingray High Performance Air Blown Fiber'
                            ]
                UOM = ['FT','FT','FT','FT','FT','FT','EA','EA','EA','EA','EA','EA','EA','EA','EA','FT','FT','FT','FT','FT','FT']
                if selected_option == "LLD":
                    workbook = xlsxwriter.Workbook(f'{downloads_path}/novos_lld_bom.xlsx')
                    worksheet,header_format = self.create_worksheet(workbook,headers)
                    max_length = max(len(item) for item in hld_item)
                    worksheet.set_column('B:B', max_length+4)
                    worksheet.set_column('C:C', 20)
                    max_length = max(len(item) for item in bom_item)
                    worksheet.set_column('D:D', max_length+4)
                    max_length = max(len(item) for item in UOM)
                    worksheet.set_column('F:F', max_length+6)
                    worksheet.set_column('E:E', 25)
                    wrap_center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter','border': 1})
                    for i in range(3,24):
                        worksheet.write(i, 1, hld_item[i-3],wrap_center_format)
                        worksheet.write(i, 2, size[i-3],wrap_center_format)
                        worksheet.write(i, 3, bom_item[i-3],wrap_center_format)
                        worksheet.write(i, 5, UOM[i-3],wrap_center_format)
                    self.common_qty(worksheet,wrap_center_format,"lld",workbook,header_format)
                    
                elif selected_option == 'HLD':
                    workbook = xlsxwriter.Workbook(f'{downloads_path}/novos_hld_bom.xlsx')
                    worksheet,header_format = self.create_worksheet(workbook,headers)
                    max_length = max(len(item) for item in hld_item)
                    worksheet.set_column('B:B', max_length+4)
                    worksheet.set_column('C:C', 20)
                    max_length = max(len(item) for item in bom_item)
                    worksheet.set_column('D:D', max_length+4)
                    max_length = max(len(item) for item in UOM)
                    worksheet.set_column('F:F', max_length+6)
                    worksheet.set_column('E:E', 20)
                    wrap_center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
                    offset = 0
                    for i in range(3,25):
                        if i == 8:
                            erow = ['Conduit - Backhaul','18/14','4 way Direct Buried Microduct',0,'FT']
                            for j,e in enumerate(erow):
                                worksheet.write(i, j+1, erow[j],wrap_center_format)
                            offset = 1
                            continue
                        worksheet.write(i, 1, hld_item[i-3-offset],wrap_center_format)
                        worksheet.write(i, 2, size[i-3-offset],wrap_center_format)
                        worksheet.write(i, 3, bom_item[i-3-offset],wrap_center_format)
                        worksheet.write(i, 5, UOM[i-3-offset],wrap_center_format)
                    self.common_qty(worksheet,wrap_center_format,"hld",workbook,header_format)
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
  
bom = NovosBOM()  
bom.calculate_quantity()