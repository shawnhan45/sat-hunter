import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
import shapely
from PIL import Image, ImageTk, ImageDraw

from boundary import SYSTEMS, make_job, read_shapes
from grid import pixel, offset
from download import download_tile

def preview(job, key, fetch=download_tile):
    west,south,east,north = job['bounds']
    for z in range(job['zoom'],2,-1):
        world = 256*2**z
        left,top = pixel(west,north,world)
        right,bottom = pixel(east,south,world)
        if right-left <= 440 and bottom-top <= 300:
            break
    x0,y0 = int((left+right)/2)-250,int((top+bottom)/2)-180
    canvas = Image.new('RGB',(500,360),'#dedede')
    def load(tile):
        x,y = tile
        data = fetch(dict(job,zoom=z),x,y,'base',key,threading.Event())
        return Image.open(BytesIO(data)).convert('RGB')
    tiles = [(x,y) for x in range(x0//256,(x0+499)//256+1)
                   for y in range(y0//256,(y0+359)//256+1)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (x,y),image in zip(tiles,pool.map(load,tiles)):
            canvas.paste(image,(x*256-x0,y*256-y0))
    draw = ImageDraw.Draw(canvas)
    area = shapely.from_wkb(bytes.fromhex(job['outline']))
    for part in shapely.get_parts(area):
        for ring in shapely.get_rings(part):
            points = shapely.get_coordinates(ring)
            x,y = pixel(points[:,0],points[:,1],world)
            if job['correctGcj']:
                dx,dy = offset(x,y,world)
                x,y = x+dx,y+dy
            draw.line(list(zip(x-x0,y-y0)),fill='#ff4040',width=3)
    return canvas

def import_area(root,path,key,config,accept):
    win = tk.Toplevel(root)
    win.title('导入规划红线 · '+path.name)
    win.grab_set()
    pane = ttk.Frame(win,padding=14)
    pane.pack()
    info = tk.StringVar(value='正在通过 ArcGIS 读取闭合红线，请稍候…')
    ttk.Label(pane,textvariable=info,wraplength=450).grid(row=0,column=0,columnspan=2,pady=6)
    events = queue.SimpleQueue()
    def background(func,callback):
        def work():
            try:
                events.put((callback,func()))
            except Exception as exc:
                events.put((None,str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def poll():
        if not events.empty():
            callback,value = events.get()
            if callback:
                callback(value)
            else:
                info.set(value)
        win.after(150,poll)

    def show(data):
        records = data['items']
        layers = sorted({r[0] for r in records})
        info.set(f'共 {len(records)} 个范围，可按 Ctrl 多选。请核对图纸坐标系和单位。')
        def combo(row,label,values,default):
            ttk.Label(pane,text=label).grid(row=row,column=0,sticky='w')
            field = ttk.Combobox(pane,values=values,state='readonly',width=34)
            field.set(default)
            field.grid(row=row,column=1,pady=3,sticky='ew')
            return field
        layer = combo(1,'图层',layers,layers[0])
        features = tk.Listbox(pane,selectmode='extended',height=7,exportselection=False)
        features.grid(row=2,column=0,columnspan=2,sticky='ew')
        filtered = []
        def update(event=None):
            filtered[:] = [r for r in records if r[0]==layer.get()]
            features.delete(0,'end')
            for record in filtered:
                area = shapely.from_wkb(bytes.fromhex(record[2])).area
                features.insert('end',f'编号 {record[1]}    图纸面积 {area:,.8g} 平方图纸单位')
            features.selection_set(0)
        update()
        layer.bind('<<ComboboxSelected>>',update)
        systems = [f'{code} {name}' for code,name in SYSTEMS.items()]
        code = data['epsg'] or config.get('src',4526)
        source = combo(3,'原始坐标系',systems,next((s for s in systems if s.startswith(str(code)+' ')),'请选择'))
        distance = ttk.Combobox(pane,values=['0','100','500','1000'])
        distance.set('0')
        ttk.Label(pane,text='向外扩展（米）').grid(row=4,column=0)
        distance.grid(row=4,column=1,sticky='ew')
        clip = combo(5,'范围',['按红线裁剪','外接矩形'],'按红线裁剪')
        base = combo(6,'影像',['高德','天地图'],'高德')
        mode = combo(7,'下载内容',['影像＋道路地名','纯卫星影像','仅透明注记'],'影像＋道路地名')
        zoom = combo(8,'级别',list(range(6,19)),18)
        display = ttk.Label(pane)
        display.grid(row=0,column=2,rowspan=10,padx=10)
        def build():
            return make_job([filtered[i] for i in features.curselection()],int(source.get().split()[0]),
                            float(distance.get()),clip.current()==0,['gaode_vector','tianditu'][base.current()],
                            ['both','base','labels'][mode.current()],int(zoom.get()))
        def action(view):
            try:
                job = build()
                if not view:
                    config['src'] = int(source.get().split()[0])
                    accept(job)
                    win.destroy()
                    return
                if base.current()==1 and not key:
                    raise ValueError('请先在下载器填写天地图密钥')
                info.set('正在获取底图…')
                def draw(image):
                    if job != build():
                        info.set('选项有变化，请重新预览')
                        return
                    display.image = ImageTk.PhotoImage(image)
                    display.configure(image=display.image)
                    info.set('红线为本次范围，修改选项后请重新预览')
                background(lambda:preview(job,key),draw)
            except Exception as exc:
                messagebox.showerror('请检查范围',str(exc),parent=win)
        ttk.Button(pane,text='地图预览',command=lambda:action(True)).grid(row=9,column=0,pady=8)
        ttk.Button(pane,text='使用此范围',command=lambda:action(False)).grid(row=9,column=1)
    background(lambda:read_shapes(path),show)
    poll()
