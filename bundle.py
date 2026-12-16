"""Assemble Windows x64 single-file EXE (default) or portable ZIP release."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parent
version = json.loads((root / 'package.json').read_text(encoding='utf-8'))['version']
base_name = f'SatHunter-Windows-x64-v{version}'
runtime = root / 'runtime'
icon_path = root / 'desktop' / 'sat_hunter.ico'


def ensure_icon():
    if icon_path.is_file():
        return icon_path
    from PIL import Image, ImageDraw
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Outer orbit ring
    draw.ellipse((24, 24, 232, 232), outline=(59, 130, 246, 255), width=8)
    # Inner light blue disc
    draw.ellipse((58, 58, 198, 198), fill=(219, 234, 254, 255))
    # Download arrow
    draw.line((128, 86, 128, 166), fill=(29, 78, 216, 255), width=16)
    draw.line((100, 138, 128, 168, 156, 138), fill=(29, 78, 216, 255), width=16, joint='curve')
    # Orbiting satellite dot
    draw.rounded_rectangle((184, 54, 214, 84), radius=6, fill=(29, 78, 216, 255))
    img.save(icon_path, format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return icon_path


def build_exe():
    if not (root / 'dist' / 'index.html').exists():
        raise RuntimeError('Build the website first (pnpm run build)')
    ensure_icon()
    out_dir = root / 'build' / 'dist_exe'
    work_dir = root / 'build' / 'pyinstaller'
    spec_dir = root / 'build'
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',
        '--windowed',
        '--noconfirm',
        '--clean',
        '--name', base_name,
        '--icon', str(icon_path),
        '--paths', str(root / 'desktop'),
        '--distpath', str(out_dir),
        '--workpath', str(work_dir),
        '--specpath', str(spec_dir),
        '--add-data', f'{root / "dist"};dist',
        '--add-data', f'{root / "desktop" / "arc_read.py"};.',
        '--add-data', f'{icon_path};.',
        '--collect-data', 'pyproj',
        '--collect-binaries', 'shapely',
        '--collect-data', 'certifi',
        str(root / 'desktop' / 'gui.pyw'),
    ]
    subprocess.run(cmd, check=True, cwd=root)
    built = out_dir / f'{base_name}.exe'
    if not built.is_file():
        raise RuntimeError(f'Expected executable not found: {built}')
    target = root / f'{base_name}.exe'
    shutil.copy2(built, target)
    print(target.name)
    return target


def prepare_runtime():
    base = Path(sys.base_prefix)
    if sys.version_info < (3, 12) or not (base / 'pythonw.exe').exists():
        raise RuntimeError('Windows Python 3.12+ x64 required')
    runtime.mkdir()
    for folder in ['DLLs', 'Lib', 'tcl']:
        shutil.copytree(base / folder, runtime / folder, ignore=shutil.ignore_patterns(
            'site-packages', 'test', 'tests', '__pycache__', 'idlelib', 'ensurepip'))
    for pattern in ['python*.dll', 'python.exe', 'pythonw.exe', 'vcruntime*.dll', 'LICENSE.txt']:
        for file in base.glob(pattern):
            shutil.copy2(file, runtime)
    pth = f'python{sys.version_info.major}{sys.version_info.minor}._pth'
    (runtime / pth).write_text('.\nLib\nDLLs\npackages\n../desktop\n')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--only-binary=:all:',
                    '--target', runtime / 'packages', '-r', root / 'requirements.txt'], check=True)


def build_zip():
    if not (root / 'dist' / 'index.html').exists():
        raise RuntimeError('Build the website first')
    if not runtime.exists():
        prepare_runtime()
    subprocess.run([runtime / 'python.exe', '-B', '-c', 'import download, redline, tkinter, webmap'], check=True)
    files = [root / '启动下载器.cmd', root / '使用说明.txt', root / 'LICENSE']
    for folder in ('desktop', 'dist', 'runtime'):
        for file in (root / folder).rglob('*'):
            if not file.is_file() or '__pycache__' in file.parts:
                continue
            if file.name == 'shapefile.py' or any(part.startswith('pyshp-') for part in file.parts):
                continue
            if file.is_relative_to(runtime / 'packages' / 'bin'):
                continue
            files.append(file)
    with zipfile.ZipFile(root / (base_name + '.zip'), 'w', zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
        for file in files:
            archive.write(file, Path(base_name) / file.relative_to(root))
    print(base_name + '.zip')


if __name__ == '__main__':
    if '--zip' in sys.argv:
        build_zip()
    else:
        build_exe()
