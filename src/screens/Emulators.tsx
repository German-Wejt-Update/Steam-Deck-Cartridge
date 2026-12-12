// 0.3.3: окно «Нет эмулятора» (эскиз docs/design/Emulators.html, одобрен 01.12.2026) и раздел «Эмуляторы» в
// настройках. Общий код и данные — бэкенд scm/emupick.py (путь хранится только на этом Деке, на карту не пишется).
//   Окно: только платформы без найденного эмулятора; «Указать» = выбор файла Decky → проверка (без сохранения);
//   «ОК» — сохранить выбранные (можно не все строки); «Пропустить» — ничего не сохранять. После ОК/Пропустить окно
//   само не всплывает, пока не появятся новые игры без эмулятора. Кнопка в панели — всегда.
//   Раздел: все платформы карты; сверху «не найден» и «указан вручную», найденные сами — в «ещё ▾».
import { openFilePicker } from "@decky/api";
import { ButtonItem, DialogButton, Focusable, Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { useEffect, useState } from "react";
import { EmuCheck, emuCheck, emuMissing, emuPlatforms, emuPromptDone, emuRescan, emuReset, emuSet, isErr, selected } from "../backend";
import { t } from "../i18n";
import { EmuPick, EmuPlatform, EmuRow, picksToSave, splitEmuRows } from "../offers";
import { BigCart, BigUsb, C, Note, Screen } from "../ui";
import { answer } from "../answer";

const FILE = 0;                                         // FileSelectionType.FILE
const START = "/home/deck";

async function pickFile(): Promise<string | null> {
  try {
    const r = await openFilePicker(FILE as any, START, true, true, undefined, undefined, false, true);
    return r?.realpath || r?.path || null;
  } catch {
    return null;                                        // пользователь закрыл выбор
  }
}

const base = (p: string) => p.split("/").pop() || p;
const emuName = (id: string | null) => (id ? id.replace(/^ra_.*/, "retroarch").toUpperCase() : "");

// Предупреждение «это не эмулятор <платформы>?» — общее для окна и раздела.
export function EmuWarning(props: { platform: string; path: string; warnings: string[]; onOther: () => void; onAnyway: () => void }) {
  return (
    <div className="cart-emu-warn" style={{ border: `3px solid #ff6b5a`, padding: "10px 12px", margin: "6px 0", fontSize: 13 }}>
      <div style={{ fontWeight: 700, color: "#ff6b5a", marginBottom: 4 }}>{t("emu.warn_title", { platform: props.platform })}</div>
      {props.warnings.map((w) => <div key={w}>{t("emu.warn." + w, { file: base(props.path) })}</div>)}
      <Focusable style={{ display: "flex", gap: 10, marginTop: 8 }}>
        <div style={{ flex: 1 }}><DialogButton onClick={props.onOther}>{t("emu.pick_other")}</DialogButton></div>
        <div style={{ flex: 1 }}><DialogButton onClick={props.onAnyway}>{t("emu.anyway")}</DialogButton></div>
      </Focusable>
    </div>
  );
}

function Tag(props: { children: string; color: string }) {
  return <span style={{ fontSize: 11, border: `2px solid ${props.color}`, color: props.color, padding: "0 4px",
                        marginLeft: 6, whiteSpace: "nowrap" }}>{props.children}</span>;
}

// --- окно при переносе
export default function Emulators() {
  const [label, setLabel] = useState("");
  const [usb, setUsb] = useState(false);             // 0.3.21: флешка — значок флешки и «drive»
  const [rows, setRows] = useState<EmuPlatform[]>([]);
  const [picks, setPicks] = useState<Record<string, EmuPick | undefined>>({});
  const [warn, setWarn] = useState<string | null>(null);   // система, по которой показано предупреждение
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      const r = await emuMissing(selected.uuid);
      if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
      setLabel(r.label);
      setUsb(!!r.external);
      setRows(r.platforms);
    })();
  }, []);

  const choose = async (system: string) => {
    const path = await pickFile();
    if (!path) return;
    const c = await emuCheck(system, path);
    if (isErr(c)) { setMsg(t("error.generic", { code: c.error })); return; }
    const v = c as EmuCheck;
    if (v.error) { setMsg(t("emu.err", { code: t("emu.err." + v.error) })); return; }
    setMsg("");
    setPicks({ ...picks, [system]: { path, emulator: v.emulator, warnings: v.warnings, force: false } });
    setWarn(v.warnings.length ? system : null);
  };

  const finish = async (save: boolean) => {
    if (busy) return;
    answer();                                        // 0.3.20: ОК / Пропустить — ответ пользователя
    setBusy(true);
    try {
      let n = 0;
      if (save) {
        for (const p of picksToSave(picks)) {
          const r = await emuSet(p.system, p.path, p.force);
          if (!isErr(r) && r.saved) n++;
        }
      }
      await emuPromptDone(selected.uuid, save ? "ok" : "skip");
      if (save && n) setMsg(t("emu.saved", { n }));
      Navigation.NavigateBack();
    } finally {
      setBusy(false);
    }
  };

  const side = (
    <>
      {usb ? <BigUsb /> : <BigCart />}
      <div style={{ textAlign: "center", display: "flex", flexDirection: "column", gap: 8 }}>
        <span style={{ fontWeight: 700, fontSize: 16, color: C.white, wordBreak: "break-word" }}>{label}</span>
        <span style={{ fontSize: 14, color: C.dim }}>{t(usb ? "emu.side_drive" : "emu.side")}</span>
      </div>
    </>
  );
  return (
    <Screen kicker={t("emu.kicker")} title={t("emu.title", { n: rows.length })} side={side} onClose={answer} auto
            onStep={() => { if (warn === null) return false; setPicks({ ...picks, [warn]: undefined }); setWarn(null); return true; }}>  {/* «Назад» — убрать предупреждение */}
      <Note>{rows.length ? t("emu.note") : t("emu.empty")}</Note>
      <Focusable style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {rows.map((r) => {
          const p = picks[r.system];
          return (
            <div key={r.system} style={{ border: `3px solid ${C.line}`, background: C.panel, padding: "8px 10px" }}>
              <Focusable style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <span><b style={{ color: C.white }}>{r.name}</b><Tag color={C.dim}>{t("emu.waits", { n: r.count })}</Tag></span>
                <div className={p ? "" : "cart-primary"} style={{ minWidth: 120 }}>
                  <DialogButton disabled={busy} onClick={() => choose(r.system)}>{t("emu.pick")}</DialogButton>
                </div>
              </Focusable>
              <div style={{ fontSize: 12, marginTop: 4, wordBreak: "break-all", color: p ? C.text : C.dim }}>
                {p ? p.path : t("emu.none_picked")}
                {p && p.emulator && (!p.warnings.length || p.force) && <Tag color={C.accent}>{emuName(p.emulator) + " ✓"}</Tag>}
              </div>
              {warn === r.system && p && (
                <EmuWarning platform={r.name} path={p.path} warnings={p.warnings}
                            onOther={() => { setWarn(null); setPicks({ ...picks, [r.system]: undefined }); choose(r.system); }}
                            onAnyway={() => { setWarn(null); setPicks({ ...picks, [r.system]: { ...p, force: true } }); }} />
              )}
            </div>
          );
        })}
      </Focusable>
      <Focusable style={{ display: "flex", gap: 14, marginTop: 12 }}>
        <div className="cart-primary" style={{ flex: 1 }}>
          <DialogButton disabled={busy} onClick={() => finish(true)}>{t("emu.ok")}</DialogButton>
        </div>
        <div style={{ flex: 1 }}>
          <DialogButton disabled={busy} onClick={() => finish(false)}>{t("emu.skip")}</DialogButton>
        </div>
      </Focusable>
      {msg && <Note>{msg}</Note>}
    </Screen>
  );
}

// --- раздел «Эмуляторы» в настройках (те же данные: emu_platforms / emu_set / emu_reset / emu_rescan)
export function EmulatorsSection() {
  const [rows, setRows] = useState<EmuRow[]>([]);
  const [more, setMore] = useState(false);
  const [warn, setWarn] = useState<{ system: string; path: string; warnings: string[]; name: string } | null>(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async (rescan = false) => {
    const r = rescan ? await emuRescan() : await emuPlatforms();
    if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
    setRows(Array.isArray(r) ? r : []);
  };
  useEffect(() => { load(); }, []);

  const save = async (system: string, path: string, force: boolean, name: string) => {
    const r = await emuSet(system, path, force);
    if (isErr(r)) { setMsg(t("emu.err", { code: t("emu.err." + r.error) })); return; }
    if (!r.saved) { setWarn({ system, path, warnings: r.warnings, name }); return; }
    setWarn(null);
    setMsg("");
    await load();
  };
  const choose = async (r: EmuRow) => {
    const path = await pickFile();
    if (path) await save(r.system, path, false, r.name);
  };
  const act = async (fn: () => Promise<unknown>) => {
    if (busy) return;
    setBusy(true);
    try { await fn(); } finally { setBusy(false); }
  };

  const { top, more: auto } = splitEmuRows(rows);
  const row = (r: EmuRow) => (
    <PanelSectionRow key={r.system}>
      <div style={{ border: `3px solid ${C.line}`, background: C.panel, padding: "8px 10px", marginRight: 4 }}>
        <div><b style={{ color: C.white }}>{r.name}</b>
          <Tag color={r.source === "none" ? "#ff6b5a" : r.source === "manual" ? C.accent : C.ok}>
            {t("emu.src_" + r.source)}</Tag>
        </div>
        <div style={{ fontSize: 12, marginTop: 4, wordBreak: "break-all", color: r.path ? C.text : C.dim }}>{r.path || "—"}</div>
        {r.waiting > 0 && <div style={{ fontSize: 12, color: C.dim }}>{t("emu.waits", { n: r.waiting })}</div>}
      </div>
      {warn?.system === r.system && (
        <EmuWarning platform={warn.name} path={warn.path} warnings={warn.warnings}
                    onOther={() => { setWarn(null); act(() => choose(r)); }}
                    onAnyway={() => act(() => save(warn.system, warn.path, true, warn.name))} />
      )}
      <ButtonItem layout="below" disabled={busy} onClick={() => act(() => choose(r))}>{t("emu.pick")}</ButtonItem>
      {r.source === "manual" && (
        <ButtonItem layout="below" disabled={busy} onClick={() => act(async () => { await emuReset(r.system); await load(); })}>
          {t("emu.reset")}
        </ButtonItem>
      )}
    </PanelSectionRow>
  );
  return (
    <PanelSection title={t("emu.section")}>
      {top.map(row)}
      {auto.length > 0 && (
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={() => setMore(!more)}>
            {more ? t("emu.less") : t("emu.more", { n: auto.length })}
          </ButtonItem>
        </PanelSectionRow>
      )}
      {more && auto.map(row)}
      {!rows.length && <PanelSectionRow><Note>{t("emu.no_cards")}</Note></PanelSectionRow>}
      <PanelSectionRow>
        <ButtonItem layout="below" disabled={busy} onClick={() => act(() => load(true))}>{t("emu.rescan")}</ButtonItem>
      </PanelSectionRow>
      {msg && <PanelSectionRow><Note>{msg}</Note></PanelSectionRow>}
    </PanelSection>
  );
}
