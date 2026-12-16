# -*- coding: utf-8 -*-
"""ArcGIS Desktop Python 2.7 bridge. Read geometry only."""
import json
import os
import sys
import arcpy

def scan(path):
    cad = path.lower().endswith('.dwg')
    source = os.path.join(path, 'Polyline') if cad else path
    if not arcpy.Exists(source):
        raise ValueError(u'ArcGIS 无法打开图纸。请用 CAD 另存为 DWG 2010 版本。')
    desc = arcpy.Describe(source)
    if desc.shapeType not in ('Polygon', 'Polyline'):
        raise ValueError(u'需要面或闭合线')
    fields = ['OID@', 'SHAPE@'] + (['Layer'] if cad else [])
    result = []
    with arcpy.da.SearchCursor(source, fields) as cursor:
        for row in cursor:
            geom = row[1]
            if not geom or not geom.pointCount:
                continue
            if geom.type.lower() == 'polyline':
                if geom.partCount != 1 or geom.pointCount < 4:
                    continue
                first, last = geom.firstPoint, geom.lastPoint
                if first.X != last.X or first.Y != last.Y:
                    continue
                geom = arcpy.Polygon(geom.getPart(0), geom.spatialReference)
            if geom.area:
                result.append([row[2] if cad else os.path.basename(path), row[0], geom.WKB.hex() if sys.version_info.major == 3 else str(geom.WKB).encode('hex')])
    return dict(items=result, epsg=desc.spatialReference.factoryCode)

try:
    with open(sys.argv[1], 'r') as request:
        data = scan(json.load(request))
except Exception as exc:
    data = dict(error=unicode(exc) if sys.version_info.major == 2 else str(exc))
with open(sys.argv[2], 'w') as response:
    json.dump(data, response)
