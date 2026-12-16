"""Exercise the desktop button and loopback handoff without starting a real download."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit
import webmap

task = dict(version=1,selection="rectangle",bounds=[113.7,22.85,113.86,22.96],
            zoom=17,provider="gaode_vector",correctGcj=True,mode="both")
responses = []
dialogs = []
errors = []
opener = build_opener(ProxyHandler({}))

def submit(url):
    origin = url.split("/#")[0]
    token = urlsplit(url).fragment.split("=")[1]
    for payload,session in [(task,"stale"),(dict(task,key="unexpected"),token),(task,token)]:
        req = Request(origin+"/api/selection",data=json.dumps(payload).encode(),headers={
            "Content-Type":"application/json","Origin":origin,"X-Sat-Session":session})
        try:
            with opener.open(req,timeout=10) as response:
                responses.append(response.status)
        except HTTPError as exc:
            responses.append(exc.code)

def launch(command):
    assert command[0].lower().endswith("chrome.exe")
    threading.Thread(target=submit,args=(command[-1],),daemon=True).start()

def widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from widgets(child)

loop = tk.Tk.mainloop
def mainloop(root):
    root.withdraw()
    root.deiconify = lambda: None
    root.attributes = lambda *args: None
    button = next(w for w in widgets(root) if w.winfo_class()=="TButton" and w.cget("text")=="Chrome 框选")
    root.after(10,button.invoke)
    def check():
        if dialogs or errors:
            root.destroy()
        else:
            root.after(100,check)
    root.after(100,check)
    root.after(15000,root.destroy)
    loop(root)

with tempfile.TemporaryDirectory() as temp:
    os.environ["LOCALAPPDATA"] = temp
    tk.Tk.mainloop = mainloop
    webmap.subprocess.Popen = launch
    messagebox.askokcancel = lambda title,msg,**kwargs: dialogs.append(msg) or False
    messagebox.showerror = lambda title,msg,**kwargs: errors.append(msg)
    runpy.run_path("desktop/gui.pyw",run_name="__main__")
    assert responses == [403,400,204], (responses,errors)
    assert len(dialogs)==1 and "Z17" in dialogs[0] and "下载成功后自动清理" in dialogs[0], (dialogs,errors)
    saved = next(Path(temp).rglob("*.satregion"))
    assert json.loads(saved.read_text())==task
    print("PASS Chrome command, session, schema, desktop receipt, confirmation and stored range")
