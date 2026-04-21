import pandas as pd

from com.accolite.v1fiber.utils.db_util import db_util
from com.accolite.v1fiber.tobis.common.Parcels import parcels


class OutputDAPLogics:
    def __init__(self, dapqueries):
        self.dapqueries = dapqueries
        self.rid = 0
        self.dbu = db_util()
        self.parcels=parcels(self.dapqueries)
    
    def removeDumpPoints(self, group, table, table1):
        visited = []
        nextStep = []
        aclids = set()
        added = set()
        delete = []
        data=self.dbu.execute_query(self.dapqueries.getAcL_IDs(table))
        aclids.update(item['id'] for item in data)
        for rows in group:
            df = pd.DataFrame(rows)
            for index, row in df.iterrows():
                row_set =set()
                row_set.update(row['intersecting_acl_ids'])
                row_set=list(row_set)
                if(len(row_set)>1 and row['geom']!=''):
                    if row_set[0] not in visited and  row_set[1] not in visited :
                        visited.append(row_set[0])
                        visited.append(row_set[1])
                        added.add(row_set[0])
                        added.add(row_set[1])
                    else:
                        delete.append(row['geom'])
        missing_elements = aclids - added
        nextStep.extend(missing_elements)  
        if len(delete)!=0:
            self.dbu.execute_dcl(self.dapqueries.deleteTobis(delete),is_commit=True)
        # print(nextStep)
        columns=self.dbu.execute_query(self.dapqueries.getColumns())
        self.dbu.execute_dcl(self.dapqueries.insert_into_tobis(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.insert_into_step2(nextStep, columns, table, table1),is_commit=True)
        
    def generateTobiesStep1(self):
        self.dbu.execute_dcl(self.dapqueries.createParcelsTestCopy(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.createParcelsTestCopyRem(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.fixGeometries(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.disolveParcels(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.dumppoints(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.deleteUnnecessaryLines(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.generateParcelid(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.deleteDuplicates('"WO7"."tobisResult"'),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.createTobis(),is_commit=True)
        
    def generateTobiesStep11(self, distance, table):
        self.dbu.execute_dcl(self.dapqueries.deletePoints(distance),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.deleteDuplicates('"WO7"."tobisResultFiltered"'),is_commit=True)
        # ----self.dbu.execute_dcl(self.dapqueries.generateParcelid(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.generateTobis(table),is_commit=True)
        # ----self.dbu.execute_dcl(self.dapqueries.createParcelTestFor2('"WO7"."parcels_citr_0015_simp_valid"'),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.deleteDuplicates('"WO7"."Tobis2"'),is_commit=True)
                
    def generateTobisStep2(self):
        # --- self.dbu.execute_dcl(self.dapqueries.deleteColumn(),is_commit=True)
        table=f"""
            "WO7".parcels_test_copy_2
            """
        self.dbu.execute_dcl(self.dapqueries.generateCentroid(table),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.drawLine('"WO7".citrus_streets'),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.generateTobis1(table),is_commit=True)
        table =f"""
            "WO7".tobis1
        """
        self.dbu.execute_dcl(self.dapqueries.insert_into_tobis1(table),is_commit=True)
        
    def generateTobisStep3(self):
        self.dbu.execute_dcl(self.dapqueries.createParcelTestFor3(),is_commit=True)
        table=f"""
            "WO7".parcels_test_copy_3
            """
        self.dbu.execute_dcl(self.dapqueries.generateCentroid(table),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.drawLine('"WO7".citrus_streets'),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.generateTobis1(table),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.drawBuffer(),is_commit=True)
        self.dbu.execute_dcl(self.dapqueries.placeTobisFor3(),is_commit=True)
        table=f"""
            "WO7"."boundary_intersection_points"
            """
        self.dbu.execute_dcl(self.dapqueries.insert_into_tobis1(table),is_commit=True)
        
    def dropTables(self):
        tables=['"WO7".parcels_test_copy_ori', '"WO7".parcels_test_copy','"WO7".parcel_test_dissolved','"WO7"."tobisResult"',
                '"WO7"."tobisResultFiltered"','"WO7"."Tobis2"','"WO7".parcels_test_copy_2','"WO7".parcels_test_copy_1',
                '"WO7".parcels_with_centroids','"WO7".shortest_lines','"WO7".tobis1','"WO7".parcels_test_copy_3','"WO7".points_with_buffers',
                '"WO7".buffer_parcel_intersections']
        queries=[]
        for table in tables:
            queries.append(self.dapqueries.drop_tables(table))
        self.dbu.execute_dcls(queries)
