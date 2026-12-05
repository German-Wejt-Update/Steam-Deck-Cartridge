// 0.3.18 (эскиз «внешний накопитель», утверждён 04.12.2026): окно «EXTERNAL DRIVE» — одно предупреждение перед
// первым использованием внешнего накопителя (USB: флешка, SSD, HDD, кардридер дока). SD в слоте его не получает.
//   «USE AS CARTRIDGE» — согласие на ЭТОТ накопитель (по UUID), навсегда, для всех аккаунтов (CORE_LOGIC §3),
//                        и сразу — окно «Найден картридж» (тот же маршрут, без лишнего шага «Назад»).
//   «Not now» / «Назад» — ничего не запоминается; спросим при следующей вставке. ФОКУС ПО УМОЛЧАНИЮ — «Not now».
import { DialogButton, Focusable, Navigation } from "@decky/ui";
import { useEffect, useState } from "react";
import { driveApprove, DriveWaiting, drivesPending, isErr, selected } from "../backend";
import { t } from "../i18n";
import { BigUsb, C, Screen, size } from "../ui";
import { answer } from "../answer";
import Prompt from "./Prompt";

const POINTS = ["drive.p_read", "drive.p_never", "drive.p_write", "drive.p_backup"];
// Steam: узел навигации с autoFocus забирает фокус при появлении (в типах @decky/ui свойства нет).
const AUTO_FOCUS = { autoFocus: true } as any;

// 0.3.19 (решение пользователя 04.12.2026): режим просмотра — то же окно с примером данных, для снимка без накопителя
// (маршрут /cartridge/drive-preview, открывается только командой e2e/drive.py). Бэкенд не вызывается вовсе:
// ни списка накопителей, ни согласия; «USE AS CARTRIDGE» неактивна; «Not now» / «Назад» — только закрыть.
export const PREVIEW_DRIVE: DriveWaiting = { uuid: "", label: "PREVIEW", mount_id: "", games: 2, total: 61.6e9, used: 0 };
export function DrivePreview() { return <Drive preview />; }

export default function Drive(props: { preview?: boolean; children?: unknown }) {
  const preview = !!props.preview;
  const [d, setD] = useState<DriveWaiting | null>(preview ? PREVIEW_DRIVE : null);
  const [done, setDone] = useState(false);          // согласие дано / накопитель уже одобрен → окно «Найден картридж»
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (preview) return;
    (async () => {
      const r = await drivesPending();
      if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
      const x = r.find((y) => y.uuid === selected.uuid);
      if (x) setD(x); else setDone(true);
    })();
  }, []);

  if (done) return <Prompt />;

  const use = async () => {
    if (busy || !d || preview) return;
    answer();
    setBusy(true);
    const r = await driveApprove(d.uuid);
    setBusy(false);
    if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
    setDone(true);
  };

  const side = (
    <>
      <BigUsb scale={0.7} />
      <div style={{ textAlign: "center", display: "flex", flexDirection: "column", gap: 8 }}>
        <span style={{ fontWeight: 700, fontSize: 16, color: C.white, wordBreak: "break-word" }}>{d?.label ?? ""}</span>
        {d && <span style={{ fontSize: 14, color: C.dim }}>{t("drive.size", { size: size(d.total) })}</span>}
        {d && <span style={{ fontSize: 14, color: C.dim }}>{t("drive.games", { n: d.games })}</span>}
        {/* 0.3.19: «спрашиваем один раз…» — слева, под накопителем: справа всё предупреждение без прокрутки */}
        <span style={{ fontSize: 13, lineHeight: "19px", color: C.dim }}>{t("drive.once")}</span>
      </div>
    </>
  );
  const footer = (
    <Focusable style={{ display: "flex", gap: 14 }}>
      <div className="cart-primary" style={{ flex: 1 }}>
        <DialogButton disabled={busy || !d || preview} onClick={use}>{t("drive.use")}</DialogButton>
      </div>
      <div style={{ flex: 1 }}>
        <DialogButton {...AUTO_FOCUS} disabled={busy} onClick={() => { answer(); Navigation.NavigateBack(); }}>{t("prompt.later")}</DialogButton>
      </div>
    </Focusable>
  );
  return (
    <Screen kicker={t("drive.title")} title={t("drive.question")} side={side} footer={footer} onClose={answer}
            auto={!preview} note={msg || undefined}>
      <div style={{ color: C.dim, fontSize: 13, lineHeight: "19px", margin: "2px 0" }}>{t("drive.intro")}</div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6, margin: "2px 0" }}>
        {POINTS.map((k) => (
          <div key={k} style={{ display: "flex", gap: 10, fontSize: 14, lineHeight: "20px", color: C.text }}>
            <span style={{ color: C.ok, flex: "none" }}>✓</span><span>{t(k)}</span>
          </div>
        ))}
      </div>
    </Screen>
  );
}
