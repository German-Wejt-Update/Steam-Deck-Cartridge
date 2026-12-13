// Шаг 6 (0.3.0): когда показывать окно «Найдены новые игры». Чистая логика без @decky (tests/offers.test.mjs).
//   ask  + в библиотеке/меню → открыть окно (существующий экран «Чужая карта») — один раз на набор игр;
//   ask  + идёт игра         → только уведомление (один раз); окно — после выхода из игры;
//   auto (и не «Наблюдение») → добавить без окна (семейный режим / «запомнить: да») — шаг 7;
//   snoozed / none           → ничего.

export interface EmuPlatform { system: string; name: string; count: number }
export interface WaitingGame { rom: string; name: string; system: string; platform: string }
export interface Offer {
  uuid: string; label: string; foreign: boolean; mode: "ask" | "auto" | "none" | "snoozed";
  count: number; roms: string[];
  emu_prompt?: EmuPlatform[];       // 0.3.3: окно «Нет эмулятора» нужно (есть игры без эмулятора, ещё не показанные)
  waiting?: WaitingGame[];          // 0.3.3: игры с пометкой «нет эмулятора» (панель — всегда)
  emu_ready?: boolean;              // 0.3.3: эмулятор появился — эти игры только с подтверждения (обычное окно)
  mount_id?: string;                // 0.3.8: ID монтирования — новый при каждой вставке накопителя
}
export type Action = { kind: "open" | "toast" | "auto" | "emu_open" | "emu_toast"; offer: Offer; key: string }
  | { kind: "drive_open"; drive: Drive; key: string };
export interface OfferMemory {
  opened: Set<string>; toasted: Set<string>; auto: Set<string>; emuOpened: Set<string>; emuToasted: Set<string>;
  drives: Set<string>;
  repair?: Set<string>; repairToasted?: Set<string>;     // 0.3.24 окно «Скрытые игры»
  gone?: Set<string>;                                     // 0.3.26 окно «С накопителя пропали все игры»
}
// 0.3.18: внешний накопитель без согласия (CORE_LOGIC §4). Окно-предупреждение — ВСЕГДА при вставке, при любых
// настройках («Наблюдение», семейный режим, «Спрашивать о чужих») — один раз на вставку (ключ = UUID + номер
// вставки): «Не сейчас» / «Назад» — до следующей вставки. В игре — не открываем, откроется после выхода.
export interface Drive { uuid: string; label: string; mount_id: string }
export const driveKey = (d: Drive) => d.uuid + "\n#" + d.mount_id;

export const newMemory = (): OfferMemory => ({ opened: new Set(), toasted: new Set(), auto: new Set(),
                                               emuOpened: new Set(), emuToasted: new Set(), drives: new Set(),
                                               repair: new Set(), repairToasted: new Set(), gone: new Set() });
// 0.3.8: номер вставки накопителя в ключах окон (пусто — бэкенд старый / тесты эталона).
const insertion = (o: Offer) => (o.mount_id ? "\n#" + o.mount_id : "");
// 0.3.3: ключ окна «Нет эмулятора» = карта + платформы и число игр (бэкенд сам помнит ОК/Пропустить по играм).
// 0.3.8: + номер вставки — окно, закрытое «Назад» без ответа, откроется при следующей вставке.
export const emuKey = (o: Offer) => o.uuid + "\n" + (o.emu_prompt ?? []).map((p) => p.system + ":" + p.count).join(",")
  + insertion(o);

// Ключ = карта + набор игр: появились ещё игры → спросим снова.
export const offerKey = (o: Offer) => o.uuid + "\n" + [...o.roms].sort().join("\n");
// 0.3.8: окно / уведомление «Найдены новые игры» — один раз на ВСТАВКУ и набор игр. «Назад» без ответа — до
// следующей вставки (как «Не сейчас»); пока накопитель вставлен — кнопка «Новые игры: N → Добавить» в панели.
// Автодобавление (auto) — по offerKey без номера вставки, как в эталоне.
export const askKey = (o: Offer) => offerKey(o) + insertion(o);

export function plan(offers: Offer[] | undefined, inGame: boolean, observe: boolean, mem: OfferMemory,
                     drives?: Drive[], menuOpen = false): Action[] {
  const out: Action[] = [];
  // 0.3.19: открыто боковое меню Steam → ни одно окно не открываем (и не помечаем показанным): откроется после
  // закрытия меню, на следующей сверке/опросе. Автодобавление и уведомления в игре — как раньше.
  let opening = menuOpen;
  // 0.3.18: предупреждение о внешнем накопителе — раньше всех окон (до согласия его игр нет нигде)
  for (const d of drives ?? []) {
    const key = driveKey(d);
    if (inGame || opening || mem.drives.has(key)) continue;
    out.push({ kind: "drive_open", drive: d, key });
    opening = true;
  }
  // 0.3.3: окно «Нет эмулятора» — раньше окна «Найдены новые игры» (оно решает, что вообще можно добавить).
  // Вне игры — само, один раз на набор игр; в игре — только уведомление. Автодобавление остального не ждёт его.
  for (const o of offers ?? []) {
    if (!o.emu_prompt?.length) continue;
    const key = emuKey(o);
    if (mem.emuOpened.has(key)) continue;
    if (inGame) {
      if (!mem.emuToasted.has(key)) out.push({ kind: "emu_toast", offer: o, key });
    } else if (!opening) {
      out.push({ kind: "emu_open", offer: o, key });
      opening = true;
    }
  }
  for (const o of offers ?? []) {
    if (!o.count) continue;
    const key = offerKey(o);
    if (o.mode === "auto" && !observe) {
      if (!mem.auto.has(key)) out.push({ kind: "auto", offer: o, key });
      continue;
    }
    if (o.mode !== "ask" && o.mode !== "auto") continue;          // auto при «Наблюдении» = спросить
    const ak = askKey(o);
    if (mem.opened.has(ak)) continue;
    if (inGame) {
      if (!mem.toasted.has(ak)) out.push({ kind: "toast", offer: o, key: ak });
    } else if (!opening) {
      out.push({ kind: "open", offer: o, key: ak });               // одно окно за раз
      opening = true;
    }
  }
  return out;
}

// 0.3.24 окно «Скрытые игры» (key — пусто, если спрашивать нечего): ПОСЛЕ всех окон плана, по тем же правилам —
// одно окно за раз (busy: меню открыто / окно на экране / план уже открывает окно), в игре только уведомление,
// один раз на вставку («Назад» — до следующей вставки). «Наблюдение» — не спрашиваем (в Steam ничего не меняем).
export type RepairAction = { kind: "repair_open" | "repair_toast"; key: string } | null;
export function planRepair(key: string, inGame: boolean, observe: boolean, mem: OfferMemory, busy: boolean,
                           before: Action[]): RepairAction {
  if (!key || observe) return null;
  mem.repair ??= new Set(); mem.repairToasted ??= new Set();
  if (mem.repair.has(key)) return null;
  if (inGame) return mem.repairToasted.has(key) ? null : { kind: "repair_toast", key };
  if (busy || before.some((a) => a.kind === "open" || a.kind === "emu_open" || a.kind === "drive_open")) return null;
  return { kind: "repair_open", key };
}

// 0.3.26: окно «С накопителя пропали все игры (N)» — вне игры, когда другого окна нет; одно за раз; в игре — ждём
// (ничего не убирается без ответа). «Наблюдение» — бэкенд и так не присылает.
export function planGone(keys: string[], inGame: boolean, mem: OfferMemory, busy: boolean, before: Action[],
                         repairOpen: boolean): string | null {
  mem.gone ??= new Set();
  if (inGame || busy || repairOpen || before.some((a) => a.kind === "open" || a.kind === "emu_open" || a.kind === "drive_open"))
    return null;
  return keys.find((k) => !mem.gone!.has(k)) ?? null;
}

// 0.3.3: раздел «Эмуляторы» — сверху «не найден» и «указан вручную», найденные сами — в «ещё ▾» (решение пользователя).
export interface EmuRow {
  system: string; name: string; games: number; waiting: number; source: "manual" | "auto" | "none";
  path: string; emulator: string | null; missing: string[];
}
export function splitEmuRows(rows: EmuRow[]): { top: EmuRow[]; more: EmuRow[] } {
  const rank = (r: EmuRow) => (r.source === "none" ? 0 : r.source === "manual" ? 1 : 2);
  const sorted = [...rows].sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
  return { top: sorted.filter((r) => r.source !== "auto"), more: sorted.filter((r) => r.source === "auto") };
}

// Окно: что сохранить по «ОК» — только выбранные строки, проверенные (без ошибки); с предупреждением — только
// если пользователь нажал «всё равно» (force). «Пропустить» не сохраняет ничего.
export interface EmuPick { path: string; emulator: string | null; warnings: string[]; force: boolean }
export function picksToSave(picks: Record<string, EmuPick | undefined>): { system: string; path: string; force: boolean }[] {
  return Object.entries(picks).filter(([, p]) => !!p && !!p.path && (!p.warnings.length || p.force))
    .map(([system, p]) => ({ system, path: p!.path, force: p!.force }));
}
