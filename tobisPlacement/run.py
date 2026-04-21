import traceback
import pandas as pd
from datetime import datetime

from com.accolite.v1fiber.tobisPlacement.SqlQuery import SqlQuery
from com.accolite.v1fiber.tobisPlacement.OutputDAPLogics import OutputDAPLogics
from com.accolite.v1fiber.utils.db_util import db_util


class Run:
    def __init__(self, schema, table, valid_addr, streets, db) -> None:
        self.dapqueries = SqlQuery(schema, table, valid_addr, streets, db)
        self.dap = OutputDAPLogics(self.dapqueries)
        self.dbu = db_util()
        
    def process(self, table, table1):
        data=self.dbu.execute_query(self.dapqueries.getTobisData())
        if len(data)>0:
            df = pd.DataFrame(data)
            grouped = df.groupby('polygonid')
            grouped = [group for _, group in grouped]
            print("step1----------------------")
            self.dap.removeDumpPoints(grouped, table, table1)
        else:
            self.dbu.execute_dcl(self.dapqueries.copyForStep2(table,table1),is_commit=True)

    def run(self):
        self.dap.generateTobiesStep1()
        self.dap.generateTobiesStep11(100,'"WO7"."parcels_test_copy"')
        self.process('"WO7"."parcels_test_copy"', '"WO7"."parcels_test_copy_1"')
        self.dap.generateTobiesStep11(150, '"WO7"."parcels_test_copy_1"')
        self.process('"WO7"."parcels_test_copy_1"', '"WO7"."parcels_test_copy_2"')
        self.dbu.execute_dcl(self.dapqueries.createParcelTestFor2(),is_commit=True)
        self.dap.generateTobisStep2()
        self.dap.generateTobisStep3()
        self.dap.dropTables()
