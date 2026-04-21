class Queries:
    def __init__(self, schema, table, dbu):
        self.schema = schema
        self.table = table
        self.dbu = dbu
        
    def drop_parcels_copy(self):
        return(
            f"DROP TABLE IF EXISTS \"{self.schema}\".\"parcels_test_copy\" CASCADE"
        )
        
    def create_parcels_copy(self):
        return(
            f"CREATE TABLE \"{self.schema}\".\"parcels_test_copy\" AS "
            f"SELECT * FROM \"{self.schema}\".\"{self.table}\""
        )
        
    def fix_parcel_geometries(self):
        return(
            f"""update \"{self.schema}\".parcels_test_copy set geom = ST_MakeValid(geom); """
        )
        
    def parcels_dissolve(self):
        return (
            f"""DROP TABLE IF EXISTS "{self.schema}".parcel_test_dissolved;
                create table "{self.schema}".parcel_test_dissolved as
                select ST_Union(geom) as geom,
                ROW_NUMBER() OVER () AS dissolved_id
                from "{self.schema}".parcels_test_copy"""
        )
    
    def fix_street_geometries(self):
        return(
            f"""update "{self.schema}".parcel_test_streets set geom = ST_MakeValid(geom);
                delete from "WO7".parcel_test_streets
                where highway like '%service%'"""
        )
    
    def parcels_dissolve_buffer(self):
        return (
            f"""Drop table IF EXISTS "{self.schema}".parcel_test_buffered CASCADE;
                create table "{self.schema}".parcel_test_buffered as
                select ST_OffsetCurve(ST_Boundary((ST_DUMP(geom)).geom), 10) as geom, ROW_NUMBER() OVER(order by (ST_DUMP(geom)).geom) as buffer_id
                from "{self.schema}".parcel_test_dissolved"""
        )
        
    def parcels_streets_dissolve(self):
        return(
            f"""Drop table IF EXISTS "{self.schema}".parcel_test_streets_dissolved CASCADE;
                create table "{self.schema}".parcel_test_streets_dissolved as
                select (ST_Dump(ST_Union(geom))).geom as geom
                from "{self.schema}".parcel_test_streets"""
        )
        
    def parcel_street_intersections(self):
        return(
            f"""
            DROP TABLE IF EXISTS "{self.schema}".intersections;
            CREATE TABLE "{self.schema}".intersections AS(
            with dumped as(
                SELECT (ST_Dump(geom)).geom AS geom
                FROM "WO7".parcel_test_streets_dissolved
            ),
            inter as(
            SELECT DISTINCT ON (geom) geom
            FROM (
                SELECT 
                    ST_Intersection(a.geom, b.geom) AS geom
                FROM 
                    dumped a,
                    dumped b
                WHERE 
                    ST_Intersects(a.geom, b.geom) AND NOT ST_Equals(a.geom, b.geom)
            ) AS subquery
            WHERE ST_GeometryType(geom) = 'ST_Point')
            
            SELECT i.geom,
            COUNT(ls.geom) AS line_count
            FROM 
                inter i
            JOIN 
                dumped ls
            ON 
                ST_Intersects(i.geom, ls.geom)
            WHERE 
                ST_GeometryType(i.geom) = 'ST_Point'
            GROUP BY 
                i.geom);
            """
        )
        
    def parcel_simplified_vertices(self):
        return(
            f"""
                DROP TABLE IF EXISTS "{self.schema}".parcel_vertices;
                CREATE TABLE "{self.schema}".parcel_vertices AS
                with ds as(
                    select ST_Simplify(geom, 20) as geom
                    from "{self.schema}"."parcel_test_buffered"
                )
                SELECT
                (ST_DumpPoints(dt.geom)).geom AS geom,
                ROW_NUMBER() OVER () AS id
                FROM
                "{self.schema}"."parcel_test_buffered" as dt;
                """
        )
    
    def buffered_vertices(self):
        return (
            f"""
            DROP TABLE IF EXISTS "WO7"."buffered_points";
                CREATE TABLE "WO7"."buffered_points" AS (
                        SELECT ST_Buffer(geom, 7) AS geom
                        FROM "{self.schema}".parcel_vertices
                    )"""
        )
        
    def parcel_vertices_centroid(self):
        return( f"""
                update "{self.schema}".buffered_points set geom = ST_MakeValid(geom);
                DROP TABLE IF EXISTS "WO7"."centroids";
                CREATE TABLE "WO7"."centroids" AS (
                SELECT ST_Union(geom) AS geom FROM "{self.schema}".buffered_points
                );
                DROP TABLE IF EXISTS "{self.schema}"."centroids_p";
                CREATE TABLE "{self.schema}"."centroids_p" AS (
                SELECT  ST_Centroid((ST_Dump(unioned.geom)).geom) AS geom,
                ROW_NUMBER() OVER () AS id
                FROM "{self.schema}".centroids as unioned
                );
                """)
    
    def replace_centroids(self):
        return(
            f"""
            DROP TABLE IF EXISTS "WO7"."centroids1";
            CREATE TABLE "WO7"."centroids1" AS (
                WITH ranked_points AS (
                    SELECT
                        c.geom AS centroid_geom,
                        p.geom AS parcel_geom,
                        ROW_NUMBER() OVER (
                            PARTITION BY c.geom
                            ORDER BY ST_Distance(c.geom, p.geom)
                        ) AS rank
                    FROM "WO7".centroids_p AS c
                    CROSS JOIN "WO7".parcel_vertices AS p
                    where ST_Distance(c.geom, p.geom)<=50
                )
                SELECT
                    parcel_geom as geom
                FROM ranked_points
                WHERE rank = 1
            );
            ALTER TABLE "WO7".centroids1
            ADD COLUMN buffered_parcel_id INTEGER;
            UPDATE "WO7".centroids1 np
            SET buffered_parcel_id = bp.buffer_id
            FROM "WO7".parcel_test_buffered bp
            WHERE ST_Intersects(np.geom, bp.geom);
            """
        )
        
    def join_nearest_points(self):
        return(
            f"""DROP TABLE IF EXISTS "{self.schema}"."nearest_centroid_lines";
                CREATE TABLE "{self.schema}"."nearest_centroid_lines" AS (
                WITH ranked_vertices AS (
                    SELECT
                        a.geom AS geom_a,
                        b.geom AS geom_b,
                        ST_ShortestLine(a.geom, b.geom) AS shortest_line,
                        ROW_NUMBER() OVER (PARTITION BY a.geom ORDER BY ST_Distance(a.geom, b.geom)) AS rank_vertex
                    FROM "WO7"."nearest_points" a
                    JOIN "WO7"."nearest_points" b on ST_Intersects(a.geom,b.geom)=FALSE
                    where ST_Distance(a.geom, b.geom)<=120
                )
                SELECT distinct shortest_line
                FROM ranked_vertices
                WHERE rank_vertex <= 2
                );
                """
                )
    
    def get_nearest_points(self):
        return (
            f"""DROP TABLE "WO7"."nearest_points";
            CREATE TABLE "WO7"."nearest_points" AS (
            with inter as(
                select geom from "WO7"."intersections"
                where line_count>=4
            ),
            nearest_centroids AS (
            SELECT
                i.geom AS intersection_geom,
                c.geom AS geom,
                c.buffered_parcel_id,
                ROW_NUMBER() OVER (
                    PARTITION BY i.geom, c.buffered_parcel_id
                    ORDER BY ST_Distance(i.geom, c.geom)
                ) AS rank_per_parcel
            FROM
                inter i,
                "WO7"."centroids1" c
            ),
            firstCentroid as(
                select geom,
                buffered_parcel_id,
                ROW_NUMBER() OVER (PARTITION BY intersection_geom ORDER BY ST_Distance(intersection_geom, geom)) AS rank
                FROM
                nearest_centroids
            WHERE
                rank_per_parcel = 1
            )
            SELECT
                geom,
                buffered_parcel_id
            FROM
                firstCentroid
            WHERE
                rank <= 4
        );"""
        )
    
    def get_short_lines(self):
        return(
            f"""
                WITH ranked_vertices AS (
                    SELECT
                        a.geom AS geom_a,
                        b.geom AS geom_b,
                        ST_ShortestLine(a.geom, b.geom) AS shortest_line,
                        ROW_NUMBER() OVER (PARTITION BY a.geom ORDER BY ST_Distance(a.geom, b.geom)) AS rank_vertex
                    FROM "WO7"."nearest_centroid_lines" a
                    JOIN "WO7"."nearest_centroid_lines" b on ST_Intersects(a.geom,b.geom)=FALSE
                    where ST_Distance(a.geom, b.geom)<=150
                )
                SELECT distinct shortest_line, geom_a, geom_b
                FROM ranked_vertices
                WHERE rank_vertex <= 2;
                """
                )
    
    def delete_diagnols(self):
        return (f"""
                DROP TABLE if Exists "WO7"."inner_centroids";
                CREATE TABLE "WO7"."inner_centroids" AS(
                with buffered_nearest_vertices as(
                    select st_buffer(geom,50) as geom
                    from "WO7"."nearest_points"),
                unioned_vertices as(
                    select st_union(geom) as geom
                    from buffered_nearest_vertices),
                centroids_vertices as(
                    select ST_Centroid((ST_Dump(geom)).geom) AS geom
                    from unioned_vertices)
                select geom from centroids_vertices);
                
                with delete_lines as(
                    SELECT
                        c.geom AS centroid_geom,
                        p.shortest_line AS geom,
                        ROW_NUMBER() OVER (
                            PARTITION BY c.geom
                            ORDER BY ST_Distance(c.geom, p.shortest_line)
                        ) AS rank
                    FROM "WO7"."inner_centroids" AS c
                    cross JOIN "WO7".nearest_centroid_lines AS p
                    where ST_Distance(c.geom, p.shortest_line)<=10)
                    
                    delete from "WO7".nearest_centroid_lines
                    where shortest_line in (select geom from delete_lines);
                    """)
    
    def get_nearest_points3(self):
        return (
            f"""DROP TABLE if exists "WO7"."nearest_points3";
            CREATE TABLE "WO7"."nearest_points3" AS (
            with inter as(
                select geom from "WO7"."intersections"
                where line_count=3
            ),
            nearest_centroids AS (
            SELECT
                i.geom AS intersection_geom,
                c.geom AS geom,
                ROW_NUMBER() OVER (PARTITION BY i.geom ORDER BY ST_Distance(i.geom, c.geom)) AS rank
            FROM
                inter i,
                "WO7"."centroids1" c
            where ST_Distance(i.geom, c.geom)<=100
            )
            SELECT
                geom
            FROM
                nearest_centroids
            WHERE
                rank <= 3
        );"""
        )
    
    def add_buffer_id(self):
        return (f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 
                        FROM information_schema.columns 
                        WHERE table_schema = 'WO7' 
                        AND table_name = 'nearest_points' 
                        AND column_name = 'buffered_parcel_id'
                    ) THEN
                        ALTER TABLE "WO7".nearest_points
                        ADD COLUMN buffered_parcel_id INTEGER;
                    END IF;
                END $$;

                UPDATE "WO7".nearest_points np
                SET buffered_parcel_id = bp.buffer_id
                FROM "WO7".parcel_test_buffered bp
                WHERE ST_Intersects(np.geom, bp.geom);""")
    
    def add_buffer_id3(self):
        return (f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 
                        FROM information_schema.columns 
                        WHERE table_schema = 'WO7' 
                        AND table_name = 'nearest_points3' 
                        AND column_name = 'buffered_parcel_id'
                    ) THEN
                        ALTER TABLE "WO7".nearest_points3
                        ADD COLUMN buffered_parcel_id INTEGER;
                    END IF;
                END $$;

                UPDATE "WO7".nearest_points3 np
                SET buffered_parcel_id = bp.buffer_id
                FROM "WO7".parcel_test_buffered bp
                WHERE ST_Intersects(np.geom, bp.geom);""")