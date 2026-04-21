import argparse
import logging
import math
import csv
import os
from pyautocad import Autocad
from pyproj import Transformer
import time
import pythoncom
from pyautocad import Autocad
import re

# ─── SETTINGS ────────────────────────────────────────────────────────────────────
TOLERANCE       = 40.0  # grouping and endpoint tolerance
EXTEND_DIST     = 10.0

BORE_KEYWORDS     = {"BORE", "RT", "HEX", "2-WAY", "PLACE"}
TOBY_KEYWORDS     = {"TOBY"}
DAP_KEYWORDS      = {"DAP"}
BORE_PIT_KEYWORDS = {"PIT"}

# Label layers per object type
LABEL_LAYERS = {
    'BORE':     'BORE_LABEL',
    'DAP':      'DAP_LABEL',
    'BORE_PIT': 'PIT_LABEL',
    'TOBY':     'TOBY_LABEL',
}

# Object and mapline layers
LAYERS = {
    'BORE':         "BORE",
    'MAPLINE_BORE': "MAPLINES_BORE",
    'MAPLINE_DAP':  "MAPLINES",
    'MAPLINE_PIT':  "MAPLINES_PIT",
    'MAPLINE_TOBY': "MAPLINES_TOBY",
    'TOBY':         "HEXATRONICS_TOBY_BOX",  # List of possible TOBY layers
    'DAP':          "19X24 DAP (HAND DIG)",
    'BORE_PIT':     "BORE PIT",
}

# ── GEOMETRY HELPERS ─────────────────────────────────────────────────────────────


def format_bore_text(text):
    # Remove any existing \P after "BORE & PLACE (number')"
    text = re.sub(r"(BORE & PLACE \(\d+'\))\\P+", r"\1", text)
    # Insert a single \P after "BORE & PLACE (number')"
    text = re.sub(r"(BORE & PLACE \(\d+'\))\s*", r"\1\\P", text)
    # Insert \P between all consecutive RT*-HEX-*-WAY phrases
    text = re.sub(
        r'(RT\d+-HEX-\d+-WAY)\s*(?=RT\d+-HEX-\d+-WAY)',
        r'\1\\P',
        text
    )
    # Remove accidental double \P
    text = re.sub(r'(\\P)+', r'\\P', text)
    return text

def distance(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def vector_sub(a, b): return (a[0]-b[0], a[1]-b[1])

def vector_length(v): return math.hypot(v[0], v[1])

def vector_normalize(v):
    l = vector_length(v)
    return (v[0]/l, v[1]/l) if l else (0.0, 0.0)

def extend_line_ends(p1, p2, extend_dist=EXTEND_DIST):
    dir_vec = vector_sub(p2, p1)
    dir_unit = vector_normalize(dir_vec)
    return (
        (p1[0] - dir_unit[0]*extend_dist, p1[1] - dir_unit[1]*extend_dist),
        (p2[0] + dir_unit[0]*extend_dist, p2[1] + dir_unit[1]*extend_dist)
    )

def point_to_segment_distance(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    abx, aby = bx-ax, by-ay
    apx, apy = px-ax, py-ay
    denom = abx*abx + aby*aby
    if denom == 0:
        return math.hypot(px-ax, py-ay)
    t = max(0, min(1, (apx*abx + apy*aby)/denom))
    cx, cy = ax + t*abx, ay + t*aby
    return math.hypot(px-cx, py-cy)

def segments_intersect(p1, p2, a, b):
    def orient(u, v, w): return (v[0]-u[0])*(w[1]-u[1]) - (v[1]-u[1])*(w[0]-u[0])
    def on_seg(u, v, w): return min(u[0],w[0])<=v[0]<=max(u[0],w[0]) and min(u[1],w[1])<=v[1]<=max(u[1],w[1])
    o1, o2 = orient(p1,p2,a), orient(p1,p2,b)
    o3, o4 = orient(a,b,p1),   orient(a,b,p2)
    if o1*o2<0 and o3*o4<0: return True
    if o1==0 and on_seg(p1,a,p2): return True
    if o2==0 and on_seg(p1,b,p2): return True
    if o3==0 and on_seg(a,p1,b): return True
    if o4==0 and on_seg(a,p2,b): return True
    return False

def clean(text):
    return text.replace("\\P", " ").replace("\\X", " ").replace("\\", "")


# ─── BORE MAPPING FUNCTION ────────────────────────────────────────────────────────
def map_bore_labels(
    map_bore, bore_lines, texts, statexts,
    LABEL_LAYERS, BORE_KEYWORDS, TOLERANCE, dcrs
):
    """
    Returns a dict { bore_handle: enriched_label_text } by:
      - extending each mapline in map_bore,
      - finding the bore whose geometry intersects it,
      - grabbing the first valid label at either endpoint,
      - injecting length, station, and GPS.
    """
    results = {}

    for _, p1, p2 in map_bore:
        # extend only for intersection tests
        p1_ext, p2_ext = extend_line_ends(p1, p2)

        for h_b, segs, length in bore_lines:
            # does this mapline hit the bore?
            if not any(segments_intersect(p1_ext, p2_ext, a, b) for a, b in segs):
                continue

            # try each raw endpoint in turn, but only take the first label found
            out_txt = None
            for ep in (p1, p2):
                # 1) strict layer match
                cands = [
                    (pt, txt) for (_, pt, txt, lyr) in texts
                    if lyr.upper() == LABEL_LAYERS['BORE'].upper() and distance(pt, ep) < TOLERANCE
                ]
                # 2) fallback on keyword (still only on the same layer)
                if not cands:
                    cands = [
                        (pt, txt) for (_, pt, txt, lyr) in texts
                        if lyr.upper() == LABEL_LAYERS['BORE'].upper()
                           and any(kw in txt.upper() for kw in BORE_KEYWORDS)
                           and distance(pt, ep) < TOLERANCE
                    ]
                if not cands:
                    continue  # no candidates at this endpoint → try the other

                # pick the nearest text
                pt_sel, txt_sel = min(cands, key=lambda x: distance(x[0], ep))
                out_txt = txt_sel

                # replace "Len" placeholder
                if "LEN" in txt_sel.upper() and length is not None:
                    out_txt = out_txt.replace("Len", str(int(round(length))))

                # enrich STA
                for st in statexts:
                    st_pt = (
                        round(st.InsertionPoint[0], 6),
                        round(st.InsertionPoint[1], 6)
                    )
                    if distance(st_pt, ep) < TOLERANCE:
                        out_txt = out_txt.replace("STA.", f"STA. {st.TextString}")
                        break

                # enrich GPS
                try:
                    lon, lat = Transformer.from_crs(
                        f"EPSG:{dcrs}", "EPSG:4326", always_xy=True
                    ).transform(*pt_sel)
                    out_txt = out_txt.replace(
                        "GPS:", f"GPS:{lat:.6f},{lon:.6f}"
                    )
                except Exception:
                    pass

                break  # found a label, exit the endpoint loop

            # if we found any label, record it and move to next bore
            if out_txt is not None:
                results[h_b] = out_txt
            break  # whether found or not, we’re done with this bore

    return results


# ─── MAIN ─────────────────────────────────────────────────────────────────────────
def main(acad, verbose=False):
    dcrs = input("please enter drawing file crs:")
    logging.basicConfig(format="%(asctime)s %(levelname)s: %(message)s")
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    t1 = time.time()
    
    #acad = Autocad(create_if_not_exists=True)
    logger.info(f"Connected to: {acad.doc.Name}")
    print("time:", time.time() - t1)
    # Caches
    t2 = time.time()
    texts = []
    bore_lines = []
    toby_blocks = []
    dap_blocks = []
    pit_blocks = []
    map_bore = []
    map_dap = []
    map_pit = []
    map_toby = []
    statexts = []

    # Collect entities
    for obj in acad.iter_objects():
        layer = obj.Layer.upper()
        name = obj.ObjectName

        if name == "AcDbMText":
            pt = (round(obj.InsertionPoint[0],6), round(obj.InsertionPoint[1],6))
            #txt = clean(obj.TextString)
            txt = obj.TextString # Keep original text for debugging
            texts.append((obj.Handle, pt, txt, layer.upper()))
            if layer.lower() == "stationing markers":
                statexts.append(obj)

        elif name in ("AcDbLine", "AcDbPolyline") and layer == LAYERS['BORE']:
            coords = getattr(obj, 'Coordinates', None)
            if coords:
                segs = [((coords[i],coords[i+1]),(coords[i+2],coords[i+3]))
                        for i in range(0, len(coords)-3, 2)]
            else:
                segs = [((obj.StartPoint[0], obj.StartPoint[1]),
                         (obj.EndPoint[0], obj.EndPoint[1]))]
            bore_lines.append((obj.Handle, segs, getattr(obj, 'Length', None)))

        elif name in ("AcDbLine", "AcDbPolyline") and layer.upper() == LAYERS['MAPLINE_BORE'].upper():
            coords = getattr(obj, 'Coordinates', None)
            p1 = (round(coords[0],6), round(coords[1],6)) if coords else (round(obj.StartPoint[0],6), round(obj.StartPoint[1],6))
            p2 = (round(coords[-2],6),round(coords[-1],6)) if coords else (round(obj.EndPoint[0],6),   round(obj.EndPoint[1],6))
            map_bore.append((obj.Handle, p1, p2))

        elif name in ("AcDbLine", "AcDbPolyline") and layer.upper() == LAYERS['MAPLINE_DAP'].upper():
            coords = getattr(obj, 'Coordinates', None)
            p1 = (round(coords[0],6), round(coords[1],6)) if coords else (round(obj.StartPoint[0],6), round(obj.StartPoint[1],6))
            p2 = (round(coords[-2],6),round(coords[-1],6)) if coords else (round(obj.EndPoint[0],6),   round(obj.EndPoint[1],6))
            map_dap.append((obj.Handle, p1, p2))

        elif name in ("AcDbLine", "AcDbPolyline") and layer.upper() == LAYERS['MAPLINE_PIT'].upper():
            coords = getattr(obj, 'Coordinates', None)
            p1 = (round(coords[0],6), round(coords[1],6)) if coords else (round(obj.StartPoint[0],6), round(obj.StartPoint[1],6))
            p2 = (round(coords[-2],6),round(coords[-1],6)) if coords else (round(obj.EndPoint[0],6),   round(obj.EndPoint[1],6))
            map_pit.append((obj.Handle, p1, p2))


        # ... inside your for obj in acad.iter_objects():
        elif name in ("AcDbLine", "AcDbPolyline") and layer.upper() == LAYERS['MAPLINE_TOBY'].upper():
            coords = getattr(obj, 'Coordinates', None)
            p1 = (round(coords[0],6), round(coords[1],6)) if coords else (round(obj.StartPoint[0],6), round(obj.StartPoint[1],6))
            p2 = (round(coords[-2],6),round(coords[-1],6)) if coords else (round(obj.EndPoint[0],6),   round(obj.EndPoint[1],6))
            map_toby.append((obj.Handle, p1, p2))
        elif name == "AcDbBlockReference":
            pt = (round(obj.InsertionPoint[0],6), round(obj.InsertionPoint[1],6))
            if layer.upper() == LAYERS['TOBY'].upper():
                toby_blocks.append((obj.Handle, pt))
            elif layer.upper() == LAYERS['DAP'].upper() or layer.upper() == "HEXATRONICS_DUCT_ACCESS_POINT" or layer.upper() =="HEXATRONICS_DUCT_ACCESS_P":
                dap_blocks.append((obj.Handle, pt))
            elif layer.upper() == LAYERS['BORE_PIT'].upper():
                pit_blocks.append((obj.Handle, pt))

    logger.info(
        f"Cached: bore-maplines={len(map_bore)}, dap-maplines={len(map_dap)}, pit-maplines={len(map_pit)}, "
        f"texts={len(texts)}, bores={len(bore_lines)}, tobys={len(toby_blocks)}, daps={len(dap_blocks)}, pits={len(pit_blocks)}"
    )

    if not map_bore:
        logger.warning(f"Layer '{LAYERS['MAPLINE_BORE']}' missing or no objects; skipping BORE mapping.")
    if not map_dap:
        logger.warning(f"Layer '{LAYERS['MAPLINE_DAP']}' missing or no objects; skipping DAP mapping.")
    if not map_pit:
        logger.warning(f"Layer '{LAYERS['MAPLINE_PIT']}' missing or no objects; skipping PIT mapping.")
    if not map_toby:
        logger.warning(f"Layer '{LAYERS['MAPLINE_TOBY']}' missing or no objects; skipping TOBY mapping.")

    results = {}

    # ─── BORE mapping via helper ───────────────────────────────────────────────
    if map_bore:
        bore_results = map_bore_labels(
            map_bore, bore_lines, texts, statexts,
            LABEL_LAYERS, BORE_KEYWORDS, TOLERANCE, dcrs
        )
        results.update(bore_results)
        for h_b, txt in bore_results.items():
            logger.info(f"BORE {h_b} -> '{format_bore_text(txt)}'")

    # ─── DAP mapping ─────────────────────────────────────────────────────────
    if map_pit:
        for h_ml, p1, p2 in map_pit:  # or map_dap/map_toby
            # Find nearest PIT block to p1 and p2
            obj1 = min(pit_blocks, key=lambda x: distance(x[1], p1), default=None)
            obj2 = min(pit_blocks, key=lambda x: distance(x[1], p2), default=None)
            d_obj1 = distance(obj1[1], p1) if obj1 else float('inf')
            d_obj2 = distance(obj2[1], p2) if obj2 else float('inf')

            # Find nearest PIT label to p1 and p2
            label1 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['BORE_PIT'].upper()],
                key=lambda x: distance(x[0], p1), default=None
            )
            label2 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['BORE_PIT'].upper()],
                key=lambda x: distance(x[0], p2), default=None
            )
            d_label1 = distance(label1[0], p1) if label1 else float('inf')
            d_label2 = distance(label2[0], p2) if label2 else float('inf')

            # Decide which endpoint is object and which is label
            # Decide which endpoint is object and which is label
            mapped = False
            if obj1 and label2 and d_obj1 < TOLERANCE and d_label2 < TOLERANCE:
                h_blk = obj1[0]
                out = label2[1]
                label_pt = label2[0]
                mapped = True
            elif obj2 and label1 and d_obj2 < TOLERANCE and d_label1 < TOLERANCE:
                h_blk = obj2[0]
                out = label1[1]
                label_pt = label1[0]
                mapped = True

            if not mapped:
                # Try mapping if only one endpoint has both block and label within tolerance
                if obj1 and label1 and d_obj1 < TOLERANCE and d_label1 < TOLERANCE:
                    h_blk = obj1[0]
                    out = label1[1]
                    label_pt = label1[0]
                    mapped = True
                elif obj2 and label2 and d_obj2 < TOLERANCE and d_label2 < TOLERANCE:
                    h_blk = obj2[0]
                    out = label2[1]
                    label_pt = label2[0]
                    mapped = True

            if not mapped:
                continue  # Could not find a valid mapping

             # Enrich with STA (for PIT, use the PIT block point)
            # Always pick the closest STA marker, but only enrich if within TOLERANCE
            if statexts:
                closest_sta = min(
                    statexts,
                    key=lambda st: distance(
                        (round(st.InsertionPoint[0], 6), round(st.InsertionPoint[1], 6)),
                        label_pt
                    )
                )
                sta_dist = distance(
                    (round(closest_sta.InsertionPoint[0], 6), round(closest_sta.InsertionPoint[1], 6)),
                    label_pt
                )
                if sta_dist < 55:
                    out = out.replace("STA.", f"STA. {closest_sta.TextString}")
                else:
                    logger.info(f"⚠️ PIT Closest STA marker is {sta_dist:.2f} units away from label, not enriching STA.")

            # After you set h_blk and out, and after STA enrichment
            h_pt = None
            if h_blk == obj1[0]:
                h_pt = obj1[1]
            elif h_blk == obj2[0]:
                h_pt = obj2[1]

            if h_pt:
                try:
                    lon, lat = Transformer.from_crs(
                        f"EPSG:{dcrs}", "EPSG:4326", always_xy=True
                    ).transform(*h_pt)
                    out = out.replace("GPS:", f"GPS:{lat:.6f},{lon:.6f}")
                except Exception:
                    pass
                
            results[h_blk] = out
            logger.info(f"PIT {h_blk} -> '{out}'")
            
    if map_toby:
        for h_ml, p1, p2 in map_toby:
            obj1 = min(toby_blocks, key=lambda x: distance(x[1], p1), default=None)
            obj2 = min(toby_blocks, key=lambda x: distance(x[1], p2), default=None)
            d_obj1 = distance(obj1[1], p1) if obj1 else float('inf')
            d_obj2 = distance(obj2[1], p2) if obj2 else float('inf')

            label1 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['TOBY'].upper()],
                key=lambda x: distance(x[0], p1), default=None
            )
            label2 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['TOBY'].upper()],
                key=lambda x: distance(x[0], p2), default=None
            )
            d_label1 = distance(label1[0], p1) if label1 else float('inf')
            d_label2 = distance(label2[0], p2) if label2 else float('inf')

            if d_obj1 < TOLERANCE and d_label2 < TOLERANCE:
                h_blk = obj1[0]
                out = label2[1]
                label_pt = label2[0]
            elif d_obj2 < TOLERANCE and d_label1 < TOLERANCE:
                h_blk = obj2[0]
                out = label1[1]
                label_pt = label1[0]
            else:
                continue

            # Enrich with STA
            # Always pick the closest STA marker, but only enrich if within TOLERANCE
            if statexts:
                closest_sta = min(
                    statexts,
                    key=lambda st: distance(
                        (round(st.InsertionPoint[0], 6), round(st.InsertionPoint[1], 6)),
                        label_pt
                    )
                )
                sta_dist = distance(
                    (round(closest_sta.InsertionPoint[0], 6), round(closest_sta.InsertionPoint[1], 6)),
                    label_pt
                )
                if sta_dist < 55:
                    out = out.replace("STA.", f"STA. {closest_sta.TextString}")
                else:
                    logger.info(f"⚠️ Toby Closest STA marker is {sta_dist:.2f} units away from label, not enriching STA.")
            # After you set h_blk and out, and after STA enrichment
            h_pt = None
            if h_blk == obj1[0]:
                h_pt = obj1[1]
            elif h_blk == obj2[0]:
                h_pt = obj2[1]

            if h_pt:
                try:
                    lon, lat = Transformer.from_crs(
                        f"EPSG:{dcrs}", "EPSG:4326", always_xy=True
                    ).transform(*h_pt)
                    out = out.replace("GPS:", f"GPS:{lat:.6f},{lon:.6f}")
                except Exception:
                    pass
                
            results[h_blk] = out
            logger.info(f"TOBY {h_blk} -> '{out}'")    
                
    if map_dap:
        for h_ml, p1, p2 in map_dap:
            obj1 = min(dap_blocks, key=lambda x: distance(x[1], p1), default=None)
            obj2 = min(dap_blocks, key=lambda x: distance(x[1], p2), default=None)
            d_obj1 = distance(obj1[1], p1) if obj1 else float('inf')
            d_obj2 = distance(obj2[1], p2) if obj2 else float('inf')

            label1 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['DAP'].upper()],
                key=lambda x: distance(x[0], p1), default=None
            )
            label2 = min(
                [(pt, txt) for _, pt, txt, lyr in texts if lyr.upper() == LABEL_LAYERS['DAP'].upper()],
                key=lambda x: distance(x[0], p2), default=None
            )
            d_label1 = distance(label1[0], p1) if label1 else float('inf')
            d_label2 = distance(label2[0], p2) if label2 else float('inf')

            if d_obj1 < TOLERANCE and d_label2 < TOLERANCE:
                h_blk = obj1[0]
                out = label2[1]
                label_pt = label2[0]
            elif d_obj2 < TOLERANCE and d_label1 < TOLERANCE:
                h_blk = obj2[0]
                out = label1[1]
                label_pt = label1[0]
            else:
                continue

            # Enrich with STA
            # Always pick the closest STA marker, but only enrich if within TOLERANCE
            if statexts:
                closest_sta = min(
                    statexts,
                    key=lambda st: distance(
                        (round(st.InsertionPoint[0], 6), round(st.InsertionPoint[1], 6)),
                        label_pt
                    )
                )
                sta_dist = distance(
                    (round(closest_sta.InsertionPoint[0], 6), round(closest_sta.InsertionPoint[1], 6)),
                    label_pt
                )
                if sta_dist < 55:
                    out = out.replace("STA.", f"STA. {closest_sta.TextString}")
                else:
                    logger.info(f"⚠️ DAP Closest STA marker is {sta_dist:.2f} units away from label, not enriching STA.")

            # After you set h_blk and out, and after STA enrichment
            h_pt = None
            if h_blk == obj1[0]:
                h_pt = obj1[1]
            elif h_blk == obj2[0]:
                h_pt = obj2[1]

            if h_pt:
                try:
                    lon, lat = Transformer.from_crs(
                        f"EPSG:{dcrs}", "EPSG:4326", always_xy=True
                    ).transform(*h_pt)
                    out = out.replace("GPS:", f"GPS:{lat:.6f},{lon:.6f}")
                except Exception:
                    pass
                
            results[h_blk] = out
            logger.info(f"DAP {h_blk} -> '{out}'")
                    
    print("time: t2", time.time() - t2)
    # ─── OUTPUT & CSV ─────────────────────────────────────────────────────────
    logger.info("Final Mapping Dict:")
    for h, txt in results.items():
        logger.info(f"{h} -> {txt}")

    # --- Report missed objects ---
    all_object_handles = set()
    for h, *_ in bore_lines:
        all_object_handles.add(h)
    for h, _ in pit_blocks:
        all_object_handles.add(h)
    for h, _ in toby_blocks:
        all_object_handles.add(h)
    for h, _ in dap_blocks:
        all_object_handles.add(h)

    mapped_object_handles = set(results.keys())
    missed_objects = all_object_handles - mapped_object_handles

    print(f"\nTotal objects: {len(all_object_handles)}")
    print(f"Mapped objects: {len(mapped_object_handles)}")
    print(f"Missed objects: {len(missed_objects)}")
    if missed_objects:
        print("Missed object handles:")
        for h in missed_objects:
            print(f"  {h}")
    else:
        print("All objects mapped!")

    out_path = os.path.join(os.path.dirname(__file__), "final_mapping_output.csv")
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Handle", "Text"])
        for h, txt in results.items():
            formatted_txt = format_bore_text(txt)
            writer.writerow([h, formatted_txt])
    logger.info(f"Saved {len(results)} entries to: {out_path}")


if __name__ == "__main__":
    for attempt in range(5):
        try:
            pythoncom.CoInitialize()
            acad = Autocad(create_if_not_exists=True)
            print("Connected to AutoCAD.")
            break
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
            time.sleep(3)
    else:
        print("Failed to connect to AutoCAD after several attempts.")
        exit(1)
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()
    main(acad, verbose=args.verbose)
