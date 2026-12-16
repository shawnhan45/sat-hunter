"""Check cache retention and cleanup with generated tiles in an isolated output folder."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch
from PIL import Image

from download import run, task_id, Stopped

job = dict(version=1,selection="rectangle",bounds=[113.7,22.85,113.71,22.86],
           zoom=16,provider="gaode_vector",correctGcj=False,mode="base")
other = dict(job,mode="both")
stop = Event()
calls = []
messages = []
png = BytesIO()
Image.new("RGB",(256,256),"green").save(png,"PNG")

def fetch(*args):
    calls.append(1)
    return png.getvalue()

def fail(*args):
    raise RuntimeError("network")

def pause(message):
    if message.endswith("块"):
        stop.set()

with TemporaryDirectory() as temp:
    folder = Path(temp)
    root = folder/".sat-cache"
    db = root/task_id(job)/"tiles.db"
    output = run(job,folder,"",stop,messages.append,fetch)
    assert output.is_file() and not root.exists()
    with Image.open(output) as raster:
        raster.load()
        assert raster.tag_v2[34735][-1]==4326
    run(job,folder,"",stop,messages.append,fetch,cleanup=False)
    assert db.is_file()
    calls.clear()
    try:
        run(other,folder,"",stop,messages.append,fail)
        raise AssertionError("expected failure")
    except RuntimeError:
        pass
    otherdb = root/task_id(other)/"tiles.db"
    assert otherdb.exists()
    try:
        run(job,folder,"",stop,pause,fetch,size=256)
        raise AssertionError("expected pause")
    except Stopped:
        stop.clear()
    assert db.exists()
    run(job,folder,"",stop,messages.append,fetch)
    assert db.exists() and "拼接进度" in messages[-1]
    result = run(job,folder,"",stop,messages.append,fetch,size=256)
    assert not calls and not db.exists() and otherdb.exists()
    assert len(list(result.glob("*.tif")))>1
    with patch("download.clear_completed_cache",side_effect=PermissionError()):
        result = run(other,folder,"",stop,messages.append,fetch)
    assert result.exists() and otherdb.exists() and "未清理" in messages[-1]
    run(other,folder,"",stop,messages.append,fetch)
    assert not root.exists() and output.is_file()
    print("PASS default, retain, pause, resume, failure, shared tiles, separate tasks and file locks")
