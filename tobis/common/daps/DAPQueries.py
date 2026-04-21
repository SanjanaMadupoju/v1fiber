import os


class DAPQueries:
    def __init__(self, schema, table, dbu):
        self.schema = schema
        self.table = table
        self.dbu = dbu

    def GetStreetQuery(self):
        return (
            f"SELECT DISTINCT TRIM(\"STREETNAME_FULL\") AS STREETNAME_FULL "
            f"FROM \"{self.schema}\".dapprocess ORDER BY TRIM(\"STREETNAME_FULL\")"
        )

    def CleanUnwantedPointsMeters(self):
        return (
            f"DELETE FROM \"{self.schema}\".\"daptool\" WHERE \"ACL_ID\" IN "
            f"(SELECT ACLID FROM (SELECT a.\"ACL_ID\" AS ACLID, COUNT(*) "
            f"FROM \"{self.schema}\".\"daptool\" a, \"{self.schema}\".\"dapprocess\" b "
            f"WHERE ST_Intersects(ST_Buffer(a.geom, 1), b.geom) "
            f"GROUP BY a.\"ACL_ID\" HAVING COUNT(*) > 2) AS k)"
        )

    def DropTabledapprocess(self):
        return (
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"dapprocess\" CASCADE"
        )

    def DropDAPToolTable(self):
        return (
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"daptool\" CASCADE"
        )

    def DropDAPerrorTable(self):
        return (
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"daperror\" CASCADE"
        )

    def CreateDAPToolTable(self):
        return (
            f"CREATE TABLE \"{self.schema}\".\"daptool\" ("
            f"\"X\" character varying(24), "
            f"\"Y\" character varying(24), "
            f"\"ACL_ID\" numeric NOT NULL, "
            f"\"parcel1\" numeric, "
            f"\"BID\" numeric, "
            f"\"ADDR\" character varying(150), "
            f"geom geometry(Point, 2237), "
            f"\"POLYORDER\" numeric, "
            f"\"SID\" numeric)"
        )

    def AlterTableDapToolNotNull(self):
        return (
            f"ALTER TABLE IF EXISTS \"{self.schema}\".\"daptool\" "
            f"ALTER COLUMN \"ACL_ID\" SET NOT NULL"
        )

    def AlterTableDapToolPrimaryIndex(self):
        return (
            f"ALTER TABLE IF EXISTS \"{self.schema}\".\"daptool\" "
            f"ADD CONSTRAINT \"DAP_ACL_ID_IDX1\" PRIMARY KEY (\"ACL_ID\")"
        )

    def CreateSpatialIndexDAPTool(self):
        return (
            f"CREATE INDEX IF NOT EXISTS \"sidx_DAPTool_geom\" "
            f"ON \"{self.schema}\".\"daptool\" USING gist(geom)"
        )

    def RegisterdaptoolTable(self):
        return (
            f"INSERT INTO geometry_columns (f_table_catalog, f_table_schema, "
            f"f_table_name, f_geometry_column, coord_dimension, srid, type) "
            f"VALUES ('{self.dbu}', '{self.schema}', 'daptool', 'geom', 2, 2237, 'POINT')"
        )

    def CreateTableDapProcess(self):
        return (
            f"CREATE TABLE \"{self.schema}\".\"dapprocess\" AS "
            f"SELECT * FROM \"{self.schema}\".\"{self.table}\""
        )

    def AlterTableDapProcessNotNull(self):
        return (
            f"ALTER TABLE IF EXISTS \"{self.schema}\".\"dapprocess\" "
            f"ALTER COLUMN \"ACL_ID\" SET NOT NULL"
        )

    def AlterTableDapProcessPrimaryIndex(self):
        return (
            f"ALTER TABLE IF EXISTS \"{self.schema}\".\"dapprocess\" "
            f"ADD CONSTRAINT \"ACL_ID_IDX\" PRIMARY KEY (\"ACL_ID\")"
        )

    def CreateSpatialIndexdapProcess(self):
        return (
            f"CREATE INDEX IF NOT EXISTS \"sidx_dapprocess_geom\" "
            f"ON \"{self.schema}\".\"dapprocess\" USING gist(geom)"
        )

    def CreateErrorTable(self):
        return (
            f"CREATE TABLE \"{self.schema}\".\"daperror\" AS "
            f"(SELECT * FROM \"{self.schema}\".\"dapprocess\" "
            f"WHERE \"ACL_ID\" NOT IN "
            f"(SELECT b.\"ACL_ID\" AS ACLID FROM \"{self.schema}\".\"daptool\" a, "
            f"\"{self.schema}\".\"dapprocess\" b "
            f"WHERE ST_Intersects(b.geom, ST_Buffer(a.geom, 1))))"
        )

    def CleanUnwantedPointsDegrees(self):
        return (
            f"DELETE FROM \"{self.schema}\".\"daptool\" WHERE \"ACL_ID\" IN "
            f"(SELECT ACLID FROM (SELECT a.\"ACL_ID\" AS ACLID, COUNT(*) "
            f"FROM \"{self.schema}\".\"daptool\" a, \"{self.schema}\".\"dapprocess\" b "
            f"WHERE ST_Intersects(ST_Buffer(a.geom, 0.000003), b.geom) "
            f"GROUP BY a.\"ACL_ID\" HAVING COUNT(*) > 2) AS k)"
        )

    def GetStreetIntersecting(self, street_name):
        x = (
            f"SELECT DISTINCT TRIM(\"STREETNAME_FULL\") AS STREETNAME_FULL "
            f"FROM \"{self.schema}\".dapprocess ORDER BY TRIM(\"STREETNAME_FULL\")"
        )
    
        return (
            f"SELECT a.\"ACL_ID\" AS parcel1, b.\"ACL_ID\" AS bid "
            f"FROM \"{self.schema}\".\"dapprocess\" a, \"{self.schema}\".\"dapprocess\" b "
            f"WHERE a.\"ACL_ID\" <> b.\"ACL_ID\" AND ST_Intersects(a.geom, b.geom) "
            f"AND (a.\"STREETNAME_FULL\") = '{street_name}' "
            f"AND (b.\"STREETNAME_FULL\") = '{street_name}' "
            f"GROUP BY a.\"ACL_ID\", b.\"ACL_ID\" ORDER BY a.\"ACL_ID\""
        )

    def ExtractClusterPolygonPoints(self):
        return (
            f"""WITH interactions AS(
            SELECT a."ACL_ID" as parcel1,b."ACL_ID" as parcel2,
            ST_X(ST_AsText((St_dumppoints(ST_Intersection(a.geom,b.geom))).geom)) as X1,
	        ST_Y(ST_AsText((St_dumppoints(ST_Intersection(a.geom,b.geom))).geom)) as Y1 
	        FROM "WO7"."dapprocess" a join "WO7"."dapprocess" b 
	        ON ST_Intersects(a.geom,b.geom))
            SELECT * FROM interactions"""
        )
    
    def result(self):
        return(
            f"""
                drop table if exists \"{self.schema}\".\"tobisResult\";
                create table \"{self.schema}\".\"tobisResult\"(
          
                    geom geometry
                )
            """
        )
        
    def DropParcelsTestCopy(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy\" CASCADE"
        )
        
    def CreateParcelsTestCopyRem(self):
        return(
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy\" AS "
            f"SELECT * FROM \"{self.schema}\".\"parcels_test_valid\" where numpoints =1"
        )
    
    def CreateParcelTestFor2(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy_2\" CASCADE;"
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy_2\" AS "
            f"SELECT * FROM \"{self.schema}\".\"parcels_test_valid\" where numpoints >1 and numpoints <5"
        )
        
    def CreateParcelTestFor3(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy_3\" CASCADE;"
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy_3\" AS "
            f"SELECT * FROM \"{self.schema}\".\"parcels_test_valid\" where numpoints >2 and numpoints <5"
        )
    
    def CreateParcelsTestCopy(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy_ori\" CASCADE;"
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy_ori\" AS "
            f"SELECT * FROM \"{self.schema}\".\"parcels_test\""
        )
        
    def FixGeometries(self):
        return(
            f"""update \"{self.schema}\".parcels_test_copy_ori set geom = ST_MakeValid(geom) """
        )
        
    def DropDisolveParcels(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcel_test_dissolved\" CASCADE"
        )
        
    def DisolveParcels(self):
        return( 
            f"""
            CREATE TABLE "{self.schema}".parcel_test_dissolved AS
            SELECT
                dissolved_geom,
                ROW_NUMBER() OVER (ORDER BY dissolved_geom) AS polygonid
            FROM
                (
                    SELECT 
                        (ST_Dump(ST_Union(geom))).geom AS dissolved_geom
                    FROM 
                        "{self.schema}".parcels_test_copy_ori
                ) AS dissolved
            """
        )
    
    def generateParcelid(self):
        return(
            f"""
            DROP TABLE IF EXISTS \"{self.schema}\".\"original_parcels_with_ids\" CASCADE;
            CREATE TABLE "WO7"."original_parcels_with_ids" AS
            SELECT
                o.*,
                d.polygonid,
                ROW_NUMBER() OVER (PARTITION BY d.polygonid ORDER BY o.geom) AS parcel_id
            FROM
                "WO7"."parcels_test_copy" o
            JOIN
                "WO7"."parcel_test_dissolved" d
            ON
                ST_Intersects(o.geom, d.dissolved_geom);
            """
        )
    
    def Dumppoints(self):
        return(
            f"""
                drop table "WO7"."tobisResult";
                create table "WO7"."tobisResult" as(
                    select polygonid,
                        (St_dumppoints((St_dump(dissolved_geom)).geom)).geom as geom
                    from "WO7".parcel_test_dissolved
                )
            """
        )
    
    def deletePoints(self):
        return(
            f"""
            DROP TABLE IF EXISTS "WO7"."tobisResultFiltered";
            CREATE TABLE "WO7"."tobisResultFiltered" AS (
                SELECT tr.polygonid, tr.geom
                FROM "WO7"."tobisResult" tr
                JOIN "WO7"."parcel_test_streets"  ns ON ST_DWithin(tr.geom, ns.geom, 100)
            );
            """
        )
    
    def generateTobis(self):
        return(
            f"""
                drop table if exists "WO7"."Tobis";
                CREATE TABLE "WO7"."Tobis" AS
                WITH point_intersections AS (
                    SELECT
                        t.geom,
                        COUNT(DISTINCT p.parcel_id) AS intersect_count,
                        array_agg(p.parcel_id) AS intersecting_parcel_ids,
                        array_agg(p.acl_id) AS intersecting_acl_ids
                    FROM "WO7"."tobisResultFiltered" t
                    JOIN "WO7"."original_parcels_with_ids" p
                    ON ST_Intersects(t.geom, p.geom)
                    GROUP BY t.geom
                )
                SELECT 
                    t.*, 
                    pi.intersect_count, 
                    pi.intersecting_parcel_ids,
                    pi.intersecting_acl_ids
                FROM 
                    "WO7"."tobisResultFiltered" t
                JOIN 
                    point_intersections pi
                ON 
                    t.geom = pi.geom;
               """
        )
        
    def getTobisData(self):
        return(
            f"""
                select * from "WO7"."Tobis"
            """
        )
        
    def deleteTobisPoint(self):
        return(
            f"""
                DELETE FROM "WO7"."Tobis"
                WHERE intersect_count != 2
            """
        )
    
    def deleteUnnecessaryLines(self):
        return(
            f"""
                delete from "WO7"."parcel_test_streets" 
                where highway not in('residential', 'tertiary', 'trunk', 'primary', 'unclassified', 'secondary', 'path', 'living_street')
            """
        )
    
    def generateCentroid(self):
        return(
            f"""
                drop table if exists  "WO7".parcels_with_centroids;
                CREATE TABLE "WO7".parcels_with_centroids AS
                SELECT
                    id
                    geom,
                    ST_Centroid(geom) AS centroid
                FROM
                    "WO7".parcels_test_copy_2
            """
        )
        
    def drawLine(self):
        return(
            f"""
                drop table if exists "WO7".shorest_lines;
                create table "WO7".shorest_lines as(
                WITH nearest_streets AS (
                SELECT
                    p.geom AS parcel_id,
                    p.centroid AS parcel_centroid,
                    s.geom AS street_geom,
                    ST_ClosestPoint(s.geom, p.centroid) AS closest_point_on_street,
                    ST_Distance(p.centroid, s.geom) AS distance
                FROM
                    "WO7".parcels_with_centroids p,
                    "WO7".parcel_test_streets s
                ORDER BY
                    p.geom,
                    p.centroid <-> s.geom
            ),
            ranked_streets AS (
                SELECT
                    ns.*,
                    ROW_NUMBER() OVER (PARTITION BY parcel_id ORDER BY distance) AS rank
                FROM
                    nearest_streets ns
            )
            SELECT
                parcel_id,
                parcel_centroid,
                street_geom,
                closest_point_on_street,
                ST_MakeLine(parcel_centroid, closest_point_on_street) AS shortest_line
            FROM
                ranked_streets
            WHERE
                rank = 1
                )
            """
        )
    
    def generateTobis1(self):
        return(
            f"""
                DROP TABLE IF EXISTS "WO7".tobis1;
                CREATE TABLE "WO7".tobis1 AS (
                    SELECT
                        sl.parcel_id,
                        (ST_Dump(ST_Intersection(sl.shortest_line, p.geom))).geom AS intersection_geom
                    FROM
                        "WO7".shorest_lines sl
                    JOIN
                        "WO7".parcels_test_copy_2 p ON sl.parcel_id = p.id
                    WHERE
                        ST_Intersects(sl.shortest_line, p.geom)
                );
               UPDATE "WO7".tobis1
                SET intersection_geom = (
                    SELECT ST_ClosestPoint(ST_Boundary(p2.geom), intersection_geom)
                    FROM "WO7".parcels_test_copy_2 p2
                    WHERE p2.id = tobis1.parcel_id
                )
                WHERE ST_GeometryType(intersection_geom) != 'ST_Point'
                OR NOT ST_Within(intersection_geom, ST_Boundary((
                        SELECT geom FROM "WO7".parcels_test_copy_2 p3 WHERE p3.id = tobis1.parcel_id
                )));

            """
        )
    
    def deleteDuplicates(self):
        return(
            f"""
            WITH duplicates AS (
                SELECT
                    ctid,
                    ROW_NUMBER() OVER (PARTITION BY geom ORDER BY geom) AS rn
                FROM
                    "WO7"."Tobis"
            )
            DELETE FROM "WO7"."Tobis"
            WHERE ctid IN (
                SELECT ctid
                FROM duplicates
                WHERE rn > 1
            )
            """
        )
        
    def getTobis(self):
        return(
             f"""
                select *from "WO7"."Tobis"
             """   
        )
        
        
    @classmethod
    def format_query(cls, query, schema=None, table=None):
        if schema:
            fquery = query.format(schema=schema)
        if table:
            fquery = query.format(table=table)
        return query

    @property
    def GetTooLpath(self):
        path='/opt/workspace/v1fiber/output'
        directory=os.path.dirname(path)
        if not os.path.exists(directory):
            os.makedirs(directory)
        return path