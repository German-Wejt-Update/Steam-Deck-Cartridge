// Cartridge — фронтенд. Руки: получает desired от бэкенда и применяет через steam.ts; экраны по эскизам.
import { addEventListener, callable, definePlugin, removeEventListener, routerHook, toaster } from "@decky/api";
import { ButtonItem, DropdownItem, Navigation, PanelSection, PanelSectionRow, staticClasses, ToggleField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { artTodo, Card, cardArt, cardsInfo, claimAdd, markCreated, forgetRemoved, getLog, getSettings, isErr, isWriting, newGames, recordArt, recordWindow, registerShortcut, releaseClaim, selected, sgdbArt, setSetting, Settings, SlotPending, slotsPending } from "./backend";
import { applyArtTodo, applyArtwork, ArtDeps, autoAddBatch, LibraryDeps, serialize } from "./library";
import { Drive as DriveInfo, newMemory, Offer, plan } from "./offers";
import { changed } from "./panel";
import { SgdbKey } from "./sgdbkey";
import Key from "./screens/Key";
import Help from "./screens/Help";
import { pendingText, pulledToast, showEmpty } from "./slots";
import { LANGUAGE_NAMES, setLanguage, SUPPORTED, t } from "./i18n";
import Make from "./screens/Make";
import Migrate from "./screens/Migrate";
import Prompt from "./screens/Prompt";
import Drive, { DrivePreview } from "./screens/Drive";
import Emulators, { EmulatorsSection } from "./screens/Emulators";
import { CartCard, CartIcon, Console, LogItem, Note, Primary, Root, ScrollGroup, Status, TitleView, WriteBusy } from "./ui";
import { servicesReady, sideMenuOpen } from "./steam";
import { holdReason, loginSettled, opened, setWindowLog, showing } from "./answer";
import { addShortcut, applyDesired, ART_TYPE, appName, currentAccount, holdRunning, inGame, markPathTried, onResume, PathFix, PathTry, pendingPathFixes, personaName, ready, removeShortcut, runningAppId, setArtwork, tileLoaded, updateShortcutPath } from "./steam";

const VERSION = "0.3.24-ru";      // = package.json (проверяет tests/ui.test.mjs)
const ROUTE_MAKE = "/cartridge/make";
const ROUTE_PROMPT = "/cartridge/prompt";
const ROUTE_MIGRATE = "/cartridge/migrate";
const ROUTE_EMU = "/cartridge/emulators";      // 0.3.3: окно «Нет эмулятора»
// 0.3.14 (решение пользователя 02.12.2026): ключ SteamGridDB — одна страница: поле, QR с телефона, из файла.
// Отдельное окно «Ключ с телефона» убрано; в панели — только строка «Ключ: …» и кнопка «Ввести ключ…».
const ROUTE_KEY = "/cartridge/key";
const ROUTE_HELP = "/cartridge/help";      // 0.3.16: «Помощь» → «Сообщить об ошибке»
const ROUTE_DRIVE = "/cartridge/drive";    // 0.3.18: «Внешний накопитель» — согласие перед первым использованием
const ROUTE_DRIVE_PREVIEW = "/cartridge/drive-preview";   // 0.3.19: то же окно для снимка, без накопителя (только e2e)

interface State {
  merge_remove?: number[];       // сборка 1, план №2: лишние копии, созданные плагином, — убрать
  current_account: string | null;
  observe: boolean;
  desired: { show: number[]; hide: number[] };
  preview: { show: number[]; hide: number[] };
  path_fixes?: PathFix[];        // 0.3.0: новый путь монтирования → поправить ярлыки (пусто при «Наблюдении»)
  seq?: number;                  // 0.3.13: номер сверки бэкенда — правка пути повторяется не чаще раза на сверку
  offers?: Offer[];              // 0.3.0: «Найдены новые игры» по вставленным картам
  drives?: DriveInfo[];          // 0.3.18: внешние накопители без согласия → окно-предупреждение
}

const getState = callable<[], State | null>("get_state");
// via — откуда применили (event / poll / button / restore): в журнале видно, доходит ли decky.emit.
const recordApplied = callable<[string, number[], number[], string], boolean>("record_applied");
const restoreAll = callable<[], { ids: number[]; observe_was: boolean; observe_changed: boolean } | { error: string }>("restore_all");
const recordPathFixed = callable<[number, number, string, number[]], boolean>("record_path_fixed");
const systemResumed = callable<[], boolean>("system_resumed");
const recordAutoAdded = callable<[number, number, number, number, number, number, number], boolean>("record_auto_added");
const resync = callable<[string], boolean>("resync");
const recordMerged = callable<[number[], number[]], boolean>("record_merged");

let applying = false;
const pulledShown = new Set<number>();               // 0.3.6: «вынут во время игры» уже показано
// 0.3.13: попытки правки пути (аккаунт:appid → сверка, число попыток). Правка повторяется на каждой НОВОЙ сверке,
// пока бэкенд по shortcuts.vdf видит старый путь; на той же сверке (опрос, повтор события) — не повторяется.
const pathTries = new Map<string, PathTry>();

// Применить desired, если интерфейс Steam готов и аккаунт совпадает с тем, для кого считал бэкенд.
// «Наблюдение»: бэкенд и так отдаёт пустой desired — здесь вторая страховка.
// Сборка 1 (семейный режим): память окон/автодобавления — СВОЯ у каждого аккаунта. Раньше была общей: после смены
// аккаунта без перезапуска интерфейса ключ «карта + игры» уже был «сделан» → второму аккаунту автодобавление не шло.
const offerMems = new Map<string, ReturnType<typeof newMemory>>();
const memFor = (acc: string | null) => {
  const k = acc ?? "";
  if (!offerMems.has(k)) offerMems.set(k, newMemory());
  return offerMems.get(k)!;
};
// Автодобавление с ошибкой (Steam ещё не готов, накопитель вынули посреди прохода) — повтор на следующих сверках,
// не больше AUTO_TRIES раз на вставку накопителя (ключ + номер вставки), чтобы не долбить Steam.
const AUTO_TRIES = 3;
const autoTries = new Map<string, number>();
const AUTO_MAX = 50;                                 // не больше стольких ярлыков за один проход
const libDeps: LibraryDeps = { addShortcut, register: registerShortcut, forgetRemoved, account: currentAccount,
                                     claim: claimAdd, release: releaseClaim, removeShortcut,
                                     created: (id: number) => markCreated(id, currentAccount()) };
const artDeps: ArtDeps = { kinds: ART_TYPE, cardArt, sgdbArt, setArtwork };

// Шаг 7 (семейный режим / «запомнить: да»): добавить новые игры карты без окна. Удалённые вручную и
// отклонённые бэкенд уже отфильтровал; дубли — ensureShortcut. Обложки — с карты, если включено.
async function autoAdd(o: Offer): Promise<boolean> {
  const r = await newGames(o.uuid);
  if (isErr(r)) return false;
  const st = await getSettings();
  const want = new Set(o.roms);
  const acc = currentAccount();
  const games = r.games.filter((g) => want.has(g.rom) && g.shortcut).slice(0, AUTO_MAX);   // остальное — на следующей сверке
  // 0.3.3: ярлыки одним проходом и сразу скрытыми → обложки отдельным шагом → показ одним вызовом.
  // 0.3.6: новые ярлыки скрываются одним вызовом; картинки в Steam — по одной.
  const art = { ...artDeps, setArtwork: serialize(setArtwork) };
  const res = await autoAddBatch(o.uuid, games, {
    ...libDeps,
    hide: async (ids) => (await applyDesired({ show: [], hide: ids })).hidden,
    show: async (ids) => (await applyDesired({ show: ids, hide: [] })).shown,
    record: async (h, s) => { if (acc) await recordApplied(acc, h, s, "auto"); },
    art: (appid, g) => applyArtwork(o.uuid, appid, g, st, art),
  });
  await recordAutoAdded(res.created, res.linked, res.failed, res.art, res.shown.length, res.msAdd, res.msArt);
  return res.failed === 0;
}

// 0.3.21: решения по окнам — строкой в журнал плагина («window: open prompt try1», «window: gone emu no_answer»…)
setWindowLog((e, k, w) => { recordWindow(e, k, w).catch(() => undefined); });

// Шаг 6: окно «Найдены новые игры» (экран «Чужая карта») — в меню сразу, в игре — только уведомление.
async function handleOffers(s: State) {
  const offerMem = memFor(s.current_account);
  // 0.3.20 (решение пользователя): окна — только когда вход в аккаунт закончен, меню закрыто и другого окна нет.
  // «Показано» — только по ответу пользователя (answer.ts); закрыл Steam — откроется снова на следующей проверке.
  // 0.3.21: «окно на экране» — проверка, что окно правда видно (answer.showing); почему ждём — в журнал
  const hold = holdReason(sideMenuOpen(), loginSettled(currentAccount(), servicesReady()), showing()) !== "";
  for (const a of plan(s.offers, inGame(), s.observe, offerMem, s.drives, hold)) {
    if (a.kind === "drive_open") {               // 0.3.18: одно предупреждение на вставку, при любых настройках
      opened(a.key, offerMem.drives, "drive");
      go(ROUTE_DRIVE, a.drive.uuid);
    } else if (a.kind === "auto") {
      offerMem.auto.add(a.key);
      let ok = false;
      try { ok = await autoAdd(a.offer); } catch { ok = false; }
      if (!ok) {                                   // сборка 1: ошибка → повтор на следующей сверке (с пределом)
        const tk = (s.current_account ?? "") + "\n" + a.key + "\n#" + (a.offer.mount_id ?? "");
        const n = (autoTries.get(tk) ?? 0) + 1;
        autoTries.set(tk, n);
        if (n < AUTO_TRIES) offerMem.auto.delete(a.key);
      }
    } else if (a.kind === "emu_open") {           // 0.3.3: вне игры — само, один раз на набор игр
      opened(a.key, offerMem.emuOpened, "emu");
      go(ROUTE_EMU, a.offer.uuid);
    } else if (a.kind === "emu_toast") {          // в игре — только уведомление
      offerMem.emuToasted.add(a.key);
      const ps = a.offer.emu_prompt ?? [];
      toaster.toast({ title: "Cartridge", duration: 6000, body: t("toast.no_emu", {
        n: ps.reduce((x, p) => x + p.count, 0), platforms: ps.map((p) => p.name).join(", ") }) });
    } else if (a.kind === "toast") {
      offerMem.toasted.add(a.key);
      toaster.toast({ title: "Cartridge", body: t("toast.new_games", { n: a.offer.count }), duration: 5000 });
    } else {
      opened(a.key, offerMem.opened, "prompt");
      go(ROUTE_PROMPT, a.offer.uuid);
    }
  }
}

// Сборка 1 (семейный режим): Steam стал готов после старта плагина или сменился аккаунт → бэкенд делает ПОЛНУЮ
// сверку (все вставленные накопители + предложения), её итог приходит событием → автодобавление как при вставке.
// Без новых таймеров: проверка — в уже существующих событии/опросе. Один запрос на каждый новый аккаунт.
let seenAccount: string | null = null;
let lastMismatch = "";
function checkAccount(): boolean {
  if (!ready()) return false;
  const acc = currentAccount();
  if (!acc || acc === seenAccount) return false;
  const why = seenAccount === null ? "start" : "account";
  seenAccount = acc;
  resync(why).catch(() => undefined);
  return true;
}

async function onState(s: State | null, via: string) {
  checkAccount();
  if (!s || applying || !ready()) return;
  const acc = currentAccount();
  if (acc && s.current_account && acc !== s.current_account) {   // бэкенд ещё не увидел новый аккаунт
    const mm = acc + ">" + s.current_account;
    if (mm !== lastMismatch) { lastMismatch = mm; resync("mismatch").catch(() => undefined); }   // раз на пару
    return;
  }
  if (s.observe) {                                  // «Наблюдение»: в Steam ничего не меняем, только спрашиваем
    applying = true;
    try { await handleOffers(s); } finally { applying = false; }
    return;
  }
  applying = true;
  try {
    const todo = acc ? pendingPathFixes(s.path_fixes, pathTries, acc, s.seq ?? 0, tileLoaded) : [];
    if (todo.length && acc) {
      const sent: number[] = [];
      for (const f of todo) {
        markPathTried(pathTries, acc, s.seq ?? 0, f);
        if (updateShortcutPath(f)) sent.push(f.appid);
      }
      await recordPathFixed(sent.length, todo.length - sent.length, via, sent);
    }
    // 0.3.6: накопитель выдернули во время игры с него — запущенную игру не скрываем, пока она идёт; уведомление — один раз
    const hr = holdRunning(s.desired, runningAppId());
    const r = await applyDesired(hr.desired);
    const pulled = pulledToast(hr.held, pulledShown);
    if (pulled !== null) toaster.toast({ title: "Cartridge", duration: 8000, body: t("toast.pulled_in_game", { game: appName(pulled) }) });
    if (r.ok && s.current_account && (r.hidden.length || r.shown.length)) {
      await recordApplied(s.current_account, r.hidden, r.shown, via);
    }
    await mergePass(s);
    await handleOffers(s);
    await artPass();
  } finally {
    applying = false;
  }
}

// Сборка 1, план №2: одна игра — один ярлык. Бэкенд решил, какие копии СОЗДАЛ ПЛАГИН и лишние (игра уже привязана
// к оставленному ярлыку) — убираем их функцией Steam. Запущенную игру не трогаем. Каждую — один раз за сессию
// (если Steam не убрал — бэкенд пришлёт снова после перезапуска интерфейса).
const merged = new Set<number>();
async function mergePass(s: State) {
  const ids = (s.merge_remove ?? []).filter((a) => typeof a === "number" && !merged.has(a) && a !== runningAppId());
  if (!ids.length) return;
  const ok: number[] = [], bad: number[] = [];
  for (const a of ids) {
    merged.add(a);
    try { (await removeShortcut(a)) ? ok.push(a) : bad.push(a); } catch { bad.push(a); }
  }
  await recordMerged(ok, bad);
}

// 0.3.2: обложки уже добавленных ярлыков текущего аккаунта — сами, как только появились на карте / у семьи /
// в SteamGridDB. Только недостающие (решает бэкенд). Не при «Наблюдении» (onState туда не доходит).
async function artPass() {
  const items = await artTodo();
  if (isErr(items) || !Array.isArray(items) || !items.length) return;
  const r = await applyArtTodo(items, ART_TYPE, setArtwork);   // по одной (последовательно)
  await recordArt(r.ok, r.failed);
}

function go(route: string, uuid = "") {
  selected.uuid = uuid;
  Navigation.CloseSideMenus();
  Navigation.Navigate(route);
}
const openKey = () => go(ROUTE_KEY);   // одна функция на всё время → memo строки ключа не сбивается

// «Вернуть всё»: показать всё, что скрыл сам плагин (только реально скрытое), и сообщить бэкенду.
async function restore(): Promise<string> {
  const ids = await restoreAll();
  if (isErr(ids)) return t("error.generic", { code: ids.error });
  if (!ready()) return t("error.no_api");
  const acc = currentAccount();
  const r = await applyDesired({ show: ids.ids, hide: [] });
  if (acc && r.shown.length) await recordApplied(acc, [], r.shown, "restore");
  // 0.3.2: «Наблюдение» включено, чтобы игры вынутых карт не скрылись снова — говорим об этом прямо.
  if (ids.observe_changed) {
    toaster.toast({ title: "Cartridge", body: t("restore.observe_on"), duration: 8000 });
    return t("restore.done", { n: r.shown.length }) + " · " + t("restore.observe_on");
  }
  return t("restore.done", { n: r.shown.length });
}

// Имя в Steam; нет имени — «аккаунт ✓» без номера (ID аккаунта в панели не показываем).
function statusText(): string {
  const name = personaName();
  return name ? t("status.steam_ok", { account: name }) : t("status.steam_ok_noname");
}

function Main() {
  const [cards, setCards] = useState<Card[]>([]);
  const [st, setSt] = useState<Settings | null>(null);
  const [state, setState] = useState<State | null>(null);
  const [msg, setMsg] = useState("");
  const [steam, setSteam] = useState({ ok: ready(), text: "" });
  const [writing, setWriting] = useState(false);
  const [log, setLog] = useState<LogItem[]>([]);
  const [pending, setPending] = useState<SlotPending[]>([]);
  const [, rerender] = useState(0);

  // 0.3.8: опрос раз в 3 с, но перерисовка — только если данные изменились (changed: сравнение с прошлым по JSON).
  // Раньше каждый опрос заново ставил все состояния → панель перерисовывалась целиком каждые 3 с.
  const memo = useRef<Record<string, string>>({});
  const put = <T,>(name: string, v: T, setter: (x: T) => void) => { if (changed(memo.current, name, v)) setter(v); };
  const refresh = async () => {
    put("writing", !!(await isWriting()), setWriting);
    const c = await cardsInfo();
    put("cards", isErr(c) ? [] : c, setCards);
    const p = await slotsPending();
    put("pending", Array.isArray(p) ? p : [], setPending);
    put("st", await getSettings(), setSt);
    put("state", await getState(), setState);
    const l = await getLog();
    put("log", Array.isArray(l) ? l : [], setLog);
    const ok = ready();                              // статус Steam тоже только при изменении
    put("steam", { ok, text: ok ? statusText() : "" }, setSteam);
  };
  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 3000);
    return () => clearInterval(id);
  }, []);

  const set = async (k: keyof Settings, v: unknown) => {
    await setSetting(k, v);
    if (k === "language") { setLanguage(String(v)); rerender((x) => x + 1); }
    refresh();
  };
  const langOptions = SUPPORTED.map((c) => ({ data: c, label: c === "steam" ? t("settings.lang_steam") : LANGUAGE_NAMES[c] }));

  const apiOk = steam.ok;
  // 0.3.3: «нет эмулятора» — из расчёта сверки (без отдельного сканирования карты)
  const waiting = (state?.offers ?? []).filter((o) => o.waiting?.length)
    .map((o) => ({ uuid: o.uuid, games: o.waiting ?? [] }));
  return (
    <Root>
      {/* 0.2.5: статус + СЛОТ (карточка, MAKE…) — невидимая группа: фокус на кнопке → Steam показывает всю группу */}
      <ScrollGroup>
      <Status ok={apiOk}>{apiOk ? steam.text || statusText() : t("status.steam_wait")}</Status>
      {writing && <WriteBusy />}
      <PanelSection title={t("slot")}>
        {cards.map((c) => (
          <PanelSectionRow key={c.uuid}>
            {c.approved === false ? (
              <>
                {/* 0.3.18: внешний без согласия — не картридж: ни «Сделать картридж», ни новых игр; только согласие */}
                <CartCard label={c.label} foreign={false} used={c.used ?? 0} total={c.total ?? 0} usb tag={t("slot.tag_new")}>
                  <div style={{ fontSize: 13, marginTop: 4 }}>{t("slot.not_used")}</div>
                </CartCard>
                <Primary><ButtonItem layout="below" onClick={() => go(ROUTE_DRIVE, c.uuid)}>{t("btn.use_drive")}</ButtonItem></Primary>
              </>
            ) : (<>
            <CartCard label={c.label} foreign={c.foreign} used={c.used ?? 0} total={c.total ?? 0} usb={c.bus === "usb"}>
              <div style={{ fontSize: 13, marginTop: 4 }}>
                {c.foreign ? t("slot.foreign") : ""}{c.foreign && c.manifest ? " · " : ""}
                {c.manifest ? t(c.bus === "usb" ? "slot.games_drive" : "slot.games", { n: c.games_on_card }) : ""}
              </div>
            </CartCard>
            {/* 0.3.8: всегда, пока есть что добавить, — в т.ч. после «Назад» / «Не сейчас» в окне */}
            {c.ask && <Primary><ButtonItem layout="below" onClick={() => go(ROUTE_PROMPT, c.uuid)}>{t("btn.new_games", { n: c.new_count ?? 0 })}</ButtonItem></Primary>}
            {!c.foreign && <Primary><ButtonItem layout="below" onClick={() => go(ROUTE_MAKE, c.uuid)}>{t("btn.make")}</ButtonItem></Primary>}
            </>)}
          </PanelSectionRow>
        ))}
        {pending.map((p) => (
          <PanelSectionRow key={p.dev}>
            <div className={`cart-pending ${p.state}`}>
              {(() => { const x = pendingText(p); return t(x.key, x.vars); })()}
            </div>
          </PanelSectionRow>
        ))}
        {waiting.map((w) => (
          <PanelSectionRow key={"emu-" + w.uuid}>
            {/* 0.3.3: игры без эмулятора — в библиотеку не добавлены; кнопка — всегда, пока такие игры есть */}
            <div className="cart-observe">
              <div className="cart-observe-title">{t("emu.panel_title", { n: w.games.length })}</div>
              {w.games.slice(0, 6).map((g) => (
                <div key={g.rom} style={{ display: "flex", justifyContent: "space-between", gap: 8, fontSize: 13 }}>
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{g.name}</span>
                  <span style={{ color: "#8fbf86", flex: "none" }}>{g.platform}</span>
                </div>
              ))}
              {w.games.length > 6 && <div style={{ fontSize: 13 }}>…</div>}
            </div>
            <Primary><ButtonItem layout="below" onClick={() => go(ROUTE_EMU, w.uuid)}>{t("emu.panel_btn")}</ButtonItem></Primary>
          </PanelSectionRow>
        ))}
        {showEmpty(cards.length, pending.length) && <PanelSectionRow><div className="cart-empty">{t("slot.empty")}</div></PanelSectionRow>}
        {st && !st.migrated && (
          <PanelSectionRow><Primary><ButtonItem layout="below" onClick={() => go(ROUTE_MIGRATE)}>{t("btn.first_run")}</ButtonItem></Primary></PanelSectionRow>
        )}
        {(state?.observe ?? st?.observe) && (
          <PanelSectionRow>
            {/* 0.3.2: режим «Наблюдение» заметно: плашка-предупреждение (выключается в настройках ниже) */}
            <div className="cart-observe">
              <div className="cart-observe-title">{t("observe.banner")}</div>
              <div>{t("observe.banner_hint")}</div>
              {state && <div>{t("observe.preview", { hide: state.preview.hide.length, show: state.preview.show.length })}</div>}
            </div>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={async () => { await onState(await getState(), "button"); refresh(); }}>{t("btn.reconcile")}</ButtonItem>
        </PanelSectionRow>
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={async () => { setMsg(await restore()); refresh(); }}>{t("btn.restore")}</ButtonItem>
        </PanelSectionRow>
        {msg && <PanelSectionRow><Note>{msg}</Note></PanelSectionRow>}
        {!apiOk && <PanelSectionRow><Note>{t("error.no_api")}</Note></PanelSectionRow>}
      </PanelSection>
      </ScrollGroup>
      {st && (
        <PanelSection title={t("settings")}>
          <PanelSectionRow>
            <ToggleField label={t("settings.observe")} description={t("settings.observe_hint")} checked={st.observe}
                         onChange={(v: boolean) => set("observe", v)} />
          </PanelSectionRow>
          <PanelSectionRow>
            <DropdownItem label={t("settings.language")} rgOptions={langOptions} selectedOption={st.language}
                          onChange={(o: { data: string }) => set("language", o.data)} />
          </PanelSectionRow>
          <PanelSectionRow>
            <ToggleField label={t("settings.family")} description={t("settings.family_hint")} checked={st.family}
                         onChange={(v: boolean) => set("family", v)} />
          </PanelSectionRow>
          <PanelSectionRow>
            <ToggleField label={t("settings.ask_foreign")} description={t("settings.ask_foreign_hint")} checked={st.ask_foreign}
                         onChange={(v: boolean) => set("ask_foreign", v)} />
          </PanelSectionRow>
          <PanelSectionRow>
            <ToggleField label={t("settings.art_card")} description={t("settings.art_card_hint")} checked={st.art_card}
                         onChange={(v: boolean) => set("art_card", v)} />
          </PanelSectionRow>
          <PanelSectionRow>
            <ToggleField label={t("settings.sgdb")} description={t("settings.sgdb_hint")} checked={st.sgdb}
                         onChange={(v: boolean) => set("sgdb", v)} />
          </PanelSectionRow>
          {st.sgdb && <SgdbKey tail={st.sgdb_key_tail ?? ""} onOpen={openKey} />}
        </PanelSection>
      )}
      {st && <EmulatorsSection />}
      {/* 0.3.16: «ПОМОЩЬ» — после «Эмуляторы», перед журналом событий (эскиз 04.12.2026) */}
      <PanelSection title={t("help.section")}>
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={() => go(ROUTE_HELP)}>{t("help.report_btn")}</ButtonItem>
        </PanelSectionRow>
      </PanelSection>
      <Console items={log} tail={apiOk ? "STEAM API: OK" : "STEAM API: …"} />
    </Root>
  );
}

export default definePlugin(() => {
  getSettings().then((s) => setLanguage(s?.language ?? "steam")).catch(() => setLanguage("steam"));
  routerHook.addRoute(ROUTE_MAKE, Make);
  routerHook.addRoute(ROUTE_PROMPT, Prompt);
  routerHook.addRoute(ROUTE_MIGRATE, Migrate);
  routerHook.addRoute(ROUTE_EMU, Emulators);
  routerHook.addRoute(ROUTE_KEY, Key);
  routerHook.addRoute(ROUTE_HELP, Help);
  routerHook.addRoute(ROUTE_DRIVE, Drive);
  routerHook.addRoute(ROUTE_DRIVE_PREVIEW, DrivePreview);
  const listener = addEventListener<[State]>("cartridge_state", (s) => { onState(s, "event"); });
  const poll = setInterval(async () => onState(await getState(), "poll"), 10000);  // запасной путь, если событие потерялось
  getState().then((s) => onState(s, "start"));
  const offResume = onResume(() => { systemResumed().catch(() => undefined); });   // 0.3.6: сон → одна сверка
  return {
    name: "Cartridge",
    titleView: <TitleView className={staticClasses.Title} version={VERSION} />,
    content: <Main />,
    icon: <CartIcon size={20} color="currentColor" />,
    onDismount() {
      removeEventListener("cartridge_state", listener);
      clearInterval(poll);
      offResume?.();
      routerHook.removeRoute(ROUTE_MAKE);
      routerHook.removeRoute(ROUTE_PROMPT);
      routerHook.removeRoute(ROUTE_MIGRATE);
      routerHook.removeRoute(ROUTE_EMU);
      routerHook.removeRoute(ROUTE_KEY);
      routerHook.removeRoute(ROUTE_HELP);
      routerHook.removeRoute(ROUTE_DRIVE);
      routerHook.removeRoute(ROUTE_DRIVE_PREVIEW);
    },
  };
});
