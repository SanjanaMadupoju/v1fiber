from com.accolite.v1fiber.dbo.Constants import DB_TABLE_STREETS_QGIS_INPUT, DB_TABLE_STREETS, DB_TABLE_HOUSEHOLD, DB_TABLE_STREET_HOUSEHOLD_MAPPING
# DB_TABLE_STREETS = "streets

class SQLQuery:
    def __init__(self, schema):
        self.schema = schema

    def createStreetDumps(self):
        return(
            f"""
            DROP TABLE IF EXISTS \"{self.schema}\".\"{DB_TABLE_STREETS}\";
            create table \"{self.schema}\".\"{DB_TABLE_STREETS}\" as
            SELECT
                linegeom,
                ROW_NUMBER() OVER (ORDER BY linegeom) AS lineid
            FROM
               (
                select
                    (ST_DUMP(ST_Union(geom))).geom as linegeom
                from
                    \"{self.schema}\".\"{DB_TABLE_STREETS_QGIS_INPUT}\"
                ) as dissolved
            """
        )
    
    def getStreetHouseholdMappingRowCount(self):
        return(
            f"""
                SELECT count(*) FROM 
                \"{self.schema}\".\"{DB_TABLE_STREET_HOUSEHOLD_MAPPING}\"
            """
        )

    def recreateStreetHouseholdMappingTable(self):
        return(
            f"""
                -- Step 1: Drop and create the result table
                DROP TABLE IF EXISTS \"{self.schema}\".\"{DB_TABLE_STREET_HOUSEHOLD_MAPPING}\";
                CREATE TABLE \"{self.schema}\".\"{DB_TABLE_STREET_HOUSEHOLD_MAPPING}\" (
                    lineid INTEGER,
                    point_count INTEGER,
                    acl_ids TEXT, -- Storing ACL_IDs as a comma-separated string
                    linegeom geometry
                );

            """
        )
    
    def repopulateStreetHouseholdMapping(self):
        return(
            self.recreateStreetHouseholdMappingTable() + 
            f"""
                -- Step 2: Find the nearest points and count them for each line
                WITH nearest_points AS (
                    SELECT 
                        a."ACL_ID",
                        s.lineid,
                        s.linegeom,
                        ST_Distance(ST_Transform(a.geom, 3857), ST_Transform(s.linegeom, 3857)) AS distance
                    FROM 
                        \"{self.schema}\".\"{DB_TABLE_HOUSEHOLD}\" a
                    CROSS JOIN 
                        \"{self.schema}\".\"{DB_TABLE_STREETS}\" s
                ),
                nearest_points_ranked AS (
                    SELECT
                        np."ACL_ID",
                        np.lineid,
                        np.linegeom,
                        np.distance,
                        ROW_NUMBER() OVER (PARTITION BY np."ACL_ID" ORDER BY np.distance) AS rnk
                    FROM
                        nearest_points np
                )
                -- Filter to keep only the nearest point for each ACL_ID
                SELECT
                    lineid,
                    COUNT("ACL_ID") AS point_count,
                    linegeom,
                    array_to_string(array_agg("ACL_ID"), ',') AS acl_ids -- Aggregate ACL_IDs into a comma-separated string
                INTO TEMP temp_nearest_point_counts
                FROM
                    nearest_points_ranked
                WHERE
                    rnk = 1
                GROUP BY
                    lineid, linegeom;

                -- Step 3: Insert into result table from temporary table
                INSERT INTO \"{self.schema}\".\"{DB_TABLE_STREET_HOUSEHOLD_MAPPING}\" (lineid, point_count, acl_ids, linegeom)
                SELECT
                    lineid,
                    point_count,
                    acl_ids,
                    linegeom
                FROM
                    temp_nearest_point_counts;

                -- Clean up the temporary table
                DROP TABLE IF EXISTS temp_nearest_point_counts;

            """
        )
         
        
    def prepare_input_data(self):
        return( f"""
            SELECT * FROM "WO7"."DumbHexatronicStreets_Copy"
        """
        )
    def getPointData(self):
        return(
            f"""
                SELECT "ACL_ID", geom FROM "WO7"."Hexatronics_Addresses"
            """
        )
        
    def prepare_input_data1(self):
        return( f"""
            drop table if exists "WO7"."points";
            create table "WO7"."points" as(
            SELECT 
                "ACL_ID", 
                geom,
                street_nam
            FROM 
                "WO7"."Hexatronics_Addresses")
        """
        )
        
    def drr(self):
        return(
             f"drop table if exists \"{self.schema}\".\"result12\" CASCADE"
        )
    
    def result(self):
        return(
            f"drop table if exists \"{self.schema}\".\"FDHClusterPoints\" CASCADE;"
            f"CREATE TABLE \"{self.schema}\".\"FDHClusterPoints\" ("
            f"\"ACL_ID\" numeric NOT NULL, "
            f"geom geometry, "
            f"\"final_cluster_id\" numeric)"
        )
    
    def updateStreetTable(self):
        return(
            f"""
                drop table if exists "{self.schema}"."DumbHexatronicStreets_Copy";
                create table "{self.schema}"."DumbHexatronicStreets_Copy" as(
                    SELECT 
                        ds.*, 
                        COALESCE(dhm.point_count, 0) AS point_count,
                        COALESCE(dhm.acl_ids, NULL) AS acl_ids
                    FROM 
                        "{self.schema}"."DumbHexatronicStreets" ds
                    LEFT JOIN 
                        "{self.schema}"."{DB_TABLE_STREET_HOUSEHOLD_MAPPING}" dhm
                    ON 
                        ds.lineid = dhm.lineid
                )
            """
        )
    
    
    # def p1(self):
    #     return f"""
    #         DROP TABLE IF EXISTS "{self.schema}"."clustered_points";
    #         CREATE TABLE "{self.schema}"."clustered_points" AS
    #         SELECT
    #             "ACL_ID",
    #             geom,
    #             street_nam,
    #             COALESCE(cluster_id, row_number() OVER ()) AS cluster_id
    #         FROM (
    #             SELECT
    #                 "ACL_ID",
    #                 geom,
    #                 street_nam,
    #                 ST_ClusterKMeans(geom, 90) OVER (PARTITION BY street_nam) AS cluster_id
    #             FROM "{self.schema}"."points"
    #         ) AS clusters
    #         WHERE cluster_id IS NOT NULL
    #         ORDER BY cluster_id;
    #     """
    
    def p1(self):
        return """
        DROP TABLE IF EXISTS "WO7"."clustered_points";
        CREATE TABLE "WO7"."clustered_points" AS
        WITH numbered_points AS (
            SELECT
                "ACL_ID",
                geom,
                street_nam,
                (ROW_NUMBER() OVER (PARTITION BY street_nam ORDER BY "ACL_ID") - 1) / 90 AS cluster_id
            FROM "WO7"."points"
        )
        SELECT
            "ACL_ID",
            geom,
            street_nam,
            cluster_id
        FROM numbered_points
        ORDER BY cluster_id;
        """


    def p2(self):
        return(
            f"""
            SELECT COUNT(*) AS total_points
            FROM "WO7"."points";
            """
        )
    
#     def p2(self):
#         return(
#             f"""DROP TABLE IF EXISTS "WO7"."clustered_points";

#             CREATE TABLE "WO7"."clustered_points" AS
#             SELECT
#                 "ACL_ID",
#                 geom,
#                 street_nam,
#                 COALESCE(cluster_id, row_number() OVER ()) AS cluster_id
#             FROM (
#                 SELECT
#                     "ACL_ID",
#                     geom,
#                     street_nam,
#                     ST_ClusterDBSCAN(geom, eps := 258, minpoints := 90) OVER (PARTITION BY street_nam) AS cluster_id
#                 FROM "WO7"."points"
#             ) AS clusters
#             WHERE cluster_id IS NOT NULL
#             ORDER BY cluster_id"""

#         )
#     def p3(self):
#         return(
#             f"""
#             WITH k_distances AS (
#     SELECT
#         "ACL_ID",
#         ST_ClusterDBSCAN(geom, eps := 258, minpoints := 90) OVER (PARTITION BY street_nam) AS cluster_id,
#         ST_Distance(geom, ST_PointN(geom, 2)) AS distance -- Calculate distance to the second nearest point
#     FROM "WO7"."points"
# )
# SELECT
#     cluster_id,
#     COUNT(*) AS num_points
# FROM k_distances
# WHERE cluster_id IS NOT NULL
# GROUP BY cluster_id
# ORDER BY cluster_id
#             """
#         )
        
#     def p4(self):
#         return(
#             f"""
#             WITH distances AS (
#     SELECT
#         p1."ACL_ID" AS ACL_ID1,
#         p2."ACL_ID" AS ACL_ID2,
#         ST_Distance(p1.geom, p2.geom) AS distance
#     FROM "WO7"."points" p1
#     CROSS JOIN "WO7"."points" p2
#     WHERE p1."ACL_ID" < p2."ACL_ID"
# )
# SELECT AVG(distance) AS average_distance
# FROM distances;
#             """
#         )