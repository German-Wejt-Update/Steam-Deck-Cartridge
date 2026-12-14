// Учёт игр (0.3.0/0.3.2): добавить игру с карты в библиотеку БЕЗ ДУБЛЕЙ и сразу записать AppID в базу плагина.
//   0.3.2: перед AddShortcut — claim в бэкенде (ярлык уже есть → linked; игру уже добавляют → busy).
// Без @decky — зависимости передаются параметрами (тесты: tests/library.test.mjs).
//   existing_appid → ярлык уже есть (свой/SRM): новый не создаём, только запоминаем AppID;
//   removed        → пользователь сам удалил ярлык: возвращаем ТОЛЬКО по явному выбору (explicit=true);
//   иначе          → AddShortcut через Steam → AppID сразу в базу (не ждём, пока Steam запишет shortcuts.vdf).

export interface GameToAdd {
  name: string; rom: string;
  shortcut: { name: string; exe: string; start_dir: string; launch_options: string; compat_tool?: string } | null;
  existing_appid?: number | null; removed?: boolean;
}

export interface LibraryDeps {
  addShortcut: (name: string, exe: string, startDir: string, launchOptions: string, compatTool?: string) => Promise<number | null>;
  register: (uuid: string, rel: string, appid: number, account: string | null, name: string, token?: string | null) => Promise<unknown>;
  forgetRemoved: (uuid: string, rel: string) => Promise<unknown>;
  account: () => string | null;
  // 0.3.2: резерв в бэкенде ПЕРЕД AddShortcut — один живой ярлык на игру на аккаунт (бэкенд — единый арбитр
  // для всех окон, автодобавления и повторных нажатий).
  claim: (uuid: string, rel: string) => Promise<{ existing?: number; token?: string } | { error: string }>;
  release: (token: string) => Promise<unknown>;
  removeShortcut: (appid: number) => Promise<boolean>;
  // сборка 1: «этот ярлык создал плагин» — сразу после AddShortcut, до привязки (слияние дублей, план №2)
  created?: (appid: number) => Promise<unknown>;
}

export type AddResult = "linked" | "created" | "skipped_removed" | "no_emulator" | "busy" | "failed";

const errOf = (x: unknown): string | null =>
  x && typeof x === "object" && "error" in (x as object) ? String((x as any).error) : null;

// Защита от двойного нажатия в ЭТОМ окне (быстрый отказ без вызова бэкенда). Главная защита — claim в бэкенде.
const inFlight = new Set<string>();

export async function ensureShortcut(uuid: string, g: GameToAdd, deps: LibraryDeps, explicit = false): Promise<{ result: AddResult; appid: number | null }> {
  const key = uuid + "\u0000" + g.rom;
  if (inFlight.has(key)) return { result: "busy", appid: null };
  inFlight.add(key);
  try {
    const acc = deps.account();
    if (g.existing_appid) {
      await deps.register(uuid, g.rom, g.existing_appid, acc, g.name);
      return { result: "linked", appid: g.existing_appid };
    }
    if (g.removed) {
      if (!explicit) return { result: "skipped_removed", appid: null };
      await deps.forgetRemoved(uuid, g.rom);
    }
    if (!g.shortcut) return { result: "no_emulator", appid: null };
    const c = await deps.claim(uuid, g.rom);            // список в окне мог устареть — решает бэкенд
    const ce = errOf(c);
    if (ce) return { result: ce === "busy" ? "busy" : ce === "removed by user" ? "skipped_removed" : "failed", appid: null };
    const cl = c as { existing?: number; token?: string };
    if (cl.existing) {
      await deps.register(uuid, g.rom, cl.existing, acc, g.name);
      return { result: "linked", appid: cl.existing };
    }
    const token = cl.token ?? null;
    if (!token) return { result: "failed", appid: null };
    const s = g.shortcut;
    let appid: number | null = null;
    try {
      appid = await deps.addShortcut(s.name, s.exe, s.start_dir, s.launch_options, s.compat_tool);   // 0.3.24: ПК — Proton
    } catch {
      appid = null;
    }
    if (appid === null) {
      await deps.release(token);
      return { result: "failed", appid: null };
    }
    try { await deps.created?.(appid); } catch { /* только отметка */ }
    const r = await deps.register(uuid, g.rom, appid, acc, g.name, token);
    const re = errOf(r);
    if (re === "duplicate") {                           // ярлык на игру уже есть → только что созданную копию убираем
      await deps.removeShortcut(appid);
      return { result: "busy", appid: null };
    }
    if (re) return { result: "failed", appid };
    return { result: "created", appid };
  } finally {
    inFlight.delete(key);
  }
}

// Шаг 8 (0.3.0): обложки НОВОГО ярлыка. Порядок: 1) с карты (если «Обложки с карты» ВКЛ); 2) у пользователя —
// у только что созданного ярлыка их нет; 3) SteamGridDB — только недостающие и только при ВКЛ + ключ (ключ — в бэкенде).
export type Img = { b64: string; ext: string };
export interface ArtDeps {
  kinds: Record<string, number>;                                                  // ART_TYPE
  cardArt: (uuid: string, rel: string) => Promise<Img | null | { error: string }>;
  sgdbArt: (name: string, kinds: string[]) => Promise<Record<string, Img> | { error: string }>;
  setArtwork: (appid: number, b64: string, ext: string, type: number) => Promise<boolean>;
  onApplied?: (it: { appid: number; kind: string; src: string }) => void;          // 0.4.0: отметка источника (§7)
}
const isImg = (x: unknown): x is Img => !!x && typeof x === "object" && "b64" in (x as object) && "ext" in (x as object);
// 0.3.3: Steam принимает в SetCustomArtworkForApp только png/jpg (webp отвергает) — остальное не отправляем.
const extOf = (path: string) => (String(path).split(".").pop() ?? "").toLowerCase().replace("jpeg", "jpg");
export const steamExt = (ext: string) => ["png", "jpg"].includes(String(ext).toLowerCase().replace("jpeg", "jpg"));
export const SGDB_KINDS = ["grid_p", "grid", "hero", "logo"];

export async function applyArtwork(uuid: string, appid: number, g: { name: string; art?: Record<string, string> },
                                   opts: { art_card: boolean; sgdb: boolean; sgdb_has_key: boolean }, deps: ArtDeps): Promise<number> {
  let n = 0;
  const done = new Set<string>();
  if (opts.art_card) {
    for (const [kind, rel] of Object.entries(g.art ?? {})) {
      if (!(kind in deps.kinds) || !steamExt(extOf(rel))) continue;          // webp с карты — не читаем и не шлём
      const a = await deps.cardArt(uuid, rel);
      if (isImg(a) && steamExt(a.ext) && await deps.setArtwork(appid, a.b64, a.ext, deps.kinds[kind])) {
        done.add(kind); n++; deps.onApplied?.({ appid, kind, src: "card" });
      }
    }
  }
  const missing = SGDB_KINDS.filter((k) => !done.has(k));
  if (opts.sgdb && opts.sgdb_has_key && missing.length) {
    const r = await deps.sgdbArt(g.name, missing);
    if (r && !("error" in r)) {
      for (const [kind, img] of Object.entries(r)) {
        if (kind in deps.kinds && missing.includes(kind) && isImg(img) && steamExt(img.ext) && await deps.setArtwork(appid, img.b64, img.ext, deps.kinds[kind])) {
          n++; deps.onApplied?.({ appid, kind, src: "sgdb" });
        }
      }
    }
  }
  return n;
}

// 0.3.2: обложки УЖЕ добавленных ярлыков (любого аккаунта): бэкенд отдаёт только недостающие виды
// (art_todo: картридж → семья на этом Деке → SteamGridDB), здесь — только поставить. Неизвестный вид — пропуск.
export async function applyArtTodo(items: { appid: number; kind: string; b64: string; ext: string }[] | unknown,
                                   kinds: Record<string, number>,
                                   setArtwork: (appid: number, b64: string, ext: string, type: number) => Promise<boolean>,
                                   // 0.4.0: кто поставил (user / sgdb / card / family) — для закона «Ручная обложка» (§7)
                                   onApplied?: (it: { appid: number; kind: string; src: string }) => void): Promise<{ ok: number; failed: number }> {
  let ok = 0, failed = 0;
  if (!Array.isArray(items)) return { ok, failed };
  for (const it of items as { appid: number; kind: string; b64: string; ext: string }[]) {
    const okShape = !!it && typeof it === "object" && typeof it.appid === "number" && typeof it.kind === "string"
      && it.kind in kinds && typeof it.b64 === "string" && typeof it.ext === "string";
    if (!okShape) { failed++; continue; }
    if (!steamExt(it.ext)) continue;                                      // Steam не примет (webp) — не шлём
    try {
      if (await setArtwork(it.appid, it.b64, it.ext, kinds[it.kind])) {
        ok++;
        const src = (it as { src?: unknown }).src;
        if (onApplied && typeof src === "string") onApplied({ appid: it.appid, kind: it.kind, src });
      } else failed++;
    } catch {
      failed++;
    }
  }
  return { ok, failed };
}

// 0.3.3: автодобавление (семейный режим / «запомнить: да») — игры появляются РАЗОМ, а не по одной.
//   1) все ярлыки — одним проходом, каждый сразу после создания скрывается (в библиотеке их ещё не видно);
//   2) обложки — отдельным шагом, когда все ярлыки уже есть (параллельно, не больше artParallel);
//   3) показ — ОДНИМ пакетным вызовом в конце (одно SetAppsAsHidden(false) на весь проход).
// Скрытое плагином сразу записывается в базу (record): если проход прервётся, следующая сверка их покажет.
// Уже существующие ярлыки (linked) не скрываются и не показываются — их видимость решает обычная сверка.
// 0.3.6: в Steam одновременно не больше ОДНОЙ картинки (картинки до 8 МБ в base64), чтение с карты — параллельно.
export function serialize<A extends unknown[], R>(fn: (...a: A) => Promise<R>): (...a: A) => Promise<R> {
  let chain: Promise<unknown> = Promise.resolve();
  return (...a: A) => {
    const run = chain.then(() => fn(...a));
    chain = run.catch(() => undefined);
    return run;
  };
}

export interface BatchDeps extends LibraryDeps {
  hide: (ids: number[]) => Promise<number[]>;          // → реально скрытые (BIsHidden)
  show: (ids: number[]) => Promise<number[]>;          // → реально показанные; ОДИН вызов Steam на весь список
  record: (hidden: number[], shown: number[]) => Promise<unknown>;
  art: (appid: number, g: GameToAdd & { art?: Record<string, string> }) => Promise<number>;
  now?: () => number;
  artParallel?: number;
}
export interface BatchResult {
  created: number; linked: number; failed: number; art: number; shown: number[];
  msAdd: number; msArt: number;
}

export async function runLimited<T>(items: T[], limit: number, fn: (x: T) => Promise<void>): Promise<void> {
  let i = 0;
  const worker = async () => {
    while (i < items.length) {
      const x = items[i++];
      try { await fn(x); } catch { /* одна игра не мешает остальным */ }
    }
  };
  await Promise.all(Array.from({ length: Math.max(1, Math.min(limit, items.length)) }, worker));
}

// 0.3.6: SetAppsAsHidden — это сохранение всей коллекции «скрытые» (код Steam: AddOrRemoveApp → Save), поэтому
// новые ярлыки скрываются ОДНИМ вызовом. Чтобы игры не мелькали в библиотеке, между первым AddShortcut и этим
// вызовом нет обращений к бэкенду: сначала резерв (claim) всех игр, потом подряд только AddShortcut, сразу одно
// скрытие, и лишь затем запись AppID в базу (register). Окно «видно до скрытия» = время самих AddShortcut.
export async function autoAddBatch(uuid: string, games: (GameToAdd & { art?: Record<string, string> })[],
                                   deps: BatchDeps): Promise<BatchResult> {
  const now = deps.now ?? (() => Date.now());
  const res: BatchResult = { created: 0, linked: 0, failed: 0, art: 0, shown: [], msAdd: 0, msArt: 0 };
  const made: { appid: number; g: GameToAdd & { art?: Record<string, string> } }[] = [];
  const t0 = now();
  const acc = deps.account();
  const keys: string[] = [];
  const todo: { g: GameToAdd & { art?: Record<string, string> }; token: string; appid?: number | null }[] = [];
  try {
    for (const g of games) {                                       // 1) резерв в бэкенде (Steam не трогаем)
      const key = uuid + "\u0000" + g.rom;
      if (inFlight.has(key)) { res.failed++; continue; }
      inFlight.add(key); keys.push(key);
      try {
        if (g.existing_appid) { await deps.register(uuid, g.rom, g.existing_appid, acc, g.name); res.linked++; continue; }
        if (g.removed || !g.shortcut) { res.failed++; continue; }
        const c = await deps.claim(uuid, g.rom);
        if (errOf(c)) { res.failed++; continue; }
        const cl = c as { existing?: number; token?: string };
        if (cl.existing) { await deps.register(uuid, g.rom, cl.existing, acc, g.name); res.linked++; continue; }
        if (!cl.token) { res.failed++; continue; }
        todo.push({ g, token: cl.token });
      } catch { res.failed++; }
    }
    for (const t of todo) {                                        // 2) ярлыки — подряд, без бэкенда между ними
      const s = t.g.shortcut!;
      try { t.appid = await deps.addShortcut(s.name, s.exe, s.start_dir, s.launch_options, s.compat_tool); } catch { t.appid = null; }
    }
    const ids = todo.filter((t) => t.appid != null).map((t) => t.appid as number);
    let hidden: number[] = [];
    let asked: number[] = [];
    const gone: number[] = [];
    if (ids.length) {                                              // 3) ОДИН вызов скрытия на все новые ярлыки
      // 0.3.24, причина Б: запись «скрыто плагином» отправляется ДО просьбы к Steam (без ожидания — между AddShortcut
      // и скрытием по-прежнему нет пауз). Раньше писали только подтверждённое BIsHidden сразу после вызова — Steam
      // скрывал позже, запись терялась, плитка оставалась скрытой навсегда. Вызов скрытия упал — запись снимается.
      const pre = deps.record(ids, []).catch(() => undefined);
      let threw = false;
      try { hidden = await deps.hide(ids); } catch { hidden = []; threw = true; }
      await pre;
      if (threw) { try { await deps.record([], ids); } catch { /* сверка повторит */ } } else asked = ids;
    }
    for (const id of ids) { try { await deps.created?.(id); } catch { /* только отметка */ } }   // после скрытия
    for (const t of todo) {                                        // 4) AppID в базу
      if (t.appid == null) { await deps.release(t.token); res.failed++; continue; }
      const r = await deps.register(uuid, t.g.rom, t.appid, acc, t.g.name, t.token);
      const re = errOf(r);
      if (re === "duplicate") { await deps.removeShortcut(t.appid); gone.push(t.appid); res.failed++; continue; }
      if (re) { res.failed++; continue; }
      res.created++;
      made.push({ appid: t.appid, g: t.g });
    }
    const t1 = now();
    res.msAdd = t1 - t0;
    await runLimited(made, deps.artParallel ?? 3, async (m) => { const n = await deps.art(m.appid, m.g); res.art += n; });  // 5)
    res.msArt = now() - t1;
    // 6) показ — один пакетный вызов. 0.3.24, причина Б: показываем все новые плитки, которые просили скрыть (а не
    // только подтверждённые); запись снимается только с реально показанных. Остальные остаются в записи — их покажет
    // обычная сверка (а ложную запись видимой плитки она снимет сама, applyDesiredRecorded).
    const toShow = (asked.length ? asked : hidden).filter((a) => made.some((m) => m.appid === a));
    if (toShow.length) {
      res.shown = await deps.show(toShow);
      if (res.shown.length) await deps.record([], res.shown);
    }
    if (gone.length) await deps.record([], gone);                  // плитку убрали (дубль) — записи не место
  } finally {
    for (const k of keys) inFlight.delete(k);
  }
  return res;
}
