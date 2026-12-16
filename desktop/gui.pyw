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
import webbrowser

from download import PROVIDERS, Stopped, estimate, read_job, run, task_id
from webmap import open_map

VERSION = '2.0.4'
TDT_CONSOLE_URL = 'https://console.tianditu.gov.cn/api/key'

OUTPUT_SYSTEMS = {
    4526: 'CGCS2000 38带',
    4547: 'CGCS2000 114°',
    4490: 'CGCS2000 经纬度',
    4326: 'WGS84',
}

BG_APP = '#F1F5F9'
BG_CARD = '#FFFFFF'
BG_BANNER = '#F8FAFC'
BG_BANNER_OK = '#EFF6FF'
BORDER = '#E2E8F0'
BORDER_OK = '#BFDBFE'
TEXT_MAIN = '#0F172A'
TEXT_MUTED = '#64748B'
ACCENT = '#2563EB'
ACCENT_HOVER = '#1D4ED8'
ACCENT_PRESSED = '#1E40AF'

MODE_LABELS = {
    'both': '影像＋路网注记',
    'base': '纯卫星影像',
    'labels': '仅透明注记',
}

CACHE_POLICIES = [
    ('继续续传 · 完成后自动清理缓存', False, True),
    ('继续续传 · 保留缓存方便再次导出', False, False),
    ('重新下载全部瓦片 · 完成后清理', True, True),
]

SIZE_OPTIONS = [
    ('8192 像素（ArcGIS 推荐）', 8192),
    ('4096 像素（轻量分幅）', 4096),
    ('16384 像素（大单幅）', 16384),
    ('单张不分幅', 0),
]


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


def configure_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass

    font_ui = ('Microsoft YaHei UI', 9)
    font_bold = ('Microsoft YaHei UI', 9, 'bold')
    font_btn = ('Microsoft YaHei UI', 10, 'bold')

    style.configure('.', font=font_ui, background=BG_CARD, foreground=TEXT_MAIN)
    style.configure('App.TFrame', background=BG_APP)
    style.configure('Card.TFrame', background=BG_CARD)
    style.configure('Banner.TFrame', background=BG_BANNER)
    style.configure('BannerOk.TFrame', background=BG_BANNER_OK)

    style.configure('Title.TLabel', background=BG_APP, foreground=TEXT_MAIN, font=('Microsoft YaHei UI', 13, 'bold'))
    style.configure('Badge.TLabel', background='#DBEAFE', foreground='#1D4ED8', font=('Microsoft YaHei UI', 8, 'bold'), padding=(6, 2))
    style.configure('Section.TLabel', background=BG_CARD, foreground=TEXT_MAIN, font=('Microsoft YaHei UI', 10, 'bold'))
    style.configure('Field.TLabel', background=BG_CARD, foreground='#475569', font=('Microsoft YaHei UI', 9))
    style.configure('Hint.TLabel', background=BG_CARD, foreground=TEXT_MUTED, font=('Microsoft YaHei UI', 8))
    style.configure('Status.TLabel', background=BG_APP, foreground='#334155', font=('Microsoft YaHei UI', 9))
    style.configure('Pct.TLabel', background=BG_APP, foreground=ACCENT, font=font_bold)

    style.configure('BannerTitle.TLabel', background=BG_BANNER, foreground='#475569', font=font_bold)
    style.configure('BannerSub.TLabel', background=BG_BANNER, foreground=TEXT_MUTED, font=('Microsoft YaHei UI', 8))
    style.configure('BannerOkTitle.TLabel', background=BG_BANNER_OK, foreground='#1E3A8A', font=font_bold)
    style.configure('BannerOkSub.TLabel', background=BG_BANNER_OK, foreground='#3B82F6', font=('Microsoft YaHei UI', 8))

    style.configure('Primary.TButton',
                    background=ACCENT, foreground='#FFFFFF', font=font_btn,
                    borderwidth=0, focusthickness=0, padding=(14, 9))
    style.map('Primary.TButton',
              background=[('disabled', '#CBD5E1'), ('pressed', ACCENT_PRESSED), ('active', ACCENT_HOVER)],
              foreground=[('disabled', '#64748B'), ('!disabled', '#FFFFFF')])

    style.configure('Secondary.TButton',
                    background='#FFFFFF', foreground=TEXT_MAIN, font=font_ui,
                    bordercolor='#CBD5E1', lightcolor='#FFFFFF', darkcolor='#FFFFFF',
                    borderwidth=1, focusthickness=0, padding=(10, 7))
    style.map('Secondary.TButton',
              background=[('disabled', '#F1F5F9'), ('pressed', '#E2E8F0'), ('active', '#F8FAFC')],
              foreground=[('disabled', '#94A3B8')])

    style.configure('Small.TButton',
                    background='#F8FAFC', foreground='#334155', font=('Microsoft YaHei UI', 8),
                    bordercolor='#CBD5E1', borderwidth=1, focusthickness=0, padding=(8, 4))
    style.map('Small.TButton',
              background=[('disabled', '#F1F5F9'), ('active', '#EFF6FF')],
              foreground=[('disabled', '#94A3B8'), ('active', ACCENT)])

    style.configure('Link.TButton',
                    background=BG_CARD, foreground=ACCENT, font=('Microsoft YaHei UI', 8, 'bold'),
                    borderwidth=0, focusthickness=0, padding=(4, 1))
    style.map('Link.TButton',
              background=[('active', '#EFF6FF')],
              foreground=[('active', ACCENT_HOVER)])

    style.configure('Card.TCheckbutton', background=BG_CARD, foreground='#475569', font=('Microsoft YaHei UI', 8))
    style.map('Card.TCheckbutton', background=[('active', BG_CARD)])

    style.configure('Modern.TEntry',
                    fieldbackground='#F8FAFC', foreground=TEXT_MAIN,
                    bordercolor='#CBD5E1', lightcolor='#F8FAFC', darkcolor='#CBD5E1',
                    padding=(6, 5))
    style.map('Modern.TEntry', bordercolor=[('focus', ACCENT)])

    style.configure('Modern.TCombobox',
                    fieldbackground='#F8FAFC', background='#F8FAFC', foreground=TEXT_MAIN,
                    bordercolor='#CBD5E1', arrowcolor='#475569', padding=(6, 4))
    style.map('Modern.TCombobox',
              fieldbackground=[('readonly', '#F8FAFC')],
              bordercolor=[('focus', ACCENT)])

    style.configure('Modern.Horizontal.TProgressbar',
                    troughcolor='#E2E8F0', background=ACCENT,
                    bordercolor='#E2E8F0', lightcolor=ACCENT, darkcolor=ACCENT, thickness=7)


def make_card(parent):
    outer = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, bd=0)
    inner = ttk.Frame(outer, style='Card.TFrame', padding=(14, 12))
    inner.pack(fill='both', expand=True)
    return outer, inner


def main():
    enable_high_dpi()
    root = tk.Tk()
    root.title(f'Sat Hunter {VERSION} · 本地 GeoTIFF 下载器')
    root.configure(bg=BG_APP)
    root.minsize(600, 480)
    configure_styles(root)

    icon_base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    icon_file = icon_base / 'sat_hunter.ico'
    if icon_file.is_file():
        try:
            root.iconbitmap(str(icon_file))
        except tk.TclError:
            pass

    app = ttk.Frame(root, style='App.TFrame', padding=(16, 14))
    app.pack(fill='both', expand=True)
    app.columnconfigure(0, weight=1)

    # Header
    header = ttk.Frame(app, style='App.TFrame')
    header.grid(row=0, column=0, sticky='ew', pady=(0, 10))
    ttk.Label(header, text='Sat-Hunter 本地下载器', style='Title.TLabel').pack(side='left')
    ttk.Label(header, text=f'v{VERSION}', style='Badge.TLabel').pack(side='left', padx=(8, 0))

    # State variables
    current_job_path = {'path': Path(sys.argv[1]) if len(sys.argv) > 1 else None}
    current_job_data = {'job': None}
    folder = tk.StringVar(value=str(Path.home() / 'Downloads'))
    key = tk.StringVar()
    remember = tk.BooleanVar()
    show_key = tk.BooleanVar(value=False)
    status = tk.StringVar(value='就绪 — 点击上方「打开地图框选范围」在浏览器中选区，发送后自动同步至此。')
    progress_val = tk.DoubleVar(value=0.0)
    progress_pct = tk.StringVar(value='')

    keyfile = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'SatHunterLocal' / 'key.dpapi'
    if keyfile.exists():
        try:
            key.set(protect(keyfile.read_bytes(), True).decode())
            remember.set(True)
        except OSError:
            status.set('上次保存的天地图密钥不可用，请重新输入')

    settings = keyfile.with_name('settings.json')
    try:
        config = json.loads(settings.read_text(encoding='utf8'))
    except (OSError, ValueError):
        config = {}

    if config.get('folder') and Path(config['folder']).is_dir():
        folder.set(config['folder'])

    def save():
        settings.parent.mkdir(parents=True, exist_ok=True)
        temp = settings.with_suffix('.tmp')
        temp.write_text(json.dumps(config), encoding='utf8')
        temp.replace(settings)

    controls = []

    # ── Card 1: 选区来源（最上方直接地图框选，后台自动传任务） ──
    card1_outer, card1 = make_card(app)
    card1_outer.grid(row=1, column=0, sticky='ew', pady=(0, 10))
    card1.columnconfigure(0, weight=1)

    ttk.Label(card1, text='1. 选择下载范围', style='Section.TLabel').grid(row=0, column=0, sticky='w', pady=(0, 8))

    action_bar = ttk.Frame(card1, style='Card.TFrame')
    action_bar.grid(row=1, column=0, sticky='ew')
    action_bar.columnconfigure(0, weight=1)

    def launch_map():
        try:
            open_map(events, get_key=lambda: key.get().strip())
            status.set('已打开浏览器地图：选好行政区或画好矩形后，点「发送到本地下载器」即可自动传回。')
        except OSError as exc:
            messagebox.showerror('无法打开网页', str(exc), parent=root)

    map_btn = ttk.Button(action_bar, text='打开地图框选范围', style='Primary.TButton', command=launch_map)
    map_btn.grid(row=0, column=0, sticky='ew')

    # Current task summary banner (no raw file path!)
    banner_outer = tk.Frame(card1, bg=BG_BANNER, highlightbackground=BORDER, highlightthickness=1, bd=0)
    banner_outer.grid(row=2, column=0, sticky='ew', pady=(10, 0))
    banner_inner = ttk.Frame(banner_outer, style='Banner.TFrame', padding=(10, 8))
    banner_inner.pack(fill='both', expand=True)

    task_title_var = tk.StringVar(value='尚未接收下载范围')
    task_sub_var = tk.StringVar(value='点击上方蓝色按钮在浏览器中直观选区，发送后将自动在后台同步至此')
    task_title_lbl = ttk.Label(banner_inner, textvariable=task_title_var, style='BannerTitle.TLabel')
    task_title_lbl.pack(anchor='w')
    task_sub_lbl = ttk.Label(banner_inner, textvariable=task_sub_var, style='BannerSub.TLabel')
    task_sub_lbl.pack(anchor='w', pady=(2, 0))

    # ── Card 2: 导出与保存设置 ──
    card2_outer, card2 = make_card(app)
    card2_outer.grid(row=2, column=0, sticky='ew', pady=(0, 10))
    card2.columnconfigure(0, weight=1)
    card2.columnconfigure(1, weight=1)

    ttk.Label(card2, text='2. 导出与保存设置', style='Section.TLabel').grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 8))

    # Output directory row
    dir_row = ttk.Frame(card2, style='Card.TFrame')
    dir_row.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(0, 8))
    dir_row.columnconfigure(1, weight=1)
    ttk.Label(dir_row, text='输出目录', style='Field.TLabel').grid(row=0, column=0, sticky='w')
    dir_entry = ttk.Entry(dir_row, textvariable=folder, style='Modern.TEntry')
    dir_entry.grid(row=0, column=1, sticky='ew', padx=(8, 6))

    def choose_dir():
        chosen = filedialog.askdirectory(parent=root, initialdir=folder.get())
        if chosen:
            folder.set(chosen)
            config['folder'] = chosen
            try:
                save()
            except OSError:
                pass

    def open_folder():
        if Path(folder.get()).is_dir():
            os.startfile(str(Path(folder.get()).resolve()))

    dir_btn = ttk.Button(dir_row, text='更改…', style='Small.TButton', command=choose_dir)
    dir_btn.grid(row=0, column=2, padx=(0, 4))
    open_btn = ttk.Button(dir_row, text='打开', style='Small.TButton', command=open_folder)
    open_btn.grid(row=0, column=3)
    controls.extend([dir_entry, dir_btn])

    # 2-column settings grid: CRS + Sheet size
    systems = [f"{epsg} {name}" for epsg, name in OUTPUT_SYSTEMS.items()]
    ttk.Label(card2, text='输出坐标系', style='Field.TLabel').grid(row=2, column=0, sticky='w', pady=(0, 2))
    ttk.Label(card2, text='分幅边长', style='Field.TLabel').grid(row=2, column=1, sticky='w', padx=(10, 0), pady=(0, 2))

    crs = ttk.Combobox(card2, state='readonly', values=systems, style='Modern.TCombobox')
    crs.set(config.get('output', '4326 WGS84'))
    crs.grid(row=3, column=0, sticky='ew', pady=(0, 8))

    size_labels = [item[0] for item in SIZE_OPTIONS]
    saved_size = config.get('size', '8192')
    default_size_label = next((lbl for lbl, px in SIZE_OPTIONS if str(px) == str(saved_size) or lbl == saved_size), size_labels[0])
    split = ttk.Combobox(card2, state='readonly', values=size_labels, style='Modern.TCombobox')
    split.set(default_size_label)
    split.grid(row=3, column=1, sticky='ew', padx=(10, 0), pady=(0, 8))

    # Cache policy (unified single dropdown)
    ttk.Label(card2, text='续传与缓存策略', style='Field.TLabel').grid(row=4, column=0, columnspan=2, sticky='w', pady=(0, 2))
    policy_labels = [item[0] for item in CACHE_POLICIES]
    default_policy = policy_labels[0 if config.get('cleanup', True) else 1]
    cache_combo = ttk.Combobox(card2, state='readonly', values=policy_labels, style='Modern.TCombobox')
    cache_combo.set(default_policy)
    cache_combo.grid(row=5, column=0, columnspan=2, sticky='ew', pady=(0, 8))

    def remember_cache_choice(_event=None):
        idx = cache_combo.current()
        if idx in (0, 1):
            config['cleanup'] = CACHE_POLICIES[idx][2]
            try:
                save()
            except OSError:
                pass
    cache_combo.bind('<<ComboboxSelected>>', remember_cache_choice)

    # Tianditu key row
    def show_tdt_guide():
        dlg = tk.Toplevel(root)
        dlg.title('天地图服务端密钥 (tk) 申请指引')
        dlg.configure(bg=BG_APP)
        dlg.resizable(False, False)
        dlg.transient(root)
        dlg.grab_set()
        if icon_file.is_file():
            try:
                dlg.iconbitmap(str(icon_file))
            except tk.TclError:
                pass
        wrap = ttk.Frame(dlg, style='App.TFrame', padding=14)
        wrap.pack(fill='both', expand=True)
        card_out, card_in = make_card(wrap)
        card_out.pack(fill='both', expand=True)
        ttk.Label(card_in, text='如何申请天地图服务端 tk？', style='Section.TLabel').pack(anchor='w', pady=(0, 8))
        tips = (
            '1. 前往天地图开发者控制台（console.tianditu.gov.cn）免费注册并登录，点击「创建新应用」。\n\n'
            '2. 应用类型务必选择「服务端」（若误选「浏览器端」，本地下载瓦片时会返回 403 拒绝访问）。\n\n'
            '3. IP 白名单可留空；创建完成后复制生成的 tk 粘贴到主界面并勾选「记住密钥」。\n\n'
            '4. 从本程序点击「打开地图框选范围」时，浏览器会自动通过本地代理复用此密钥预览天地图，无需再单独申请浏览器端密钥。'
        )
        ttk.Label(card_in, text=tips, style='Field.TLabel', wraplength=440, justify='left').pack(anchor='w')
        btns = ttk.Frame(wrap, style='App.TFrame')
        btns.pack(fill='x', pady=(10, 0))
        ttk.Button(
            btns,
            text='打开天地图控制台 ↗',
            style='Primary.TButton',
            command=lambda: webbrowser.open(TDT_CONSOLE_URL),
        ).pack(side='left')
        ttk.Button(btns, text='我知道了', style='Secondary.TButton', command=dlg.destroy).pack(side='right')
        dlg.bind('<Escape>', lambda _e: dlg.destroy())
        dlg.update_idletasks()
        rx = root.winfo_rootx() + (root.winfo_width() - dlg.winfo_width()) // 2
        ry = root.winfo_rooty() + (root.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f'+{max(0, rx)}+{max(0, ry)}')

    tdt_head = ttk.Frame(card2, style='Card.TFrame')
    tdt_head.grid(row=6, column=0, columnspan=2, sticky='ew', pady=(2, 2))
    ttk.Label(tdt_head, text='天地图服务端 tk（仅天地图必填）', style='Field.TLabel').pack(side='left')
    ttk.Button(tdt_head, text='? 申请指引', style='Link.TButton', command=show_tdt_guide).pack(side='left', padx=(6, 0))
    remember_chk = ttk.Checkbutton(tdt_head, text='记住密钥', variable=remember, style='Card.TCheckbutton')
    remember_chk.pack(side='right')

    def forget():
        if not remember.get():
            keyfile.unlink(missing_ok=True)
    remember_chk.config(command=forget)

    tdt_row = ttk.Frame(card2, style='Card.TFrame')
    tdt_row.grid(row=7, column=0, columnspan=2, sticky='ew')
    tdt_row.columnconfigure(0, weight=1)
    key_entry = ttk.Entry(tdt_row, textvariable=key, show='•', style='Modern.TEntry')
    key_entry.grid(row=0, column=0, sticky='ew', padx=(0, 6))

    def toggle_key_vis():
        show_key.set(not show_key.get())
        key_entry.config(show='' if show_key.get() else '•')
        vis_btn.config(text='隐藏' if show_key.get() else '显示')

    vis_btn = ttk.Button(tdt_row, text='显示', style='Small.TButton', command=toggle_key_vis)
    vis_btn.grid(row=0, column=1)

    controls.extend([crs, split, cache_combo, key_entry, remember_chk])

    # Helper to refresh the human-readable Task Summary Banner
    def refresh_task_banner():
        job = current_job_data['job']
        if not job:
            banner_outer.configure(bg=BG_BANNER, highlightbackground=BORDER)
            banner_inner.configure(style='Banner.TFrame')
            task_title_lbl.configure(style='BannerTitle.TLabel')
            task_sub_lbl.configure(style='BannerSub.TLabel')
            task_title_var.set('尚未接收下载范围')
            task_sub_var.set('点击上方蓝色按钮在浏览器中直观选区，发送后将自动在后台同步至此')
            return
        prov_name = PROVIDERS[job['provider']][0]
        mode_name = MODE_LABELS[job['mode']] if PROVIDERS[job['provider']][1] else '纯影像'
        area_name = job.get('name') or ('多边形裁剪区' if 'outline' in job else '矩形框选区')
        banner_outer.configure(bg=BG_BANNER_OK, highlightbackground=BORDER_OK)
        banner_inner.configure(style='BannerOk.TFrame')
        task_title_lbl.configure(style='BannerOkTitle.TLabel')
        task_sub_lbl.configure(style='BannerOkSub.TLabel')
        task_title_var.set(f'✓ 已就绪：{area_name} · {prov_name} · Z{job["zoom"]} · {mode_name}')
        try:
            epsg = int(crs.get().split()[0])
            size_px = SIZE_OPTIONS[max(0, split.current())][1]
            layout, total = estimate(job, epsg, size_px)
            need = (layout.blocks * 262400 + total * 40000) / 1024**3
            task_sub_var.set(f'输出尺寸 {layout.width:,} × {layout.height:,} px · {layout.count} 幅 · {total:,} 次瓦片请求 · 预计 {need:.2f} GiB')
        except Exception as exc:
            task_sub_var.set(f'当前坐标系/范围提示：{exc}')

    crs.bind('<<ComboboxSelected>>', lambda _e: refresh_task_banner())
    split.bind('<<ComboboxSelected>>', lambda _e: refresh_task_banner())

    def set_active_job(path, job):
        current_job_path['path'] = path
        current_job_data['job'] = job
        refresh_task_banner()

    def accept_job_dict(job):
        path = settings.parent / (task_id(job) + '.satregion')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(job), encoding='utf8')
        set_active_job(path, job)
        save()

    if current_job_path['path'] and current_job_path['path'].is_file():
        try:
            set_active_job(current_job_path['path'], read_job(current_job_path['path']))
        except Exception as exc:
            status.set(f'启动参数任务无效：{exc}')

    # ── Bottom Progress & Action Bar ──
    prog_row = ttk.Frame(app, style='App.TFrame')
    prog_row.grid(row=3, column=0, sticky='ew', pady=(2, 4))
    prog_row.columnconfigure(0, weight=1)
    pbar = ttk.Progressbar(prog_row, mode='determinate', maximum=100, variable=progress_val,
                           style='Modern.Horizontal.TProgressbar')
    pbar.grid(row=0, column=0, sticky='ew')
    ttk.Label(prog_row, textvariable=progress_pct, width=5, anchor='e', style='Pct.TLabel').grid(row=0, column=1, padx=(8, 0))

    ttk.Label(app, textvariable=status, wraplength=580, style='Status.TLabel').grid(row=4, column=0, sticky='w', pady=(0, 10))

    footer = ttk.Frame(app, style='App.TFrame')
    footer.grid(row=5, column=0, sticky='ew')
    footer.columnconfigure(0, weight=1)

    events = queue.SimpleQueue()
    stop = threading.Event()
    active = False
    closing = False

    def start():
        nonlocal active
        try:
            path = current_job_path['path']
            if not path or not path.is_file():
                raise ValueError('请先点击「打开地图框选范围」在浏览器中选择区域并发送到本地下载器')
            job = read_job(path)
            dest = Path(folder.get())
            if not dest.is_dir():
                raise ValueError('请选择有效的输出目录')
            token = key.get().strip()
            if job['provider'] == 'tianditu' and not token:
                raise ValueError('天地图本地任务需要服务端 tk；其他图源可留空')
            epsg = int(crs.get().split()[0])
            size = SIZE_OPTIONS[max(0, split.current())][1]
            _, refresh, cleanup = CACHE_POLICIES[max(0, cache_combo.current())]
            layout, total = estimate(job, epsg, size)
            free = shutil.disk_usage(dest).free / 1024**3
            need = (layout.blocks * 262400 + total * 40000) / 1024**3
            prov_name = PROVIDERS[job['provider']][0]
            area_name = job.get('name') or ('多边形裁剪区' if 'outline' in job else '矩形框选区')
            msg = (
                f"范围：{area_name}（{prov_name} · Z{job['zoom']}）\n"
                f"输出：{layout.width:,} × {layout.height:,} px · 共 {layout.count} 幅\n"
                f"瓦片：{total:,} 次图层请求 · 预计 {need:.2f} GiB（磁盘剩余 {free:.2f} GiB）\n"
                f"设置：{crs.get()} · {cache_combo.get()}\n"
                f"目录：{dest}"
            )
            if refresh:
                msg += '\n注：将清空本任务旧瓦片缓存并重新请求。'
            if not messagebox.askokcancel('确认开始下载', msg + '\n\n点击「取消」可返回调整坐标系或目录。', parent=root):
                return
            config.update(output=crs.get(), size=str(size), cleanup=cleanup, folder=str(dest.resolve()))
            save()
            if refresh:
                cache_combo.current(0 if cleanup else 1)
            if remember.get() and token:
                keyfile.parent.mkdir(exist_ok=True, parents=True)
                keyfile.write_bytes(protect(token.encode()))
        except Exception as e:
            messagebox.showerror('无法开始', str(e), parent=root)
            return

        active = True
        stop.clear()
        progress_val.set(0.0)
        progress_pct.set('0%')
        status.set('正在准备任务…')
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
                events.put(('paused', '已暂停。保持相同设置再次点击「开始 / 继续下载」即可续传。'))
            except Exception as e:
                events.put(('error', str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def pause():
        stop.set()
        status.set('正在收尾保存进度，请稍候…')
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
                    accept_job_dict(job)
                except OSError as exc:
                    receipt.set_result(500)
                    status.set(str(exc))
                    continue
                receipt.set_result(204)
                source = PROVIDERS[job['provider']][0]
                area_tag = f" ({job['name']})" if job.get('name') else ""
                status.set(f'已从浏览器接收：{source}{area_tag} · Z{job["zoom"]}。')
                root.deiconify()
                root.lift()
                root.attributes('-topmost', True)
                root.after(400, lambda: root.attributes('-topmost', False))
                if job['provider'] == 'tianditu' and not key.get().strip():
                    status.set('已接收天地图范围。请填写下方服务端 tk，再点击「开始 / 继续下载」。')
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
                    messagebox.showerror('任务未完成（已下载瓦片保留）', msg, parent=root)
        root.after(150, poll)

    startbtn = ttk.Button(footer, text='开始 / 继续下载', style='Primary.TButton', command=start)
    startbtn.grid(row=0, column=0, sticky='ew', padx=(0, 8))
    cancel = ttk.Button(footer, text='暂停', style='Secondary.TButton', command=pause)
    cancel.grid(row=0, column=1)
    cancel.state(['disabled'])

    root.protocol('WM_DELETE_WINDOW', close)
    root.after(150, poll)
    root.mainloop()


if __name__ == '__main__':
    main()
