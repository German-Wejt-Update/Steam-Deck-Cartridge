"""Шаг 8 (0.3.0): обложки из SteamGridDB — только если их нет ни на карте, ни у пользователя (или по кнопке).

- Свой ключ API пользователя: файл в папке данных плагина (0600, settings.Settings.key_path). Ключ НИКОГДА не
  пишется на карту, в манифест, в журнал и не отдаётся фронтенду; ошибки — только коды без ключа и без URL.
- Только HTTPS и только хосты *.steamgriddb.com (в т.ч. при перенаправлениях).
- Скачанное — только картинки (сигнатура PNG/JPG/WEBP), не больше manifest.MAX_ART; таймауты.
- Нет ключа или настройка выключена → функция просто выключена (ничего не запрашивается).
"""
import base64
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from . import manifest as mf

API = "https://www.steamgriddb.com/api/v2"
TIMEOUT = 10
MAX_JSON = 2 * 1024 * 1024
# вид обложки (как в манифесте/ART_TYPE) → путь API и параметры
# 0.3.15: форматы (mimes) — ПО ВИДУ. Steam принимает только png/jpg; у SGDB логотипы бывают только png/webp,
# иконки — png/ico. Запрос logos/icons с image/jpeg SGDB отвергает (400) — так 02.12.2026 не приходила ни одна
# обложка игры, у которой на SGDB есть логотип (NEXT.md «ОБЛОЖКИ SGDB НЕ ПРИХОДЯТ»).
PNG_JPG = "image/png,image/jpeg"
KINDS = {
    "grid_p": ("grids", {"dimensions": "600x900,342x482,660x930", "mimes": PNG_JPG}),
    "grid": ("grids", {"dimensions": "920x430,460x215", "mimes": PNG_JPG}),
    "hero": ("heroes", {"mimes": PNG_JPG}),
    "logo": ("logos", {"mimes": "image/png"}),
    "icon": ("icons", {"mimes": "image/png"}),
}


STEAM_EXT = ("png", "jpg")


class SgdbError(Exception):
    """Код ошибки без подробностей (ключ и адреса в текст не попадают)."""


def allowed_url(url: str) -> bool:
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and (host == "steamgriddb.com" or host.endswith(".steamgriddb.com")) \
        and not u.username and not u.password and u.port in (None, 443)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise SgdbError("redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# 0.3.9: Decky Loader — сборка PyInstaller со своим OpenSSL, а он ищет сертификаты в /usr/lib/ssl (сборка Ubuntu;
# проверено: strings libcrypto.so.3 → OPENSSLDIR "/usr/lib/ssl"). На SteamOS этой папки нет → любой HTTPS из плагина
# падал с проверкой сертификата («check=net» в журнале 01.12). Берём системный набор SteamOS (только чтение);
# проверка сертификата и имени хоста остаётся включённой — её не выключаем никогда.
CA_FILES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/ca-certificates/extracted/tls-ca-bundle.pem",
            "/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt")


def ssl_context(ca_files=CA_FILES):
    env = os.environ.get("SSL_CERT_FILE")
    for f in ((env,) if env else ()) + tuple(ca_files):
        if f and os.path.isfile(f):
            return ssl.create_default_context(cafile=f)
    try:
        import certifi                                   # у Decky он вложен — запасной путь
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _default_opener():
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context()), _SafeRedirect()).open


def read_key(key_path):
    try:
        st = os.stat(key_path)
        if st.st_mode & 0o077:                         # ключ доступен другим → не используем
            return None
        with open(key_path) as f:
            k = f.read(256).strip()
    except OSError:
        return None
    return k if valid_key(k) else None


class Client:
    def __init__(self, key, opener=None):
        if not key:
            raise SgdbError("no_key")
        self._key = key
        self._open = opener or _default_opener()

    def __repr__(self):                                 # ключ не печатается даже случайно
        return "<sgdb.Client>"

    def _get(self, url, limit, auth=True):
        if not allowed_url(url):
            raise SgdbError("url")
        req = urllib.request.Request(url, headers={"User-Agent": "Cartridge-Decky"})
        if auth:
            req.add_header("Authorization", "Bearer " + self._key)
        try:
            with self._open(req, timeout=TIMEOUT) as r:
                data = r.read(limit + 1)
        except SgdbError:
            raise
        except urllib.error.HTTPError as e:             # 0.3.8: 401/403 = ключ не подходит (для проверки ключа)
            e.close()
            if auth and e.code in (401, 403):
                raise SgdbError("auth") from None
            raise SgdbError("http:%d" % int(e.code)) from None      # 0.3.15: код виден (400/404 ≠ сбой сети)
        except Exception as e:                          # сеть/HTTP: только тип ошибки
            raise SgdbError("net:" + type(e).__name__) from None
        if len(data) > limit:
            raise SgdbError("too_large")
        return data

    def _json(self, path, params=None):
        q = ("?" + urllib.parse.urlencode(params)) if params else ""
        try:
            d = json.loads(self._get(API + path + q, MAX_JSON))
        except ValueError:
            raise SgdbError("json") from None
        if not isinstance(d, dict) or not d.get("success"):
            raise SgdbError("api")
        return d.get("data")

    def find_game(self, name):
        name = (name or "").strip()[:mf.MAX_NAME]
        if not name:
            return None
        data = self._json("/search/autocomplete/" + urllib.parse.quote(name, safe=""))
        for g in data if isinstance(data, list) else []:
            if isinstance(g, dict) and isinstance(g.get("id"), int):
                return g["id"]
        return None

    def image(self, game_id, kind):
        """→ {"b64", "ext"} или None. Берётся первая подходящая картинка (SGDB сортирует по оценкам)."""
        path, params = KINDS[kind]
        # 0.3.6: Steam принимает только png/jpg (webp и анимацию — нет) → просим у SGDB только статичные png/jpg
        # и проверяем ещё раз по содержимому; webp пропускаем и берём следующую картинку.
        params = dict(params, types="static")
        data = self._json("/%s/game/%d" % (path, int(game_id)), params)
        err = None
        for it in (data if isinstance(data, list) else [])[:5]:
            url = it.get("url") if isinstance(it, dict) else None
            if not isinstance(url, str) or not allowed_url(url):
                continue
            try:
                blob = self._get(url, mf.MAX_ART, auth=False)
            except SgdbError as e:                      # 0.3.15: одна битая картинка → берём следующую
                err = err or e
                continue
            ext = mf.image_type(blob)
            if ext in STEAM_EXT:
                return {"b64": base64.b64encode(blob).decode(), "ext": ext}
        if err is not None:
            raise err                                   # ни одна не скачалась — ошибка вида (сеть → повтор)
        return None


# 0.3.15: итог по виду. «none» — у SGDB картинки этого вида нет (или запрос вида отвергнут 400/404): запоминается
# памятью «нет картинки», повторно не спрашиваем. Остальное (сеть, 5xx, ответ API) — повтор позже.
NONE_CODES = ("none", "http:400", "http:404")


def fetch_art_report(key, name, kinds, opener=None):
    """→ (картинки {kind: {"b64","ext"}}, итог {kind: "ok" | "none" | код ошибки}).
    Ошибка ОДНОГО вида не трогает остальные. Всю игру обрывают только ключ (auth) и ошибка поиска → SgdbError."""
    c = Client(key, opener)
    gid = c.find_game(name)
    want = [k for k in kinds if k in KINDS]
    if gid is None:
        return {}, {k: "none" for k in want}
    out, status = {}, {}
    for k in want:
        try:
            img = c.image(gid, k)
        except SgdbError as e:
            if str(e) == "auth":
                raise
            status[k] = str(e)
            continue
        if img:
            out[k] = img
            status[k] = "ok"
        else:
            status[k] = "none"
    return out, status


def fetch_art(key, name, kinds, opener=None):
    """→ {kind: {"b64","ext"}} для недостающих видов. Ошибка ключа/поиска → SgdbError(код); если НИ ОДИН вид не
    получен и хоть один упал с ошибкой (не «нет картинки») — тоже SgdbError (первая ошибка)."""
    out, status = fetch_art_report(key, name, kinds, opener)
    errs = [v for v in status.values() if v not in NONE_CODES and v != "ok"]
    if not out and errs:
        raise SgdbError(errs[0])
    return out


# 0.3.9: ключ API SteamGridDB — ровно 32 шестнадцатеричных символа. Только такая строка принимается откуда угодно
# (поле, буфер, файл, телефон): обрывок «a» из поля (01.12: сохранился ключ из 1 символа) больше не сохраняется.
KEY_RE = re.compile(r"[0-9A-Fa-f]{32}")
KEY_MAX = 32


def valid_key(k) -> bool:
    return isinstance(k, str) and bool(KEY_RE.fullmatch(k))


def clean_key(raw) -> str:
    """Ключ из поля / буфера / файла → обрезаются пробелы, переводы строки (\n, \r\n), BOM и невидимые символы
    по краям. Не 32 hex → ValueError("bad_key") БЕЗ самого ключа в тексте."""
    k = str(raw or "").strip().strip("\ufeff\u200b\u200c\u200d\u2060").strip()
    if not valid_key(k):
        raise ValueError("bad_key")
    return k


def check_key_why(key, opener=None):
    """→ ("ok"|"bad"|"net", причина). Причина — только тип ошибки (без ключа и адресов), для журнала."""
    try:
        Client(key, opener).find_game("Tetris")
    except SgdbError as e:
        code = str(e)
        return ("bad" if code in ("auth", "no_key") else "net"), code
    return "ok", ""


def check_key(key, opener=None) -> str:
    """0.3.8: работает ли ключ — один запрос поиска. → "ok" | "bad" (ключ не принят) | "net" (нет сети/сбой SGDB)."""
    return check_key_why(key, opener)[0]
