class Queries:
    def __init__(self, schema, table, dbu):
        self.schema = schema
        self.table = table
        self.dbu = dbu
        
    def DropParcelsTestCopy(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy\" CASCADE"
        )
        
    def CreateParcelsTestCopy(self):
        return(
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy\" AS "
            f"SELECT * FROM \"{self.schema}\".\"{self.table}\""
        )
        
    def FixGeometries(self):
        return(
            f"""update \"{self.schema}\".parcels_test_copy set geom = ST_MakeValid(geom) """
        )
        
    def DropDisolveParcels(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcel_test_dissolved\" CASCADE"
        )
        
    def DisolveParcels(self):
        return(
            f"""create table \"{self.schema}\".parcel_test_dissolved as
                select ST_Union(geom) as geom
                from \"{self.schema}\".parcels_test_copy"""
        )