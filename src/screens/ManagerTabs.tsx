// 0.4.0 (решение владельца 13.12.2026, эскизы docs/design/0.4.0): «Менеджер игр» — три вкладки: «Менеджмент игр»
// (прежний экран без изменений) · «Обложки» · «Накопители». Открывается на «Менеджмент игр». Строка вкладок — РОДНАЯ
// Steam (Tabs из @decky/ui): значки L1 / R1 и переключение бамперами — её; своих значков и обработчиков нет.
// Видна только активная вкладка (остальные не держим открытыми). Навигация внутри экранов — §11, как была.
import { Tabs } from "@decky/ui";
import { useState } from "react";
import { t } from "../i18n";
import { TabId, TabsCtx } from "../ui";
import Manager from "./Manager";
import Covers from "./Covers";
import Drives from "./Drives";

const BOX = { marginTop: 40, height: "calc(100% - 40px)" } as const;   // под верхней строкой Steam, как другие экраны

export default function ManagerTabs() {
  const [active, setActive] = useState<TabId>("games");
  const tab = (id: TabId, el: JSX.Element) => ({ id, title: t("tabs." + id), content: active === id ? el : null });
  return (
    <div style={BOX}>
      <TabsCtx.Provider value={true}>
        <Tabs activeTab={active} onShowTab={(id: string) => setActive(id as TabId)} autoFocusContents
              tabs={[tab("games", <Manager key="games" />), tab("covers", <Covers key="covers" />), tab("drives", <Drives key="drives" />)]} />
      </TabsCtx.Provider>
    </div>
  );
}
