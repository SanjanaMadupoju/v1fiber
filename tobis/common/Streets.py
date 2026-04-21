import traceback
import pandas as pd

from com.accolite.v1fiber.utils.db_util import db_util


class Streets:
    def __init__(self,dapqueries) -> None:
        self.dbu = db_util()
        self.dapqueries=dapqueries
    
    def get_streets(self):
        try:
            streets = self.dbu.execute_query(self.dapqueries.GetStreetQuery())
            streets_df = pd.DataFrame(streets)
            return streets_df
        except Exception as ex:
            traceback.print_exc()
        return None
    
    def get_streets_parcels(self, street):
        try:
            dtStreets = self.dbu.execute_query(self.dapqueries.GetStreetIntersecting(street))
            dtStreets = pd.DataFrame(dtStreets)
            return dtStreets
        except Exception as ex:
            traceback.print_exc()
        return None
