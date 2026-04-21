from com.accolite.v1fiber.conduit_boundary.Queries import Queries
from com.accolite.v1fiber.utils.db_util import db_util

class Run:
    def __init__(self, schema, table, db) -> None:
        self.queries =  Queries(schema, table, db)
        self.db = db_util()

    def process(self):
        self.db.execute_dcl(self.queries.drop_parcels_copy(),is_commit=True)
        self.db.execute_dcl(self.queries.create_parcels_copy(),is_commit=True)
        self.db.execute_dcl(self.queries.fix_parcel_geometries(),is_commit=True)
        self.db.execute_dcl(self.queries.parcels_dissolve(),is_commit=True)
        self.db.execute_dcl(self.queries.fix_street_geometries(),is_commit=True)
        self.db.execute_dcl(self.queries.parcels_dissolve_buffer(),is_commit=True)
        self.db.execute_dcl(self.queries.parcels_streets_dissolve(),is_commit=True)
        self.db.execute_dcl(self.queries.parcel_street_intersections(),is_commit=True)
        self.db.execute_dcl(self.queries.parcel_simplified_vertices(),is_commit=True)
        self.db.execute_dcl(self.queries.buffered_vertices(),is_commit=True)
        self.db.execute_dcl(self.queries.parcel_vertices_centroid(),is_commit=True)
        self.db.execute_dcl(self.queries.replace_centroids(),is_commit=True)
        self.db.execute_dcl(self.queries.get_nearest_points(),is_commit=True)
        self.db.execute_dcl(self.queries.join_nearest_points(),is_commit=True)
        self.db.execute_dcl(self.queries.delete_diagnols(),is_commit=True)
        self.db.execute_dcl(self.queries.get_nearest_points3(),is_commit=True)
        pass
    
    def run(self):
        self.process()
        # self.demo()
        
    def demo(self):
        k=self.db.execute_query(self.queries.get_short_lines())
        vis=[]
        result=[]
        for i in k:
            if i['geom_a'] not in vis or i['geom_b'] not in vis:
                result.append(i['shortest_line'])
                vis.append(i['geom_b'])
                vis.append(i['geom_a'])
        values=",".join(
            [f"('{i}'::geometry)" for i in result]
        )
        print(result)
        str=f"""DROP TABLE IF EXISTS "WO7"."nearest_points";
                CREATE TABLE "WO7"."nearest_points" (
                    shortest_line geometry(LineString, 2237)
                );
                INSERT INTO "WO7"."nearest_points" (shortest_line) VALUES 
                    {values}"""
        self.db.execute_dcl(str,is_commit=True)