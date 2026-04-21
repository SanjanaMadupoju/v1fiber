class SQLQuery:
    def __init__(self, schema, table, table1, dbu):
        self.schema = schema
        self.table = table
        self.table1=table1
        self.dbu = dbu
        
    def get_insert_query(self, aid, fid):
        ins_qry = f"""INSERT INTO \"WO7\".\"FDHClusterPoints\" SELECT *, {fid} AS fid
        FROM "WO7"."glendale1"
        WHERE id = {aid};"""
        return ins_qry
    
    def DeleteStreets(self):
        return(
            f""" delete from "WO7".fdhstreetline
                where highway not in('residential', 'tertiary', 'trunk', 'primary', 'unclassified', 'secondary', 'path', 'living_street')
            """
        )
        
    def AddLineid(self):
        return(
            f"""
                            DROP TABLE IF EXISTS \"WO7\".\"DumbHexatronicStreets\";
            create table \"WO7\".\"DumbHexatronicStreets\" as
            SELECT
                geom as linegeom,
                name,
                ROW_NUMBER() OVER (ORDER BY geom) AS lineid
            FROM
               (
                select *
                from \"WO7\".split_streetlines
                ) as dissolved
                            """
        )
        
    def CreateTable(self):
        return(
            f"""
            DROP TABLE IF EXISTS "WO7"."result23";
                CREATE TABLE "WO7"."result23" (
                    lineid INTEGER,
                    point_count INTEGER,
                    acl_ids TEXT, -- Storing ACL_IDs as a comma-separated string
                    linegeom geometry
                );
            """
        )
        
    def PointsToLine(self, street_name, aclids):
        aclids = ', '.join(map(str, aclids))
        return(
            f"""
            WITH aclid_list AS (
                SELECT unnest(ARRAY[{aclids}]) AS "ACL_ID"
            ),
            normalized_streets AS (
                SELECT 
                    *
                FROM 
                    "WO7"."DumbHexatronicStreets"
                where Lower(name) = lower('{street_name}')
            ),
            normalized_addresses AS(
                select g.* from "WO7".glendale1 g inner join aclid_list acl ON g.id = acl."ACL_ID"
            ),
            matched_streets AS (
                SELECT 
                    a.id AS "ACL_ID",
                    s.lineid,
                    s.linegeom,
                    ST_Distance(ST_Transform(a.geom, 3857), ST_Transform(s.linegeom, 3857)) AS distance
                FROM 
                    normalized_addresses a
                CROSS JOIN 
                    normalized_streets s
            ),
            nearest_points_ranked AS (
                SELECT
                    np."ACL_ID",
                    np.lineid,
                    np.linegeom,
                    np.distance,
                    ROW_NUMBER() OVER (PARTITION BY np."ACL_ID" ORDER BY np.distance) AS rnk
                FROM
                    matched_streets np
            ),
            nearest_point_counts AS(
                SELECT
                    lineid,
                    COUNT("ACL_ID") AS point_count,
                    array_to_string(array_agg("ACL_ID"), ',') AS acl_ids, -- Aggregate ACL_IDs into a comma-separated string
                    linegeom
                FROM
                    nearest_points_ranked
                WHERE
                    rnk = 1 -- Keep only the nearest point for each ACL_ID
                GROUP BY
                    lineid, linegeom
            )
                
            INSERT INTO "WO7"."result23" (lineid, point_count, acl_ids, linegeom)
            SELECT
                lineid,
                point_count,
                acl_ids,
                linegeom
            FROM
                nearest_point_counts;

            DROP TABLE IF EXISTS nearest_point_counts;
            """
        )
        
    def ExtraLines(self):
        return(
            f"""
            INSERT INTO "WO7"."result23" (lineid, point_count, acl_ids, linegeom)
            SELECT
                s.lineid,
                0 AS point_count,          
                NULL AS acl_ids,           
                s.linegeom
            FROM
                "WO7"."DumbHexatronicStreets" s
            WHERE
                s.lineid NOT IN (SELECT lineid FROM "WO7"."result23");
            """
        )
        
    def result(self):
        return(
            f"""drop table if exists \"{self.schema}\".\"FDHClusterPoints\";
            CREATE TABLE \"{self.schema}\".\"FDHClusterPoints\" AS
            SELECT *, NULL::integer AS fid
            FROM "WO7"."glendale1"
            WHERE 1=0; """
        )
    