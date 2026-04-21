from com.accolite.v1fiber.utils.db_util import db_util


class parcels:
    def __init__(self, dapqueries) -> None:
        self.dbu = db_util()
        self.dapqueries=dapqueries
    
    def get_parcel_intersections(self):
        dt=self.dbu.execute_query(self.dapqueries.ExtractClusterPolygonPoints())
        tempData={}
        for row in dt:
            key=(row["parcel1"],row["parcel2"])
            if key in tempData:
                tempData[key].append([row["x1"],row["y1"]])
            else:
                tempData[key]=[[row["x1"],row["y1"]]]
        return tempData
