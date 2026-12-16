"""Serve the map, proxy Tianditu preview tiles, and receive selections on this computer."""
from concurrent.futures import Future, TimeoutError
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlsplit
import webbrowser
import winreg

from download import USER_AGENT, tile_url, validate_job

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
    for name in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        if os.getenv(name):
            path = Path(os.environ[name]) / 'Google/Chrome/Application/chrome.exe'
            if path.is_file():
                return path
    return None

class MapServer(ThreadingHTTPServer):
    # On Windows two HTTPServer instances can otherwise share the same port.
    allow_reuse_address = False
    allow_reuse_port = False

class MapHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args):
        super().__init__(*args, directory=str(map_directory()))

    def log_message(self, *args):
        pass

    def list_directory(self, path):
        self.send_error(404)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        super().end_headers()

    def _valid_session_query(self, query):
        tokens = parse_qs(query).get('sat', [])
        return len(tokens) == 1 and tokens[0] == self.server.session

    def do_GET(self):
        if self.headers.get('Host') != self.server.host:
            return self.send_error(403)
        parsed = urlsplit(self.path)
        if parsed.path == '/api/capabilities':
            if not self._valid_session_query(parsed.query):
                return self.send_error(403)
            has_key = bool(self.server.get_key())
            payload = json.dumps({'tiandituProxy': has_key, 'version': '2.0.0'}).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if parsed.path.startswith('/api/tdt/'):
            if not self._valid_session_query(parsed.query):
                return self.send_error(403)
            parts = parsed.path.strip('/').split('/')
            if len(parts) != 6 or parts[2] not in ('img', 'cia'):
                return self.send_error(400)
            try:
                z, y, x = int(parts[3]), int(parts[4]), int(parts[5])
                if not (0 <= z <= 20 and x >= 0 and y >= 0):
                    raise ValueError()
            except ValueError:
                return self.send_error(400)
            token = self.server.get_key()
            if not token:
                return self.send_error(400)
            layer = 'base' if parts[2] == 'img' else 'labels'
            url = tile_url('tianditu', x, y, z, layer, token)
            try:
                req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = resp.read(2 * 1024 * 1024)
                    ctype = resp.headers.get('Content-Type', 'image/png')
                self.send_response(200)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except urllib.error.HTTPError as exc:
                self.send_error(exc.code)
            except OSError:
                self.send_error(502)
            return
        super().do_GET()

    def do_POST(self):
        if self.path != '/api/selection':
            return self.send_error(404)
        if (self.headers.get('Host') != self.server.host or
            self.headers.get('Origin') != 'http://' + self.server.host or
            self.headers.get('X-Sat-Session') != self.server.session or
            self.headers.get_content_type() != 'application/json'):
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 8 * 1024 * 1024:
                raise ValueError()
            self.connection.settimeout(10)
            job = validate_job(json.loads(self.rfile.read(length)))
        except (ValueError, OverflowError, RecursionError, OSError):
            return self.send_error(400)
        accepted = Future()
        self.server.events.put(('selection', (job, accepted)))
        try:
            status = accepted.result(timeout=6)
        except TimeoutError:
            if accepted.cancel():
                return self.send_error(409)
            status = accepted.result()
        self.send_response(status)
        self.end_headers()

def map_directory():
    if hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / 'dist'
    return Path(__file__).resolve().parents[1] / 'dist'

def open_map(events, get_key=None):
    global _server
    if not (map_directory() / 'index.html').is_file():
        raise FileNotFoundError('未找到网页构建文件 dist/index.html')
    if _server is None:
        try:
            _server = MapServer(('127.0.0.1', 18736), MapHandler)
        except OSError:
            _server = MapServer(('127.0.0.1', 0), MapHandler)
        _server.events = events
        _server.session = secrets.token_urlsafe(32)
        _server.host = f'127.0.0.1:{_server.server_port}'
        _server.get_key = get_key or (lambda: '')
        threading.Thread(target=_server.serve_forever, daemon=True).start()
    elif get_key is not None:
        _server.get_key = get_key
    url = f'http://{_server.host}/#sat={_server.session}'
    chrome = chrome_path()
    if chrome:
        subprocess.Popen([str(chrome), '--new-tab', url])
    elif not webbrowser.open(url):
        raise OSError('无法启动浏览器，请检查 Chrome 安装')
