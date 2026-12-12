// «Первый запуск» (эскиз Migrate): уже скрытые игры с карт можно доверить плагину; остальные не трогаем.
import { DialogButton, Focusable, Navigation, ToggleField } from "@decky/ui";
import { useEffect, useState } from "react";
import { isErr, MigrateInfo, migrateInfo, migrateSkip, migrateTrust } from "../backend";
import { t } from "../i18n";
import { appName, hiddenAppIds } from "../steam";
import { Note, Screen, Stat } from "../ui";

export default function Migrate() {
  const [info, setInfo] = useState<MigrateInfo | null>(null);
  const [msg, setMsg] = useState("");
  const [pick, setPick] = useState(false);
  const [picked, setPicked] = useState<Set<number>>(new Set());

  useEffect(() => {
    const hidden = hiddenAppIds();
    if (hidden === null) { setMsg(t("error.no_api")); return; }
    migrateInfo(hidden).then((r) => {
      if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
      setInfo(r);
      setPicked(new Set(r.from_cards));
    });
  }, []);

  const trust = async (ids: number[]) => {
    const r = await migrateTrust(ids);
    setMsg(isErr(r) ? t("error.generic", { code: r.error }) : t("migrate.done", { n: r }));
  };
  const keep = async () => { await migrateSkip(); Navigation.NavigateBack(); };

  // Подпись плитки = строка перевода без числа (число крупно сверху, как в эскизе).
  const cap = (key: string) => t(key, { n: "\u0000" }).replace("\u0000", "").trim();
  return (
    <Screen kicker={t("migrate.title")} title={t("migrate.found")}
            onStep={() => { if (!pick) return false; setPick(false); return true; }}>    {/* «Назад» — из выбора */}
      <Note>{t("migrate.explain")}</Note>
      {info && (
        <>
          <div style={{ display: "flex", gap: 12, margin: "8px 0" }}>
            <Stat n={info.total} label={cap("migrate.total")} />
            <Stat n={info.from_cards.length} label={cap("migrate.cards")} accent />
            <Stat n={info.others} label={cap("migrate.others")} />
          </div>
          {pick && (
            <Focusable style={{ display: "flex", flexDirection: "column", gap: 4 }}>
              {info.from_cards.map((id) => (
                <ToggleField key={id} label={appName(id)} checked={picked.has(id)}
                             onChange={(v: boolean) => { const s = new Set(picked); if (v) s.add(id); else s.delete(id); setPicked(s); }} />
              ))}
            </Focusable>
          )}
          <Focusable style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 12 }}>
            <div className="cart-primary">
              {!pick && <DialogButton onClick={() => trust(info.from_cards)}>{t("migrate.trust", { n: info.from_cards.length })}</DialogButton>}
              {pick && <DialogButton onClick={() => trust([...picked])}>{t("migrate.trust", { n: picked.size })}</DialogButton>}
            </div>
            <Focusable style={{ display: "flex", gap: 12 }}>
              {!pick && <DialogButton style={{ flex: 1 }} onClick={() => setPick(true)}>{t("migrate.pick")}</DialogButton>}
              <DialogButton style={{ flex: 1 }} onClick={keep}>{t("migrate.keep")}</DialogButton>
            </Focusable>
          </Focusable>
          <Note>{t("migrate.keep_hint")}</Note>
        </>
      )}
      {msg && <Note>{msg}</Note>}
    </Screen>
  );
}
