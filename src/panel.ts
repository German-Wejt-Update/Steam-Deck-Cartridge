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

// 0.3.24 (пункт 1, причина найдена 08.12.2026 пробой drive.py probe-focus): меню выбора языка Steam открывает
// отдельным окном; панель быстрого доступа становится скрытой, и Decky перестаёт рисовать панель плагина (плагин без
// alwaysRender) — все её узлы удаляются (в журнале пробы: узел «Язык» isConnected=false через 5 мс после открытия
// меню). После выбора языка панель рисуется заново, прежнего узла нет → Steam ставит фокус куда придётся (журнал
// внизу, вкладка Decky). Починка точечная: открыли меню «Язык» → запомнили время; панель, нарисованная заново не
// позже LANG_REFOCUS_MS, ОДИН раз ставит фокус на «Язык». Остальная панель живёт как раньше.
export const LANG_REFOCUS_MS = 30000;
const langMenu = { at: 0 };
export const langMenuOpened = (now: number) => { langMenu.at = now; };
// Вызывается один раз при создании панели: true — фокус на «Язык»; отметка гасится в любом случае.
export function takeLangRefocus(now: number): boolean {
  const at = langMenu.at;
  langMenu.at = 0;
  return at > 0 && now >= at && now - at <= LANG_REFOCUS_MS;
}

// 0.3.24 (вариант А, решение пользователя 08.12.2026): Decky прокручивает список плагинов и панель плагина ОДНИМ
// контейнером — вошли в Cartridge из пролистанного списка → панель открыта сдвинутой вниз (проба: 234 px), строка
// аккаунта (верхняя «тихая» точка) за верхним краем, Steam доводит её лишь частично — кажется, что фокус на
// «СДЕЛАТЬ КАРТРИДЖ» и выше не идёт. Так было и в 0.3.23. Починка ТОЛЬКО для верхней тихой точки: фокус встал на
// строку аккаунта → ближайший прокручиваемый предок — в самый верх (scrollTop = 0). Больше ничего не прокручиваем.
export interface ScrollNode { parentElement: ScrollNode | null; scrollHeight: number; clientHeight: number; scrollTop: number }
export function scrollerOf(el: ScrollNode | null, overflowY: (n: ScrollNode) => string): ScrollNode | null {
  for (let n = el?.parentElement ?? null; n; n = n.parentElement) {
    if (n.scrollHeight > n.clientHeight + 1 && /(auto|scroll)/.test(overflowY(n))) return n;
  }
  return null;
}

// 0.3.24, dev4 (проба 08.12.2026): фокус встал на строку аккаунта → Steam ещё ~150 мс докручивает панель СВОЕЙ плавной
// анимацией (234 → 195 → … → 97) и перебивает установку «в самый верх». Поэтому верх ставим ПОСЛЕ неё: ждём, пока
// прокрутка утихнет (TOP_SETTLE_MS без событий scroll), не дольше TOP_WATCH_MS и только пока фокус на строке аккаунта.
export const TOP_SETTLE_MS = 120;
export const TOP_WATCH_MS = 800;
export interface Timers { set(f: () => void, ms: number): unknown; clear(id: unknown): void; now(): number }
export function holdTop(sc: ScrollNode | null, still: () => boolean, t: Timers,
                        listen: (f: () => void) => () => void): boolean {
  if (!sc) return false;
  const start = t.now();
  let timer: unknown = null;
  let off: () => void = () => undefined;
  const finish = () => { off(); off = () => undefined; if (timer !== null) t.clear(timer); timer = null; };
  const settle = () => { timer = null; if (still() && sc.scrollTop > 0) sc.scrollTop = 0; finish(); };
  off = listen(() => {
    if (t.now() - start > TOP_WATCH_MS || !still()) { finish(); return; }
    if (timer !== null) t.clear(timer);
    timer = t.set(settle, TOP_SETTLE_MS);
  });
  timer = t.set(settle, TOP_SETTLE_MS);
  return true;
}
