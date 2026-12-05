// 0.3.14: ключ SteamGridDB в панели — ТОЛЬКО строка «Ключ: ••••abcd ✓» и кнопка «Ввести ключ…» (эскиз
// docs/SKETCH_KEY_SCREEN.md, одобрен 02.12.2026). Поле ввода из панели убрано: панель быстрого доступа — отдельное
// окно Steam, касание экранной клавиатуры уводит у него фокус, и Steam теряет нажатия (проба 02.12: 3 из 6 дошли;
// на полноэкранной странице — 9 из 9, NEXT.md «ВВОД КЛЮЧА КАСАНИЕМ»). Ввод — на странице /cartridge/key.
// Отдельный компонент (memo): опрос панели раз в 3 с его не перерисовывает, пока маска та же.
import { ButtonItem, PanelSectionRow } from "@decky/ui";
import { memo, useEffect, useState } from "react";
import { t } from "./i18n";
import { keyMemGet, keyMemWatch, keyPanelLine } from "./panel";
import { Note } from "./ui";

export const SgdbKey = memo(function SgdbKey(props: { tail: string; onOpen: () => void }) {
  const [mem, setMem] = useState(keyMemGet());
  useEffect(() => keyMemWatch(() => setMem(keyMemGet())), []);
  const line = keyPanelLine(props.tail, mem);
  return (
    <PanelSectionRow>
      <Note>{t(line.key, line.vars)}</Note>
      <ButtonItem layout="below" onClick={props.onOpen}>{t("key.open")}</ButtonItem>
    </PanelSectionRow>
  );
});
