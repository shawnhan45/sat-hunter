from pathlib import Path
import threading
from io import BytesIO
import tempfile
from PIL import Image
from boundary import make_job
from redline import preview
from download import run,estimate,Stopped
import numpy as np

def fake(job,x,y,layer,key,stop):
    calls.append((x,y,layer))
    out=BytesIO()
    color=(x%255,y%255,128,255) if layer=='base' else (240,20,0,80)
    Image.new('RGBA',(256,256),color).save(out,format='PNG')
    return out.getvalue()

calls=[]
stop=threading.Event()
with tempfile.TemporaryDirectory() as temp:
    folder=Path(temp)
    import shapely
    ring=shapely.Polygon([(38470000,2535000),(38470200,2535000),(38470200,2535100),(38470000,2535200)])
    data={'items':[['test',1,ring.wkb_hex]]}
    for source in ('tianditu','gaode_vector'):
        job=make_job(data['items'],4526,100,True,source,'both',18)
        preview(job,'',fake)
        layout,count=estimate(job,4526,256)
        assert abs(layout.west-38469900)<1 and abs(layout.north-2535300)<1
        print(source,count,layout.width,layout.height,flush=True)
        def pause(msg):
            if '1/' in msg and 'GeoTIFF' not in msg and msg.endswith('块'):
                stop.set()
        try:
            run(job,folder,'',stop,pause,fake,epsg=4526,size=256)
            raise AssertionError('pause')
        except Stopped:
            stop.clear()
        calls.clear()
        def execute(size,refresh=False):
            return run(job,folder,'',stop,lambda m:None,fake,epsg=4526,size=size,refresh=refresh,cleanup=False)
        tiled=execute(256)
        full=execute(0)
        assert not calls
        with Image.open(full) as img:
            assert 4526 in img.tag_v2[34735]
            result=np.array(img)
            assert result[0,0,3]==0 and result[300,300,3]==255
        out=Image.new('RGBA',(layout.width,layout.height))
        for f,sheet in zip(sorted(tiled.glob('*.tif')),layout.sheets(),strict=True):
            with Image.open(f) as tile:
                out.paste(tile,(sheet.col,sheet.row))
        assert np.array_equal(out,result)
        assert execute(0,True)!=full and len(calls)==count
        print('OK',full,flush=True)
