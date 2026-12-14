// 0.4.0 вкладка «Обложки» (решение владельца 13.12.2026, эскизы docs/design/0.4.0/1–5; CORE_LOGIC §7 «Ручная обложка»).
// Только обложки: без скрытия и удаления игр. Список: слева вставленные накопители, справа игры по группам
// («Игры эмуляторов» / «Игры для ПК») — название, «платформа · обложки: N из 4», четыре квадратика. A — карточка:
// четыре места (вертикальная, горизонтальная, фон, логотип) — превью, источник, «Выбрать файл» / «Убрать»; справа
// памятка и QR на Cover Studio. Выбор — окно Decky (openFilePicker): только картинки, начало — последняя папка /
// Pictures / Downloads. Сохранение — сразу в Steam текущего аккаунта и на накопитель; другим аккаунтам — при их входе.
// 0.4.0 (владелец 13.12.2026, эскизы 10–11): памятки на экране нет — слева кнопка «ПАМЯТКА ▸», по ней справа поверх
// экрана панель с памяткой и QR Cover Studio, B закрывает. Четыре места — сетка 2×2 на всю ширину: заголовок слева,
// размер справа, превью, источник, две кнопки одинаковой ширины; всё без прокрутки. «B — к списку игр» — один раз.
// Навигация — §11: группы Steam (flow-children), своих обработчиков крестовины нет; B в карточке — к списку.
import { openFilePicker } from "@decky/api";
import { DialogButton, Focusable } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { artApplied, CoverCard, coverCard, coverInfo, CoverKind, CoverGame, coverRemove, coverSet, coversList, DriveKnown,
         drivesList, isErr } from "../backend";
import { t } from "../i18n";
import { qrPath } from "../keyphone";
import { ART_TYPE, clearArtwork, isHidden, setArtwork } from "../steam";
import { C, Screen } from "../ui";
import { useDriveChange } from "../drivewatch";

const KINDS: CoverKind[] = ["grid_p", "grid", "hero", "logo"];
const WANT: Record<CoverKind, string> = { grid_p: "600 × 900", grid: "920 × 430", hero: "3840 × 1240", logo: "1280 × 720" };
const FILE = 0;                                          // FileSelectionType.FILE
const EXTS = ["png", "jpg", "jpeg", "webp", "apng"];
const LIST_NAV = { "flow-children": "column", scrollIntoViewWhenChildFocused: true } as any;
const COL = { "flow-children": "column" } as any;
const ROWF = { "flow-children": "row" } as any;
const AUTO = { autoFocus: true } as any;
const DANGER = { borderColor: "#ff4d4d", color: "#ffd9d9" };
// 0.4.0 (владелец): кнопки слота — одинаковой ширины; надпись не влезает — переносится на вторую строку (без многоточия)
const SLOT_BTN = { minWidth: 0, flex: 1, padding: "8px 8px", fontSize: 12, lineHeight: "16px", whiteSpace: "normal" as const,
                   overflowWrap: "anywhere" as const, height: "auto", minHeight: 36 };
// памятка: каждый блок — узел фокуса Steam, панель прокручивается сама (§11: стик и крестовина Steam, своих обработчиков нет)
const MEMO_NAV = { "flow-children": "column", scrollIntoViewWhenChildFocused: true } as any;
const noop = () => {};
const sysText = (s: string) => (s === "pc" ? t("covers.pc") : s.toUpperCase());
const count = (k: Partial<Record<CoverKind, string>>) => KINDS.filter((x) => k[x] && k[x] !== "none").length;
const driveName = (d: { label: string; external: boolean }) => t(d.external ? "manager.usb" : "manager.sd", { label: d.label });

function Squares(props: { kinds: Partial<Record<CoverKind, string>>; size?: number }) {
  const s = props.size ?? 14;
  return (
    <span style={{ display: "inline-flex", gap: 4 }}>
      {KINDS.map((k) => (
        <span key={k} style={{ width: s, height: s + 2, boxSizing: "border-box", border: `2px solid ${C.ok}`,
                               background: props.kinds[k] && props.kinds[k] !== "none" ? C.ok : "transparent" }} />
      ))}
    </span>
  );
}

async function pick(start: string): Promise<string | null> {
  try {
    const r = await openFilePicker(FILE as any, start, true, true, undefined, EXTS, false, false);
    return r?.realpath || r?.path || null;
  } catch {
    return null;                                       // пользователь закрыл выбор
  }
}

// 0.4.0 (владелец 14.12): фокуса по умолчанию нет — его постановка во время анимации вкладки Steam сдвигала страницу (замер)
export default function Covers() {
  const [drives, setDrives] = useState<DriveKnown[]>([]);
  const [uuid, setUuid] = useState("");
  const [list, setList] = useState<{ label: string; external: boolean; games: CoverGame[] } | null>(null);
  const [open, setOpen] = useState<CoverGame | null>(null);
  const [err, setErr] = useState("");
  const loadDrives = () => drivesList().then((r) => {
    if (isErr(r)) { setErr(t("error.generic", { code: r.error })); return; }
    const m = r.filter((d) => d.mounted);
    setDrives(m);
    // выбранный вынут → первый вставленный; вставленных нет — список и карточка пусты («Вставьте накопитель»)
    setUuid((u) => (m.some((d) => d.uuid === u) ? u : m[0]?.uuid ?? ""));
    if (!m.length) { setList(null); setOpen(null); }
  });
  useEffect(() => { loadDrives(); }, []);
  useDriveChange(() => { loadDrives(); });                 // 0.4.0: вставили / вынули — обновляется сам
  const load = (u: string) => coversList(u).then((r) => {
    if (isErr(r)) { setErr(t("error.generic", { code: r.error })); setList(null); return; }
    setErr(""); setList(r);
  });
  useEffect(() => { if (uuid) load(uuid); }, [uuid]);

  if (open && list) return <Card uuid={uuid} drive={driveName(list)} game={open} onBack={() => { setOpen(null); load(uuid); }} />;

  const emu = (list?.games ?? []).filter((g) => g.system !== "pc");
  const pc = (list?.games ?? []).filter((g) => g.system === "pc");
  const side = (
    <Focusable {...COL} style={{ width: "100%", display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ color: C.dim, fontSize: 13, alignSelf: "flex-start" }}>{t("covers.drive")}</div>
      {drives.map((d) => {
        const on = d.uuid === uuid;
        const withArt = on && list ? list.games.filter((g) => count(g.kinds) > 0).length : null;
        return (
          <DialogButton key={d.uuid} onClick={() => setUuid(d.uuid)}
                        style={{ textAlign: "left", padding: "10px 14px", border: `3px solid ${on ? C.ok : C.line}` }}>
            <div style={{ fontWeight: 700, color: C.white, fontSize: 16 }}>{driveName(d)}</div>
            <div style={{ color: C.dim, fontSize: 13 }}>
              {withArt === null ? t("covers.games", { n: d.count }) : t("covers.games_art", { n: list!.games.length, art: withArt })}
            </div>
          </DialogButton>
        );
      })}
      <div style={{ color: C.dim, fontSize: 13, marginTop: 8 }}>
        {t("covers.legend")} <Squares kinds={{ grid_p: "user", grid: "user" }} size={12} /> {t("covers.legend_have")}
        <div style={{ fontSize: 11 }}>{t("covers.legend_kinds")}</div>
      </div>
      <div style={{ color: C.dim, fontSize: 12, lineHeight: "18px" }}>{t("covers.side_hint")}</div>
    </Focusable>
  );
  const row = (g: CoverGame) => {
    const hidden = g.appid != null && isHidden(g.appid) === true;
    return (
      <DialogButton key={g.rel} className="cart-cover-row" onClick={() => setOpen(g)}
                    style={{ display: "flex", alignItems: "center", gap: 12, textAlign: "left", padding: "8px 12px" }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ color: C.white, fontSize: 17, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{g.name}</div>
          <div style={{ color: C.dim, fontSize: 13 }}>
            {sysText(g.system)} · {t("covers.count", { n: count(g.kinds) })}
            {g.removed ? <span style={{ color: "#8a8a8a" }}> · {t("covers.removed_mark")}</span>
              : hidden ? <span style={{ color: "#8a8a8a" }}> · {t("covers.hidden")}</span> : null}
          </div>
        </div>
        <Squares kinds={g.kinds} />
        <span style={{ color: C.dim }}>›</span>
      </DialogButton>
    );
  };
  return (
    <Screen title="" side={side} rowNav note={err || t("covers.a_hint")} footer={<span />}>
      <Focusable {...LIST_NAV} className="cart-cover-list" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {!drives.length && <div style={{ color: C.dim }}>{t("covers.no_drives")}</div>}
        {emu.length > 0 && <div style={{ color: C.dim, fontWeight: 700, fontSize: 14 }}>{t("manager.emu")}</div>}
        {emu.map(row)}
        {pc.length > 0 && <div style={{ color: C.dim, fontWeight: 700, fontSize: 14, marginTop: 8 }}>{t("manager.pc")}</div>}
        {pc.map(row)}
      </Focusable>
    </Screen>
  );
}

function Card(props: { uuid: string; drive: string; game: CoverGame; onBack: () => void }) {
  const [card, setCard] = useState<CoverCard | null>(null);
  const [info, setInfo] = useState<{ qr: string[]; start: string } | null>(null);
  const [busy, setBusy] = useState("");
  const [line, setLine] = useState<Partial<Record<CoverKind, string>>>({});
  const [ask, setAsk] = useState<{ kind: CoverKind; path: string; text: string } | null>(null);
  const [saved, setSaved] = useState("");
  const [memoOpen, setMemoOpen] = useState(false);
  const memoBtn = useRef<HTMLElement>(null);
  const closeMemo = () => { setMemoOpen(false); window.setTimeout(() => memoBtn.current?.focus?.(), 0); };
  const timer = useRef(0);
  const load = () => coverCard(props.uuid, props.game.rel).then((r) => { if (!isErr(r)) setCard(r); });
  useEffect(() => {
    load();
    coverInfo().then((r) => { if (!isErr(r)) setInfo(r); });
    return () => window.clearTimeout(timer.current);
  }, []);
  const flash = (kind: CoverKind, drive: boolean) => {
    setSaved(t(drive ? "covers.saved" : "covers.saved_steam", { kind: t("covers.k." + kind) }));
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setSaved(""), 2500);
  };
  const apply = async (kind: CoverKind, path: string, force: boolean) => {
    setBusy(kind);
    setLine((l) => ({ ...l, [kind]: "" }));
    const r = await coverSet(props.uuid, props.game.rel, kind, path, force);
    setBusy("");
    if (isErr(r)) {
      const big = /^big:(\d+)$/.exec(r.error);
      setLine((l) => ({ ...l, [kind]: big ? t("covers.too_big", { n: big[1] }) : t("covers.not_image") }));
      return;
    }
    if ("ask" in r) {
      setAsk({ kind, path, text: t("covers.aspect", { w: r.ask[0], h: r.ask[1], W: r.want[0], H: r.want[1] }) });
      return;
    }
    if (r.appid != null && !r.removed) {
      let ok = false;
      try { ok = await setArtwork(r.appid, r.b64, r.ext, ART_TYPE[kind]); } catch { ok = false; }
      if (ok) await artApplied([{ appid: r.appid, kind, src: r.src }]);
    }
    flash(kind, r.drive);
    await load();
  };
  const choose = async (kind: CoverKind) => {
    if (busy) return;
    const p = await pick(info?.start ?? "/home/deck");
    if (p) await apply(kind, p, false);
  };
  const remove = async (kind: CoverKind) => {
    if (busy) return;
    setBusy(kind);
    const r = await coverRemove(props.uuid, props.game.rel, kind);
    if (!isErr(r) && r.appid != null) { try { await clearArtwork(r.appid, ART_TYPE[kind]); } catch { /* нет API */ } }
    setBusy("");
    await load();
  };
  const n = card ? KINDS.filter((k) => card.kinds[k].src !== "none").length : 0;
  const side = (
    <div style={{ width: "100%", minHeight: "100%", display: "flex", flexDirection: "column", gap: 6, color: C.dim, fontSize: 13, lineHeight: "17px" }}>
      <div>{props.drive} ›</div>
      <div style={{ color: C.white, fontWeight: 700, fontSize: 20, wordBreak: "break-word" }}>{props.game.name}</div>
      <div>{sysText(props.game.system)}</div>
      <div style={{ color: C.white, fontWeight: 700, borderBottom: `3px solid ${C.line}`, paddingBottom: 6 }}>{t("covers.n_of_4", { n })}</div>
      {card?.removed ? <div style={{ color: C.accent }}>{t("covers.removed_hint")}</div> : <div>{t("covers.card_hint")}</div>}
      <div>{t("covers.other_accounts")}</div>
      <Focusable style={{ marginTop: 6 }}>
        <DialogButton className="cart-cover-memo-btn" ref={memoBtn as any} style={{ width: "100%", minWidth: 0, padding: "8px 12px", fontWeight: 700, whiteSpace: "normal" }}
                      onClick={() => setMemoOpen((o) => !o)}>{t("covers.memo")} ▸</DialogButton>
      </Focusable>
      <div style={{ fontSize: 12, width: "100%", whiteSpace: "normal", overflowWrap: "anywhere" }}>{t("covers.memo_sub")}</div>
      {saved && <div className="cart-cover-saved" style={{ border: `3px solid ${C.ok}`, background: "#1c3a22", color: C.white, padding: "8px 10px" }}>✔ {saved}</div>}
      <div style={{ marginTop: "auto" }}>{t("covers.back_hint")}</div>
    </div>
  );
  const slot = (kind: CoverKind) => {
    const it = card?.kinds[kind];
    const has = !!it && it.src !== "none";
    const srcText = !it || it.src === "none" ? t("covers.src_none")
      : it.src === "sgdb" ? t("covers.src_sgdb") : it.anim ? t("covers.src_user_anim") : t("covers.src_user");
    const dot = !it || it.src === "none" ? "#8a8a8a" : it.src === "sgdb" ? "#8fa8ff" : C.ok;
    return (
      <div key={kind} className="cart-cover-slot" style={{ display: "flex", flexDirection: "column", gap: 8, minWidth: 0, minHeight: 0 }}>
        {/* не влезает в строку — размер уходит на следующую, слово заголовка не рвётся */}
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "baseline", columnGap: 8 }}>
          <span style={{ color: C.white, fontWeight: 700, fontSize: 15 }}>{t("covers.k." + kind)}</span>
          <span style={{ color: C.dim, fontSize: 12, whiteSpace: "nowrap" }}>{WANT[kind]}{kind === "logo" ? " · PNG" : ""}</span>
        </div>
        {/* превью: занимает остаток высоты ячейки — сетка помещается на экран без прокрутки */}
        <div style={{ flex: 1, minHeight: 40, position: "relative" }}>
          {has && it?.b64
            ? <img src={`data:${it.mime};base64,${it.b64}`} style={{ position: "absolute", inset: 0, margin: "auto", maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} />
            : <div style={{ position: "absolute", inset: "4px 12%", border: `2px dashed ${C.line}`, display: "flex", alignItems: "center", justifyContent: "center" }}>
                <span style={{ color: C.dim, fontSize: 12 }}>{has ? t("covers.src_user") : t("covers.empty")}</span>
              </div>}
          {it?.anim && <span style={{ position: "absolute", right: 4, bottom: 4, background: C.accent, color: "#000",
                                      fontSize: 10, fontWeight: 700, padding: "1px 5px" }}>▶ {t("covers.anim")}</span>}
        </div>
        <div style={{ fontSize: 12, color: line[kind] ? "#ff6b6b" : C.dim }}>
          {line[kind] ? <>✖ {line[kind]}</> : <><span style={{ color: dot }}>●</span> {srcText}</>}
        </div>
        {ask?.kind === kind ? (
          <div style={{ border: `2px solid ${C.accent}`, padding: 6 }}>
            <div style={{ color: C.white, fontSize: 12, marginBottom: 6 }}>{ask.text}</div>
            <Focusable {...ROWF} style={{ display: "flex", gap: 8 }}>
              <DialogButton {...AUTO} style={{ minWidth: 0, padding: "6px 12px", fontSize: 12 }}
                            onClick={() => { const a = ask; setAsk(null); apply(a.kind, a.path, true); }}>{t("covers.yes")}</DialogButton>
              <DialogButton style={{ minWidth: 0, padding: "6px 12px", fontSize: 12 }} onClick={() => setAsk(null)}>{t("covers.no")}</DialogButton>
            </Focusable>
          </div>
        ) : (
          <Focusable {...ROWF} style={{ display: "flex", gap: 8 }}>
            <DialogButton style={{ ...SLOT_BTN }} disabled={!!busy}
                          onClick={() => choose(kind)}>{busy === kind ? "…" : t("covers.choose")}</DialogButton>
            <DialogButton style={{ ...SLOT_BTN, ...(has ? DANGER : {}) }} disabled={!has || !!busy}
                          onClick={() => remove(kind)}>{t("covers.remove")}</DialogButton>
          </Focusable>
        )}
      </div>
    );
  };
  // памятка — поверх экрана справа (рамка — ближайший позиционированный предок, см. ui.tsx), B закрывает
  const blk = (key: string, el: JSX.Element, first = false) => (
    <Focusable key={key} noFocusRing onActivate={noop} {...(first ? AUTO : {})} style={{ display: "flex", flexDirection: "column", gap: 6 }}>{el}</Focusable>
  );
  const memo = memoOpen ? (
    <Focusable {...MEMO_NAV} className="cart-cover-memo" style={{ position: "absolute", top: 0, right: 0, bottom: 0, width: 600, maxWidth: "100%", zIndex: 5,
                  background: C.panel, borderLeft: `4px solid ${C.accent}`, boxSizing: "border-box", padding: "14px 20px",
                  fontSize: 14, color: C.dim, display: "flex", flexDirection: "column", gap: 10, overflowY: "auto" }}>
      {/* 0.4.0 (владелец 14.12): QR справа от таблицы размеров — вся памятка без прокрутки; прокрутка — запасной вариант */}
      {blk("k", <div style={{ display: "flex", gap: 20, alignItems: "flex-start" }}>
        <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ color: C.accent, fontWeight: 700, fontSize: 17 }}>{t("covers.memo")}</div>
          {KINDS.map((k) => <div key={k} style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", columnGap: 12, color: C.white }}><span>{t("covers.k." + k)}</span><span style={{ color: C.dim }}>{WANT[k]}</span></div>)}
          <div style={{ textAlign: "right" }}>{t("covers.logo_png")}</div>
        </div>
        <div style={{ flex: "none", width: 150, display: "flex", flexDirection: "column", gap: 6, alignItems: "flex-start" }}>
          <div style={{ color: C.white, fontWeight: 700, fontSize: 13, lineHeight: "17px" }}>{t("covers.studio")}</div>
          <div style={{ color: C.accent, fontWeight: 700 }}>Cover Studio</div>
          {info?.qr?.length ? (
            <svg width={120} height={120} style={{ flex: "none" }} viewBox={`0 0 ${info.qr.length + 8} ${info.qr.length + 8}`} shapeRendering="crispEdges" role="img" aria-label="QR">
              <rect width={info.qr.length + 8} height={info.qr.length + 8} fill="#ffffff" />
              <path d={qrPath(info.qr)} fill="#000000" />
            </svg>
          ) : null}
          <span style={{ fontSize: 12 }}>{t("covers.qr_hint")}</span>
        </div>
      </div>, true)}
      {blk("f", <div style={{ borderTop: `2px solid ${C.line}`, paddingTop: 8, display: "flex", flexDirection: "column", gap: 6 }}>
        <div>{t("covers.formats")}</div>
        <div>{t("covers.yours_first")}</div>
        <div style={{ textAlign: "right", fontSize: 12 }}>{t("covers.memo_close")}</div>
      </div>)}
    </Focusable>
  ) : null;
  const grid = { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 40, flex: 1, minHeight: 0 } as const;
  return (
    <Screen title="" side={side} rowNav bare footer={<span />}
            onStep={() => { if (memoOpen) { closeMemo(); return true; } props.onBack(); return true; }}>
      <Focusable {...COL} className="cart-cover-grid" style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", gap: 22 }}>
        {/* верхний ряд выше: вертикальная обложка узкая — превью крупнее */}
        <Focusable {...ROWF} style={{ ...grid, flex: 1.35 }}>{slot("grid_p")}{slot("grid")}</Focusable>
        <Focusable {...ROWF} style={grid}>{slot("hero")}{slot("logo")}</Focusable>
      </Focusable>
      {memo}
    </Screen>
  );
}
