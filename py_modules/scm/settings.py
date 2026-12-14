"""Настройки плагина (своя папка данных, права 0600). Ключ SteamGridDB — отдельным файлом 0600,
наружу (фронтенду, на карту, в логи) не отдаётся: только признак «ключ есть»."""
import json
import os
import tempfile
import uuid as uuid_mod

DEFAULTS = {"language": "steam", "family": False, "ask_foreign": True, "art_card": True, "shelf_refresh": True, "cover_dir": "", "revoke_later": [], "forgotten": {}, "sgdb": False,
            "migrated": False, "observe": True, "deck_id": "", "answers": {}, "declined": {},
            "emu_manual": {}, "emu_wait": {}, "emu_asked": {}, "kept_hidden": {}}
# 0.4.0 forgotten: {card_uuid: [account, …]} — «Забыть накопитель»: при следующей вставке он как новый и открывается окно
# «Найден картридж» (и в семейном режиме); в списке — аккаунты, где игры с него уже добавлены снова (дальше — как обычно).
# 0.3.24 kept_hidden: {account: [appid, …]} — «Оставить скрытыми» в окне «Скрытые игры» (как скрытые вручную):
# больше не спрашиваем, плагин их сам не показывает никогда.
# 0.3.3 emu_manual / emu_wait / emu_asked — ручной выбор эмулятора (см. emupick.py). Только на этом Деке.
# declined: {card_uuid: {account: [rel, …]}} — игры, с которых сняли галочку при «Добавить» (шаг 6): не предлагать снова.
# observe = «Наблюдение»: плагин считает и показывает, что сделал бы, но в Steam НИЧЕГО не меняет. По умолчанию ВКЛ.
PUBLIC = ("language", "family", "ask_foreign", "art_card", "shelf_refresh", "sgdb", "migrated", "observe")
LANGS = {"steam", "ru", "en", "de", "es", "pt", "fr", "it", "pl", "uk", "tr", "zh", "ja", "ko"}


def _write(path, text):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".s-", dir=os.path.dirname(path))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


class Settings:
    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, "settings.json")
        self.key_path = os.path.join(data_dir, "sgdb_key")
        try:
            with open(self.path) as f:
                raw = json.load(f)
        except (OSError, ValueError):
            raw = {}
        self.data = json.loads(json.dumps(DEFAULTS))            # глубокая копия: answers/declined — свои у экземпляра
        self.data.update({k: v for k, v in raw.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
        if not self.data["deck_id"]:
            self.data["deck_id"] = uuid_mod.uuid4().hex
            self.save()

    def save(self):
        _write(self.path, json.dumps(self.data, ensure_ascii=False, indent=1))

    def public(self):
        out = {k: self.data[k] for k in PUBLIC}
        out["sgdb_has_key"] = os.path.isfile(self.key_path)
        out["sgdb_key_tail"] = self.key_tail()          # 0.3.8: только 4 последних символа, ключ целиком — никогда
        return out

    def key_tail(self) -> str:
        try:
            with open(self.key_path) as f:
                k = f.read(256).strip()
        except OSError:
            return ""
        return k[-4:] if len(k) >= 8 else ""

    def set(self, key, value):
        if key not in PUBLIC or key == "migrated" and value is not True:
            raise ValueError("bad setting")
        if type(value) is not type(DEFAULTS[key]) or (key == "language" and value not in LANGS):
            raise ValueError("bad value")
        self.data[key] = value
        self.save()

    def set_sgdb_key(self, key):
        key = (key or "").strip()
        if not key:
            if os.path.exists(self.key_path):
                os.unlink(self.key_path)
            return
        if len(key) > 128 or not key.isalnum():
            raise ValueError("bad key")
        _write(self.key_path, key)

    def answer(self, card_uuid, account):
        return self.data["answers"].get(card_uuid, {}).get(str(account))

    def declined(self, card_uuid, account):
        v = self.data["declined"].get(card_uuid, {}).get(str(account), [])
        return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []

    def decline(self, card_uuid, account, rels, limit=5000):
        cur = set(self.declined(card_uuid, account)) | {r for r in rels if isinstance(r, str) and len(r) <= 1024}
        self.data["declined"].setdefault(card_uuid, {})[str(account)] = sorted(cur)[:limit]
        self.save()

    def remember(self, card_uuid, account, ans):
        if ans not in ("yes", "no"):
            raise ValueError("bad answer")
        self.data["answers"].setdefault(card_uuid, {})[str(account)] = ans
        self.save()

    # 0.3.24 окно «Скрытые игры»
    def kept_hidden(self, account):
        v = self.data["kept_hidden"].get(str(account), [])
        return {int(x) for x in v if isinstance(x, int)} if isinstance(v, list) else set()

    def unkeep_hidden(self, account, appids):
        """0.4.0: пользователь сам показал игру в Steam («Скрыто» → «Показать») — она больше не «скрыта вручную»."""
        drop = {int(x) for x in appids}
        cur = self.kept_hidden(account)
        if not cur & drop:
            return 0
        self.data["kept_hidden"][str(account)] = sorted(cur - drop)
        self.save()
        return len(cur & drop)

    def keep_hidden(self, account, appids, limit=5000):
        cur = self.kept_hidden(account) | {int(x) for x in appids}
        self.data["kept_hidden"][str(account)] = sorted(cur)[:limit]
        self.save()
