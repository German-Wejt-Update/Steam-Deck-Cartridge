// 0.3.24 «Менеджер игр» (решение пользователя 08.12.2026, эскиз владельца; CORE_LOGIC §7): перенос и удаление игр —
// ТОЛЬКО по команде пользователя здесь. Экран в стиле «Найден картридж»: слева ОТКУДА · «⇅ поменять» · КУДА,
// справа списки с галочками («Игры эмуляторов» / «Игры для ПК»), «Выбрано: N · размер — поместится», кнопки
// строго ПЕРЕНЕСТИ · Отмена · УДАЛИТЬ. Перенос: копия → сверка хэшей → на место → только потом удаление исходника
// (бэкенд). Удаление — отдельное подтверждение со списком игр. Один накопитель или «Наблюдение» — «Перенести»
// недоступно, «Удалить» работает. Ход переноса — раз в секунду и только пока перенос идёт и окно открыто.
import { DialogButton, Focusable, ToggleField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { addEventListener, removeEventListener } from "@decky/api";
import { cardsInfo, isErr, managerCancel, managerCopy, managerDelete, ManagerList, managerList, managerMove, managerPlanDelete, managerStatus,
         MoveStatus, selected } from "../backend";
import { t } from "../i18n";
import { afterDrives, driveKey } from "../mgrdrives";
import { C, Label, Note, Primary, Screen, leaveToPanel, sizeFine, WriteBusy } from "../ui";
import { focusKeepTop } from "../listtop";
import { runningAppId } from "../steam";
import { QUIET_FOCUS, ROOT } from "../style";
import { ProgressMode, ProgressWindow } from "../progress";

const WHY = ["running", "space", "exists", "verify", "gone", "cancelled", "busy", "observe", "token", "same"];
export const whyText = (code: string) =>
  code.startsWith("unclear") ? t("manager.err.unclear")
    : WHY.includes(code) ? t("manager.err." + code) : t("error.generic", { code });
// эскиз владельца: «УДАЛИТЬ» / «ДА, УДАЛИТЬ» — красная рамка, «НЕТ» — янтарная. В фокусе правила .gpfocus (!important)
// перекрывают эти цвета — дышащая рамка та же, что у всех кнопок.
const DANGER = { borderColor: "#ff4d4d", color: "#ffd9d9" };
const NO = { borderColor: C.accent, color: C.accent };
const PROGRESS_MIN_MS = 1500;
// §11 (владелец 12.12.2026): неактивная строка («уже есть на накопителе», недоступная, «Нет игр») — узел столбика
// с той же «дышащей» рамкой (style.ts, .cart-mgr-off), галочки нет, A ничего не делает. Невидимых точек в списке нет.
const OFF_ROW = { ...QUIET_FOCUS, className: "cart-mgr-off" } as any;
const DIR_RIGHT = 12;                              // GamepadButton.DIR_RIGHT (@decky/ui)
const ROW = { display: "flex", gap: 14, flexWrap: "nowrap", alignItems: "center" } as const;
// 0.3.24 (владелец 12.12.2026): с «КОПИРОВАТЬ» четыре кнопки не помещались — поля уже, шрифт на ступень меньше;
// в крайнем случае кнопка сжимается, надпись обрезается многоточием, ряд не вылезает за панель
const ITEM = { flex: "0 1 auto", minWidth: 0 } as const;
const FIT = { width: "100%", minWidth: 0, padding: "10px 12px", whiteSpace: "nowrap", fontSize: 15, letterSpacing: 0,
  overflow: "hidden", textOverflow: "ellipsis" } as const;
// 0.3.25 (эскиз владельца ManagerButtons, 12.12.2026): ряд ПЕРЕНЕСТИ · КОПИРОВАТЬ · Отмена · УДАЛИТЬ — один ряд, для всех
// языков одинаково: шрифт 13, поля по бокам 8, промежуток 10 — подписи целиком на всех 13 языках (de/uk ≈ 582 из 651 px);
// многоточие осталось только страховкой на будущий язык. Подтверждение удаления (ДА/НЕТ) — по-прежнему ROW/FIT.
const FOOT_ROW = { ...ROW, gap: 10 } as const;
const FOOT_FIT = { ...FIT, padding: "10px 8px", fontSize: 13 } as const;
const NO_FOCUS = { autoFocus: true } as any;     // подтверждение удаления: фокус сразу на «НЕТ»
// CORE_LOGIC §11 (владелец 12.12.2026): навигацию задаёт раскладка групп Steam — список и обе его части столбики
// (flow-children column, scrollIntoViewWhenChildFocused); прокручивает Steam сам, своей докрутки и обработчиков
// крестовины нет; неактивные строки («уже есть», недоступные) — такие же тихие узлы столбика; после списка — кнопки
const LIST_NAV = { "flow-children": "column", scrollIntoViewWhenChildFocused: true, noFocusRing: true } as any;
// 0.3.24 (владелец 12.12.2026): игра уже есть на КУДА → строка неактивна, без галочки; поверх — ни перенос, ни копия
export const there = (g: { exists_on?: string[] } | undefined, dst: string) => !!g && !!dst && (g.exists_on ?? []).includes(dst);
const driveName = (d: { label: string; external: boolean }) => t(d.external ? "manager.usb" : "manager.sd", { label: d.label });

function DriveBox(props: { kicker: string; name: string; sub: string; onClick?: () => void }) {
  const body = (
    <div style={{ border: `3px solid ${C.line}`, padding: "10px 14px", width: "100%", boxSizing: "border-box", textAlign: "left" }}>
      <div style={{ fontSize: 12, letterSpacing: 2, color: C.dim }}>{props.kicker}</div>
      <div style={{ fontWeight: 700, fontSize: 17, color: C.white, margin: "4px 0", wordBreak: "break-word" }}>{props.name}</div>
      <div style={{ fontSize: 13, color: C.dim }}>{props.sub}</div>
    </div>
  );
  return props.onClick ? <Focusable style={{ width: "100%" }} onActivate={props.onClick}>{body}</Focusable> : body;
}

export default function Manager() {
  const [src, setSrc] = useState(selected.uuid);
  const [l, setL] = useState<ManagerList | null>(null);
  const [err, setErr] = useState("");
  const [dst, setDst] = useState("");
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [job, setJob] = useState<MoveStatus | null>(null);
  const [ask, setAsk] = useState<{ token: string; names: string[]; files: number; size: number } | null>(null);
  const [done, setDone] = useState("");
  // 0.3.24 окно хода (эскиз владельца 12.12): только оформление; delRun — идёт удаление (номер игры — manager_status)
  const [delRun, setDelRun] = useState<{ moved: number; total: number } | null>(null);
  const names = useRef<Map<string, string>>(new Map());
  const timer = useRef<number | null>(null);
  const srcRef = useRef(src);
  srcRef.current = src;

  const load = async (uuid: string, want = dst) => {
    const r = await managerList(uuid);
    if (isErr(r)) { setErr(r.error); setL(null); return; }
    setErr(""); setL(r);
    const d = r.targets.some((x) => x.uuid === want) ? want : r.targets[0]?.uuid ?? "";
    setPicked((p) => new Set([...p].filter((x) => r.games.some((g) => g.rel === x && !g.unclear))));
    setDst(d);
  };
  const poll = async () => {
    const s = await managerStatus();
    setJob(s);
    if (s.state === "copy" || s.state === "install") { timer.current = window.setTimeout(poll, 1000); return; }
    timer.current = null;
    if (s.state === "done") setDone(t(s.mode === "copy" ? "manager.copied" : "manager.moved", { n: s.moved ?? 0 }));
    else if (s.state === "failed" || s.state === "cancelled") setDone(whyText(s.error ?? ""));
    setPicked(new Set());
    load(srcRef.current);
  };
  useEffect(() => { managerStatus().then((s) => { if (s.state === "copy" || s.state === "install") poll(); }); }, []);
  // 0.4.0: открыт без выбранного накопителя (плагин перезагрузился при открытом экране) — берём вставленный, как кнопка
  // панели; пустой номер в бэкенд не шлём (иначе «card not mounted»)
  useEffect(() => {
    if (src) { load(src); return; }
    cardsInfo().then((c) => {
      const u = isErr(c) ? "" : c.find((x) => x.approved !== false)?.uuid ?? "";
      if (u) { selected.uuid = u; setSrc(u); } else setErr("no_drive");   // 0.4.0 п. 7в: без накопителя — «Вставьте накопитель»
    });
  }, [src]);
  useEffect(() => () => { if (timer.current !== null) window.clearTimeout(timer.current); }, []);
  // 0.3.25 (владелец 12.12.2026): вставили / вынули накопитель при открытом «Менеджере» — список обновляется сам,
  // по событию сверки бэкенда (без своего опроса); логика — mgrdrives.ts
  const loadRef = useRef(load);
  loadRef.current = load;
  const keyRef = useRef<string | null>(null);
  const busyRef = useRef(false);
  useEffect(() => {
    let alive = true;
    cardsInfo().then((c) => { if (alive && !isErr(c) && keyRef.current === null) keyRef.current = driveKey(c); });
    const onDrives = async () => {
      const c = await cardsInfo();
      if (!alive || isErr(c)) return;
      const r = afterDrives(keyRef.current, c, srcRef.current, busyRef.current);
      keyRef.current = r.key;
      if (!r.reload) return;
      if (r.src !== srcRef.current) setSrc(r.src); else loadRef.current(srcRef.current);
    };
    const listener = addEventListener<[unknown]>("cartridge_state", onDrives);
    return () => { alive = false; removeEventListener("cartridge_state", listener); };
  }, []);

  const running = () => runningAppId() ?? 0;
  const busy = !!job && (job.state === "copy" || job.state === "install");
  busyRef.current = busy;
  const moveMode: ProgressMode = job?.mode === "copy" ? "copy" : "move";
  const nameOf = (rel: string) => names.current.get(rel) ?? l?.games.find((g) => g.rel === rel)?.name ?? rel.split("/").pop() ?? "";
  const target = l?.targets.find((x) => x.uuid === dst);
  const sel = l ? l.games.filter((g) => picked.has(g.rel)) : [];
  // владелец 12.12.2026: отмеченная игра уже есть на КУДА → перенос и копирование недоступны (поверх — никогда),
  // удалить её с ОТКУДА можно (лишняя копия)
  const clash = sel.some((g) => there(g, dst));
  const selSize = sel.reduce((a, g) => a + (g.size ?? 0), 0);
  const fits = !!target && selSize <= target.free;
  const canMove = !!l && !l.observe && !!target && sel.length > 0 && fits && !clash && !busy && !ask;

  const swap = () => { if (!l || !target) return; setDone(""); setPicked(new Set()); const old = src; setSrc(target.uuid); setDst(old); };
  const nextTarget = () => {                      // три накопителя и больше: КУДА — по кругу
    if (!l || l.targets.length < 2) return;
    const i = l.targets.findIndex((x) => x.uuid === dst);
    const d = l.targets[(i + 1) % l.targets.length].uuid;
    setDst(d);
  };
  const move = async (copy = false) => {
    if (!canMove) return;
    setDone("");
    names.current = new Map(sel.map((g) => [g.rel, g.name]));
    const r = copy ? await managerCopy(src, sel.map((g) => g.rel), dst, running())
                   : await managerMove(src, sel.map((g) => g.rel), dst, running());
    if (isErr(r)) { setDone(whyText(r.error)); return; }
    setJob({ state: "copy", done: 0, total: r.total, rels: sel.map((g) => g.rel), moved: 0, mode: copy ? "copy" : "move" });        // красная строка сразу
    timer.current = window.setTimeout(poll, 200);              // маленькая игра успевает за 0,2 с; дальше — раз в секунду
  };
  const planDelete = async () => {
    if (!sel.length || busy) return;
    setDone("");
    const r = await managerPlanDelete(src, sel.map((g) => g.rel), running());
    if (isErr(r)) { setDone(whyText(r.error)); return; }
    setAsk({ token: r.token, names: sel.map((g) => g.name), files: r.files, size: r.size });
  };
  const doDelete = async () => {
    if (!ask) return;
    names.current = new Map(sel.map((g) => [g.rel, g.name]));
    const total = ask.names.length, t0 = Date.now();
    setDelRun({ moved: 0, total });
    let on = true;
    const tick = async () => {                       // номер игры — раз в 0,5 с, только пока идёт удаление
      if (!on) return;
      const st = await managerStatus();
      if (on && st.state === "delete") setDelRun({ moved: st.moved ?? 0, total });
      if (on) window.setTimeout(tick, 500);
    };
    window.setTimeout(tick, 500);
    const r = await managerDelete(ask.token, running());
    on = false;
    const rest = PROGRESS_MIN_MS - (Date.now() - t0);  // окно не мигает: видно хотя бы PROGRESS_MIN_MS
    if (rest > 0) await new Promise((ok) => window.setTimeout(ok, rest));
    setDelRun(null);
    setAsk(null);
    setDone(isErr(r) ? whyText(r.error) : t("manager.deleted", { n: ask.names.length }));
    setPicked(new Set());
    load(src);
  };
  // идёт перенос — прервать; подтверждение — закрыть; 0.4.0 (владелец 14.12): отмечены игры — снять отметки и остаться;
  // иначе — назад, как B (сначала уходит Steam, потом панель: сразу открытая панель терялась → «на главный экран»)
  const cancel = () => {
    if (busy) { managerCancel(); return; }
    if (ask) { setAsk(null); return; }
    if (picked.size) { setPicked(new Set()); setDone(""); return; }
    leaveToPanel();
  };

  // 0.4.0 (владелец 14.12): большого белого заголовка нет — только маленький жёлтый «Менеджер игр»; список сразу под ним.
  // Фокус по умолчанию — на первой игре списка (не на неактивной «Перенести»): один раз, когда список пришёл.
  // Тот же приём, что «вправо» из колонки (toList, с 0.3.24): только фокус, ничего не нажимается.
  const listRef = useRef<HTMLSpanElement>(null);
  const focused = useRef(false);
  useEffect(() => {
    if (!l || focused.current) return;
    const el = listRef.current?.parentElement?.querySelector("[tabindex], .DialogButton") as HTMLElement | null;
    if (el) { focused.current = true; focusKeepTop(el); }
  }, [l]);
  // 0.3.24: левая колонка — своя группа фокуса; Steam не ищет вправо за её пределами. «Вправо» → первая игра
  // списка (нет игр — первая кнопка внизу). Только фокус, ничего не нажимается.
  const toList = (e: any) => {
    if (e?.detail?.button !== DIR_RIGHT) return;
    const box = (e.currentTarget as HTMLElement | null)?.closest("." + ROOT) ?? document;
    const el = box.querySelector(".cart-mgr-list [tabindex], .cart-mgr-list .DialogButton, .cart-mgr-foot .DialogButton:not(:disabled)") as HTMLElement | null;
    el?.focus();
  };
  const side = l && (
    // 0.3.24 (b914 + «влево»): у колонки — настоящая рамка (display: contents её не даёт — Steam не видел колонку
    // при «влево» из списка). Вид тот же (колонка, по центру, отступ 20). В списке и у кнопок обработчиков нет —
    // они отрезали кнопки внизу (проверено: 89db, 7364, 7939).
    <Focusable style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 20, width: "100%" }} onGamepadDirection={toList}>
      <DriveBox kicker={t("manager.from")} name={driveName(l)}
                sub={t("manager.used", { n: l.games.length, size: sizeFine(l.used) })} />
      <Focusable style={{ display: "flex", justifyContent: "center" }}>
        <DialogButton style={{ width: "auto", padding: "8px 18px" }} disabled={!target || busy || !!ask} onClick={swap}>
          {t("manager.swap")}
        </DialogButton>
      </Focusable>
      {target ? <DriveBox kicker={t("manager.to")} name={driveName(target)} sub={t("manager.free", { size: sizeFine(target.free) })}
                          onClick={l.targets.length > 1 ? nextTarget : undefined} />
        : <DriveBox kicker={t("manager.to")} name="—" sub={t("manager.no_target")} />}
    </Focusable>
  );
  // 09.12 (владелец: прокрутка не до краёв): Steam докручивает только до элемента, на который встаёт фокус.
  // Недоступная игра, «Нет игр», верх и низ списка — тихие точки (фокус есть, рамки нет, A ничего не делает),
  // их Steam не пропускает. Без обработчиков крестовины (они отрезали кнопки внизу).
  const field = (g: ManagerList["games"][number]) => (
    <ToggleField key={g.rel} label={g.name} disabled={!!g.unclear || busy || !!ask} checked={picked.has(g.rel)}
                 description={`${g.system.toUpperCase()}${g.size != null ? " · " + sizeFine(g.size) : ""}${g.unclear ? " · " + t("manager.err.unclear") : ""}${there(g, dst) ? " · " + t("manager.already") : ""}`}
                 onChange={(v: boolean) => { const s = new Set(picked); if (v) s.add(g.rel); else s.delete(g.rel); setPicked(s); }} />
  );
  const row = (g: ManagerList["games"][number]) => g.unclear || busy || ask
    ? <Focusable key={g.rel} {...OFF_ROW}>{field(g)}</Focusable>
    : field(g);
  const none = <Focusable {...OFF_ROW}><div style={{ color: C.dim, fontSize: 14 }}>{t("manager.none")}</div></Focusable>;
  const emu = l ? l.games.filter((g) => g.system !== "pc") : [];
  const pc = l ? l.games.filter((g) => g.system === "pc") : [];
  const pct = job?.total ? Math.min(100, Math.round(((job.done ?? 0) / job.total) * 100)) : 0;

  // 0.3.24: низ закреплён, как в «Найден картридж»: список прокручивается над ним (тихие точки вверху и внизу)
  const footer = (
    <div className="cart-mgr-foot">
      {!ask && l && <div style={{ margin: "0 0 10px", fontSize: 14, color: clash || (sel.length && target && !fits) ? "#ff4d4d" : C.dim,
                    fontWeight: clash || (sel.length && target && !fits) ? 700 : 400 }}>
        {t(clash ? "manager.clash" : sel.length && target && !fits ? "manager.nofit" : "manager.picked", { n: sel.length, size: sizeFine(selSize) })}
      </div>}
      {ask && l && (                                /* эскиз владельца: подтверждение — красная рамка под списком */
        <div style={{ border: "3px solid #ff4d4d", background: "#1e1414", padding: "12px 18px", marginTop: 0 }}>
          <div style={{ color: "#ff4d4d", fontWeight: 700, letterSpacing: 2, fontSize: 17 }}>{t("manager.confirm_title")}</div>
          <div style={{ color: C.white, margin: "6px 0", fontSize: 15 }}>
            {t("manager.confirm", { drive: driveName(l) })} <b>{ask.names.join(", ")}</b>
          </div>
          <div style={{ color: C.dim, fontSize: 12, marginBottom: 4 }}>{t("manager.confirm_note")}</div>
          <div style={{ color: C.white, fontSize: 13, marginBottom: 10 }}>{t("manager.confirm_tiles")}</div>
          <Focusable style={ROW}>
            <div style={ITEM}><DialogButton style={{ ...FIT, ...DANGER }} onClick={doDelete}>{t("manager.confirm_yes")}</DialogButton></div>
            <div style={ITEM}><DialogButton style={{ ...FIT, ...NO }} {...NO_FOCUS} onClick={() => setAsk(null)}>{t("manager.confirm_no")}</DialogButton></div>
          </Focusable>
        </div>
      )}
      {!ask && (
        <Focusable style={FOOT_ROW}>                       {/* эскиз: в один ряд, по ширине надписи */}
          <div style={ITEM}><Primary><DialogButton style={FOOT_FIT} disabled={!canMove} onClick={() => move()}>{t("manager.move")}</DialogButton></Primary></div>
          <div style={ITEM}><DialogButton style={FOOT_FIT} disabled={!canMove} onClick={() => move(true)}>{t("manager.copy")}</DialogButton></div>
          <div style={ITEM}><DialogButton style={FOOT_FIT} onClick={cancel}>{t("manager.cancel")}</DialogButton></div>
          <div style={ITEM}><DialogButton style={{ ...FOOT_FIT, ...DANGER }} disabled={!sel.length || busy} onClick={planDelete}>{t("manager.delete")}</DialogButton></div>
        </Focusable>
      )}
    </div>
  );

  return (
    <Screen kicker={t("manager.title")} title="" side={side} note={done || undefined} footer={footer} rowNav
            onStep={() => { if (!ask) return false; setAsk(null); return true; }}>
      {busy && <WriteBusy moving />}
      {busy && (
        <div style={{ height: 12, background: C.deep, border: `2px solid ${C.line}` }} aria-label={t("manager.progress", { pct })}>
          <div style={{ width: `${pct}%`, height: "100%", background: C.ok }} />
        </div>
      )}
      {busy && job && <ProgressWindow mode={moveMode} done={job.moved ?? 0} total={job.rels?.length ?? 1}
                                       name={nameOf(job.rels?.[Math.min(job.moved ?? 0, (job.rels?.length ?? 1) - 1)] ?? "")} />}
      {delRun && <ProgressWindow mode="delete" done={delRun.moved} total={delRun.total}
                                 name={[...names.current.values()][Math.min(delRun.moved, delRun.total - 1)] ?? ""} />}
      {err && <Note>{err === "no_drive" ? t("covers.no_drives") : t("error.generic", { code: err })}</Note>}
      {l && (
        <Focusable className="cart-mgr-list" {...LIST_NAV} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <span ref={listRef} style={{ display: "none" }} />{/* метка: от неё — первая игра (фокус по умолчанию) */}
          <Label>{t("manager.emu")}</Label>
          <Focusable {...LIST_NAV} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {emu.length ? emu.map(row) : none}
          </Focusable>
          <Label>{t("manager.pc")}</Label>
          <Focusable {...LIST_NAV} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {pc.length ? pc.map(row) : none}
          </Focusable>
          {l.observe && <Note>{t("manager.err.observe")}</Note>}
        </Focusable>
      )}
    </Screen>
  );
}
