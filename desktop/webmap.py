"""Serve the map and receive selected rectangles on this computer."""
from concurrent.futures import Future, TimeoutError
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import webbrowser
import winreg

from download import validate_job

_server = None

def chrome_path():
    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, key) as entry:
                path = Path(winreg.QueryValueEx(entry, '')[0].strip('"'))
                if path.is_file():
                    return path
        except OSError:
            pass
    for name in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
        if os.getenv(name):
            path = Path(os.environ[name])/'Google/Chrome/Application/chrome.exe'
            if path.is_file():
                return path
    return None

class MapServer(ThreadingHTTPServer):
    # On Windows two HTTPServer instances can otherwise share the same port.
    allow_reuse_address = False
    allow_reuse_port = False

class MapHandler(SimpleHTTPRequestHandler):
    def __init__(self,*args):
        super().__init__(*args,directory=str(map_directory()))

    def log_message(self,*args):
        pass

    def list_directory(self,path):
        self.send_error(404)

    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        super().end_headers()

    def do_GET(self):
        if self.headers.get('Host') != self.server.host:
            return self.send_error(403)
        super().do_GET()

    def do_POST(self):
        if self.path != '/api/selection':
            return self.send_error(404)
        if (self.headers.get('Host') != self.server.host or
            self.headers.get('Origin') != 'http://'+self.server.host or
            self.headers.get('X-Sat-Session') != self.server.session or
            self.headers.get_content_type() != 'application/json'):
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 4096:
                raise ValueError()
            self.connection.settimeout(5)
            job = validate_job(json.loads(self.rfile.read(length)))
        except (ValueError, OverflowError, RecursionError, OSError):
            return self.send_error(400)
        accepted = Future()
        self.server.events.put(('selection',(job,accepted)))
        try:
            status = accepted.result(timeout=6)
        except TimeoutError:
            if accepted.cancel():
                return self.send_error(409)
            status = accepted.result()
        self.send_response(status)
        self.end_headers()

def map_directory():
    return Path(__file__).resolve().parents[1]/'dist'

def open_map(events):
    global _server
    if not (map_directory()/'index.html').is_file():
        raise FileNotFoundError('未找到网页构建文件 dist/index.html')
    if _server is None:
        try:
            _server = MapServer(('127.0.0.1',18736),MapHandler)
        except OSError:
            _server = MapServer(('127.0.0.1',0),MapHandler)
        _server.events = events
        _server.session = secrets.token_urlsafe(32)
        _server.host = f'127.0.0.1:{_server.server_port}'
        threading.Thread(target=_server.serve_forever,daemon=True).start()
    url = f'http://{_server.host}/#sat={_server.session}'
    chrome = chrome_path()
    if chrome:
        subprocess.Popen([str(chrome),'--new-tab',url])
    elif not webbrowser.open(url):
        raise OSError('无法启动浏览器，请检查 Chrome 安装')
