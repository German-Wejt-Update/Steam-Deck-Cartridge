// 0.4.0 вкладка «Накопители» (решение владельца 13.12.2026, эскизы docs/design/0.4.0/6–9; CORE_LOGIC §7).
// 0.4.0 (владелец 13.12.2026, эскизы 12–13): кнопки одинаковой ширины в одну строку, текст без переноса; над ними —
// описание только той кнопки, на которой фокус (крупнее). Невставленный: «Добавить заново» неактивна, но фокус на неё
// попадает и показывает описание с припиской «вставьте накопитель».
// Слева — все накопители, которые знает плагин: вставленные (зелёная точка) и нет (серая), «вставлен / не вставлен ·
// игр: N». Справа — выбранный: «вставлен · своя / чужая · картридж записан / не записан» или «не вставлен · последний
// раз: <дата>», его игры. Внизу ДВЕ кнопки, обе всегда видны:
//   «Забыть накопитель» — вставленный и нет: окно «Забыть накопитель?» (эскиз 7), «Нет» по умолчанию;
//   «Добавить заново» — только вставленный (у невставленного неактивна, под ней «вставьте накопитель»): окно «Добавить
//   заново?» (эскиз 9), «Нет» по умолчанию; потом сразу «Найден картридж», как для нового накопителя.
// Окна — родное модальное окно Steam (showModal / ModalRoot): фокус держит Steam, B закрывает; своих обработчиков нет (§11).
// Файлы на накопителе не трогаются.
import { DialogButton, Focusable, ModalRoot, Navigation, showModal } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { driveForget, DriveKnown, driveReset, drivesList, isErr, selected } from "../backend";
import { currentLang, t } from "../i18n";
import { C, Screen } from "../ui";
import { ROOT } from "../style";
import { useDriveChange } from "../drivewatch";

const COL = { "flow-children": "column" } as any;
const LIST_NAV = { "flow-children": "column", scrollIntoViewWhenChildFocused: true } as any;
const ROW = { "flow-children": "row" } as any;
const AUTO = { autoFocus: true } as any;
const DANGER = { borderColor: "#ff4d4d", color: "#ffb0b0" };
const NO = { borderColor: C.accent, color: C.accent };
const SHOW = 4;
const ROUTE_PROMPT = "/cartridge/prompt";
const driveName = (d: { label: string; external: boolean }) => t(d.external ? "manager.usb" : "manager.sd", { label: d.label });
const sysText = (s: string) => (s === "pc" ? t("covers.pc") : s.toUpperCase());
const day = (sec: number) => {
  // 0.4.0 (живая проверка 14.12): дата — на языке плагина, а не Steam («December 14» в русском интерфейсе)
  try { return sec ? new Date(sec * 1000).toLocaleDateString(currentLang(), { day: "numeric", month: "long" }) : "—"; } catch { return "—"; }
};
export const driveState = (d: DriveKnown) => d.mounted
  ? [t("drives.state_in"), t(d.foreign ? "drives.foreign" : "drives.own"), t(d.cartridge ? "drives.cart_yes" : "drives.cart_no")].join(" · ")
  : t("drives.state_out", { date: day(d.last_seen) });

// окно подтверждения: «Нет» — фокус при открытии; «Да» — действие. Закрывается после выбора или по B.
function Confirm(props: { title: string; drive: string; body: string; yes: string; onYes: () => void; closeModal?: () => void }) {
  const close = () => props.closeModal?.();
  return (
    <ModalRoot onCancel={close} closeModal={props.closeModal} bDestructiveWarning>
      <div className={ROOT} style={{ textAlign: "center", padding: "8px 12px" }}>
        <div style={{ color: C.white, fontWeight: 700, fontSize: 24, marginBottom: 12 }}>{props.title}</div>
        <div style={{ color: C.text, fontSize: 15, marginBottom: 18 }}>{props.drive}</div>
        <div style={{ color: C.dim, fontSize: 15, lineHeight: "24px", marginBottom: 24 }}>{props.body}</div>
        <Focusable {...ROW} style={{ display: "flex", gap: 40, justifyContent: "center" }}>
          <DialogButton style={{ width: 240, minWidth: 0, ...DANGER }} onClick={() => { close(); props.onYes(); }}>{props.yes}</DialogButton>
          <DialogButton {...AUTO} className="cart-confirm-no" style={{ width: 240, minWidth: 0, ...NO }} onClick={close}>{t("drives.no")}</DialogButton>
        </Focusable>
      </div>
    </ModalRoot>
  );
}

export default function Drives() {
  const [list, setList] = useState<DriveKnown[]>([]);
  const [sel, setSel] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [focus, setFocus] = useState<"forget" | "again" | null>(null);
  const stick = useRef("");
  const listRef = useRef<DriveKnown[]>([]);
  listRef.current = list;
  const load = () => drivesList().then((r) => {
    if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
    setList(r);
    // 0.4.0 (живая проверка 14.12): забытый вставленный сразу возвращается в список (сверка видит его снова) — выбор
    // остаётся на нём, а не перескакивает на другой накопитель (сообщение о нём было бы под чужими кнопками)
    setSel((s) => (stick.current && r.some((d) => d.uuid === stick.current) ? stick.current
      : r.some((d) => d.uuid === s) ? s : (r[0]?.uuid ?? "")));
  });
  useEffect(() => { load(); }, []);
  // вставили / вынули — статус обновляется сам; забытый вставленный — пока сверка не вернула его в список
  useDriveChange(() => { load(); }, () => !!stick.current && !listRef.current.some((d) => d.uuid === stick.current));
  const d = list.find((x) => x.uuid === sel);
  const forget = async (x: DriveKnown) => {
    setBusy(true);
    stick.current = x.uuid;
    const r = await driveForget(x.uuid);
    setBusy(false);
    // 0.4.0 (тестер, п. 7а): забыли вставленный — подсказать, как вернуть его как новый
    setMsg(isErr(r) ? t("error.generic", { code: r.error })
      : t("drives.forgotten", { name: driveName(x), n: r.tiles }) + (x.mounted ? " · " + t("drives.reinsert") : ""));
    await load();
  };
  const again = async (x: DriveKnown) => {
    setBusy(true);
    const r = await driveReset(x.uuid);
    setBusy(false);
    if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); await load(); return; }
    selected.uuid = x.uuid;                                  // «Найден картридж» этого накопителя, как для нового
    Navigation.Navigate(ROUTE_PROMPT);
  };
  const ask = (x: DriveKnown, re: boolean) => showModal(
    <Confirm title={t(re ? "drives.reset_title" : "drives.ask_title")} drive={`${driveName(x)} · ${t("drives.games_n", { n: x.count })}`}
             body={t(re ? "drives.reset_body" : "drives.ask_body", { n: x.count })} yes={t(re ? "drives.reset_yes" : "drives.yes")}
             onYes={() => (re ? again(x) : forget(x))} />);
  const side = (
    <Focusable {...COL} style={{ width: "100%", display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ color: C.dim, fontSize: 13 }}>{t("drives.known")}</div>
      {list.map((x) => (
        <DialogButton key={x.uuid} className={"cart-drive-row" + (x.uuid === sel ? " cart-sel" : "")} onClick={() => { if (x.uuid !== sel) { stick.current = ""; setMsg(""); } setSel(x.uuid); }}
                      style={{ textAlign: "left", padding: "10px 14px" }}>
                      {/* 0.4.0 (владелец 14.12): выбранный по A — класс cart-sel (светло-зелёная подсветка, style.ts) */}
          <div style={{ fontWeight: 700, color: C.white, fontSize: 16 }}>
            <span style={{ color: x.mounted ? C.ok : "#7a7a7a" }}>●</span> {driveName(x)}
          </div>
          <div style={{ color: C.dim, fontSize: 13 }}>{t(x.mounted ? "drives.in" : "drives.out", { n: x.count })}</div>
        </DialogButton>
      ))}
    </Focusable>
  );
  // 0.4.0 (владелец): надпись не влезает в одну строку — переносится на вторую, без многоточия
  const BTN = { flex: 1, minWidth: 0, padding: "10px 12px", whiteSpace: "normal" as const, overflowWrap: "anywhere" as const,
                lineHeight: "20px", height: "auto", minHeight: 44 };
  const off = !!d && !d.mounted;
  // 0.4.0 (владелец, п. 5): по умолчанию — компактные подписи под кнопками; подробный текст — только когда фокус на кнопке
  const footer = d ? (
    <div>
      {focus && (
        <div className="cart-drives-desc" style={{ marginBottom: 16 }}>
          <div style={{ color: C.accent, fontWeight: 700, fontSize: 16, marginBottom: 8 }}>{t(focus === "forget" ? "drives.forget" : "drives.reset")}</div>
          <div style={{ color: C.text, fontSize: 16, lineHeight: "26px" }}>{t(focus === "forget" ? "drives.desc_forget" : "drives.desc_again")}</div>
          {focus === "again" && off && <div style={{ color: C.accent, fontSize: 16, lineHeight: "26px", marginTop: 4 }}>{t("drives.insert")}</div>}
        </div>
      )}
      <Focusable {...ROW} className="cart-drives-foot" style={{ display: "flex", gap: 20 }}>
        <DialogButton className="cart-drives-forget" style={{ ...BTN, ...DANGER }} disabled={busy}
                      onGamepadFocus={() => setFocus("forget")} onGamepadBlur={() => setFocus(null)} onClick={() => ask(d, false)}>{t("drives.forget")}</DialogButton>
        {/* невставленный: не disabled (иначе фокус не попадёт и описание не показать) — нажатие ничего не делает */}
        <DialogButton className="cart-drives-again" aria-disabled={off} style={{ ...BTN, ...(off ? { opacity: 0.45 } : DANGER) }}
                      disabled={busy} onGamepadFocus={() => setFocus("again")} onGamepadBlur={() => setFocus(null)} onClick={() => { if (!off) ask(d, true); }}>{t("drives.reset")}</DialogButton>
      </Focusable>
    </div>
  ) : <span />;
  return (
    <Screen title="" side={side} rowNav footer={footer} note={msg || undefined}>
      {d && (
        <Focusable {...LIST_NAV} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <div style={{ color: C.white, fontWeight: 700, fontSize: 22 }}>{driveName(d)}</div>
          <div className="cart-drive-state" style={{ color: C.dim, fontSize: 13, marginBottom: 10 }}>{driveState(d)}</div>
          <div style={{ color: C.dim, fontSize: 13 }}>{t("drives.games")}</div>
          {d.games.slice(0, SHOW).map((g, i) => (
            <div key={i} style={{ display: "flex", justifyContent: "space-between", padding: "2px 20px", fontSize: 16 }}>
              <span style={{ color: C.white }}>{g.name}</span><span style={{ color: C.dim }}>{sysText(g.system)}</span>
            </div>
          ))}
          {d.count > SHOW && <div style={{ color: C.dim, padding: "2px 20px" }}>{t("drives.more", { n: d.count - SHOW })}</div>}
        </Focusable>
      )}
    </Screen>
  );
}
