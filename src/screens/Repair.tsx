// 0.3.24 окно «Скрытые игры» — разовая починка причины Б (решение владельца 11.12.2026, эскиз docs/design/Repair.png
// с правками владельца): список по накопителям с галочками (все отмечены), «<накопитель> · отмечено X из Y»,
// «ПОКАЗАТЬ ОТМЕЧЕННЫЕ» (как «ПЕРЕНЕСТИ» в «Менеджере игр»; ни одной галочки — неактивна) и «Оставить скрытыми»
// (фокус при открытии). Неотмеченные после «Показать» и все после «Оставить» — как скрытые вручную, больше не
// спрашиваем. «Назад» — ничего не меняем, спросим при следующей вставке. Прокрутка — как в «Менеджере игр».
import { toaster } from "@decky/api";
import { DialogButton, Focusable, Navigation, ToggleField } from "@decky/ui";
import { useRef, useState } from "react";
import { isErr, repairKeep, repairShown } from "../backend";
import { t } from "../i18n";
import { answer } from "../answer";
import { allIds, groupCount, repairBox, RepairGroup, repairSplit } from "../repair";
import { applyDesired } from "../steam";
import { QUIET_FOCUS } from "../style";
import { C, Label, Note, Primary, Screen } from "../ui";

const SHOW_MS = 200;
const EDGE_POINT = { ...QUIET_FOCUS, style: { height: 2, flex: "none" } } as any;   // тихая точка верха / низа списка
const ROW = { display: "flex", gap: 14, flexWrap: "nowrap", alignItems: "center" } as const;
const ITEM = { flex: "none" } as const;
const FIT = { width: "auto", minWidth: 0, padding: "10px 24px", whiteSpace: "nowrap" } as const;
const AUTO_FOCUS = { autoFocus: true } as any;

export default function Repair() {
  const [groups] = useState<RepairGroup[]>(() => repairBox.groups);
  const [checked, setChecked] = useState<Set<number>>(() => new Set(allIds(repairBox.groups)));
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const close = () => { Navigation.NavigateBack(); };
  const showPicked = async () => {
    if (busy || !checked.size) return;
    answer();
    setBusy(true);
    const { show, keep } = repairSplit(groups, checked);
    const r = await applyDesired({ show, hide: [] });
    if (keep.length) {
      const k = await repairKeep(keep);
      if (isErr(k)) { setBusy(false); setMsg(t("error.generic", { code: k.error })); return; }
    }
    await repairShown(r.shown.length);
    toaster.toast({ title: "Cartridge", duration: 5000, body: t("repair.done", { n: r.shown.length }) });
    close();
  };
  const keepAll = async () => {
    if (busy) return;
    answer();
    setBusy(true);
    const k = await repairKeep(allIds(groups));
    if (isErr(k)) { setBusy(false); setMsg(t("error.generic", { code: k.error })); return; }
    close();
  };

  // прокрутка — как в «Менеджере игр»: верх / низ — до края, остальное — элемент с фокусом целиком в видимой части
  const showSeq = useRef(0);
  const show = (e: any) => {
    const el = e?.target as HTMLElement | null;
    const sc = el?.closest(".cart-scroll") as HTMLElement | null;
    if (!el || !sc) return;
    const n = ++showSeq.current;
    window.setTimeout(() => {
      if (n !== showSeq.current) return;
      if (el.closest(".cart-rep-top")) { sc.scrollTop = 0; return; }
      if (el.closest(".cart-rep-end")) { sc.scrollTop = sc.scrollHeight; return; }
      const r = el.getBoundingClientRect(), b = sc.getBoundingClientRect();
      if (r.top < b.top) sc.scrollTop -= b.top - r.top + 8;
      else if (r.bottom > b.bottom) sc.scrollTop += r.bottom - b.bottom + 8;
    }, SHOW_MS);
  };

  const footer = (
    <Focusable style={ROW}>
      <div style={ITEM}><Primary><DialogButton style={FIT} disabled={busy || !checked.size} onClick={showPicked}>{t("repair.show")}</DialogButton></Primary></div>
      <div style={ITEM}><DialogButton style={FIT} {...AUTO_FOCUS} disabled={busy} onClick={keepAll}>{t("repair.keep")}</DialogButton></div>
    </Focusable>
  );
  return (
    <Screen title={t("repair.title")} footer={footer} onClose={answer} auto note={msg || undefined}>
      <div style={{ color: C.text, fontSize: 15, lineHeight: "22px" }}>{t("repair.body")}</div>
      <div className="cart-rep-list" style={{ display: "flex", flexDirection: "column", gap: 6 }} onFocus={show}>
        <Focusable className="cart-rep-top" {...EDGE_POINT} />
        {groups.map((g) => {
          const c = groupCount(g, checked);
          return (
            <div key={g.uuid} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
              <Label>{t("repair.group", { drive: g.label, x: c.x, y: c.y })}</Label>
              <Focusable style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                {g.games.map((x) => (
                  <ToggleField key={x.appid} label={x.name} description={t("repair.kind_" + x.kind)} disabled={busy}
                               checked={checked.has(x.appid)}
                               onChange={(v: boolean) => { const s = new Set(checked); if (v) s.add(x.appid); else s.delete(x.appid); setChecked(s); }} />
                ))}
              </Focusable>
            </div>
          );
        })}
        <Note>{t("repair.hint")}</Note>
        <Note>{t("repair.back")}</Note>
        <Focusable className="cart-rep-end" {...EDGE_POINT} />
      </div>
    </Screen>
  );
}
