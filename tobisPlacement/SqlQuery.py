import os


class SqlQuery:
    def __init__(self, schema, table, valid_addr, streets, dbu):
        self.schema = schema
        self.table = table
        self.valid_addr = valid_addr
        self.streets = streets
        self.dbu = dbu
    
    # creates copy of parcels_test
    def createParcelsTestCopy(self):
        return(
            f"""DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy_ori\" CASCADE;
            CREATE TABLE \"{self.schema}\".\"parcels_test_copy_ori\" AS 
            SELECT * FROM {self.table}"""
        )
        
    # creates copy of parcels_test_valid having numpoints = 1
    def createParcelsTestCopyRem(self):
        return(
            f"""DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy\" CASCADE;
            CREATE TABLE \"{self.schema}\".\"parcels_test_copy\" AS 
            SELECT * FROM {self.valid_addr} where numpoints = 1"""
        )
        
    def fixGeometries(self):
        return(
            f"""update \"{self.schema}\".parcels_test_copy_ori set geom = ST_MakeValid(geom) """
        )
      
    # dissolves parcel_test  
    def disolveParcels(self):
        return( 
            f"""
            DROP TABLE IF EXISTS \"{self.schema}\".\"parcel_test_dissolved\" CASCADE;
            CREATE TABLE "{self.schema}".parcel_test_dissolved AS
            SELECT
                geom,
                ROW_NUMBER() OVER (ORDER BY geom) AS polygonid
            FROM
                (
                    SELECT 
                        (ST_Dump(ST_Union(geom))).geom AS geom
                    FROM 
                        "{self.schema}".parcels_test_copy_ori
                ) AS dissolved
            """
        )
        
    # creates points
    def dumppoints(self):
        return(
            f"""
                DROP TABLE IF EXISTS "{self.schema}"."tobisResult";
                create table "{self.schema}"."tobisResult" as(
                    select polygonid,
                        (St_dumppoints((St_dump(geom)).geom)).geom as geom
                    from "{self.schema}".parcel_test_dissolved
                )
            """
        )
        
    # deletes points 
    def deletePoints(self, distance):
        return(
            f"""
            DROP TABLE IF EXISTS "{self.schema}"."tobisResultFiltered";
            CREATE TABLE "{self.schema}"."tobisResultFiltered" AS (
                SELECT tr.polygonid, tr.geom
                FROM "{self.schema}"."tobisResult" tr
                JOIN  {self.streets} ns ON ST_DWithin(tr.geom, ns.geom, {distance})
            );
            alter table "{self.schema}"."tobisResultFiltered"
                add column buffer geometry;
            update "{self.schema}"."tobisResultFiltered"
                set buffer = st_buffer(geom,0.01)
            """
        )
        
    # adds polygonid and  parcelid to parcels_test_valid having numpoints = 1
    def generateParcelid(self):
        return(
            f"""
            ALTER TABLE "{self.schema}"."parcels_test_copy" ADD COLUMN polygonid INTEGER;
            ALTER TABLE "{self.schema}"."parcels_test_copy" ADD COLUMN parcel_id INTEGER;
            WITH updated_parcels AS (
                SELECT
                    o.geom,
                    d.polygonid,
                    ROW_NUMBER() OVER (PARTITION BY d.polygonid ORDER BY o.geom) AS parcel_id
                FROM
                    "{self.schema}"."parcels_test_copy" o
                JOIN
                    "{self.schema}"."parcel_test_dissolved" d
                ON
                    ST_Intersects(o.geom, d.geom)
            )
            UPDATE "{self.schema}"."parcels_test_copy" o
            SET polygonid = up.polygonid,
                parcel_id = up.parcel_id
            FROM updated_parcels up
            WHERE o.geom = up.geom;
        """
        )
        
    # creates tobis2 , adds the intersecting count,parcels,polygonid
    def generateTobis(self, table):
        return(
            f"""
                drop table if exists "{self.schema}"."Tobis2";
                CREATE TABLE "{self.schema}"."Tobis2" AS
                WITH point_intersections AS (
                    SELECT
                        t.geom,
                        COUNT(DISTINCT p.id) AS intersect_count,
                        array_agg(p.parcel_id) AS intersecting_parcel_ids,
                        array_agg(p.id) AS intersecting_acl_ids
                    FROM "{self.schema}"."tobisResultFiltered" t
                    JOIN  {table} p
                    ON ST_Intersects(t.buffer, p.geom)
                    GROUP BY t.geom
                )
                SELECT 
                    t.polygonid, t.geom,
                    pi.intersect_count, 
                    pi.intersecting_parcel_ids,
                    pi.intersecting_acl_ids
                FROM 
                    "{self.schema}"."tobisResultFiltered" t
                JOIN 
                    point_intersections pi
                ON 
                    t.geom = pi.geom;
                DELETE FROM "{self.schema}"."Tobis2"
                WHERE intersect_count != 2
               """
        )
        
    def createTobis(self):
        return(
            f"""
            DROP TABLE IF EXISTS "{self.schema}"."Tobis";
            create table "{self.schema}"."Tobis" (geom geometry)
            """
        )
        
    def createParcelTestFor2(self):
        return(
            f"""insert into "{self.schema}"."parcels_test_copy_2"
                select * from {self.valid_addr} where numpoints = 2;
            """
        )
        
    def deleteDuplicates(self, table):
        return(
            f"""
            WITH duplicates AS (
                SELECT
                    ctid,
                    ROW_NUMBER() OVER (PARTITION BY geom ORDER BY geom) AS rn
                FROM
                    {table}
            )
            DELETE FROM {table}
            WHERE ctid IN (
                SELECT ctid
                FROM duplicates
                WHERE rn > 1
            )
            """
        )
        
    def deleteUnnecessaryLines(self):
        return(
            f"""
                delete from {self.streets} 
                where highway not in('residential', 'tertiary', 'trunk', 'primary', 'unclassified', 'secondary', 'path', 'living_street')
            """
        )
        
    def getTobisData(self):
        return(
             f"""
                select * from "{self.schema}"."Tobis2"
             """   
        )
        
    def getAcL_IDs(self, table):
        return(
            f"""
                select id from {table}
            """
        )
        
    def deleteTobis(self,val):
        val_str = "', '".join(map(str, val))
        return (
            f"""
                DELETE FROM "{self.schema}"."Tobis2"
                WHERE geom IN ('{val_str}')
            """
        )
        
    def getColumns(self):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'WO7' AND table_name = 'parcels_test_copy'
            """
        )
        
    def insert_into_tobis(self):
        return(
            f"""
            insert into "{self.schema}"."Tobis" (geom)
            select geom from "{self.schema}"."Tobis2"
            """
        )
        
    def insert_into_step2(self, arr, column_names, table, table1):
        acl_ids_str = ', '.join(map(str, arr))
        filtered_column_names = [col['column_name'] for col in column_names if col['column_name'] not in ['polygonid']]
        column_list = ', '.join(filtered_column_names)
        prefixed_column_list = ', '.join([f's.{col}' for col in filtered_column_names])
        return (
            f"""
            drop table if exists {table1};
            create table {table1} as
            WITH acl_ids AS (
                SELECT unnest(ARRAY[{acl_ids_str}]) AS acl_id
            )
            SELECT {prefixed_column_list}
            FROM {table} s
            JOIN acl_ids a ON s.id = a.acl_id
            where s.numpoints=1;"""
        )
    
    def deleteColumn(self):
        return(
            f"""
            alter table "{self.schema}"."Tobis"
            drop column polygonid, 
            drop column intersect_count,
            drop column intersecting_parcel_ids,
            drop column intersecting_acl_ids
            """
        )
    
    def generateCentroid(self, table):
        return(
            f"""
                drop table if exists  "{self.schema}".parcels_with_centroids;
                CREATE TABLE "{self.schema}".parcels_with_centroids AS
                SELECT
                    id,
                    ST_Centroid(geom) AS geom
                FROM
                    {table}
            """
        )
        
    def drawLine(self, table):
        return(
            f"""
                drop table if exists "{self.schema}".shortest_lines;
                CREATE TABLE "{self.schema}".shortest_lines as(
                        WITH ranked_vertices AS (
                        SELECT
                            a.geom AS geom_a,
                            b.geom AS geom_b,
							a.id as parcel_id,
                            ST_ShortestLine(a.geom, b.geom) AS shortest_line,
                            ROW_NUMBER() OVER (PARTITION BY a.geom ORDER BY ST_Distance(a.geom, b.geom)) AS rank_vertex
                        FROM
                            "{self.schema}".parcels_with_centroids a
                        JOIN
                            {table} b
                        ON
                            ST_Intersects(a.geom, b.geom) = FALSE
                            AND ST_Distance(a.geom,b.geom) <= 200
                    )select 
						parcel_id,shortest_line as geom
                    FROM ranked_vertices
                    where rank_vertex=1
                    );
            """
        )
    
    def generateTobis1(self, table):
        return(
            f"""
                DROP TABLE IF EXISTS "{self.schema}".tobis1;
                CREATE TABLE "{self.schema}".tobis1 AS (
                    SELECT
                        sl.parcel_id as parcel_id,
                        (ST_Dump(ST_Intersection(sl.geom, p.geom))).geom AS intersection_geom
                    FROM
                        "{self.schema}".shortest_lines sl
                    JOIN
                        {table} p ON sl.parcel_id = p.id
                    WHERE
                        ST_Intersects(sl.geom, p.geom)
                );
                 WITH duplicates AS (
                SELECT
                    ctid,
                    ROW_NUMBER() OVER (PARTITION BY parcel_id ORDER BY parcel_id) AS rn
                FROM
                    "{self.schema}".tobis1
            )
            DELETE FROM "{self.schema}".tobis1
            WHERE ctid IN (
                SELECT ctid
                FROM duplicates
                WHERE rn > 1
            );
                UPDATE "{self.schema}".tobis1
                SET intersection_geom = (
                    SELECT ST_ClosestPoint(ST_Boundary(p2.geom), intersection_geom)
                    FROM {table} p2
                    WHERE p2.id = tobis1.parcel_id
                )
            WHERE ST_GeometryType(intersection_geom) != 'ST_Point'
            OR NOT ST_Within(intersection_geom, ST_Boundary((
                    SELECT geom FROM {table} p3 WHERE p3.id = tobis1.parcel_id
            )));

            """
        )
    
    def insert_into_tobis1(self, table):
        return(
            f"""
            insert into "{self.schema}"."Tobis" 
            select intersection_geom from {table}
            """
        )
        
    def createParcelTestFor3(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy_3\" CASCADE;"
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy_3\" AS "
            f"SELECT * FROM {self.valid_addr} where numpoints >2 and numpoints <5"
        )
    
    def drawBuffer(self):
        return(
            f"""
                DROP TABLE IF EXISTS "{self.schema}"."points_with_buffers";
                CREATE TABLE "{self.schema}"."points_with_buffers" AS
                SELECT
                    parcel_id, 
                    ST_Buffer(intersection_geom, 10) AS buffer_geom 
                FROM
                    "{self.schema}".tobis1;
            """
        )
    
    def copyForStep2(self, table, table1):
        return(
            f"""
            drop table if exists {table1};
            create table {table1} as
            select * from {table}
            """
        )
        
    def placeTobisFor3(self):
        return (
            f"""
            -- Step 1: Create the buffer-parcel intersections table
            DROP TABLE IF EXISTS "{self.schema}"."buffer_parcel_intersections";
            CREATE TABLE "{self.schema}"."buffer_parcel_intersections" AS
            SELECT
                pw.parcel_id AS parcel_id,
                ST_Boundary(pa.geom) AS parcel_boundary,
                ST_Boundary(pw.buffer_geom) AS buffer_boundary
            FROM
                "{self.schema}"."points_with_buffers" pw
            JOIN
                "{self.schema}"."parcels_test_copy_3" pa ON ST_Intersects(pw.buffer_geom, pa.geom);

            -- Step 2: Extract individual points that lie on the boundary of the parcel and intersect the buffer boundary
            DROP TABLE IF EXISTS "{self.schema}"."boundary_intersection_points";
            CREATE TABLE "{self.schema}"."boundary_intersection_points" AS
            SELECT
                parcel_id,
                (ST_DumpPoints(ST_Intersection(parcel_boundary, buffer_boundary))).geom AS intersection_geom
            FROM
                "{self.schema}"."buffer_parcel_intersections";

            -- Step 3: Ensure all geometries are points by using ST_PointOnSurface
            UPDATE "{self.schema}"."boundary_intersection_points"
            SET intersection_geom = ST_PointOnSurface(intersection_geom)
            WHERE ST_GeometryType(intersection_geom) != 'ST_Point';
            """
        )
        
    def drop_tables(self, table):
        return(
            f"""DROP TABLE IF EXISTS {table}"""
        )
