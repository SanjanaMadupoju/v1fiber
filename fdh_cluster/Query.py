class Query:
    def __init__(self, schema, table, table1, dbu):
        self.schema = schema
        self.table = table
        self.table1=table1
        self.dbu = dbu
        
    def prepare_input_data(self):
        return( f"""
            SELECT 
                id, 
                geom
            FROM 
                "WO7".glendale1
            where geom is not Null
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
            f"CREATE TABLE \"{self.schema}\".\"result12\" ("
            f"ACL_ID numeric NOT NULL, "
            f"geom geometry, "
            f"steer_name character varying(150),"
            f"final_cluster_id numeric)"
        )
    
    def MultiToSingle(self):
        return(
            f"""
            DROP TABLE IF EXISTS \"{self.schema}\".\"DumbHexatronicStreets\";
            create table \"{self.schema}\".\"DumbHexatronicStreets\" as
            SELECT
                linegeom,
                ROW_NUMBER() OVER (ORDER BY linegeom) AS lineid
            FROM
               (
                select (ST_DUMP(ST_Union(geom))).geom as linegeom
                from \"{self.schema}\".\"{self.table1}\"
                ) as dissolved
            """
        )
    
    def getPoints(self):
        return(
            f"""
                -- Step 1: Drop and create the result table
                DROP TABLE IF EXISTS "WO7"."result23";
                CREATE TABLE "WO7"."result23" (
                    lineid INTEGER,
                    point_count INTEGER,
                    acl_ids TEXT, -- Storing ACL_IDs as a comma-separated string
                    linegeom geometry
                );

                -- Step 2: Find the nearest points and count them for each line
                WITH nearest_points AS (
                    SELECT 
                        a.id as "ACL_ID",
                        s.lineid,
                        s.linegeom,
                        ST_Distance(ST_Transform(a.geom, 3857), ST_Transform(s.linegeom, 3857)) AS distance
                    FROM 
                        "WO7"."glendale1" a
                    CROSS JOIN 
                        "WO7"."DumbHexatronicStreets" s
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
                INTO TEMP nearest_point_counts
                FROM
                    nearest_points_ranked
                WHERE
                    rnk = 1
                GROUP BY
                    lineid,linegeom;

                -- Step 3: Insert into result table from temporary table
                INSERT INTO "WO7"."result23" (lineid, point_count, acl_ids,linegeom)
                SELECT
                    lineid,
                    point_count,
                    acl_ids,
                    linegeom
                FROM
                    nearest_point_counts;

                -- Clean up the temporary table
                DROP TABLE IF EXISTS nearest_point_counts;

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