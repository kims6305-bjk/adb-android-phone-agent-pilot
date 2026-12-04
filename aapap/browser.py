"""Drive Chrome on the phone through its DevTools socket (forwarded over adb). Full page text + JS, stdlib only.

    from aapap.browser import Browser
    b = Browser()                       # adb forward tcp:9333 -> chrome_devtools_remote
    t = b.open("https://example.com")   # new tab
    b.js(t, "document.title")           # -> 'Example Domain'
    b.js(t, "document.querySelector('a').click()")
Needs Chrome on the phone with USB/wireless debugging on (already true when adb works).
"""
import base64, json, os, socket, struct, time, urllib.parse, urllib.request
from .adbx import adb


class Browser:
    def __init__(self, port=9333, socket_name="chrome_devtools_remote"):
        adb("forward", f"tcp:{port}", f"localabstract:{socket_name}")
        self.base = f"http://127.0.0.1:{port}"

    def _http(self, path, method="GET"):
        return json.load(urllib.request.urlopen(urllib.request.Request(self.base + path, method=method), timeout=15))

    def tabs(self):
        return [t for t in self._http("/json") if t.get("type") == "page"]

    def open(self, url, wait=15):
        """Open via an Android VIEW intent (Chrome's /json/new returns 500), then find the tab."""
        host = urllib.parse.urlparse(url).netloc
        adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url, "-p", "com.android.chrome")
        end = time.time() + wait
        while time.time() < end:
            hit = [t for t in self.tabs() if urllib.parse.urlparse(t["url"]).netloc == host]
            if hit:
                time.sleep(1.5)
                return hit[0]
            time.sleep(1)
        raise TimeoutError(f"no Chrome tab for {url}")

    def close(self, tab):
        urllib.request.urlopen(self.base + "/json/close/" + tab["id"], timeout=15).read()

    def cdp(self, tab, method, **params):
        u = urllib.parse.urlparse(tab["webSocketDebuggerUrl"])
        s = socket.create_connection((u.hostname, u.port), timeout=20)
        try:
            key = base64.b64encode(os.urandom(16)).decode()
            s.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            hdr = b""
            while b"\r\n\r\n" not in hdr:
                hdr += s.recv(1)
            assert b" 101 " in hdr.split(b"\r\n")[0], hdr[:80]
            _send(s, json.dumps({"id": 1, "method": method, "params": params}))
            while True:
                msg = json.loads(_recv(s))
                if msg.get("id") == 1:
                    if "error" in msg:
                        raise RuntimeError(msg["error"])
                    return msg["result"]
        finally:
            s.close()

    def js(self, tab, expression):
        r = self.cdp(tab, "Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("text"))
        return r["result"].get("value")

    def text(self, tab, limit=5000):
        return self.js(tab, f"document.body.innerText.slice(0,{limit})")


def _send(s, text):
    data, mask = text.encode(), os.urandom(4)
    n = len(data)
    head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                            bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else
                            bytes([0x80 | 127]) + struct.pack(">Q", n))
    s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def _exact(s, n):
    b = b""
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c:
            raise ConnectionError("devtools socket closed")
        b += c
    return b


def _recv(s):
    """One complete (possibly fragmented) text message from the server (server frames are unmasked)."""
    out = b""
    while True:
        b1, b2 = _exact(s, 2)
        n = b2 & 0x7F
        n = struct.unpack(">H", _exact(s, 2))[0] if n == 126 else struct.unpack(">Q", _exact(s, 8))[0] if n == 127 else n
        out += _exact(s, n)
        if b1 & 0x80:
            return out.decode("utf-8")
