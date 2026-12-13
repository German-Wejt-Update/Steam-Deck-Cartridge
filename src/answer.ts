// 0.3.20 (решение пользователя 04.12.2026): окно плагина, открытое САМО (предупреждение о накопителе, «Найден
// картридж», «Нет эмулятора»), считается показанным ТОЛЬКО когда ответил пользователь: кнопка окна, ◀ или B.
// Закрыл его Steam (вход в аккаунт сбрасывает навигацию) — ответа не было → откроется снова на следующей проверке.
// Пока окно на экране (или только что открыто и ещё не появилось) — второе окно поверх не открываем.
// 0.3.21 (решение пользователя 05.12.2026): сигналу «окно закрыто» не верим одному. Живая проверка 0.3.20: после B
// в окне «Нет эмулятора» пометка «окно на экране» осталась, и больше ни одно окно не открывалось. Теперь прежде чем
// решить «окно на экране, новое не открываю», проверяем, что его элемент правда на экране (в документе и с размером).
// Нет — пометку сбрасываем (в журнал) и открываем окно. Каждое решение — строкой в журнал плагина (setWindowLog).
// Чистая логика без @decky (tests/answer.test.mjs).

export const MOUNT_WAIT = 5000;           // открыли, а окно так и не появилось за это время → не ждём его
// Защита от окна «снова и снова»: одно и то же окно (ключ = накопитель + вставка + игры) без ответа открываем
// не больше MAX_OPENS раз; потом — как «Не сейчас» (до следующей вставки; кнопка в панели остаётся).
export const MAX_OPENS = 2;
const opens = new Map<string, number>();

export type WindowKind = "drive" | "prompt" | "emu" | "repair" | "gone";
export type WindowEvent = "open" | "hold" | "answered" | "closed" | "gone" | "cap" | "lost";
type Log = (event: WindowEvent, kind: string, why: string) => void;
let log: Log = () => undefined;
/** index.tsx: строки журнала плагина о решениях по окнам (бэкенд пишет «window: <событие> <окно> <почему>»). */
export function setWindowLog(f: Log): void { log = f; }

/** Элемент окна на экране: в документе и занимает место (скрытая страница Steam — нет). */
export interface ElLike { isConnected: boolean; getClientRects(): { length: number } }
export const onScreen = (el: ElLike | null): boolean => !!el && el.isConnected && el.getClientRects().length > 0;

interface Showing { key: string; set: Set<string>; kind: string; t0: number; el: ElLike | null; answered: boolean }
let cur: Showing | null = null;

/** Окно открыто планом: ключ попадёт в set (память «показано») только по ответу пользователя. */
export function opened(key: string, set: Set<string>, kind: WindowKind = "prompt", now = Date.now()): void {
  const n = (opens.get(key) ?? 0) + 1;
  opens.set(key, n);
  cur = { key, set, kind, t0: now, el: null, answered: false };
  log("open", kind, "try" + Math.min(n, 3));
}
/** Экран окна появился (el — корень окна, по нему проверяем «правда на экране»). */
export function mounted(el: ElLike | null = null): void {
  if (cur && !cur.el) cur.el = el;
}
function forget(c: Showing, why: WindowEvent, userLeft: boolean) {
  if (!c.answered && (userLeft || (opens.get(c.key) ?? 0) >= MAX_OPENS)) {
    c.set.add(c.key);
    log(userLeft ? "closed" : "cap", c.kind, userLeft ? "user_left" : "max_opens");
  } else if (!c.answered) {
    log(why, c.kind, "no_answer");
  }
}
/** Пользователь ответил (кнопка / ◀ / B) → окно показано; до следующей вставки само не откроется. */
export function answer(): void {
  if (cur && !cur.answered) {
    cur.answered = true;
    cur.set.add(cur.key);
    log("answered", cur.kind, "user");
  }
}
/** Экран окна ушёл. Без ответа ключ в память не попадает (окно закрыл Steam — откроем снова), кроме двух случаев:
 *  userLeft — в этот момент открыто меню Steam (пользователь сам ушёл кнопкой Steam / «…»), или окно открывалось
 *  уже MAX_OPENS раз. Тогда — как «Не сейчас»: до следующей вставки. */
export function unmounted(userLeft = false): void {
  if (cur) forget(cur, "closed", userLeft);
  cur = null;
}
/** Окно сейчас ПРАВДА на экране или вот-вот появится. Пометка есть, а окна нет — сбрасываем (0.3.21). */
export function showing(now = Date.now(), visible: (el: ElLike | null) => boolean = onScreen): boolean {
  if (!cur) return false;
  if (cur.el) {
    if (visible(cur.el)) return true;
    const c = cur;
    cur = null;
    forget(c, "gone", false);                // элемент ушёл с экрана, а сигнала о закрытии не было
    return false;
  }
  if (now - cur.t0 < MOUNT_WAIT) return true;
  const c = cur;
  cur = null;                                // так и не появилось — забыли (ответа не было)
  forget(c, "lost", false);
  return false;
}

// Вход в аккаунт закончен: Steam сообщил «службы готовы», и с тех пор прошло SETTLE_MS (Steam после входа ещё
// переходит на свой стартовый экран). Окна — только после этого. Без таймеров: проверка на событии / опросе.
export const SETTLE_MS = 5000;
let settled = { acc: "", since: 0 };
export function loginSettled(acc: string | null, servicesReady: boolean, now = Date.now()): boolean {
  if (!acc || !servicesReady) { settled = { acc: "", since: 0 }; return false; }
  if (settled.acc !== acc) { settled = { acc, since: now }; return false; }
  return now - settled.since >= SETTLE_MS;
}

// 0.3.21: почему окна сейчас ждут — строкой в журнал только при смене причины (не каждые 10 с).
let lastHold = "";
export function holdReason(menu: boolean, login: boolean, onScreenNow: boolean): string {
  const why = menu ? "menu" : !login ? "login" : onScreenNow ? "window_on_screen" : "";
  if (why !== lastHold) {
    if (why) log("hold", "-", why);
    lastHold = why;
  }
  return why;
}
