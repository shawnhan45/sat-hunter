"""Assemble the Windows x64 release from an isolated Python runtime and Vite dist."""
from pathlib import Path
import shutil
import sys
import subprocess
import zipfile
import json

root = Path(__file__).resolve().parent
version = json.loads((root/'package.json').read_text())['version']
name = f'SatHunter-Windows-x64-v{version}'
runtime = root/'runtime'

def prepare_runtime():
    base = Path(sys.base_prefix)
    if sys.version_info < (3, 12) or not (base/'pythonw.exe').exists():
        raise RuntimeError('Windows Python 3.12+ x64 required')
    runtime.mkdir()
    for folder in ['DLLs','Lib','tcl']:
        shutil.copytree(base/folder,runtime/folder,ignore=shutil.ignore_patterns(
            'site-packages','test','tests','__pycache__','idlelib','ensurepip'))
    for pattern in ['python*.dll','python.exe','pythonw.exe','vcruntime*.dll','LICENSE.txt']:
        for file in base.glob(pattern):
            shutil.copy2(file,runtime)
    pth = f'python{sys.version_info.major}{sys.version_info.minor}._pth'
    (runtime/pth).write_text('.\nLib\nDLLs\npackages\n../desktop\n')
    subprocess.run([sys.executable,'-m','pip','install','--only-binary=:all:',
                    '--target',runtime/'packages','-r',root/'requirements.txt'],check=True)

def package():
    if not (root/'dist/index.html').exists():
        raise RuntimeError('Build the website first')
    if not runtime.exists():
        prepare_runtime()
    subprocess.run([runtime/'python.exe','-B','-c','import download, redline, tkinter, webmap'],check=True)
    files = [root/'启动下载器.cmd',root/'使用说明.txt',root/'LICENSE']
    for folder in ('desktop','dist','runtime'):
        for file in (root/folder).rglob('*'):
            if not file.is_file() or '__pycache__' in file.parts:
                continue
            if file.name=='shapefile.py' or any(part.startswith('pyshp-') for part in file.parts):
                continue
            if file.is_relative_to(runtime/'packages/bin'):
                continue
            files.append(file)
    with zipfile.ZipFile(root/(name+'.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=4) as archive:
        for file in files:
            archive.write(file,Path(name)/file.relative_to(root))
    print(name+'.zip')

if __name__=='__main__':
    package()
