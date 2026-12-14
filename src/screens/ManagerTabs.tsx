// 0.4.0 (решение владельца 13.12.2026, эскизы docs/design/0.4.0): «Менеджер игр» — три вкладки: «Менеджмент игр»
// (прежний экран без изменений) · «Обложки» · «Накопители». Открывается на «Менеджмент игр». Строка вкладок — РОДНАЯ
// Steam (Tabs из @decky/ui): значки L1 / R1 и переключение бамперами — её; своих значков и обработчиков нет.
// Видна только активная вкладка (остальные не держим открытыми). Навигация внутри экранов — §11, как была.
import { Navigation, Tabs } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { leaveToPanel, origin, TabId, TabsCtx } from "../ui";
import Manager from "./Manager";
import Covers from "./Covers";
import Drives from "./Drives";

const BOX = { marginTop: 40, height: "calc(100% - 40px)" } as const;   // под верхней строкой Steam, как другие экраны

export default function ManagerTabs() {
  const [active, setActive] = useState<TabId>("games");
  // 0.4.0 (баг владельца 14.12): B, когда фокус не внутри страницы вкладки (строка вкладок Steam после L1/R1), уходил
  // назад без панели — в главное меню. Теперь B с любого места экрана вкладок — как со страницы: назад и панель Cartridge.
  // Страница уже обработала «назад» (cartBack) или закрыла свой шаг (событие остановлено) — здесь ничего.
  const [fromPanel] = useState(() => origin.panel);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    // 14.12 (баг владельца): только открыть панель мало — со строки вкладок Steam «назад» сам не делал, страница
    // оставалась под панелью. Здесь — сами: свой «назад» Steam отменяем и уходим, как «Отмена» (leaveToPanel, проверено).
    const f = (e: Event) => {
      if ((e as any).cartBack) return;
      e.stopPropagation(); e.preventDefault();
      if (fromPanel) leaveToPanel(); else Navigation.NavigateBack();
    };
    el.addEventListener("vgp_oncancel", f);
    return () => el.removeEventListener("vgp_oncancel", f);
  }, [fromPanel]);
  const tab = (id: TabId, el: JSX.Element) => ({ id, title: t("tabs." + id), content: active === id ? el : null });
  return (
    <div ref={ref} style={BOX}>
      <TabsCtx.Provider value={true}>
        <Tabs activeTab={active} onShowTab={(id: string) => setActive(id as TabId)} autoFocusContents
              tabs={[tab("games", <Manager key="games" />), tab("covers", <Covers key="covers" />), tab("drives", <Drives key="drives" />)]} />
      </TabsCtx.Provider>
    </div>
  );
}
