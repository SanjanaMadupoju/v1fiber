import traceback
from datetime import datetime

from com.accolite.v1fiber.tobis.common.daps.DAPQueries import DAPQueries
from com.accolite.v1fiber.tobis.outputDAPLogics import outputDAPLogics
from com.accolite.v1fiber.tobisPlacement.OutputDAPLogics1 import OutputDAPLogics1
from com.accolite.v1fiber.tobis.common.Streets import Streets
from com.accolite.v1fiber.tobis.common.daps.Daps import Daps



class Run:
    def __init__(self, schema, table, db) -> None:
        self.dapQueries = DAPQueries(schema, table, db)
        self.dap = outputDAPLogics(self.dapQueries)
        self.dap1 = OutputDAPLogics1(self.dapQueries)
        self.streets = Streets(self.dapQueries)
        self.schemas=Daps(db, self.dapQueries)

    def process(self):
        self.schemas.create_db_schema()
        try:
            print(datetime.now().time(), ': Fetching streets')
            streets_df = self.streets.get_streets()
            print(datetime.now().time(), ': Total streets: ', streets_df.shape[0])
            parcelStreets = []
            daps = []
            for index, street in streets_df.iterrows():
                if street is not None and len(street.iloc[0].strip()) > 0:
                    # print(datetime.now().time(), ': processing street: ', index, ', name: ', street.iloc[0].strip())
                    street = street.iloc[0].strip()
                    parcels_df = self.streets.get_streets_parcels(street)
                    for index2, parcel in parcels_df.iterrows():
                        ps = ParcelStreets(parcel, street)
                        parcelStreets.append(ps)
                    self.dap.polygon_cluster(parcelStreets, daps)
                    parcelStreets = []
            if not self.dap.generate_output(daps):
                return False
        except:
            traceback.print_exc()
        return None

    def run(self):
        self.dap1.p1()
        print("done")
        # self.process()

     
class ParcelStreets:
    def __init__(self, parcels, street):
        self.parcel1 = parcels.iloc[0]
        self.parcel2 = parcels.iloc[1]
        self.Address = street

