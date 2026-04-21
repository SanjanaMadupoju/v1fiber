import traceback
from com.accolite.v1fiber.tobis.common.daps.DAPQueries import DAPQueries
from com.accolite.v1fiber.utils.db_util import db_util


class Daps:
    def __init__(self,dbu,dapqueries) -> None:
        self.dbu=db_util()
        self.dapqueries=dapqueries
        pass
    
    def get_daps():
        pass
    
    def create_db_schema(self):
        print("schema called")
        try:
            self.dbu.execute_dcl(self.dapqueries.DropTabledapprocess(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.CreateTableDapProcess(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.AlterTableDapProcessNotNull(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.AlterTableDapProcessPrimaryIndex(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.CreateSpatialIndexdapProcess(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.DropDAPToolTable(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.CreateDAPToolTable(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.AlterTableDapToolNotNull(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.RegisterdaptoolTable(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.CreateSpatialIndexDAPTool(), is_commit=True)
            self.dbu.execute_dcl(self.dapqueries.DropDAPerrorTable(), is_commit=True)

        except Exception as ex:
            print(" Error Occured at CreateDAPTempProcessTables =>" + str(ex))
            traceback.print_exc()
        return False
    
    def drop_db_schema(self):
        pass