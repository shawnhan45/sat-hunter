import concurrent.futures as futures
from contextlib import closing, contextmanager
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode
import msvcrt
import numpy as np
from PIL import Image
import shapely
from shapely.geometry import shape as shapely_shape
from grid import Grid
from layout import Layout
from tiff import TiffWriter

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

PROVIDERS = {
    'gaode_vector': ('高德卫星', True),
    'tianditu': ('天地图卫星', True),
    'google_satellite': ('Google卫星', True),
    'esri_imagery': ('ESRI卫星', False),
    'esri_imagery_firefly': ('萤火虫影像', False),
    'esri_hill_shade': ('地形阴影', False),
    'esri_light_gray': ('浅色灰底', False),
    'esri_dark_gray': ('暗色灰底', False),
}

ESRI_URLS = {
    'esri_imagery': 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    'esri_imagery_firefly': 'https://fly.maptiles.arcgis.com/arcgis/rest/services/World_Imagery_Firefly/MapServer/tile/{z}/{y}/{x}',
    'esri_hill_shade': 'https://server.arcgisonline.com/arcgis/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}',
    'esri_light_gray': 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    'esri_dark_gray': 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
}

class AccessDenied(RuntimeError):
    pass

class Stopped(Exception):
    pass

def parse_outline(outline):
    if isinstance(outline, str):
        geom = shapely.from_wkb(bytes.fromhex(outline))
    elif isinstance(outline, dict):
        if outline.get('type') not in ('Polygon', 'MultiPolygon'):
            raise ValueError("仅支持 Polygon / MultiPolygon 轮廓")
        geom = shapely_shape(outline)
    else:
        raise ValueError("无效的轮廓几何格式")
    if geom.is_empty:
        raise ValueError("轮廓几何为空")
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    return geom

def active_layers(job):
    has_labels = PROVIDERS[job['provider']][1]
    if not has_labels:
        return ['base']
    if job['mode'] == 'both':
        return ['base', 'labels']
    return [job['mode']]

def read_job(path):
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("任务文件过大（上限 16 MiB）")
    return validate_job(json.loads(path.read_text(encoding='utf-8-sig')))

def validate_job(job):
    required = {'version', 'selection', 'bounds', 'provider', 'mode', 'zoom', 'correctGcj'}
    optional = {'outline', 'name'}
    if not isinstance(job, dict) or not (required <= set(job) <= (required | optional)):
        raise ValueError("任务字段不匹配，请从新版网页导出任务或重新导入红线")
    if job['version'] != 1 or job['selection'] not in ('rectangle', 'polygon'):
        raise ValueError("仅支持第 1 版矩形或行政区轮廓任务")
    if job['provider'] not in PROVIDERS or job['mode'] not in ('base', 'labels', 'both'):
        raise ValueError("未知图源或图层模式")
    if type(job['zoom']) is not int or not 6 <= job['zoom'] <= 18 or type(job['correctGcj']) is not bool:
        raise ValueError("无效的级别或纠偏设置")
    b = job['bounds']
    if not isinstance(b, list) or len(b) != 4 or not all(type(v) in (float, int) and math.isfinite(v) for v in b):
        raise ValueError("无效的选区范围")
    if not (-180 <= b[0] < b[2] <= 180 and -85.05112878 < b[1] < b[3] < 85.05112878):
        raise ValueError("选区跨日期线或超出投影范围")
    if job['selection'] == 'polygon' and 'outline' not in job:
        raise ValueError("多边形任务缺少轮廓几何数据")
    if 'outline' in job:
        try:
            parse_outline(job['outline'])
        except Exception as exc:
            raise ValueError(f"轮廓几何无效：{exc}") from None
    if 'name' in job:
        if not isinstance(job['name'], str) or len(job['name']) > 120:
            raise ValueError("无效的任务名称")
    return job

def tile_url(provider, x, y, z, layer, key):
    if provider == 'tianditu':
        name = 'img' if layer == 'base' else 'cia'
        sub = (x + y) % 8
        return f'https://t{sub}.tianditu.gov.cn/{name}_w/wmts?' + urlencode(dict(
            SERVICE='WMTS', REQUEST='GetTile', VERSION='1.0.0', LAYER=name,
            STYLE='default', TILEMATRIXSET='w', FORMAT='tiles',
            TILEMATRIX=z, TILEROW=y, TILECOL=x, tk=key))
    if provider == 'gaode_vector':
        sub = (x + y) % 4 + 1
        style = '6' if layer == 'base' else '8&lang=zh_cn&size=1&scale=1'
        return f'https://webst0{sub}.is.autonavi.com/appmaptile?style={style}&x={x}&y={y}&z={z}'
    if provider == 'google_satellite':
        sub = (x + y) % 4
        lyrs = 's' if layer == 'base' else 'h'
        return f'https://mt{sub}.google.com/vt?hl=zh-CN&x={x}&y={y}&z={z}&lyrs={lyrs}'
    if provider in ESRI_URLS:
        return ESRI_URLS[provider].format(x=x, y=y, z=z)
    raise ValueError(f"不支持的图源：{provider}")

def download_tile(job, x, y, layer, key, stop):
    z = job['zoom']
    url = tile_url(job['provider'], x, y, z, layer, key)
    for attempt in range(3):
        if stop.is_set():
            raise Stopped()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as response:
                data = response.read(4 * 1024 * 1024 + 1)
            if len(data) > 4 * 1024 * 1024:
                raise ValueError("响应过大")
            with Image.open(BytesIO(data)) as im:
                if im.size != (256, 256):
                    raise ValueError("瓦片尺寸错误")
                im.load()
            return data
        except Exception as exc:
            code = getattr(exc, 'code', None)
            if code in (401, 403, 429):
                raise AccessDenied(f"图源拒绝请求 {code}，请检查权限、密钥或配额") from None
            if attempt == 2:
                raise RuntimeError(f"图源读取失败，瓦片 {z}/{x}/{y}（{layer}，{code or type(exc).__name__}）。请检查网络、配额或密钥的应用类型。") from None
            if stop.wait(2 ** attempt):
                raise Stopped()

@contextmanager
def exclusive(path):
    with path.open('a+b') as f:
        if f.tell() == 0:
            f.write(b'0')
            f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError("此任务正在另一个窗口运行") from None
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)

def task_id(job):
    return sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()[:16]

def estimate(job, epsg, size):
    grid = Grid(job)
    layout = Layout(grid, job, epsg, size)
    layers = active_layers(job)
    total = (grid.tx1 - grid.tx0 + 1) * (grid.ty1 - grid.ty0 + 1) * len(layers)
    return layout, total

def clear_completed_cache(cache):
    # Different projection/sheet settings share the same tile database.
    for stage in cache.glob("output_*"):
        if not stage.is_dir() or stage.is_symlink() or stage.is_junction():
            continue
        if any(stage.iterdir()):
            return "另有拼接进度，已保留共用缓存"
        stage.rmdir()
    (cache / 'tiles.db').unlink(missing_ok=True)
    return "本次瓦片缓存已清理"


@contextmanager
def task_database(cache, cleanup, report):
    lock = cache / 'lock'
    with exclusive(lock):
        with closing(sqlite3.connect(cache / 'tiles.db')) as db:
            yield db
        # Only reached after the final rename and a normal database close.
        if not cleanup:
            report("已保留瓦片缓存")
            return
        try:
            notice = clear_completed_cache(cache)
        except OSError:
            report("缓存未清理完成，请检查文件占用或目录权限")
            return
    # Windows keeps an open lock file protected. Remove only empty directories.
    try:
        lock.unlink(missing_ok=True)
        cache.rmdir()
        cache.parent.rmdir()
    except OSError:
        pass
    report(notice)


def _safe_prefix(job, digest, epsg):
    raw_name = (job.get('name') or '').strip()
    clean = re.sub(r'[\\/:*?"<>|\s]+', '_', raw_name).strip('_')[:24]
    prefix = f"{clean}_" if clean else ""
    effective_mode = job['mode'] if PROVIDERS[job['provider']][1] else 'base'
    return f"sat_{prefix}{job['provider']}_z{job['zoom']}_{effective_mode}_{digest}_EPSG{epsg}"


def run(job, folder, key, stop, report, fetch=download_tile, *, epsg=4326, size=0, refresh=False, cleanup=True):
    layout, total = estimate(job, epsg, size)
    grid = layout.grid
    digest = task_id(job)
    cache = folder / '.sat-cache' / digest
    if any(p.is_symlink() or p.is_junction() for p in (cache.parent, cache)):
        raise ValueError("缓存目录不能是链接，请选择其他输出目录")
    cache.mkdir(exist_ok=True, parents=True)
    name = _safe_prefix(job, digest, epsg)
    staging = cache / f"output_{epsg}_{size}"
    layers = active_layers(job)
    with task_database(cache, cleanup, report) as db:
        db.execute('CREATE TABLE IF NOT EXISTS tile(x INTEGER,y INTEGER,layer TEXT,data BLOB,PRIMARY KEY(x,y,layer)) WITHOUT ROWID')
        db.execute('CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, generation INTEGER)')
        db.execute('INSERT OR IGNORE INTO state VALUES (1,0)')
        db.commit()
        generation = db.execute('SELECT generation FROM state').fetchone()[0]
        staging = staging.with_name(staging.name + f"_{generation}")
        done = db.execute('SELECT COUNT(*) FROM tile').fetchone()[0]
        if refresh:
            done = 0
        written = 0
        if not refresh and staging.exists():
            written = sum(f.stat().st_size for f in staging.iterdir() if f.suffix in ('.tif', '.tmp'))
        need = max(0, layout.blocks * 262400 - written) + (total - done) * 40000
        if shutil.disk_usage(folder).free < need:
            raise OSError(f"输出盘空间不足，保守估算需 {need/1024**3:.2f} GiB")
        if refresh:
            with db:
                db.execute('DELETE FROM tile')
                db.execute('UPDATE state SET generation=generation+1')
            staging = cache / f"output_{epsg}_{size}_{generation+1}"
        report(f"读取缓存：已有 {done}/{total} 张图层瓦片")
        existing = set(db.execute('SELECT x, y, layer FROM tile').fetchall()) if done else set()
        failures = []
        def missing():
            for x, y in grid.tile_ids():
                for layer in layers:
                    if stop.is_set():
                        raise Stopped()
                    coord = (x, y, layer)
                    if coord not in existing:
                        yield coord
        work = iter(missing())
        with futures.ThreadPoolExecutor(max_workers=4) as pool:
            pending = {}
            committed, saved_at = done, time.monotonic()
            try:
                exhausted = False
                while pending or not exhausted:
                    if stop.is_set():
                        raise Stopped()
                    while len(pending) < 8 and not exhausted:
                        coord = next(work, None)
                        if coord is None:
                            exhausted = True
                            break
                        pending[pool.submit(fetch, job, *coord, key, stop)] = coord
                    if not pending:
                        break
                    ready, _ = futures.wait(pending, return_when=futures.FIRST_COMPLETED)
                    for future in ready:
                        coord = pending.pop(future)
                        try:
                            data = future.result()
                        except (AccessDenied, Stopped):
                            raise
                        except Exception as error:
                            failures.append((coord, str(error)))
                            if len(failures) >= 16:
                                raise RuntimeError("已有 16 次失败，暂停以检查网络。" + str(error)) from None
                            continue
                        db.execute('INSERT INTO tile VALUES(?,?,?,?)', (*coord, data))
                        done += 1
                    if done - committed >= 32 or time.monotonic() - saved_at >= 2:
                        db.commit()
                        committed, saved_at = done, time.monotonic()
                    report(f"下载图层瓦片 {done}/{total}")
            finally:
                for future in pending:
                    future.cancel()
                db.commit()
        if failures:
            raise RuntimeError(f"尚缺 {len(failures)} 张瓦片，继续任务仅补缺失部分。{failures[0][1]}")
        @lru_cache(maxsize=32)
        def merged(tx, ty):
            image = None
            for layer in layers:
                row = db.execute('SELECT data FROM tile WHERE x=? AND y=? AND layer=?', (tx, ty, layer)).fetchone()
                if row is None:
                    raise ValueError("缓存缺少瓦片")
                try:
                    with Image.open(BytesIO(row[0])) as src:
                        if src.size != (256, 256):
                            raise ValueError("尺寸异常")
                        tile = src.convert('RGBA')
                except (OSError, ValueError):
                    db.execute('DELETE FROM tile WHERE x=? AND y=? AND layer=?', (tx, ty, layer))
                    db.commit()
                    raise ValueError("已移除损坏瓦片，继续任务可补下载") from None
                image = tile if image is None else Image.alpha_composite(image, tile)
            return np.asarray(image)
        staging.mkdir(exist_ok=True)
        try:
            for index, sheet in enumerate(layout.sheets(), 1):
                if stop.is_set():
                    raise Stopped()
                final = staging / f"R{sheet.row//layout.size+1:04}_C{sheet.col//layout.size+1:04}.tif"
                if final.exists():
                    continue
                partial = staging / 'writing.tmp'
                checkpoint = staging / 'progress.json'
                with partial.open('r+b' if partial.exists() else 'w+b') as f:
                    writer = TiffWriter(f, sheet)
                    if checkpoint.exists():
                        state = json.loads(checkpoint.read_text())
                        if state['sheet'] == index and state['end'] <= partial.stat().st_size:
                            writer.offsets = state['offsets']
                            writer.counts = state['counts']
                            f.seek(state['end'])
                    f.truncate()
                    cols = math.ceil(sheet.width / 256)
                    blocks = cols * math.ceil(sheet.height / 256)
                    for i in range(len(writer.offsets), blocks):
                        if i % 128 == 0 or stop.is_set():
                            f.flush()
                            os.fsync(f.fileno())
                            state = dict(sheet=index, end=f.tell(), offsets=writer.offsets, counts=writer.counts)
                            temp = checkpoint.with_suffix('.tmp')
                            temp.write_text(json.dumps(state))
                            temp.replace(checkpoint)
                            if stop.is_set():
                                raise Stopped()
                        row, col = (i // cols) * 256, (i % cols) * 256
                        w, h = min(256, sheet.width - col), min(256, sheet.height - row)
                        x, y, valid = layout.sample(sheet.col + col, sheet.row + row, w, h)
                        block = np.zeros((256, 256, 4), dtype=np.uint8)
                        if valid.any():
                            x0, x1 = x[valid].min() // 256, x[valid].max() // 256
                            y0, y1 = y[valid].min() // 256, y[valid].max() // 256
                            for ty in range(y0, y1 + 1):
                                for tx in range(x0, x1 + 1):
                                    mask = valid & (x // 256 == tx) & (y // 256 == ty)
                                    if mask.any():
                                        block[:h, :w][mask] = merged(int(tx), int(ty))[y[mask] % 256, x[mask] % 256]
                        writer.append(block)
                        report(f"写入第 {index}/{layout.count} 幅 · {i+1}/{blocks} 块")
                    writer.finish()
                    f.flush()
                    os.fsync(f.fileno())
                partial.rename(final)
                checkpoint.unlink(missing_ok=True)
            suffix = '.tif' if layout.count == 1 else ''
            source = final if layout.count == 1 else staging
            serial = 0
            while True:
                target = folder / (name + (f"_{serial}" if serial else "") + suffix)
                try:
                    source.rename(target)
                    break
                except FileExistsError:
                    serial += 1
        finally:
            merged.cache_clear()
    return target
