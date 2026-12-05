"""0.3.9: «Ввести ключ с телефона» — одноразовый веб-сервер в локальной сети на время окна.

Безопасность (требования пользователя 01.12.2026):
- работает, только пока открыто окно (фронтенд опрашивает status; нет опроса IDLE с → закрыть) и не дольше TTL (5 мин);
- случайный порт (ядро выдаёт свободный), слушает только адрес Дека в локальной сети (не 0.0.0.0);
- одноразовый токен в ссылке (8 символов, ~40 бит) + после MAX_BAD неверных запросов сервер закрывается;
- принимает только строку формата ключа (32 hex, sgdb.clean_key), тело запроса не больше MAX_BODY;
- ключ НЕ пишется в журнал (свой log_message молчит; в адресе ключа нет — только в теле POST) и наружу не уходит
  (кроме самой проверки на steamgriddb.com — для неё ключ и нужен);
- после приёма ключа сервер сразу закрывается;
- без root: обычный сокет на порту > 1024, брандмауэр и система не трогаются.
Страница — без JS, CSP default-src 'none', Referrer-Policy no-referrer (токен не уйдёт на сайт SteamGridDB по ссылке).
"""
import html
import secrets
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import sgdb

TTL = 300
IDLE = 20
MAX_BAD = 20
MAX_BODY = 512
TOKEN_ABC = "abcdefghjkmnpqrstuvwxyz23456789"      # без похожих 0/o, 1/l/i — для ручного ввода
TOKEN_LEN = 8
SGDB_API_PAGE = "https://www.steamgriddb.com/profile/preferences/api"


def lan_ip():
    """Адрес Дека в локальной сети: UDP connect пакетов не шлёт — только выбирает маршрут. Нет сети → None."""
    for probe in ("192.168.0.1", "10.0.0.1", "172.16.0.1"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((probe, 9))
            ip = s.getsockname()[0]
        except OSError:
            continue
        finally:
            s.close()
        if ip and not ip.startswith("127.") and ip != "0.0.0.0":
            return ip
    return None


# 0.3.9: тексты страницы — на языке плагина: их присылает фронтенд (один источник переводов — i18n/*.json).
# Здесь — английский запас. Всё экранируется; {link} в step1 заменяется ссылкой на страницу API SteamGridDB.
TEXTS = {
    "lang": "en",
    "title": "Cartridge — SteamGridDB key",
    "step1": "1. Open the {link}, sign in and copy the key (32 characters).",
    "link": "SteamGridDB API page",
    "step2": "2. Paste the key:",
    "send": "Send",
    "bad_format": "This is not a key: 32 characters (0–9, a–f) are needed. Try again.",
    "ok": "Key accepted and working. You can close this page.",
    "bad": "Key saved, but SteamGridDB did not accept it — check the key.",
    "net": "Key saved; could not check it — no connection to SteamGridDB.",
    "got": "Key received.",
    "err": "Key not saved — see the Deck screen.",
    "closed": "The window on the Deck is already closed.",
    "not_found": "No such page.",
}
TEXT_MAX = 400


def clean_texts(raw):
    """Тексты от фронтенда: только известные ключи, только строки до TEXT_MAX; остальное — английский запас."""
    out = dict(TEXTS)
    if isinstance(raw, dict):
        for k in TEXTS:
            v = raw.get(k)
            if isinstance(v, str) and 0 < len(v) <= TEXT_MAX:
                out[k] = v
    if not (out["lang"].isascii() and out["lang"].replace("-", "").isalpha() and len(out["lang"]) <= 8):
        out["lang"] = "en"
    if "{link}" not in out["step1"]:                    # без места для ссылки — ссылка отдельной строкой
        out["step1"] += " {link}"
    return out


PAGE = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{font:18px system-ui,sans-serif;margin:24px;max-width:520px;background:#111;color:#eee}}
a{{color:#8cf}}input{{font:16px monospace;width:100%;padding:12px;box-sizing:border-box;margin:8px 0}}
button{{font:18px system-ui;padding:12px 24px}}.m{{padding:12px;border:1px solid #555}}</style></head><body>
<h2>{title}</h2>{body}</body></html>"""

FORM = """<p>{step1}</p>
<form method="post" action="/{tok}" autocomplete="off"><p>{step2}</p>
<input name="key" maxlength="64" autocapitalize="off" autocorrect="off" spellcheck="false" required>
<p><button type="submit">{send}</button></p></form>{msg}"""


class KeyServer:
    """start() → {"url", "short", "expires"}; status() → {"state", …}; stop(). on_key(key) → dict (сохранить+проверить)."""

    def __init__(self, on_key, ip=None, ttl=TTL, idle=IDLE, clock=time.monotonic):
        self.on_key = on_key
        self.texts = dict(TEXTS)
        self.ip = ip
        self.ttl, self.idle, self.clock = ttl, idle, clock
        self.state = "off"
        self.result = None
        self.bad = 0
        self._srv = None
        self._thread = None
        self._lock = threading.Lock()

    # --- управление (вызывается из плагина)
    def start(self, texts=None):
        self.stop()
        self.texts = clean_texts(texts)
        ip = self.ip or lan_ip()
        if not ip:
            self.state = "no_lan"
            return {"state": "no_lan"}
        self.token = "".join(secrets.choice(TOKEN_ABC) for _ in range(TOKEN_LEN))
        self._srv = HTTPServer((ip, 0), self._handler())
        self._srv.timeout = 0.5
        port = self._srv.server_address[1]
        now = self.clock()
        self.deadline, self.seen = now + self.ttl, now
        self.state, self.result, self.bad = "waiting", None, 0
        self._thread = threading.Thread(target=self._loop, name="cartridge-keyserver", daemon=True)
        self._thread.start()
        short = "%s:%d/%s" % (ip, port, self.token)
        return {"state": "waiting", "url": "http://" + short, "short": short, "expires": self.ttl}

    def status(self):
        """Опрос из окна: продлевает «окно открыто». Ключ сюда не попадает — только tail/check."""
        with self._lock:
            if self.state == "waiting":
                self.seen = self.clock()
            out = {"state": self.state, "left": max(0, int(getattr(self, "deadline", 0) - self.clock()))
                   if self.state == "waiting" else 0}
            if self.result:
                out.update(self.result)
            return out

    def stop(self, state="closed"):
        srv, self._srv = self._srv, None
        if srv is not None:
            if self.state == "waiting":
                self.state = state
            try:
                srv.server_close()
            except OSError:
                pass

    def _expired(self):
        now = self.clock()
        if now >= self.deadline:
            return "expired"
        if now - self.seen >= self.idle:
            return "closed"                        # окно закрыто (или Steam упал) — опросов нет
        return None

    def _loop(self):
        srv = self._srv
        while self._srv is srv and srv is not None:
            why = self._expired()
            if why:
                self.stop(why)
                break
            try:
                srv.handle_request()
            except (OSError, ValueError):
                break

    # --- HTTP
    def _bad(self):
        self.bad += 1
        if self.bad >= MAX_BAD:
            self.state = "locked"
            threading.Thread(target=self.stop, args=("locked",), daemon=True).start()

    def _p(self, key):
        return html.escape(self.texts[key])

    def form(self, msg=""):
        link = '<a href="%s" target="_blank" rel="noreferrer noopener">%s</a>' % (SGDB_API_PAGE, self._p("link"))
        return FORM.format(step1=self._p("step1").replace("{link}", link), step2=self._p("step2"),
                           send=self._p("send"), tok=self.token,
                           msg=('<p class="m">%s</p>' % self._p(msg)) if msg else "")

    def page(self, body):
        return PAGE.format(lang=self._p("lang"), title=self._p("title"), body=body)

    def _accept(self, raw):
        """Тело POST → (код, страница). Ключ не логируется и в ответ не возвращается."""
        try:
            key = sgdb.clean_key(raw)
        except ValueError:
            self._bad()
            return 400, self.form("bad_format")
        with self._lock:
            if self.state != "waiting":
                return 410, "<p>%s</p>" % self._p("closed")
            self.state = "checking"
        try:
            r = self.on_key(key)
        except Exception:
            r = {"error": "save"}
        with self._lock:
            self.result = {k: r[k] for k in ("tail", "check", "why", "error") if k in r}
            self.state = "done"
        threading.Thread(target=self.stop, daemon=True).start()      # сразу после ответа
        msg = "err" if "error" in r else {"ok": "ok", "bad": "bad", "net": "net"}.get(r.get("check"), "got")
        return 200, '<p class="m">%s</p>' % self._p(msg)

    def _handler(self):
        ks = self

        class H(BaseHTTPRequestHandler):
            timeout = 5                             # медленный клиент не держит сервер
            server_version = "Cartridge"
            sys_version = ""

            def log_message(self, *a):              # адрес с токеном и тело в журнал не пишем
                pass

            def _send(self, code, body):
                b = ks.page(body).encode("utf-8")
                self.send_response(code)
                for k, v in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(b))),
                             ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                             ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff"),
                             ("Content-Security-Policy",
                              "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'"),
                             ("Connection", "close")):
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(b)

            def _tok_ok(self):
                ok = secrets.compare_digest(self.path.split("?", 1)[0], "/" + ks.token)
                if not ok:
                    ks._bad()
                    self._send(404, "<p>%s</p>" % ks._p("not_found"))
                return ok

            def do_GET(self):
                if self._tok_ok():
                    self._send(200, ks.form())

            def do_POST(self):
                if not self._tok_ok():
                    return
                try:
                    n = int(self.headers.get("Content-Length") or "0")
                except ValueError:
                    n = -1
                if n < 0 or n > MAX_BODY:
                    ks._bad()
                    self._send(413, ks.form("bad_format"))
                    return
                body = self.rfile.read(n).decode("utf-8", "replace")
                try:
                    vals = urllib.parse.parse_qs(body, max_num_fields=4).get("key", [""])
                except ValueError:
                    vals = []
                code, page = ks._accept(vals[0] if len(vals) == 1 else "")
                self._send(code, page)

            def do_PUT(self):
                ks._bad()
                self._send(405, "<p>%s</p>" % ks._p("not_found"))
            do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = do_PUT

        return H
