// ЕДИНСТВЕННОЕ место, где плагин трогает Steam. Перед каждым вызовом — проверка, что функция есть.
// Проверено на Деке 28.11.2026: collectionStore.SetAppsAsHidden / BIsHidden (false → true → false).
// Нет API / Steam не готов → ничего не делаем и честно сообщаем (ok:false). Файлы Steam не пишем.

declare const collectionStore: any;
declare const SteamClient: any;
declare const App: any;

const g: any = globalThis as any;

export function has(path: string): boolean {
  let o: any = g;
  for (const p of path.split(".")) {
    if (o == null || !(p in Object(o))) return false;
    o = o[p];
  }
  return typeof o === "function";
}

export function ready(): boolean {
  return has("collectionStore.SetAppsAsHidden") && has("collectionStore.BIsHidden");
}

export function isHidden(appid: number): boolean | null {
  return has("collectionStore.BIsHidden") ? !!g.collectionStore.BIsHidden(appid) : null;
}

// Все скрытые сейчас AppID (для экрана «Первый запуск»). Нет API → null.
export function hiddenAppIds(): number[] | null {
  if (!has("collectionStore.GetCollection")) return null;
  const col = g.collectionStore.GetCollection("hidden");
  const apps = col?.allApps;
  if (!Array.isArray(apps)) return null;
  return apps.map((a: any) => Number(a?.appid)).filter((n: number) => Number.isFinite(n));
}

// Вид обложки → номер типа для SetCustomArtworkForApp (сверено с ASSET_TYPE в decky-steamgriddb на Деке 28.11.2026).
// 0.3.3: только то, что Steam принимает (по коду Steam — типы 0–3; файлы — только png/jpg; стенд 01.12.2026:
// ни одной _icon и .webp среди 96 сохранённых). Иконку ярлыка Steam ставит другой функцией — плагин её не ставит.
export const ART_TYPE: Record<string, number> = { grid_p: 0, hero: 1, logo: 2, grid: 3 };
export const ART_EXT = ["png", "jpg"];
export function steamTakesArt(kind: string, ext: string): boolean {
  return kind in ART_TYPE && ART_EXT.includes(String(ext).toLowerCase().replace("jpeg", "jpg"));
}

export interface Desired { show: number[]; hide: number[] }
export interface Applied { ok: boolean; hidden: number[]; shown: number[]; failed: number[] }

// Идемпотентно: скрываем только видимое, показываем только скрытое. В hidden/shown — ТОЛЬКО реальные изменения
// (уже скрытое вручную в hidden не попадает → плагин его потом не покажет).
export async function applyDesired(d: Desired): Promise<Applied> {
  const res: Applied = { ok: ready(), hidden: [], shown: [], failed: [] };
  if (!res.ok) return res;
  const toHide = d.hide.filter((a) => isHidden(a) === false);
  const toShow = d.show.filter((a) => isHidden(a) === true);
  if (toHide.length) await g.collectionStore.SetAppsAsHidden(toHide, true);
  if (toShow.length) await g.collectionStore.SetAppsAsHidden(toShow, false);
  for (const a of toHide) (isHidden(a) === true ? res.hidden : res.failed).push(a);   // этап 8: проверка BIsHidden
  for (const a of toShow) (isHidden(a) === false ? res.shown : res.failed).push(a);
  return res;
}

// 0.3.24, причина Б (решение владельца 11.12.2026): запись «скрыто плагином» — ДО просьбы к Steam скрыть, а не после
// подтверждения BIsHidden. Живой Дек 11.12: Steam скрывал плитку позже проверки → запись не делалась → плитка
// оставалась скрытой навсегда (показываем только скрытое плагином). Запись снимается, если:
//   • вызов скрытия упал;
//   • плитка реально показана;
//   • сверка просит показать, а плитка видна дольше STALE_MS подряд (запись ложная: Steam не скрыл). Не сразу —
//     Steam может применить скрытие позже, снятая раньше времени запись снова оставила бы плитку скрытой навсегда.
// Ручное скрытие пользователя: в toHide попадает только ВИДИМАЯ плитка, уже скрытая — никогда не записывается.
export type Rec = (hidden: number[], shown: number[]) => Promise<unknown>;
export const STALE_MS = 10000;
const staleSince = new Map<number, number>();
export async function applyDesiredRecorded(d: Desired, rec: Rec, now: () => number = Date.now): Promise<Applied> {
  const res: Applied = { ok: ready(), hidden: [], shown: [], failed: [] };
  if (!res.ok) return res;
  let toHide = d.hide.filter((a) => isHidden(a) === false);
  const toShow = d.show.filter((a) => isHidden(a) === true);
  const visible = new Set(d.show.filter((a) => isHidden(a) === false));
  for (const a of [...staleSince.keys()]) if (!visible.has(a)) staleSince.delete(a);
  const stale: number[] = [];
  for (const a of visible) {
    const since = staleSince.get(a);
    if (since === undefined) staleSince.set(a, now());
    else if (now() - since >= STALE_MS) { stale.push(a); staleSince.set(a, Infinity); }   // живой Дек 11.12: один раз, пока видна
  }
  if (toHide.length) {
    await rec(toHide, []);                                                   // сначала запись, потом просьба к Steam
    try {
      await g.collectionStore.SetAppsAsHidden(toHide, true);
    } catch {
      await rec([], toHide);                                                 // скрыть не удалось — запись снимается
      res.failed.push(...toHide);
      toHide = [];
    }
  }
  if (toShow.length) {
    try { await g.collectionStore.SetAppsAsHidden(toShow, false); } catch { /* запись остаётся — повтор на сверке */ }
  }
  for (const a of toHide) if (isHidden(a) === true) res.hidden.push(a);     // для журнала; не подтверждено — запись держим
  for (const a of toShow) (isHidden(a) === false ? res.shown : res.failed).push(a);
  const drop = [...res.shown, ...stale];
  if (drop.length) await rec([], drop);
  return res;
}

// Текущий аккаунт (account_id = SteamID64 − 76561197960265728). Путь в интерфейсе Steam НЕ проверен на Деке.
export function currentAccount(): string | null {
  try {
    const id64 = g.App?.m_CurrentUser?.strSteamID;
    if (!id64) return null;
    return (BigInt(id64) - 76561197960265728n).toString();
  } catch {
    return null;
  }
}

// Имя в Steam (persona name) для строки статуса. Путь проверен на Деке через CDP 29.11.2026 (строка).
// Логин (App.m_CurrentUser.strAccountName) НЕ используем никогда. Нет имени → null (панель пишет «аккаунт ✓»).
export function personaName(): string | null {
  try {
    const n = g.g_FriendsUIApp?.FriendStore?.self?.m_persona?.m_strPlayerName;
    return typeof n === "string" && n.trim() ? n.trim() : null;
  } catch {
    return null;
  }
}

// 0.3.2: бэкенд отдаёт exe/start_dir в формате shortcuts.vdf — уже в кавычках ("/путь/x.sh"). AddShortcut Steam
// сам берёт путь в кавычки (и StartDir выводит из exe) → было ""/путь/x.sh"" (проверено на Деке 01.12.2026 по
// shortcuts.vdf). Поэтому в AddShortcut — путь БЕЗ внешних кавычек. Параметры запуска — как есть.
export function unquotePath(p: string): string {
  let s = String(p ?? "").trim();
  while (s.length >= 2 && s.startsWith('"') && s.endsWith('"')) s = s.slice(1, -1).trim();
  return s;
}

// 0.3.24: compatTool — ПК-игра (Proton): назначается ТОЛЬКО что созданной своей плитке функцией Steam
// SpecifyCompatTool (по умолчанию Proton Experimental; пользователь меняет в свойствах игры). Чужим плиткам — никогда.
export const PC_COMPAT_TOOLS = ["proton_experimental"];
export async function addShortcut(name: string, exe: string, startDir: string, launchOptions: string,
                                  compatTool?: string): Promise<number | null> {
  if (!has("SteamClient.Apps.AddShortcut")) return null;
  const appid = await g.SteamClient.Apps.AddShortcut(name, unquotePath(exe), unquotePath(startDir), launchOptions);
  if (typeof appid !== "number") return null;
  // Как EmuDecky: имя и параметры выставляем отдельно (AddShortcut может их игнорировать).
  if (has("SteamClient.Apps.SetShortcutName")) g.SteamClient.Apps.SetShortcutName(appid, name);
  if (has("SteamClient.Apps.SetShortcutLaunchOptions")) g.SteamClient.Apps.SetShortcutLaunchOptions(appid, launchOptions);
  if (compatTool && PC_COMPAT_TOOLS.includes(compatTool) && has("SteamClient.Apps.SpecifyCompatTool"))
    g.SteamClient.Apps.SpecifyCompatTool(appid, compatTool);
  return appid;
}

// 0.3.2: убрать ярлык — ТОЛЬКО (а) копию, которую плагин только что сам создал и бэкенд отверг как дубль,
// (б) лишние копии, выбранные пользователем и проверенные бэкендом (plan_remove_duplicates). Нет API → false.
export async function removeShortcut(appid: number): Promise<boolean> {
  if (!has("SteamClient.Apps.RemoveShortcut")) return false;
  await g.SteamClient.Apps.RemoveShortcut(appid);
  return true;
}

// Шаг 2 (0.3.0): карта смонтировалась под другим путём → поправить путь в уже созданном ярлыке функциями Steam.
// Все нужные функции проверяются ДО первого вызова: полправки (exe новый, параметры старые) хуже, чем ничего.
export interface PathFix { appid: number; set: { exe?: string; start_dir?: string; launch_options?: string } }
const SETTERS: Record<string, string> = {
  exe: "SetShortcutExe", start_dir: "SetShortcutStartDir", launch_options: "SetShortcutLaunchOptions",
};

export function updateShortcutPath(f: PathFix): boolean {
  const keys = Object.keys(f.set ?? {}).filter((k) => k in SETTERS);
  if (!keys.length || !keys.every((k) => has(`SteamClient.Apps.${SETTERS[k]}`))) return false;
  for (const k of keys) g.SteamClient.Apps[SETTERS[k]](f.appid, (f.set as any)[k]);
  return true;
}

// 0.3.13: правка пути повторяется на КАЖДОЙ новой сверке (seq), пока бэкенд по shortcuts.vdf видит старый путь
// (Steam мог перезаписать её, загружая плитки после входа в аккаунт). Не чаще раза на сверку, не больше PATH_TRIES.
// Память — на аккаунт + AppID. Плитка ещё не загружена Steam (нет в appStore) → правку не шлём, ждём.
export const PATH_TRIES = 5;
export interface PathTry { seq: number; tries: number; set: string }

export function pendingPathFixes(fixes: PathFix[] | undefined, mem: Map<string, PathTry>, account: string,
                                 seq: number, loaded: (appid: number) => boolean): PathFix[] {
  return (fixes ?? []).filter((f) => {
    if (!loaded(f.appid)) return false;
    const m = mem.get(account + ":" + f.appid);
    if (!m || m.set !== JSON.stringify(f.set)) return true;    // новая правка
    return m.seq !== seq && m.tries < PATH_TRIES;               // та же: повтор только на новой сверке
  });
}

export function markPathTried(mem: Map<string, PathTry>, account: string, seq: number, f: PathFix) {
  const k = account + ":" + f.appid, s = JSON.stringify(f.set), m = mem.get(k);
  mem.set(k, { seq, set: s, tries: (m && m.set === s ? m.tries : 0) + 1 });
}

// 0.3.13: плитка загружена Steam (есть в библиотеке в памяти Steam) — только тогда правка пути имеет смысл.
export function tileLoaded(appid: number): boolean {
  try { return !!g.appStore?.GetAppOverviewByAppID?.(appid); } catch { return false; }
}

// Шаг 6: идёт ли игра (окно поверх игры не показываем). Нет API → считаем «идёт» (только уведомление — безопаснее).
export function inGame(): boolean {
  try {
    const st = g.SteamUIStore;
    if (!st || !("MainRunningAppID" in Object(st))) return true;
    return st.MainRunningAppID != null && st.MainRunningAppID !== 0;
  } catch {
    return true;
  }
}

// 0.3.19 (решение пользователя 04.12.2026): открыто ли боковое меню Steam (быстрого доступа / главное). Пока открыто —
// окна плагина не открываем (живая проверка 0.3.18: окно открылось под меню Decky сразу после установки, и первое
// «Не сейчас» ушло меню). Только чтение свойства Steam. Нет API → «не открыто» (как до 0.3.19).
export function sideMenuOpen(): boolean {
  try {
    const st = g.SteamUIStore;
    const ws = st?.WindowStore ?? st?.m_WindowStore;
    const ms = ws?.GamepadUIMainWindowInstance?.MenuStore;
    const v = typeof ms?.GetOpenSideMenu === "function" ? ms.GetOpenSideMenu() : ms?.m_eOpenSideMenu;
    return typeof v === "number" && v !== 0;
  } catch {
    return false;
  }
}

// 0.3.20: вход в аккаунт закончен — Steam сам ставит флаг после инициализации служб (sp.js: m_bServicesInitialized,
// GetServicesInitialized(), затем SteamClient.UI.NotifyAppInitialized). Только чтение. Нет API → «готово» (как раньше).
export function servicesReady(): boolean {
  try {
    const a = g.App;
    if (!a) return true;
    if (typeof a.GetServicesInitialized === "function") return a.GetServicesInitialized() === true;
    if (typeof a.m_bServicesInitialized === "boolean") return a.m_bServicesInitialized;
    return true;
  } catch {
    return true;
  }
}

// 0.3.6: событие Steam «вышел из сна». Проверено на Деке 01.12.2026 (drive.py probe-names):
// SteamClient.System.RegisterForOnResumeFromSuspend НЕТ (undefined, хотя есть в типах @decky/ui);
// есть SteamClient.User.RegisterForResumeSuspendedGamesProgress — по коду Steam (sp.js OnSystemResumedFromSuspend)
// на КАЖДОМ пробуждении Steam вызывает ResumeSuspendedGames → этот обработчик получает ход. Несколько вызовов за
// пробуждение — бэкенд склеивает (begin_resume). Нет функции → null: бэкенд поймает пробуждение по часам.
export const RESUME_HOOKS = ["SteamClient.System.RegisterForOnResumeFromSuspend", "SteamClient.User.RegisterForResumeSuspendedGamesProgress"];
export function onResume(cb: () => void): (() => void) | null {
  const path = RESUME_HOOKS.find((p) => has(p));
  if (!path) return null;
  try {
    const [, ns, fn] = path.split(".");
    const h = g.SteamClient[ns][fn](() => cb());
    return () => { try { h?.unregister?.(); } catch { /* уже снят */ } };
  } catch {
    return null;
  }
}

// 0.3.6: какая игра сейчас запущена (null — никакая / нет API).
export function runningAppId(): number | null {
  try {
    const id = g.SteamUIStore?.MainRunningAppID;
    return typeof id === "number" && id !== 0 ? id : null;
  } catch {
    return null;
  }
}

// 0.3.6: накопитель выдернули, пока с него идёт игра → её НЕ скрываем, пока она запущена (скрыть запущенную игру
// — лишнее вмешательство в Steam). Скроется на следующей сверке после выхода (опрос раз в 10 с).
export function holdRunning(d: Desired, running: number | null): { desired: Desired; held: number | null } {
  if (running === null || !d.hide.includes(running)) return { desired: d, held: null };
  return { desired: { show: d.show, hide: d.hide.filter((a) => a !== running) }, held: running };
}

export function appName(appid: number): string {
  return has("appStore.GetAppOverviewByAppID") ? (g.appStore.GetAppOverviewByAppID(appid)?.display_name ?? String(appid)) : String(appid);
}

export async function setArtwork(appid: number, base64: string, ext: string, assetType: number): Promise<boolean> {
  if (!has("SteamClient.Apps.SetCustomArtworkForApp")) return false;
  await g.SteamClient.Apps.SetCustomArtworkForApp(appid, base64, ext, assetType);
  return true;
}

// 0.4.0 «Обложки» → «Убрать»: снять обложку вида с плитки текущего аккаунта (функция Steam). Нет API → false.
export async function clearArtwork(appid: number, assetType: number): Promise<boolean> {
  if (!has("SteamClient.Apps.ClearCustomArtworkForApp")) return false;
  await g.SteamClient.Apps.ClearCustomArtworkForApp(appid, assetType);
  return true;
}
