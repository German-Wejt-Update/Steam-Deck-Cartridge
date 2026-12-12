// 0.3.24 окно хода — режим просмотра для снимка без переноса (маршрут /cartridge/progress-preview, только e2e/drive.py,
// как drive-preview). Бэкенд не вызывается; кнопки только переключают режим рисунка.
import { DialogButton, Focusable } from "@decky/ui";
import { useState } from "react";
import { t } from "../i18n";
import { ProgressMode, ProgressWindow } from "../progress";
import { Screen } from "../ui";

const DEMO: Record<ProgressMode, [number, number, string]> = {
  move: [1, 5, "ClassiCube-Move1"], copy: [1, 5, "ClassiCube-Move1"], delete: [0, 1, "ClassiCube-Del"] };

export default function ProgressPreview() {
  const [mode, setMode] = useState<ProgressMode>("move");
  const [done, total, name] = DEMO[mode];
  return (
    <Screen title="PREVIEW">
      <Focusable style={{ display: "flex", gap: 10 }}>
        {(["move", "copy", "delete"] as ProgressMode[]).map((m) => (
          <DialogButton key={m} style={{ width: "auto", padding: "8px 16px" }} onClick={() => setMode(m)}>{t("progress." + m)}</DialogButton>
        ))}
      </Focusable>
      <ProgressWindow mode={mode} done={done} total={total} name={name} />
    </Screen>
  );
}
