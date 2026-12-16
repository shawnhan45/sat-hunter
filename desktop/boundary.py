"""Read closed CAD/SHP features via the installed ArcGIS Desktop."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import shapely
from pyproj import Transformer
from grid import pixel, latitude, offset

SYSTEMS = {4526: 'CGCS2000 38带', 4547: 'CGCS2000 114°', 4490: 'CGCS2000 经纬度',
           4326: 'WGS84', 3857: 'Web Mercator'}

def read_shapes(path):
    interpreters = sorted(Path('C:/Python27').glob('ArcGIS*/python.exe'))
    if os.environ.get('SAT_ARCPY'):
        interpreters = [Path(os.environ['SAT_ARCPY'])]
    if not interpreters:
        raise ValueError('导入红线需要本机 ArcGIS Desktop Python，可用 SAT_ARCPY 指定 python.exe')
    with tempfile.TemporaryDirectory() as work:
        request = Path(work, 'path.json')
        result = Path(work, 'features.json')
        request.write_text(json.dumps(str(path.resolve())))
        script = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)) / 'arc_read.py'
        if not script.is_file():
            script = Path(__file__).with_name('arc_read.py')
        subprocess.run([interpreters[0], '-B', script, request, result], cwd=work,
                       creationflags=subprocess.CREATE_NO_WINDOW, timeout=240, check=True)
        data = json.loads(result.read_text())
    if 'error' in data:
        raise ValueError(data['error'])
    if not data['items']:
        raise ValueError('模型空间内没有可用的闭合线或面，请检查图层、块和 DWG 版本。')
    return data

def project(shape, src, dst):
    transform = Transformer.from_crs(src, dst, always_xy=True)
    return shapely.transform(shape, transform.transform, interleaved=False)

def make_job(records, src, buffer, clip, provider, mode, zoom):
    if not records or not 0 <= buffer <= 100000:
        raise ValueError('请选择红线，外扩距离为 0–100000 米')
    shapes = [shapely.from_wkb(bytes.fromhex(r[2])) for r in records]
    if not all(s.is_valid and not s.is_empty for s in shapes):
        raise ValueError('红线几何无效，请修复自相交或空面')
    area = shapely.union_all(shapes)
    lonlat = project(area, src, 4326)
    west, south, east, north = lonlat.bounds
    if not (72 <= west < east <= 138 and 0.8 <= south < north <= 56):
        raise ValueError('范围不在国内，核对坐标系、带号和图纸单位（米）')
    if buffer:
        metric = src if src in (4526,4547) else 32600 + int((west+east+360)/12) + 1
        local = project(area, src, metric)
        lonlat = project(local.buffer(buffer), metric, 4326)
    if not clip:
        lonlat = lonlat.envelope
    world = 256 * 2**zoom
    vertices = shapely.get_coordinates(lonlat.segmentize(0.001))
    x,y = pixel(vertices[:,0],vertices[:,1],world)
    if provider == 'gaode_vector':
        dx,dy = offset(x,y,world)
        x,y = x+dx,y+dy
    bounds = [(x.min()-2)*360/world-180, latitude(y.max()+2,world),
              (x.max()+2)*360/world-180, latitude(y.min()-2,world)]
    return dict(version=1, selection='rectangle', provider=provider, mode=mode, zoom=zoom,
                correctGcj=provider=='gaode_vector', bounds=bounds, outline=lonlat.wkb_hex)
