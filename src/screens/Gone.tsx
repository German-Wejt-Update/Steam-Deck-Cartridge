// 0.3.26 (решение владельца 13.12.2026, CORE_LOGIC §7): окно «С накопителя пропали все игры (N)». Пропали ВСЕ игры
// одной папки (Emulation/roms/<система> или Proton/PC/Games) — почти всегда переименование, а не удаление: сами ничего
// не убираем. «Нет» (фокус при открытии) — до новой вставки не спрашиваем; «Убрать» — бэкенд заново проверяет
// накопитель и убирает их из библиотеки. «Назад» — ничего не меняем, спросим снова при следующей вставке.
// 0.4.0 (замечания тестера 0.3.26, закон §7): заголовок — про папку, а не про весь накопитель; фокус при открытии —
// на «Нет» (autoFocus + явный фокус после появления — у тестера фокус оказался на «Убрать»); после ответа — панель.
import { DialogButton, Focusable, Navigation } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { callable } from "@decky/api";
import { t } from "../i18n";
import { answer } from "../answer";
import { C, Screen, toPanel } from "../ui";

export interface GoneAsk { uuid: string; label: string; folder: string; n: number; since?: number }
export const goneBox: { item: GoneAsk | null } = { item: null };
export const goneKey = (a: GoneAsk) => a.uuid + "\n" + a.folder + "\n" + a.n + "\n#" + (a.since ?? 0);

const goneAnswer = callable<[string, string, boolean], { ok: boolean; removed: number } | { error: string }>("gone_answer");

const ROW = { display: "flex", gap: 14, flexWrap: "nowrap", alignItems: "center" } as const;
const ITEM = { flex: "none" } as const;
const FIT = { width: "auto", minWidth: 0, padding: "10px 24px", whiteSpace: "nowrap" } as const;
const DANGER = { background: "#5a1f1f", color: "#ffffff" } as const;
const AUTO_FOCUS = { autoFocus: true } as any;

export default function Gone() {
  const [item] = useState<GoneAsk | null>(() => goneBox.item);
  const [busy, setBusy] = useState(false);
  const no = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const id = window.setTimeout(() => (no.current?.querySelector(".DialogButton") as HTMLElement | null)?.focus(), 0);
    return () => window.clearTimeout(id);
  }, []);
  const reply = async (remove: boolean) => {
    if (busy || !item) return;
    answer();
    setBusy(true);
    await goneAnswer(item.uuid, item.folder, remove);
    Navigation.NavigateBack();
    window.setTimeout(toPanel, 0);                     // после окна — панель Cartridge
  };
  const footer = (
    <Focusable style={ROW}>
      <div style={ITEM} ref={no} className="cart-gone-no"><DialogButton style={FIT} {...AUTO_FOCUS} disabled={busy} onClick={() => reply(false)}>{t("gone.no")}</DialogButton></div>
      <div style={ITEM}><DialogButton style={{ ...FIT, ...DANGER }} disabled={busy} onClick={() => reply(true)}>{t("gone.remove")}</DialogButton></div>
    </Focusable>
  );
  return (
    <Screen kicker={item?.label} title={t("gone.title", { n: item?.n ?? 0, folder: item?.folder ?? "" })} footer={footer} onClose={answer} auto>
      <div style={{ color: C.text, fontSize: 15, lineHeight: "22px" }}>{t("gone.body", { folder: item?.folder ?? "" })}</div>
    </Screen>
  );
}
