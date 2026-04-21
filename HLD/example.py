import psycopg2
import pandas as pd
from shapely import wkb
from PyQt5.QtWidgets import QInputDialog, QMessageBox
from PyQt5.QtCore import Qt, QEventLoop
from PyQt5.QtWidgets import QApplication
from qgis.core import QgsProject, QgsVectorLayer
import queue
from rtree import index
from shapely.geometry import LineString

import sys
sys.path.append('C:/ACLTel/V1Fiber/qgis-automation/com/accolite/v1fiber/HLD')
import importlib
import exam
import CustomLayerPropertiesDialog
importlib.reload(exam)
importlib.reload(CustomLayerPropertiesDialog)
from exam import open_custom_dialog
from CustomLayerPropertiesDialog import custom_dialog

class MyClass:
    def __init__(self):
        self.cluster_counter = 1
        self.total_clusters = 0
        self.x = 0
        self.visited_ids = []
        self.cluster_id = 0
        # self.dialog = sanjana()

    def cluster_points(self, df, conn, cur):
        clustered_points = set()  # To keep track of already clustered points
        final_result = []
        final_clustered = []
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
                result = []
                print("inserting...")
                for a in cluster_points:
                    self.get_insert_query(a, self.cluster_id, conn, cur)
                    final_result.append([a,self.cluster_id])
                    final_clustered.append(a)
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
                    self.delete_points(self.cluster_id, "fid", conn, cur)
                    self.cluster_id = self.cluster_id - 1
                    self.visited_ids = [item for item in self.visited_ids if item not in nearest_lines]
                    final_clustered = [item for item in final_clustered if item not in nearest_lines]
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
                            self.delete_points(a, "acl_id", conn, cur)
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
                        for a in insert:
                            self.get_insert_query(a, self.cluster_id, conn, cur)
                            result.append(int(a))
                    print(len(df))
                    for a in result:
                        df = self.remove_acl_id(df, a)
                print(len(df))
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
        
    def find_nearest_streets(self, df, lineid, no_of_households_included, visited_ids, max_group_possible=90):
        def recursive_search(current_lineid, visited_lines, total_houses, visited_ids, q):
            if total_houses >= max_group_possible:
                return visited_lines, total_houses
            
            current_line = LineString(df[df[0] == current_lineid][4].values[0])
            l1 = []
            l2 = []
            
            for idx in spatial_index.intersection(current_line.bounds):
                new_line_id = df.iloc[idx][0]
                if new_line_id not in visited_lines:
                    new_line = LineString(df[df[0] == new_line_id][4].values[0])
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
            spatial_index.insert(idx, LineString(row[4]).bounds)
            
        visited_lines = [lineid]
        total_houses = no_of_households_included

        visited_lines, total_houses = recursive_search(lineid, visited_lines, total_houses, visited_ids, q)
        
        return visited_lines, total_houses
    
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
    
    def get_insert_query(self, aid, fid, conn, cur):
        cur.execute(
            f"""INSERT INTO "WO7"."FDHClusterPoints" SELECT *, {fid} AS fid
            FROM "WO7"."glendale1"
            WHERE acl_id = {aid}"""
        )
        conn.commit()
        
    def delete_points(self, cluster_id, name, conn, cur):
        cur.execute(
            f"""
            delete from "WO7"."FDHClusterPoints" where {name} = {cluster_id}
            """
        )
        conn.commit()

# Database connection function
def ConObj():
    try:
        conn = psycopg2.connect(
            host="v1fiber14.cwhbsyuzcify.ap-south-1.rds.amazonaws.com", 
            database="v1fiber-wo7-dev", 
            user="accolite", 
            password="Acc0l1t3$^"
        )
        cur = conn.cursor()
        return conn, cur
    
    except Exception as e:
        print(f"Error: {e}")
        return []

def fetch_data_from_db(conn, cur):
    try:
        # Drop and recreate table
        cur.execute("""
            DROP TABLE IF EXISTS "WO7"."FDHClusterPoints";
            CREATE TABLE "WO7"."FDHClusterPoints" AS
            SELECT *, NULL::integer AS fid
            FROM "WO7"."glendale1"
            WHERE 1=0;
        """)
        conn.commit()

        # Fetch data from result23_copy f
        cur.execute('SELECT * FROM "WO7"."result23_copy"')
        data = cur.fetchall()
        
        return data
    except Exception as e:
        print(f"Error: {e}")
        return []

# Main execution
def main():
    my_obj = MyClass()
    
    # Fetch data from the database
    conn, cur = ConObj()
    data = fetch_data_from_db(conn, cur)
    
    if data:
        df = pd.DataFrame(data)
        df[4] = df[3] 
        df[4] = df[4].apply(lambda x: wkb.loads(bytes.fromhex(x))) 
        my_obj.cluster_points(df, conn, cur)

# Run the main function in QGIS Python console
main()