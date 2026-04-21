from com.accolite.v1fiber.disolve_parcel.Queries import Queries
from com.accolite.v1fiber.utils.db_util import db_util

class Run:
    def __init__(self, schema, table, db) -> None:
        self.ParcelQueries =  Queries(schema, table, db)
        self.db = db_util()
    
    def process(self):
        self.db.execute_dcl(self.ParcelQueries.DropParcelsTestCopy(),is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.CreateParcelsTestCopy(),is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.FixGeometries(),is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.DropDisolveParcels(),is_commit=True)
        self.db.execute_dcl(self.ParcelQueries.DisolveParcels(),is_commit=True)
        
    def run(self):
        self.process()
        
        
        