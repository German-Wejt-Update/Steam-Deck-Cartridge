// 0.3.8: чистая логика панели без @decky (tests/panel.test.mjs).

// Перерисовка только при изменении данных: опрос раз в 3 с кладёт значение, только если оно отличается от
// прошлого (сравнение по JSON). Одинаковые данные → setState не вызывается → панель не перерисовывается.
export function changed(memo: Record<string, string>, name: string, value: unknown): boolean {
  const j = JSON.stringify(value) ?? "undefined";
  if (memo[name] === j) return false;
  memo[name] = j;
  return true;
}

// Ключ SteamGridDB в интерфейсе — только маска с 4 последними символами.
export const keyMask = (tail: string | undefined) => (tail ? "••••" + tail : "");

// Итог проверки / ошибка бэкенда → ключ перевода. Сам ключ сюда не попадает никогда.
export function keyMessage(r: { tail?: string; check?: string; error?: string }): string {
  if (r.error) {
    return { bad_key: "sgdb.err_bad_key", key_file_missing: "sgdb.err_file_missing",
             key_file_bad: "sgdb.err_file_bad" }[r.error] ?? "error.generic";
  }
  return { ok: "sgdb.st_ok", bad: "sgdb.st_bad", net: "sgdb.st_net", none: "sgdb.st_none",
           skip: "sgdb.cleared" }[r.check ?? ""] ?? "sgdb.st_saved";
}

// Текст из поля / буфера: пусто → нечего сохранять (вид ключа проверяет бэкенд).
export const keyInput = (raw: unknown) => (typeof raw === "string" ? raw.trim() : "");

// 0.3.9: ключ SteamGridDB — ровно 32 hex. Пока набрано не всё — НЕ сохраняем (01.12 сохранился обрывок из
// 1 символа, поле пересоздалось пустым → «не вводится ни одного символа»).
export const KEY_LEN = 32;
export const keyReady = (v: string) => /^[0-9a-fA-F]{32}$/.test(v);

// 0.3.14: последний итог проверки ключа за этот сеанс Steam (страница /cartridge/key → строка в панели).
// Только маска (4 символа) и код итога; сам ключ сюда не попадает никогда. Проверку панель НЕ запускает (сеть).
export interface KeyMem { tail: string; check: string }
const keyMem: KeyMem = { tail: "", check: "" };
export const keyMemGet = (): KeyMem => ({ ...keyMem });
const keyMemSubs = new Set<() => void>();
export function keyMemSet(tail: string | undefined, check: string | undefined) {
  keyMem.tail = tail ?? "";
  keyMem.check = check ?? "";
  for (const f of [...keyMemSubs]) f();
}
// Подписка панели: итог пришёл со страницы → строка обновляется без опроса. → функция отписки.
export function keyMemWatch(f: () => void): () => void {
  keyMemSubs.add(f);
  return () => { keyMemSubs.delete(f); };
}

// Строка «Ключ: …» в панели (эскиз SKETCH_KEY_SCREEN.md): ✓ — проверен в этом сеансе; ✗ — не принят;
// «не проверен» — нет связи; итог неизвестен (после перезапуска Steam) — просто маска.
export function keyPanelLine(tail: string | undefined, mem: KeyMem): { key: string; vars: { mask: string } } {
  const mask = keyMask(tail);
  if (!tail) return { key: "key.st_none", vars: { mask } };
  const known = mem.tail === tail ? mem.check : "";
  const key = ({ ok: "key.st_ok", bad: "key.st_bad", net: "key.st_net" } as Record<string, string>)[known] ?? "key.st_saved";
  return { key, vars: { mask } };
}
