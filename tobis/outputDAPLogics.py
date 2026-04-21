import traceback
from datetime import datetime

from com.accolite.v1fiber.utils.db_util import db_util
from com.accolite.v1fiber.tobis.common.Parcels import parcels


class outputDAPLogics:
    def __init__(self, dapqueries):
        self.dapqueries = dapqueries
        self.rid = 0
        self.dbu = db_util()
        self.parcels=parcels(self.dapqueries)
        
    def get_file_content(self, t, addr, parcel1, parcel2, rid, polyorder, ssid, arg1, arg2):
        return str(t[arg1]) + "," + str(t[arg2]) + "," + addr + "," + str(parcel1) + "," + str(parcel2) + "," + str(rid) + "," + str(polyorder) + "," + str(ssid) + "\n"

    def get_insert_query(self, t, addr, parcel1, parcel2, rid, polyorder, arg1, arg2):
        ins_qry = "insert into \"" + self.dapqueries.schema + "\".\"daptool\" (\"X\",\"Y\",\"ACL_ID\",\"parcel1\", \"parcel2\", \"ADDR\" , \"POLYORDER\", \"SID\", \"geom\")"
        ins_qry += " values (" + str(t[arg1]) + "," + str(t[arg2]) + ",nextval('\"" + self.dapqueries.schema + "\".\"sq_daptool_rmsid\"'::regclass)" + "," + str(parcel1)+ "," + str(parcel2)+ ",'" + addr + "'" + "," + str(polyorder)+ "," + str(rid)
        ins_qry += ", ST_SetSRID(ST_MakePoint(" + str(t[0]) + "," + str(t[1]) + "), 2237)" + ")"
        return ins_qry

    def generate_output(self, daps):
        print(datetime.now().time(), ': Exporting Please Wait...')
        if len(daps) > 0:
            sw = open(self.dapqueries.GetTooLpath + "/out.csv", "w")
            sw.write("X,Y,Addr,parcel1,parcel2,Crid,PolyOrder,SSID\n")
            sw.flush()
            try:
                data=self.parcels.get_parcel_intersections()
                # for a in data:
                #     print(a)
                #     exit(1)
                lstdap1 = []
                lstQueries=[]
                file_contents = []
                rid = 0
                for dpout in daps:
                    parcel1, parcel2, addr, polyorder, ssid=dpout.parcel1, dpout.parcel2, dpout.Address, dpout.PolyOrder, dpout.RowId
                    if any((a.parcel1 == parcel2 for a in lstdap1) or (a.parcel2 == parcel1 for a in lstdap1)):
                        continue
                    lstdap1.append(DAPOut(parcel1, parcel2))
                    rid += 1
                    if (parcel1, parcel2) in data:
                        for t in data[(parcel1, parcel2)]:
                            file_contents.append(self.get_file_content(t, addr, parcel1, parcel2, rid, polyorder, ssid, 0, 1))
                            # file_contents.append(self.get_file_content(t, addr, parcel1, parcel2, rid, polyorder, ssid, 2, 3))

                            lstQueries.append(self.get_insert_query(t, addr, parcel1, parcel2, rid, polyorder, 0, 1))
                            # lstQueries.append(self.get_insert_query(t, addr, parcel1, parcel2, rid, polyorder, 2, 3))

                for file_content in file_contents:
                    sw.write(file_content)
                    sw.flush()

                self.dbu.execute_dcls(lstQueries)
                self.dbu.execute_dcl(self.dapqueries.CleanUnwantedPointsMeters(), is_commit=True)
                # self.dbu.execute_dcl(self.dapqueries.DropDAPerrorTable())
                self.dbu.execute_dcl(self.dapqueries.CreateErrorTable(), is_commit=True)
                print(datetime.now().time(), ": Toby (to offset DAP) points  created in 'daptool' table and 'daperror' table !")
                print(datetime.now().time(), ': *********** Done...Finally........... ***********')
            except Exception as ex:
                traceback.print_exc()
                return False
            finally:
                sw.close()
        else:
            print(datetime.now().time(), ": No Records Created!")
        return True

    def polygon_cluster(self, parcelStreets, daps):
        getCnt1 = [a.parcel1 for a in parcelStreets if a.parcel1 > 0]
        for k in range(len(getCnt1)):
            if any(a.parcel1 == getCnt1[k] for a in daps):
                continue
            try:
                rec1 = next(a for a in parcelStreets if a.parcel1 == getCnt1[k])
                if any(a.parcel1 == rec1.parcel2 or a.parcel2 == rec1.parcel2 for a in daps):
                    continue
                dap = DAPOut(rec1.parcel1, rec1.parcel2, k + 1, rec1.Address, 1)
                daps.append(dap)
                self.get_alternate_polygon(dap.parcel2, dap.parcel1, parcelStreets, daps)
            except:
                print(datetime.now().time(), ': next error, ignore for now')
                pass

    def get_alternate_polygon(self, nextid, stNum, parcelStreets, daps):
        try:
            self.rid += 1
            recNext = [a for a in parcelStreets if a.parcel2 == nextid and a.parcel1 != stNum]
            if recNext is None or len(recNext) == 0 or len(recNext) >= 3:
                return False
            getQry = [a for a in parcelStreets if a.parcel1 == recNext[0].parcel1]
            if len(getQry) >= 3:
                return False
            getRecs = next(a for a in getQry if a.parcel2 != nextid and a.parcel1 != nextid)
            if getRecs is None:
                return False
            dap = DAPOut(getRecs.parcel1, getRecs.parcel2, self.rid, getRecs.Address, self.rid)
            daps.append(dap)
            self.get_alternate_polygon(dap.parcel2, dap.parcel1, parcelStreets, daps)
        except StopIteration as ex:
            return False
        except Exception as ex:
            # traceback.print_exc()
            print(datetime.now().time(), ': next error, ignore for now', str(ex))
            return False


class DAPOut:
    def __init__(self, parcel1=0, parcel2=0, row_id=0, address="", poly_order=0):
        self.RowId = row_id
        self.parcel1 = parcel1
        self.parcel2 = parcel2
        self.Address = address
        self.PolyOrder = poly_order
