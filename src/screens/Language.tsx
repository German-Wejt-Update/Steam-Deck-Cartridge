// 0.3.24 (решение владельца 08.12.2026, вариант 2): выбор языка — своя страница плагина вместо выпадающего списка Steam.
// Проба 08.12: одно открытие и закрытие выпадающего списка Steam (даже без смены языка) ломает прокрутку панели —
// после него на каждом шаге крестовины две прокрутки Steam борются, и панель не доходит до верха и низа. Окна Steam
// здесь нет — ломаться нечему. Выбрал язык → назад в панель (фокус на «Язык», panel.ts: langMenuOpened). B / ◀ —
// назад в панель без изменений (Screen).
import { DialogButton, Focusable, Navigation } from "@decky/ui";
import { LANGUAGE_NAMES, SUPPORTED, t } from "../i18n";
import { C, Screen, toPanel } from "../ui";

export const langLabel = (code: string) => code === "steam" ? t("settings.lang_steam") : (LANGUAGE_NAMES[code] ?? code);
const CURRENT_FOCUS = { autoFocus: true } as any;   // фокус сразу на текущем языке

export default function Language(props: { current: string; onPick: (code: string) => Promise<void> }) {
  const pick = async (code: string) => {
    if (code !== props.current) await props.onPick(code);
    Navigation.NavigateBack();
    toPanel();
  };
  return (
    <Screen kicker={t("settings.language")} title="">
      <Focusable style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {SUPPORTED.map((code) => (
          <DialogButton key={code} {...(code === props.current ? CURRENT_FOCUS : {})} onClick={() => pick(code)}
                        style={{ textAlign: "left", ...(code === props.current ? { color: C.accent } : {}) }}>
            {(code === props.current ? "✓ " : "") + langLabel(code)}
          </DialogButton>
        ))}
      </Focusable>
    </Screen>
  );
}
