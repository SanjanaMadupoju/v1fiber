from qgis.core import QgsProject, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject,QgsGeometry
from PyQt5.QtCore import QVariant
from qgis.core import QgsProject, QgsExpressionContext, QgsExpressionContextUtils
import os
from pathlib import Path
import xlsxwriter
from xlsxwriter.exceptions import FileCreateError
import math
import re

class Splice_Matrix():
    
    def __init__(self):
        self.i = 0
        self.df = None
        self.name = None
        self.layer = QgsProject.instance().mapLayersByName('Hexatronics Feeder Fiber')[0]
        self.live = 0
        self.live_12 = 0
        self.stored_values = {}
        self.wrap_center_format1 = None
        self.wrap_center_format2 = None
        self.max = 0
        self.label=''
        self.loop_12 = 0
        self.con_live = 0
        self.sp48_12 = 0
    
    def run(self):
        self.name, ok = QInputDialog.getText(None, "Enter Details", "Please enter OLT ID:")
        if not ok:
            return 
        try:
            home_dir = Path.home()
            downloads_path = str(home_dir / "Downloads").replace('\\', '/')
            workbook = xlsxwriter.Workbook(f'{downloads_path}/splice_sheet.xlsx')
            # workbook = xlsxwriter.Workbook('C:/Users/madupoju.sanjana/Documents/fiber_lengths.xlsx')
            worksheet = workbook.add_worksheet("Splice Sheet")
            worksheet1 = workbook.add_worksheet(f'{self.name.strip()}')
            header_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter','bg_color':'#DBDBDB','border': 1})
            worksheet.write(0, 0, 'FX4', header_format)
            wrap_center_format1 = workbook.add_format({'valign': 'vcenter', 'bg_color': '#FFF2CC','border': 1})
            wrap_center_format2 = workbook.add_format({'valign': 'vcenter', 'bg_color': '#C6E0B4','border': 1})
            cable_format = workbook.add_format({'valign': 'vcenter','align': 'center','bold':True,'font_color':'#FF0000','border': 1})
            null_format = workbook.add_format({'valign': 'vcenter','align': 'center','font_color':'#FF0000','border': 1})
            null_format1 = workbook.add_format({'valign': 'vcenter','font_color':'#FF0000','border': 1})
            self.wrap_center_format1 = wrap_center_format1
            self.wrap_center_format2 = wrap_center_format2
            wrap_center_format = workbook.add_format({'valign': 'vcenter','border': 1})
            color = [] 
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#B9FDFB','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#4472C4','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#FFC000','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#92D050','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#996633','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#BFBFBF','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#FFFFFF','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#FF0000','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#000000','font_color': '#FFFFFF','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#FFFF00','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#B1A0C7','align': 'center','border': 1}))
            color.append(workbook.add_format({'valign': 'vcenter', 'bg_color': '#FCE4D6','align': 'center','border': 1}))
            worksheet.write(1, 0, self.name, wrap_center_format)
            cont = 0
            r = 0
            self.label = 'H'+self.name[1:3]
            print(self.label)
            col_date = 0
            bol = self.getfeature(self.name.strip(),col_date,worksheet,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,null_format1,cont,r)  
            self.i = 0
            self.live = 0
            self.live_12 = 0
            r=3
            main_head_format = workbook.add_format({'valign': 'vcenter', 'bg_color': '#FCE4D6','bold':True,'align': 'center','border': 1})
            slayer =  QgsProject.instance().mapLayersByName('Cabinet')[0]
            features = slayer.getFeatures(f'"TYPE" = \'OLT-FX4\'')
            for first_feature in features:
                geom = first_feature.geometry()
                source_crs = slayer.crs()
                dest_crs = QgsCoordinateReferenceSystem('EPSG:4326')
                transform = QgsCoordinateTransform(source_crs, dest_crs, QgsProject.instance())
                geom_4326 = QgsGeometry(geom)  
                geom_4326.transform(transform)
                if geom_4326.isMultipart():
                    points = geom_4326.asMultiPoint()
                    x, y = points[0].x(), points[0].y() 
                else:
                    point = geom_4326.asPoint()
                    x, y = point.x(), point.y()
                worksheet1.write(1,2,f'{first_feature['LOC']}',cable_format)
                worksheet1.write(1,3,f'{round(y,6)},{round(x,6)}',cable_format)
                worksheet1.write(1,5,f'{first_feature['HOMECOUNT']}',cable_format)
                sllayer = QgsProject.instance().mapLayersByName('Hexatronics Distribution Areas')[0]
                iterator = sllayer.getFeatures()
                geom_count = sum(1 for _ in iterator)
                worksheet1.write(1,4,f'{geom_count}',cable_format)
            worksheet1.write(0,1,"OLT",main_head_format)
            worksheet1.write(1,1,f'{self.name.strip()}',cable_format)
            worksheet1.write(0,2,"Address",main_head_format)
            worksheet1.write(0,3,"Co-ordinates",main_head_format)
            worksheet1.write(0,4,"FDH's",main_head_format)
            worksheet1.write(0,5,"HHP",main_head_format)
            worksheet1.write(2, 0, 'Panel', header_format)
            worksheet1.freeze_panes(3, 0)
            bol = self.getfeatures(self.name.strip(),worksheet1,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,cont,r,color,null_format,cable_format)  
            print("completed")
            workbook.close()
        except Exception as e:
            print(e)
        
    def getfeature(self,name,col_date,worksheet,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,null_format,cont,r): 
        # print("name:----",name)
        # self.i+=1
        cont+=1
        if(name == ""):
            return False
        filtered_features = []
        for fea in self.layer.getFeatures():
                if fea['FROM'] == name:
                    filtered_features.append(fea)
        # request = QgsFeatureRequest().setFilterExpression(f'"FROM" = \'{name}\'')
        # filtered_features = self.layer.getFeatures(request)
        name1,name2 = "",""
        hasgeom = False
        to_list = []
        c = 0
        for feature in filtered_features:
            hasgeom = True
            break
        filtered_features.sort(key=lambda feature: int(re.findall(r'\d+', feature['label'].split("DEAD", 1)[0].strip()[:-1])[-1]) if len(feature['label'].split("DEAD", 1)) == 2 else -1)
        to_list = filtered_features
        for index, feature in enumerate(to_list):
            parts = feature['label'].split("DEAD", 1)
            if len(parts) == 2:
                name1 = parts[0].strip()[:-1]
            else:
                name1 = feature['label']
            
            num = feature['IDENTIFIER'].split(',')[-1][:-1]
            type1 = num + "CT"
            r = self.i
            worksheet.write(0,cont*2-1,"Cable",header_format)
            worksheet.set_column(cont*2-1,cont*2-1,20)
            worksheet.set_column(cont*2,cont*2,17)  
            x = 7
            # if r == 1:
            #     worksheet.write(6,6,f"Date:",null_format)
            #     x = 7
            worksheet.write(r*x+1,cont*2-1, name1, wrap_center_format)
            worksheet.write(r*x+2, cont*2-1, type1, wrap_center_format)
            dupval = name1.split(",")
            dupval = dupval[-1].split("-")
            dif = int(dupval[-1]) - int(dupval[-2])
            if not self.live:
                if num.strip() == '12':
                    self.live = 1
                worksheet.write(r*x+3, cont*2-1, f'Live = 1-{dif+1}', wrap_center_format)
                if dif+1 != int(num.strip()):
                    worksheet.write(r*x+4,cont*2-1, f'Dead = {dif+2}-{num.strip()}', wrap_center_format)
                else:
                    worksheet.write(r*x+4,cont*2-1, f'Dead = 0', wrap_center_format)
            else:
                layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['FROM']}\''),None)
                an1 = self.live+math.ceil(iterator['HOMECOUNT']/30)
                worksheet.write(r*x+3, cont*2-1, f'Live = {an1}-{an1+dif}', wrap_center_format)
                worksheet.write(r*x+4,cont*2-1, f'Dead = 1-{an1-1} & {an1+dif+1}-{num.strip()}', wrap_center_format)
                self.live += math.ceil(iterator['HOMECOUNT']/30)
            if num.strip() in ('48','12') and feature['TO'].startswith(self.label):
                if num.strip() == '48':
                    self.live_12 += 1
                    self.con_live = 1
                else:
                    self.con_live += 1
                layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                an1 = math.ceil(iterator['HOMECOUNT']/30)
                worksheet.write(r*x+3,cont*2, f"Splitter={an1}", wrap_center_format)
                worksheet.write(r*x+5,cont*2,f"Daisy Chain-{self.live_12}.{self.con_live}",null_format)
                # if col_date != r*x+6:
                worksheet.write(r*x+6,cont*2,f"Date:",null_format)
                    # col_date = r*x+6
            bol = self.getfeature(feature['TO'],col_date,worksheet,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,null_format,cont,r)
            worksheet.write(0,cont*2,"Splice Point",header_format)
            if feature['TO'].startswith(self.label):
                worksheet.write(r*x+1,cont*2,f'FDH D-{feature['TO']}', wrap_center_format1)
            else:
                worksheet.write(r*x+1,cont*2,feature['TO'], wrap_center_format2)
            if bol:
                worksheet.write(r*x+2,cont*2, "Cable Expresses", wrap_center_format)
            else:
                self.live = 0
                worksheet.write(r*x+2,cont*2, "Cable Ends", wrap_center_format)
            if index+1<len(to_list):
                self.i+=1 
        if not hasgeom:
            return False
        return True
    
    def splice_48(self,r,cont,worksheet1,wrap_center_format,f_count,bol,color,feature,name1,null_format,cable_format):
        fcount = 0
        j=0
        co_in = 0
        st = r
        last = r
        colors = ['Blue','Orange','Green','Brown','Slate','White','Red','Black','Yellow','Violet','Rose','Aqua']
        if not bol:
            ss = 0
            while fcount<f_count:
                if (r+j,cont*5+5) in self.stored_values:
                    if self.stored_values[(r+j,cont*5+5)] != 'NULL' and self.stored_values[(r+j,cont*5+5)] != 'DEAD':
                        worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                        if (fcount+1) % 12 == 1 and fcount+1!=1:
                            worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                            co_in += 1
                            st = r+j
                        if fcount+1 == f_count:
                            worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                        fcount += 1
                    else:
                        worksheet1.write(r+j, cont*5-2, f'NULL', null_format) 
                    if self.stored_values[(r+j,cont*5+5)] != f'DEAD':
                        if self.stored_values[(r+j,cont*5+5)] == f'NULL':
                            worksheet1.write(r+j, cont*5-0, f'{self.stored_values[(r+j,cont*5+5)]}', null_format)
                        else:
                            worksheet1.write(r+j, cont*5-0, f'{self.stored_values[(r+j,cont*5+5)]}', wrap_center_format)
                        self.stored_values[(r+j,cont*5-0)] = self.stored_values[(r+j,cont*5+5)]
                    else:
                        self.stored_values[(r+j,cont*5-0)] = f'NULL'
                        worksheet1.write(r+j, cont*5-0, f'NULL', null_format)
                    j += 1
                else:
                    break
            if (r+j-1,cont*5+5) in self.stored_values:
                l = 0
                while self.stored_values[(r+j-1,cont*5+5)] == 'DEAD':
                    self.stored_values[(r+j-1,cont*5-0)] = f'DEAD'
                    worksheet1.write(r+j-1, cont*5-0, f'DEAD', wrap_center_format)
                    j -= 1
                    l += 1
                for m in range(l):
                    if fcount > f_count-1:
                        worksheet1.write(r+j, cont*5-2, f'', wrap_center_format)
                        worksheet1.write(r+j, cont*5-0, f'', wrap_center_format)
                        ss += 1
                    else:
                        worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                        if (fcount+1) % 12 == 1 and fcount+1!=1:
                            worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                            co_in += 1
                            st = r+j
                        if fcount+1 == f_count:
                            worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                        fcount += 1
                    j += 1
            while fcount<f_count :
                worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                if (fcount+1) % 12 == 1 and fcount+1!=1:
                    worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                    co_in += 1
                    st = r+j
                if fcount+1 == f_count:
                    worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                self.stored_values[(r+j,cont*5-0)] = f'DEAD'
                worksheet1.write(r+j, cont*5-0, f'DEAD', wrap_center_format)
                j += 1
                fcount += 1

            if fcount == f_count:
                worksheet1.merge_range(r, cont*5-1, r+j-1-ss, cont*5-1, feature, self.wrap_center_format2)
                worksheet1.merge_range(r, cont*5-4, r+j-1-ss, cont*5-4, name1, cable_format)
            last = r+j-ss
        else:
            fcount = int(re.findall(r'\d+', name1.split("DEAD", 1)[0].strip()[:-1])[-2])
            ffcount = 0
            co_in = fcount//12
            while ffcount<f_count:
                if (r+j,cont*5+5) in self.stored_values:
                    if self.stored_values[(r+j,cont*5+5)] not in ('NULL','DEAD','DARK'):
                        worksheet1.write(r+j, 0, f'{ffcount+fcount}', wrap_center_format)
                        worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+ffcount}', color[(ffcount+1)%12])
                        if (ffcount+1) % 12 == 1 and ffcount+1!=1:
                            worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                            co_in += 1
                            st = r+j
                        if ffcount+1 == f_count:
                            worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                        self.stored_values[(r+j,cont*5-0)] = f'{self.stored_values[(r+j,cont*5+5)]}'
                        worksheet1.write(r+j, cont*5-0, f'{self.stored_values[(r+j,cont*5+5)]}', wrap_center_format)
                        ffcount += 1
                    else:
                        worksheet1.write(r+j, 0, f'NULL', null_format)
                        worksheet1.write(r+j, cont*5-2, f'NULL', null_format) 
                        self.stored_values[(r+j,cont*5-0)] = f'NULL'
                        worksheet1.write(r+j, cont*5-0, f'NULL', null_format)
                    j += 1
                else:
                    break
            while ffcount < 128 and f_count>96:
                worksheet1.write(r+j, 0, f'{fcount+ffcount}', wrap_center_format)
                worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+ffcount}', color[(ffcount+1)%12])
                if (ffcount+1) % 12 == 1 and ffcount+1!=1:
                    worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                    co_in += 1
                    st = r+j
                if ffcount+1 == f_count:
                    worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                worksheet1.write(r+j, cont*5-0, f'SPARE', wrap_center_format)
                ffcount += 1
                j += 1
            while ffcount<f_count:
                worksheet1.write(r+j, 0, f'{fcount+ffcount}', wrap_center_format)
                worksheet1.write(r+j, cont*5-2, f'Fiber {fcount+ffcount}', color[(ffcount+1)%12])
                if (ffcount+1) % 12 == 1 and ffcount+1!=1:
                    worksheet1.merge_range(st, cont*5-3, r+j-1, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                    co_in += 1
                    st = r+j
                if ffcount+1 == f_count:
                    worksheet1.merge_range(st, cont*5-3, r+j, cont*5-3, colors[co_in%12], color[(co_in+1)%12])
                self.stored_values[(r+j,cont*5-0)] = f'DEAD'
                worksheet1.write(r+j, cont*5-0, f'DEAD', wrap_center_format)
                ffcount += 1
                j += 1
            if ffcount == f_count:
                worksheet1.merge_range(r, cont*5-1, r+j-1, cont*5-1, feature, self.wrap_center_format2)
                worksheet1.merge_range(r, cont*5-4, r+j-1, cont*5-4, name1, cable_format)
            last = r+j
        return last
    
    def getfeatures(self,name,worksheet1,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,cont,r,color,null_format,cable_format):
        cont+=1
        if not name.startswith(self.label):
            self.sp48_12 = 0
        colors = ['Blue','Orange','Green','Brown','Slate','White','Red','Black','Yellow','Violet','Rose','Aqua']
        if(name == ""):
            return False
        filtered_features = []
        for fea in self.layer.getFeatures():
            if fea['FROM'] == name:
                filtered_features.append(fea)
                    
        name1,name2 = "",""
        hasgeom = False
        to_list = []
        num1 = ''
        num_12,num_96 , num_144, num_288= '','','',''
        num_12_fea_to,num_48_fea_to ,num_96_fea_to, num_144_fea_to, num_288_fea_to= [],[],[],[],[]
        c = 0
        for feature in filtered_features:
            hasgeom = True
            num2 = feature['IDENTIFIER'].split(',')[-1][:-1]
            if num2.strip() == '12':
                num_12 = num2.strip()
                num_12_fea_to.append(feature['TO'])
            if num2.strip() == '48':
                num1 = num2.strip()
                num_48_fea_to.append(feature['TO'])
            if num2.strip() == '96':
                num_96 = num2.strip()
                num_96_fea_to.append(feature['TO'])
            if num2.strip() == '144':
                num_144_fea_to.append(feature['TO'])
                num_144 = num2.strip()
            if num2.strip() == '288':
                num_288_fea_to.append(feature['TO'])
                num_288 = num2.strip()
            if feature['TO'].startswith(self.label):
                to_list.insert(c,feature)
                c += 1
            else:
                to_list.append(feature)
        to_list.sort(key=lambda feature: int(re.findall(r'\d+', feature['label'].split("DEAD", 1)[0].strip()[:-1])[-1]) if len(feature['label'].split("DEAD", 1)) == 2 else -1)             
        for index, feature in enumerate(to_list):
            if index == 0:
                self.max = 0
            print("for ",feature['TO'],r,index,len(to_list))
            if feature['TO'] in ('') or feature['FROM'] in (''):
                return True
            co_in = 0
            parts = feature['label'].split("DEAD", 1)
            if len(parts) == 2:
                name1 = parts[0].strip()[:-1]
            else:
                name1 = feature['label']
            num = feature['IDENTIFIER'].split(',')[-1][:-1]
            worksheet1.write(2,cont*5-4,"Cable Name",header_format)
            worksheet1.set_column(cont*5-4,cont*5-4,17)
            worksheet1.write(2,cont*5-3,"Bundle",header_format)
            worksheet1.write(2,cont*5-2,"Fiber Number",header_format)
            worksheet1.write(2,cont*5-1,"Splice Point",header_format)
            worksheet1.set_column(cont*5-2,cont*5-2,12)
            worksheet1.set_column(cont*5-1,cont*5-1,12)
            worksheet1.set_column(cont*5-0,cont*5-0,12)
            worksheet1.write(2,cont*5-0,"Termination",header_format)
            worksheet1.write(r,cont*5-4, name1, cable_format)
            if feature['TO'].startswith(self.label):
                worksheet1.write(r,cont*5-1,f'FDH D-{feature['TO']}', wrap_center_format1)
            else:
                worksheet1.write(r,cont*5-1,feature['TO'], wrap_center_format2)
            dupval = name1.split(",")
            dupval = dupval[-1].split("-")
            dif = int(dupval[-1]) - int(dupval[-2])
            if not self.live_12:
                count = 0
                if num.strip() == '12':
                    for fea in self.layer.getFeatures():
                        if fea['FROM'] == feature['TO']:
                            count += 1
                if num.strip() == '12':
                    layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                    iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                    an1 = math.ceil(iterator['HOMECOUNT']/30)
                    self.live_12 = an1
                    if count <= 1:
                        for i in range(int(num)):
                            worksheet1.write(r+i, cont*5-2, f'Fiber {i+1}', color[(i+1)%12])
                        if feature['TO'].startswith(self.label):
                            worksheet1.merge_range(r, cont*5-1, r+int(num)-1, cont*5-1, f'FDH D-{feature['TO']}', wrap_center_format1)
                        else:
                            worksheet1.merge_range(r, cont*5-1, r+int(num)-1, cont*5-1, feature['TO'], wrap_center_format2)
                        worksheet1.merge_range(r, cont*5-4, r+int(num)-1, cont*5-4, name1, cable_format)
                        worksheet1.merge_range(r, cont*5-3, r+int(num)-1, cont*5-3, "Blue", color[1])
                        for i in range(an1):
                            self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                            worksheet1.write(r+i, cont*5-0, f'SPLITTER {i+1}', wrap_center_format)
                        for i in range(an1,dif+1):
                            self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                            worksheet1.write(r+i, cont*5-0, f'EXPRESS', wrap_center_format)
                        for i in range(dif+1,int(num)):
                            self.stored_values[(r+i,cont*5-0)] = f'NULL'
                            worksheet1.write(r+i, cont*5-0, f'DEAD', wrap_center_format)
                        self.max = max(self.max,r+int(num))
                    elif count > 1:
                        self.loop_12 = feature['TO']
            elif feature['TO'].startswith(self.label):
                layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                iterator1 = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                an2 = math.ceil(iterator1['HOMECOUNT']/30)
                for i in range(int(num)):
                    worksheet1.write(r+i, cont*5-2, f'Fiber {i+1}', color[(i+1)%12])
                if feature['TO'].startswith(self.label):
                    worksheet1.merge_range(r, cont*5-1, r+int(num)-1, cont*5-1, f'FDH D-{feature['TO']}', wrap_center_format1)
                else:
                    worksheet1.merge_range(r, cont*5-1, r+int(num)-1, cont*5-1, feature['TO'], wrap_center_format2)
                worksheet1.merge_range(r, cont*5-4, r+int(num)-1, cont*5-4, name1, cable_format)
                worksheet1.merge_range(r, cont*5-3, r+int(num)-1, cont*5-3, "Blue", color[1])
                for i in range(self.live_12):
                    self.stored_values[(r+i,cont*5-0)] = f'NULL'
                    worksheet1.write(r+i, cont*5-0, f'DEAD', wrap_center_format)
                for i in range(self.live_12,self.live_12+an2):
                    self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                    worksheet1.write(r+i, cont*5-0, f'SPLITTER {i-self.live_12+1}', wrap_center_format)
                for i in range(self.live_12+an2,self.live_12+dif+1):
                    self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                    worksheet1.write(r+i, cont*5-0, f'EXPRESS', wrap_center_format)
                for i in range(self.live_12+dif+1,int(num)):
                    self.stored_values[(r+i,cont*5-0)] = f'NULL'
                    worksheet1.write(r+i, cont*5-0, f'DEAD', wrap_center_format)
                self.live_12 += an2
                self.max = max(self.max,r+int(num))
            j = 0
            if not self.live:
                if num.strip() == '48'and feature['TO'].startswith(self.label):
                    layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                    iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                    # r += math.ceil(iterator['HOMECOUNT']/30)
                    self.live = 1
                    j = math.ceil(iterator['HOMECOUNT']/30)
            bol = self.getfeatures(feature['TO'],worksheet1,wrap_center_format,wrap_center_format1,wrap_center_format2,header_format,cont,r+j,color,null_format,cable_format)
            if num_12.strip() == '12' and self.loop_12 == feature['TO'] and feature['TO'] in num_12_fea_to:
                self.sp48_12 = 1
                layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                an1 = math.ceil(iterator['HOMECOUNT']/30)
                self.live_12 = an1
                fcount = 0
                jl = 0
                for i in range(an1):
                    worksheet1.write(r+i, cont*5-2, f'Fiber {i+1}', color[(i+1)%12])
                    self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                    worksheet1.write(r+i, cont*5-0, f'SPLITTER {i+1}', wrap_center_format)
                    fcount += 1
                    jl+=1
                while fcount < 12:
                    if (r+jl,cont*5+5) in self.stored_values:
                        if self.stored_values[(r+jl,cont*5+5)] != 'NULL':
                            worksheet1.write(r+jl, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                            fcount += 1
                        else:
                            worksheet1.write(r+jl, cont*5-2, f'NULL', null_format)
                        self.stored_values[(r+jl,cont*5-0)] = self.stored_values[(r+jl,cont*5+5)]
                        if self.stored_values[(r+jl,cont*5+5)] != 'NULL':
                            worksheet1.write(r+jl, cont*5-0, f'{self.stored_values[(r+jl,cont*5+5)]}', wrap_center_format)
                        else:
                            worksheet1.write(r+jl, cont*5-0, f'{self.stored_values[(r+jl,cont*5+5)]}', null_format)
                        jl += 1
                    else:
                        jl -= 1
                        break
                if feature['TO'].startswith(self.label):
                    worksheet1.merge_range(r, cont*5-1, r+jl, cont*5-1, f'FDH D-{feature['TO']}', wrap_center_format1)
                else:
                    worksheet1.merge_range(r, cont*5-1, r+jl, cont*5-1, feature['TO'], wrap_center_format2)
                worksheet1.merge_range(r, cont*5-4, r+jl, cont*5-4, name1, cable_format)
                worksheet1.merge_range(r, cont*5-3, r+jl, cont*5-3, "Blue", color[1])
                ss = jl + 1
                if fcount < 12:
                    while self.stored_values[(r+jl,cont*5-0)] == f'NULL':
                        jl -= 1
                    jl += 1
                    while fcount < 12:
                        worksheet1.write(r+jl, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                        worksheet1.write(r+jl, cont*5-0, f'DEAD', wrap_center_format)
                        jl += 1
                        fcount += 1  
                r += ss  
            if num1.strip() == '48':
                list1 = []
                if (not feature['TO'].startswith(self.label)):
                    if feature['TO'] in num_48_fea_to:
                        m = self.splice_48(r,cont,worksheet1,wrap_center_format,48,False,color,feature['TO'],name1,null_format,cable_format)
                        # if m < self.max and index+1 != len(to_list):
                        if m < self.max:
                            for i in range(0,self.max-m):
                                self.stored_values[(m+i,cont*5-0)] = f'NULL'
                                worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                                worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                            r = self.max
                        else:
                            self.max = m
                elif self.sp48_12 == 1:
                    str = r
                    contt = 0
                    self.sp48_12 = 0
                    layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                    iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                    an1 = math.ceil(iterator['HOMECOUNT']/30)
                    print("Features  :",feature['FROM'],feature['To'],iterator['HOMECOUNT'])
                    self.live_12 = an1
                    fcount = 0
                    jl = 0
                    print(feature['FROM'],'in 48 hereeeeeeeeeeeeeeee',name1)
                    for i in range(an1):
                        worksheet1.write(r+i, cont*5-2, f'Fiber {i+1}', color[(i+1)%12])
                        self.stored_values[(r+i,cont*5-0)] = f'EXPRESS'
                        worksheet1.write(r+i, cont*5-0, f'SPLITTER {i+1}', wrap_center_format)
                        fcount += 1
                        jl+=1
                    while fcount < 48:
                        if (r+jl,cont*5+5) in self.stored_values:
                            if self.stored_values[(r+jl,cont*5+5)] != 'NULL':
                                if (fcount+1)%12 == 1 and fcount+1 != 1:
                                    worksheet1.merge_range(str, cont*5-3, r+jl-1, cont*5-3, colors[contt%12], color[(contt+1)%12])
                                    str = r+jl
                                    contt += 1
                                worksheet1.write(r+jl, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                fcount += 1
                            else:
                                worksheet1.write(r+jl, cont*5-2, f'NULL', null_format)
                            self.stored_values[(r+jl,cont*5-0)] = self.stored_values[(r+jl,cont*5+5)]
                            if self.stored_values[(r+jl,cont*5+5)] != 'NULL':
                                worksheet1.write(r+jl, cont*5-0, f'{self.stored_values[(r+jl,cont*5+5)]}', wrap_center_format)
                            else:
                                worksheet1.write(r+jl, cont*5-0, f'{self.stored_values[(r+jl,cont*5+5)]}', null_format)
                            jl += 1
                        else:
                            jl -= 1
                            break
                    while self.stored_values[(r+jl,cont*5-0)] == f'NULL':
                        jl -= 1
                    jl += 1
                    if fcount % 12 != 0:
                        while fcount%12!=0:
                            if (fcount+1)%12 == 1 and fcount+1 != 1:
                                worksheet1.merge_range(str, cont*5-3, r+jl-1, cont*5-3, colors[contt%12], color[(contt+1)%12])
                                str = r+jl
                                contt += 1
                            worksheet1.write(r+jl, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                            self.stored_values[(r+jl,cont*5-0)] = f'DARK'
                            worksheet1.write(r+jl, cont*5-0, f'DARK', wrap_center_format)
                            jl += 1
                            fcount += 1
                    if fcount < 48:
                        while fcount < 48:
                            if (fcount+1)%12 == 1 and fcount+1 != 1:
                                worksheet1.merge_range(str, cont*5-3, r+jl-1, cont*5-3, colors[contt%12], color[(contt+1)%12])
                                str = r+jl
                                contt += 1
                            worksheet1.write(r+jl, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                            self.stored_values[(r+jl,cont*5-0)] = f'NULL'
                            worksheet1.write(r+jl, cont*5-0, f'DEAD', wrap_center_format)
                            jl += 1
                            fcount += 1  
                    if feature['TO'].startswith(self.label):
                        worksheet1.merge_range(r, cont*5-1, r+jl-1, cont*5-1, f'FDH D-{feature['TO']}', wrap_center_format1)
                    else:
                        worksheet1.merge_range(r, cont*5-1, r+jl-1, cont*5-1, feature['TO'], wrap_center_format2)
                    worksheet1.merge_range(r, cont*5-4, r+jl-1, cont*5-4, name1, cable_format)
                    if (fcount+1)%12 == 1 and fcount+1 != 1:
                        worksheet1.merge_range(str, cont*5-3, r+jl-1, cont*5-3, colors[contt%12], color[(contt+1)%12])
                        str = r+jl
                        contt += 1
                    r += jl 
                    self.max = max(self.max,r)
                else:
                    filtered_features1 = []
                    for fea in self.layer.getFeatures():
                        if fea == feature:
                            continue
                        flag = 0
                        if fea['FROM'] == feature['TO']:
                            filtered_features1.append(fea)
                            flag = 1
                        if flag == 0:
                            continue
                        layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                        iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{fea['FROM']}\''),None)
                        if iterator:
                            an1 = math.ceil(iterator['HOMECOUNT']/30)
                            val_12 = an1
                            list1 = [[1,-1,val_12]]
                            i = 1
                            filtered_features1.sort(key=lambda feature: int(re.findall(r'\d+', feature['label'].split("DEAD", 1)[0].strip()[:-1])[-1]) if len(feature['label'].split("DEAD", 1)) == 2 else -1)                 
                            for index,feature2 in enumerate(filtered_features1):
                                layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                                iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature2['TO']}\''),None)
                                if iterator:
                                    an1 = math.ceil(iterator['HOMECOUNT']/30)
                                    # for index,feature in enumerate(to_list):
                                    parts = feature2['label'].split("DEAD", 1)
                                    if len(parts) == 2:
                                        name12 = parts[0].strip()[:-1]
                                    else:
                                        name12 = feature2['label']
                                    dupval = name12.split(",")
                                    dupval = dupval[-1].split("-")
                                    dif = int(dupval[-1]) - int(dupval[-2])
                                    val_12 += dif+1
                                    if val_12>12 :
                                        i += 1
                                        list1.append([i,index,dif+1])
                                        val_12 = dif+1
                                    else:
                                        list1.append([i,index,dif+1]) 
                    r1 = 1
                    temp_r1 = 0
                    temp_count = 0
                    fcount = 0
                    st = r
                    for index,list in enumerate(list1):
                        if(list[1] != -1):
                            if list[0] != list1[index-1][0]:
                                temp_count = 0
                        if(list[1] == -1):
                            j = 1
                            for i in range(r1,r1+list[2]):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'EXPRESS'
                                worksheet1.write(r+i-1, cont*5-0, f'SPLITTER {j}', wrap_center_format)
                                j+=1
                                fcount += 1
                            r1 += list[2]
                            temp_count += list[2]
                        elif index+1 == len(list1):
                            for i in range(r1,r1+list[2]):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'EXPRESS'
                                worksheet1.write(r+i-1, cont*5-0, f'EXPRESS', wrap_center_format)
                                fcount += 1
                            temp_count += list[2]
                            ttemp = list[2]
                            r1 += list[2]
                            if temp_count != 12:
                                for i in range(r1,r1+12-temp_count):
                                    worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                    if (fcount+1) % 12 == 1 and fcount+1!=1:
                                        worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                        co_in += 1
                                        st = r+i-1
                                    if fcount+1 == 48:
                                        worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    self.stored_values[(r+i-1,cont*5-0)] = f'DARK'
                                    worksheet1.write(r+i-1, cont*5-0, f'DARK', wrap_center_format)
                                    fcount += 1
                                r1 += 12-temp_count
                                if list[0] == 1:
                                    for i in range(r1,r1+list1[0][2]):
                                        self.stored_values[(r+i-1,cont*5-0)] = f'NULL'
                                        worksheet1.write(r+i-1, cont*5-2, f'NULL', null_format)
                                        worksheet1.write(r+i-1, cont*5-0, f'NULL', null_format)
                                    r1 += list1[0][2]
                            else:
                                for i in range(r1,r1+12-ttemp):
                                    self.stored_values[(r+i-1,cont*5-0)] = f'NULL'
                                    worksheet1.write(r+i-1, cont*5-2, f'NULL', null_format)
                                    worksheet1.write(r+i-1, cont*5-0, f'NULL', null_format)
                                r1 += 12-ttemp
                        elif list1[index+1][0] == list[0]:
                            for i in range(r1,list[2]+r1):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'EXPRESS'
                                worksheet1.write(r+i-1, cont*5-0, f'EXPRESS', wrap_center_format)
                                fcount += 1
                            r1 += list[2]
                            temp_count += list[2]
                            for i in range(r1,r1+12-list[2]):
                                self.stored_values[(r+i-1,cont*5-0)] = f'NULL'
                                worksheet1.write(r+i-1, cont*5-2, f'NULL', null_format)
                                worksheet1.write(r+i-1, cont*5-0, f'NULL', null_format)
                            r1 += 12-list[2]
                        else:
                            c = 0
                            for i in range(r1,r1+list[2]):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'EXPRESS'
                                worksheet1.write(r+i-1, cont*5-0, f'EXPRESS', wrap_center_format)
                                fcount += 1
                            r1 += list[2]
                            c += list[2]
                            temp_count += list[2]
                            for i in range(r1,r1+12-temp_count):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'DARK'
                                worksheet1.write(r+i-1, cont*5-0, f'DARK', wrap_center_format)
                                fcount += 1
                            # temp_count += 12-temp_count
                            c += 12 - temp_count
                            r1 += 12-temp_count
                            for i in range(r1,r1+12-c):
                                self.stored_values[(r+i-1,cont*5-0)] = f'NULL'
                                worksheet1.write(r+i-1, cont*5-2, f'NULL', null_format)
                                worksheet1.write(r+i-1, cont*5-0, f'NULL', null_format)    
                            r1 += 12-c  
                    j = 0
                    if len(list1) == 0:
                        if feature['TO']=='HSH237':
                            print("in lllll3",fea['FROM'],iterator['HOMECOUNT'])
                        layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
                        iterator = next(layer.getFeatures(f'"ELEMENTID" = \'{feature['TO']}\''),None)
                        print("Features123  :",fea['FROM'],fea['To'],iterator['HOMECOUNT'])
                        if iterator:
                            an1 = math.ceil(iterator['HOMECOUNT']/30)
                            for i in range(r1,r1+an1):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'EXPRESS'
                                worksheet1.write(r+i-1, cont*5-0, f'SPLITTER {i}', wrap_center_format)
                                fcount += 1
                            r1 += an1
                            temp_count += an1
                            for i in range(r1,12+1):
                                worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                                if (fcount+1) % 12 == 1 and fcount+1!=1:
                                    worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                    co_in += 1
                                    st = r+i-1
                                if fcount+1 == 48:
                                    worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                                self.stored_values[(r+i-1,cont*5-0)] = f'DARK'
                                worksheet1.write(r+i-1, cont*5-0, f'DARK', wrap_center_format)
                                fcount += 1
                            r1 += 12+1-r1
                            temp_count += 12+1-r1
                    for i in range(r1,r1+48-fcount):
                        self.stored_values[(r+i-1,cont*5-0)] = f'DEAD'
                        worksheet1.write(r+i-1, cont*5-2, f'Fiber {fcount+1}', color[(fcount+1)%12])
                        if (fcount+1) % 12 == 1 and fcount+1!=1:
                            worksheet1.merge_range(st, cont*5-3, r+i-2, cont*5-3, colors[co_in], color[(co_in+1)%12])
                            co_in += 1
                            st = r+i-1
                        if fcount+1 == 48:
                            worksheet1.merge_range(st, cont*5-3, r+i-1, cont*5-3, colors[co_in], color[(co_in+1)%12])
                        worksheet1.write(r+i-1, cont*5-0, f'DEAD', wrap_center_format)
                        fcount += 1
                        j += 1
                    r1 += j - 1
                    if feature['TO'].startswith(self.label):
                        worksheet1.merge_range(r, cont*5-1, r+r1-1, cont*5-1, f'FDH D-{feature['TO']}', wrap_center_format1)
                    else:
                        worksheet1.merge_range(r, cont*5-1, r+r1-1, cont*5-1, feature['TO'], wrap_center_format2)
                    worksheet1.merge_range(r, cont*5-4, r+r1-1, cont*5-4, name1, cable_format)
                    self.max = max(self.max,r+r1)
                    r += r1
            if feature['FROM'] == self.name:
                if feature['TO'] in num_96_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,96,True,color,feature['TO'],name1,null_format,cable_format)
                    # if m < self.max and index+1 != len(to_list):
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    elif index+1 < len(to_list):
                        self.max = m
            elif num_96.strip() == '96':
                if feature['TO'] in num_96_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,96,False,color,feature['TO'],name1,null_format,cable_format)
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    else:
                        self.max = m
                        r = m
            if feature['FROM'] == self.name:
                if feature['TO'] in num_144_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,144,True,color,feature['TO'],name1,null_format,cable_format)
                    # if m < self.max and index+1 != len(to_list):
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    elif index+1 < len(to_list):
                        self.max = m
            elif num_144.strip() == '144':
                if feature['TO'] in num_144_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,144,False,color,feature['TO'],name1,null_format,cable_format)
                    # if m < self.max and index+1 != len(to_list):
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    elif index+1 < len(to_list):
                        self.max = m
            if feature['FROM'] == self.name:
                if feature['TO'] in num_288_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,288,True,color,feature['TO'],name1,null_format,cable_format)
                    # if m < self.max and index+1 != len(to_list):
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    elif index+1 < len(to_list):
                        self.max = m
            elif num_288.strip() == '288':
                if feature['TO'] in num_288_fea_to:
                    m = self.splice_48(r,cont,worksheet1,wrap_center_format,288,False,color,feature['TO'],name1,null_format,cable_format)
                    # if m < self.max and index+1 != len(to_list):
                    print("in 288 1333",r,m,self.max,index+1,len(to_list))
                    if m < self.max:
                        for i in range(0,self.max-m):
                            self.stored_values[(m+i,cont*5-0)] = f'NULL'
                            worksheet1.write(m+i, cont*5-2, f'NULL', null_format) 
                            worksheet1.write(m+i, cont*5-0, f'NULL', null_format) 
                        r = self.max
                    elif index+1 < len(to_list):
                        r = m
                        self.max = m
            self.live_12 = 0
            self.live = 0
            if num.strip() == '12' and self.loop_12 == feature['TO']:
                self.loop_12 = 0
            elif num.strip() == '12': 
                r+=12
        if not hasgeom:
            return False
        return True
                
sp = Splice_Matrix()
sp.run()