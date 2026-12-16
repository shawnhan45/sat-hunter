import ctypes as ct
from ctypes import wintypes
import json
import os
from pathlib import Path
import queue
import re
import shutil
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from boundary import SYSTEMS
from download import PROVIDERS, Stopped, estimate, read_job, run, task_id
from redline import import_area
from webmap import open_map

VERSION = '2.0.0'

def enable_high_dpi():
    try:
        ct.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ct.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

class Blob(ct.Structure):
    _fields_ = [('size', wintypes.DWORD), ('data', ct.POINTER(ct.c_ubyte))]

def protect(data, decrypt=False):
    buf = (ct.c_ubyte * len(data)).from_buffer_copy(data)
    inp = Blob(len(data), buf)
    out = Blob()
    func = ct.windll.crypt32.CryptUnprotectData if decrypt else ct.windll.crypt32.CryptProtectData
    if not func(ct.byref(inp), None, None, None, None, 1, ct.byref(out)):
        raise OSError('无法使用当前 Windows 账户读写密钥')
    try:
        return ct.string_at(out.data, out.size)
    finally:
        ct.windll.kernel32.LocalFree(out.data)

_TILE_RE = re.compile(r'下载图层瓦片\s+(\d+)/(\d+)')
_WRITE_RE = re.compile(r'写入第\s+(\d+)/(\d+)\s+幅\s*·\s*(\d+)/(\d+)\s+块')

def parse_progress(msg):
    m = _TILE_RE.search(msg)
    if m:
        done, total = int(m.group(1)), max(1, int(m.group(2)))
        return min(100.0, done * 100.0 / total)
    m = _WRITE_RE.search(msg)
    if m:
        idx, count = int(m.group(1)), max(1, int(m.group(2)))
        blk, total = int(m.group(3)), max(1, int(m.group(4)))
        return min(100.0, ((idx - 1) + blk / total) * 100.0 / count)
    return None

def main():
    enable_high_dpi()
    root = tk.Tk()
    root.title(f'Sat Hunter {VERSION} · 本地 GeoTIFF 下载器')
    icon_base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    icon_file = icon_base / 'sat_hunter.ico'
    if icon_file.is_file():
        try:
            root.iconbitmap(str(icon_file))
        except tk.TclError:
            pass

    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)
    frame.columnconfigure(1, weight=1)

    jobfile = tk.StringVar(value=sys.argv[1] if len(sys.argv) > 1 else '')
    folder = tk.StringVar(value=str(Path.home() / 'Downloads'))
    key = tk.StringVar()
    remember = tk.BooleanVar()
    status = tk.StringVar(value='点击「Chrome 框选」打开地图（支持全图源与行政区），也可导入 DWG / SHP 或已有任务。')
    progress_val = tk.DoubleVar(value=0.0)
    progress_pct = tk.StringVar(value='')

    keyfile = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'SatHunterLocal' / 'key.dpapi'
    if keyfile.exists():
        try:
            key.set(protect(keyfile.read_bytes(), True).decode())
            remember.set(True)
        except OSError:
            status.set('上次保存的密钥不可用，请重新输入')

    settings = keyfile.with_name("settings.json")
    try:
        config = json.loads(settings.read_text(encoding='utf8'))
    except (OSError, ValueError):
        config = {}

    def save():
        settings.parent.mkdir(parents=True, exist_ok=True)
        temp = settings.with_suffix('.tmp')
        temp.write_text(json.dumps(config), encoding='utf8')
        temp.replace(settings)

    def choose(var, path):
        if path:
            var.set(path)

    controls = []
    for row, (title, value, cmd) in enumerate([
        ('任务文件', jobfile, lambda: choose(jobfile, filedialog.askopenfilename(
            filetypes=[('Sat Hunter 任务', '*.satjob.json *.satregion *.json'), ('全部文件', '*.*')]))),
        ('输出目录', folder, lambda: choose(folder, filedialog.askdirectory()))]):
        ttk.Label(frame, text=title).grid(row=row, column=0, sticky='w')
        entry = ttk.Entry(frame, textvariable=value, width=57)
        entry.grid(row=row, column=1, sticky='ew', padx=8, pady=4)
        b = ttk.Button(frame, text='选择…', command=cmd)
        b.grid(row=row, column=2)
        controls.extend([entry, b])

    ttk.Label(frame, text='天地图服务端 tk').grid(row=2, column=0, sticky='w')
    entry = ttk.Entry(frame, textvariable=key, show='•')
    entry.grid(row=2, column=1, sticky='ew', padx=8)
    controls.append(entry)

    check = ttk.Checkbutton(frame, text='在此 Windows 账户记住密钥（框选网页将自动复用此密钥预览天地图）', variable=remember)
    check.grid(row=3, column=1, columnspan=2, sticky='w', padx=8, pady=(2, 0))
    controls.append(check)

    def forget():
        if not remember.get():
            keyfile.unlink(missing_ok=True)
    check.config(command=forget)

    options = ttk.LabelFrame(frame, text='本地导出设置', padding=10)
    options.grid(row=4, columnspan=3, sticky='ew', pady=8)
    options.columnconfigure(1, weight=1)

    def combo(row, label, items, default):
        ttk.Label(options, text=label).grid(row=row, column=0, sticky='w')
        field = ttk.Combobox(options, state='readonly', values=items, width=44)
        field.set(default)
        field.grid(row=row, column=1, padx=6, pady=3, sticky='ew')
        controls.append(field)
        return field

    systems = [f"{epsg} {name}" for epsg, name in SYSTEMS.items() if epsg != 3857]
    crs = combo(0, '输出坐标系', systems, config.get('output', '4326 WGS84'))
    sizes = ['单张', '4096', '8192', '16384']
    split = combo(1, '分幅边长（像素）', sizes, config.get('size', '8192'))
    policy = combo(2, '缓存模式', ['继续上次任务', '重新请求全部瓦片'], '继续上次任务')
    choices = ['下载成功后自动清理', '保留缓存，方便再次导出']
    retention = combo(3, '缓存管理', choices, choices[0 if config.get('cleanup', True) else 1])

    def remember_cleanup(event):
        config['cleanup'] = retention.current() == 0
        try:
            save()
        except OSError as exc:
            messagebox.showerror('未能保存缓存设置', str(exc))
    retention.bind('<<ComboboxSelected>>', remember_cleanup)

    recent = combo(4, '最近任务', [], '')
    def fill_history():
        recent['values'] = [item['label'] for item in config.get('history', [])]
    fill_history()

    def restore(event):
        item = config['history'][recent.current()]
        jobfile.set(item['source'])
        folder.set(item['folder'])
        crs.set(item['output'])
        split.set(item['size'])
        policy.current(0)
    recent.bind('<<ComboboxSelected>>', restore)

    def accept(job):
        path = settings.parent / (task_id(job) + '.satregion')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(job), encoding='utf8')
        jobfile.set(str(path))
        save()
        status.set('已导入范围，请选择输出坐标系和分幅大小')

    def redline():
        path = filedialog.askopenfilename(filetypes=[('规划范围', '*.dwg *.shp')])
        if path:
            import_area(root, Path(path), key.get().strip(), config, accept)
    cad = ttk.Button(options, text='导入 DWG / SHP', command=redline)
    cad.grid(row=0, column=2)
    controls.append(cad)

    def open_folder():
        if Path(folder.get()).is_dir():
            os.startfile(str(Path(folder.get()).resolve()))
    ttk.Button(options, text='打开目录', command=open_folder).grid(row=1, column=2)

    def launch_map():
        try:
            open_map(events, get_key=lambda: key.get().strip())
            status.set('请在网页上搜索行政区或画矩形，点击「发送到本地下载器」。')
        except OSError as exc:
            messagebox.showerror("无法打开网页", str(exc))
    ttk.Button(options, text='Chrome 框选', command=launch_map).grid(row=2, column=2)

    # Progress Bar Row
    prog_row = ttk.Frame(frame)
    prog_row.grid(row=6, column=0, columnspan=3, sticky='ew', pady=(10, 2))
    prog_row.columnconfigure(0, weight=1)
    pbar = ttk.Progressbar(prog_row, mode='determinate', maximum=100, variable=progress_val)
    pbar.grid(row=0, column=0, sticky='ew')
    ttk.Label(prog_row, textvariable=progress_pct, width=6, anchor='e').grid(row=0, column=1, padx=(6, 0))

    ttk.Label(frame, textvariable=status, wraplength=600).grid(row=7, column=0, columnspan=3, sticky='w', pady=(4, 4))

    events = queue.SimpleQueue()
    stop = threading.Event()
    active = False
    closing = False

    def start():
        nonlocal active
        try:
            path = Path(jobfile.get())
            if not path.is_file():
                raise ValueError('请选择网页任务或导入规划范围')
            job = read_job(path)
            dest = Path(folder.get())
            if not dest.is_dir():
                raise ValueError('请选择输出目录')
            token = key.get().strip()
            if job['provider'] == 'tianditu' and not token:
                raise ValueError('天地图本地任务需要服务器端 tk；其他图源可留空')
            epsg = int(crs.get().split()[0])
            size = int(split.get()) if split.current() else 0
            refresh = policy.current() == 1
            cleanup = retention.current() == 0
            layout, total = estimate(job, epsg, size)
            free = shutil.disk_usage(dest).free / 1024**3
            need = (layout.blocks * 262400 + total * 40000) / 1024**3
            prov_name = PROVIDERS[job['provider']][0]
            title_tag = f"{job['name']} · " if job.get('name') else ""
            label = f"{title_tag}{prov_name} Z{job['zoom']} {job['mode']} · {layout.width} × {layout.height} · {task_id(job)[:8]}"
            msg = (
                f"{label}\n"
                f"{total} 次图层请求（含已缓存） · {layout.count} 幅\n"
                f"预计占用 {need:.2f} GiB · 剩余 {free:.2f} GiB\n"
                f"{crs.get()} · {policy.get()}\n"
                f"{retention.get()}"
            )
            if refresh:
                msg += '\n将清空本任务的瓦片缓存，已导出成果保留。'
            if not messagebox.askokcancel('确认下载', msg + '\n保存至 ' + str(dest) + '\n取消可返回调整设置。', parent=root):
                return
            config.update(output=crs.get(), size=split.get(), cleanup=cleanup)
            item = dict(label=label, source=str(path.resolve()), folder=str(dest.resolve()), output=crs.get(), size=split.get())
            config['history'] = [item] + [v for v in config.get('history', []) if v['label'] != label][:19]
            save()
            fill_history()
            recent.current(0)
            policy.current(0)
            if remember.get() and token:
                keyfile.parent.mkdir(exist_ok=True, parents=True)
                keyfile.write_bytes(protect(token.encode()))
        except Exception as e:
            messagebox.showerror('无法开始', str(e))
            return

        active = True
        stop.clear()
        progress_val.set(0.0)
        progress_pct.set('0%')
        status.set('准备任务…')
        for widget in controls + [startbtn]:
            widget.state(['disabled'])
        cancel.state(['!disabled'])

        def worker():
            last = 0.0
            latest = ''
            def report(msg):
                nonlocal last, latest
                latest = msg
                if time.monotonic() - last > 0.15:
                    events.put(('progress', msg))
                    last = time.monotonic()
            try:
                target = run(job, dest, token, stop, report, epsg=epsg, size=size,
                             refresh=refresh, cleanup=cleanup)
                events.put(('done', f'{latest}\n已保存：{target}'))
            except Stopped:
                events.put(('paused', '已暂停。选择同一任务和输出目录，即可继续。'))
            except Exception as e:
                events.put(('error', str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def pause():
        stop.set()
        status.set('正在收尾，请稍候…')
        cancel.state(['disabled'])

    def close():
        nonlocal closing
        if active:
            closing = True
            pause()
        else:
            root.destroy()

    def poll():
        nonlocal active
        while not events.empty():
            kind, msg = events.get()
            if kind == 'selection':
                job, receipt = msg
                if not receipt.set_running_or_notify_cancel():
                    continue
                if active or closing or root.grab_current() is not None:
                    receipt.set_result(409)
                    continue
                try:
                    accept(job)
                except OSError as exc:
                    receipt.set_result(500)
                    status.set(str(exc))
                    continue
                receipt.set_result(204)
                source = PROVIDERS[job['provider']][0]
                content = {'both': '影像＋道路地名', 'labels': '仅注记', 'base': '纯影像'}[job['mode']]
                area_tag = f" ({job['name']})" if job.get('name') else ""
                recent.set('')
                status.set(f'已接收 {source}{area_tag} · Z{job["zoom"]} · {content}。取消确认后可调整导出设置。')
                root.deiconify()
                root.lift()
                root.attributes('-topmost', True)
                root.after(400, lambda: root.attributes('-topmost', False))
                if job['provider'] == 'tianditu' and not key.get().strip():
                    status.set('已接收天地图范围。请填写服务器端 tk，再点「开始 / 继续下载」。')
                else:
                    start()
            elif kind == 'progress':
                if not stop.is_set():
                    status.set(msg)
                    pct = parse_progress(msg)
                    if pct is not None:
                        progress_val.set(pct)
                        progress_pct.set(f'{pct:.0f}%')
            else:
                active = False
                status.set(msg)
                if kind == 'done':
                    progress_val.set(100.0)
                    progress_pct.set('100%')
                else:
                    progress_val.set(0.0)
                    progress_pct.set('')
                if closing:
                    root.destroy()
                    return
                for widget in controls + [startbtn]:
                    widget.state(['!disabled'])
                cancel.state(['disabled'])
                if kind == 'error':
                    messagebox.showerror('任务未完成（已下载瓦片保留）', msg)
        root.after(150, poll)

    startbtn = ttk.Button(frame, text='开始 / 继续下载', command=start)
    startbtn.grid(row=5, column=1, sticky='e')
    cancel = ttk.Button(frame, text='暂停', command=pause)
    cancel.grid(row=5, column=2)
    cancel.state(['disabled'])
    root.protocol('WM_DELETE_WINDOW', close)
    root.after(150, poll)
    root.mainloop()

if __name__ == '__main__':
    main()
