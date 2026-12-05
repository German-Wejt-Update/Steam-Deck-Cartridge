// 0.3.16: страница «Сообщить об ошибке» /cartridge/help (эскиз одобрен пользователем 04.12.2026).
// По образцу страницы ключа (Screen). QR — статичная ссылка на формы GitHub: НИКАКОЙ сервер не запускается.
// Журнал — бэкенд пишет очищенный файл в ~/Downloads (без ключа SteamGridDB и номеров/имён аккаунтов).
// «Открыть в браузере Steam» — встроенный браузер Steam (Navigation.NavigateToExternalWeb), ничего не ставится.
import { DialogButton, Focusable, Navigation } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { helpInfo, helpSaveLog, isErr } from "../backend";
import { HelpInfo, isHelpInfo, saveMessage, shortUrl, urlParts, versionRows } from "../help";
import { qrPath } from "../keyphone";
import { t } from "../i18n";
import { currentAccount, personaName } from "../steam";
import { C, Label, Note, Screen } from "../ui";

export default function Help() {
  const alive = useRef(true);
  const busy = useRef(false);
  const [info, setInfo] = useState<HelpInfo | null>(null);
  const [msg, setMsg] = useState("");
  const [good, setGood] = useState(false);

  useEffect(() => {
    alive.current = true;
    helpInfo().then((r) => { if (alive.current && !isErr(r) && isHelpInfo(r)) setInfo(r); }).catch(() => undefined);
    return () => { alive.current = false; };
  }, []);

  const save = async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      const r = await helpSaveLog(personaName() ?? "", currentAccount() ?? "");
      if (!alive.current) return;
      const m = saveMessage(isErr(r) ? r : (r as { file?: string }));
      setGood(m.key === "help.saved");
      setMsg(t(m.key, m.vars));
    } finally {
      busy.current = false;
    }
  };

  const qr = info?.qr ?? [];
  const n = qr.length + 8;
  const side = (
    <>
      <div style={{ color: C.ok, fontWeight: 700, fontSize: 15, alignSelf: "flex-start" }}>{t("help.scan")}</div>
      <div style={{ background: "#ffffff", padding: 8, lineHeight: 0 }}>
        {qr.length ? (
          <svg width={236} height={236} viewBox={`0 0 ${n} ${n}`} shapeRendering="crispEdges" role="img" aria-label="QR">
            <rect width={n} height={n} fill="#ffffff" />
            <path d={qrPath(qr)} fill="#000000" />
          </svg>
        ) : <div style={{ width: 236, height: 236 }} />}
      </div>
      {/* 0.3.17: перенос только после «/», не посреди слова */}
      <div style={{ color: C.dim, fontSize: 12, textAlign: "center" }}>
        {urlParts(shortUrl(info?.url ?? "")).map((p, i) => (
          <span key={i}><span style={{ whiteSpace: "nowrap" }}>{p}</span><wbr /></span>
        ))}
      </div>
    </>
  );

  return (
    <Screen kicker={t("help.title")} title="" side={side}>
      <div style={{ color: C.dim, fontSize: 14, lineHeight: "20px", marginBottom: 4 }}>{t("help.intro")}</div>

      <Label>{t("help.write")}</Label>
      {versionRows(info).map(([k, v]) => (
        <div key={k} style={{ display: "flex", gap: 16, fontSize: 16, lineHeight: "26px" }}>
          <span style={{ color: C.dim, width: 180, flex: "none" }}>{k}</span>
          <span style={{ color: C.text }}>{v}</span>
        </div>
      ))}

      <div style={{ color: C.ok, fontWeight: 700, fontSize: 15, margin: "18px 0 6px" }}>{t("help.attach")}</div>
      {msg && <div style={{ color: good ? C.ok : C.white, fontWeight: 700, fontSize: 15, margin: "4px 0 6px", wordBreak: "break-all" }}>{msg}</div>}
      <Focusable style={{ display: "flex", gap: 12, margin: "4px 0 4px" }}>
        <DialogButton style={{ flex: 1 }} onClick={save}>{t("help.save_log")}</DialogButton>
      </Focusable>
      <Note>{t("help.log_hint")}</Note>
      <Focusable style={{ display: "flex", gap: 12, margin: "8px 0 8px" }}>
        <DialogButton style={{ flex: 1 }} disabled={!info} onClick={() => { if (info) Navigation.NavigateToExternalWeb(info.url); }}>
          {t("help.open_browser")}
        </DialogButton>
      </Focusable>
    </Screen>
  );
}
