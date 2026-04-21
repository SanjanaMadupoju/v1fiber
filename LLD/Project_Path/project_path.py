from com.accolite.v1fiber.utils.db_util import db_util
from shapely.geometry import Point, LineString, MultiLineString
from shapely import wkt
from shapely.ops import split
import pandas as pd
from rtree import index
from collections import deque

class project_path:
    
    def __init__(self):
        self.db = db_util()
    
    def run(self):
        self.db.execute_dcl(f"""drop table if exists "WO7".split_lines""",is_commit=True)
        self.db.execute_dcl(f"""
                             CREATE TABLE "WO7".split_lines (
                                geom GEOMETRY
                            )
                             """,is_commit=True)
        lines = self.db.execute_query(f'select id, ST_AsText(geom) as geom, geom as wkt_geom from "WO7".example_split')
        # print(lines)
        visited_ids = []
        for line in lines:
            if line['id'] not in visited_ids:
                geom = wkt.loads(line['geom'])
                spatial_index = index.Index()
                queue = deque()
                queue.append(line)
                visited_lines = set()
                visited_lines.add(line['id'])
            
                for idx, line in enumerate(lines):
                    geom = wkt.loads(line['geom'])
                    spatial_index.insert(idx, geom.bounds)
            
                i=0
                while queue:
                    current_feature = queue.popleft()
                    if current_feature['id'] not in visited_ids:
                        # self.db.execute_dcl(f'INSERT INTO "WO7".split_lines (line_id, geom) values ({current_feature['id']},ST_GeomFromText(\'{current_feature['geom']}\'))',is_commit=True)
                        current_geometry = wkt.loads(current_feature['geom'])
                        visited_ids.append(current_feature['id'])
                        intersecting_lines = set()
                        
                        for idx in spatial_index.intersection(current_geometry.bounds):
                            new_line_id = lines[idx]
                            if new_line_id['id'] not in visited_ids:
                                new_line = wkt.loads(new_line_id['geom'])
                                if current_geometry.intersects(new_line):
                                    intersecting_lines.add(new_line_id['id'])
                                    visited_lines.add(new_line_id['id'])
                                    queue.append(new_line_id)
                                    
                if len(visited_lines)>1:
                    print("its empty")
                    ids_str = ','.join(map(str, visited_lines))
                    self.db.execute_dcl(f"""insert into "WO7".split_lines
                                        select ST_Union(geom) as geom
                                        FROM "WO7".example_split
                                        WHERE id IN ({ids_str})""",is_commit=True) 
                