// 0.3.14: страница «Ключ SteamGridDB» /cartridge/key (эскиз docs/SKETCH_KEY_SCREEN.md, одобрен 02.12.2026).
// Три способа на одной странице: ① поле (касанием — здесь касания не теряются, в панели теряются), ② QR с телефона
// (блок из одобренного эскиза SKETCH_KEY_PHONE.md; сервер — ТОЛЬКО по «Показать QR», закрывается по «Скрыть QR» /
// уходу со страницы), ③ из файла. Ключ целиком в интерфейс не возвращается — только маска ••••abcd.
import { DialogButton, Focusable, Navigation, TextField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { getSettings, isErr, KeyResult, keyPhoneStart, keyPhoneStatus, keyPhoneStop, PhoneStatus, sgdbKeyClear,
         sgdbKeyFromFile, sgdbKeySet } from "../backend";
import { currentLang, t } from "../i18n";
import { fmtLeft, phoneEnded, phoneMessage, phoneTexts, qrPath } from "../keyphone";
import { KEY_LEN, keyInput, keyMask, keyMemGet, keyMemSet, keyMessage, keyPanelLine, keyReady } from "../panel";
import { C, Label, Note, Screen } from "../ui";

type Res = KeyResult | { error: string };

export default function Key() {
  const typed = useRef("");                     // набранное — только здесь, в состоянии не храним
  const busy = useRef(false);
  const alive = useRef(true);
  const qrLive = useRef(false);                 // сервер для телефона запущен этой страницей
  const [ver, setVer] = useState(0);            // новое значение → поле создаётся заново, пустым
  const [len, setLen] = useState(0);            // только ДЛИНА набранного — для «набрано N из 32»
  const [tail, setTail] = useState("");
  const [mem, setMem] = useState(keyMemGet());
  const [msg, setMsg] = useState("");
  const [good, setGood] = useState(false);
  const [reminder, setReminder] = useState("");
  const [qrOn, setQrOn] = useState(false);
  const [qrRun, setQrRun] = useState(0);
  const [qr, setQr] = useState<string[]>([]);
  const [addr, setAddr] = useState("");
  const [ph, setPh] = useState<PhoneStatus>({ state: "off", left: 0 });

  const remember = (tl: string, check: string) => { keyMemSet(tl, check); setMem(keyMemGet()); setTail(tl); };

  useEffect(() => {
    alive.current = true;
    getSettings().then((s) => { if (alive.current) setTail(s?.sgdb_key_tail ?? ""); }).catch(() => undefined);
    return () => { alive.current = false; if (qrLive.current) { qrLive.current = false; keyPhoneStop(); } };
  }, []);

  // Опрос сервера для телефона раз в 1 с — только пока QR показан и сервер не закрылся.
  useEffect(() => {
    if (!qrOn) return;
    let timer: ReturnType<typeof setInterval> | null = setInterval(async () => {
      const r = await keyPhoneStatus();
      if (!alive.current || isErr(r)) return;
      setPh((old) => (old.state === "starting" ? old : r));
      if (r.state === "done" && r.tail) remember(r.tail, r.check ?? "");
      if (phoneEnded(r.state) && timer) { clearInterval(timer); timer = null; qrLive.current = false; }
    }, 1000);
    return () => { if (timer) clearInterval(timer); };
  }, [qrOn, qrRun]);

  const show = (r: Res) => {
    if (!isErr(r)) remember(r.tail, r.check);
    setGood(!isErr(r) && r.check === "ok");
    setMsg(t(keyMessage(r), { mask: isErr(r) ? "" : keyMask(r.tail), code: isErr(r) ? r.error : "" }));
  };
  const run = async (fn: () => Promise<Res>) => {
    if (busy.current) return;
    busy.current = true;
    try {
      const r = await fn();
      if (alive.current) show(r);
      return r;
    } finally {
      busy.current = false;
    }
  };
  const save = async () => {
    const v = keyInput(typed.current);
    if (!v) return;
    if (!keyReady(v)) {                          // обрывок не сохраняем и поле НЕ очищаем — можно дописать
      setGood(false);
      setMsg(t("sgdb.err_len", { n: v.length, all: KEY_LEN }));
      return;
    }
    const r = await run(() => sgdbKeySet(v));
    if (r && !isErr(r) && alive.current) {
      typed.current = "";
      setLen(0);
      setVer((x) => x + 1);                      // только после успешного сохранения: поле пустое, вверху маска
    }
  };
  const fromFile = async () => {
    const r = await run(sgdbKeyFromFile);
    setReminder(r && !isErr(r) && r.file ? r.file : "");
  };
  const clear = async () => { setReminder(""); await run(sgdbKeyClear); };

  const startQr = async () => {
    setQrOn(true); setQrRun((x) => x + 1);
    setQr([]); setAddr(""); setPh({ state: "starting", left: 0 });
    qrLive.current = true;
    const r = await keyPhoneStart(phoneTexts(t, currentLang()));
    if (!alive.current) { keyPhoneStop(); return; }
    if (isErr(r)) { qrLive.current = false; setPh({ state: "closed", left: 0, error: r.error }); return; }
    setQr(r.qr ?? []); setAddr(r.short ?? "");
    setPh({ state: r.state, left: r.expires ?? 0 });
  };
  const hideQr = () => {
    setQrOn(false);
    if (qrLive.current) { qrLive.current = false; keyPhoneStop(); }
  };

  const line = keyPanelLine(tail, mem);
  const waiting = qrOn && ph.state === "waiting";
  const n = qr.length + 8;
  const side = qrOn && (waiting || ph.state === "checking") ? (
    <div style={{ background: "#ffffff", padding: 8, lineHeight: 0 }}>
      {qr.length ? (
        <svg width={236} height={236} viewBox={`0 0 ${n} ${n}`} shapeRendering="crispEdges" role="img" aria-label="QR">
          <rect width={n} height={n} fill="#ffffff" />
          <path d={qrPath(qr)} fill="#000000" />
        </svg>
      ) : <div style={{ width: 236, height: 236 }} />}
    </div>
  ) : undefined;

  return (
    <Screen kicker={t("key.title")} title={t(line.key, line.vars)} side={side}
            onStep={() => { if (!qrOn) return false; hideQr(); return true; }}>       {/* «Назад» — убрать QR */}
      {msg && <div style={{ color: good ? C.ok : C.white, fontWeight: 700, fontSize: 16, margin: "4px 0 8px" }}>{msg}</div>}
      {reminder && <Note>{t("sgdb.file_reminder", { file: reminder })}</Note>}

      <Label>{t("key.manual")}</Label>
      <TextField key={ver} label={t("settings.sgdb_key")} bIsPassword placeholder={keyMask(tail)}
                 description={t("key.typed", { n: len, all: KEY_LEN })}
                 onChange={(e: any) => { typed.current = e?.target?.value ?? ""; setLen(keyInput(typed.current).length); }}
                 onKeyDown={(e: any) => { if (e?.key === "Enter") save(); }} />
      <Focusable style={{ display: "flex", gap: 12, margin: "8px 0 16px" }}>
        <DialogButton style={{ flex: 1 }} onClick={save}>{t("settings.sgdb_key_save")}</DialogButton>
      </Focusable>

      <Label>{t("key.phone")}</Label>
      {qrOn && (
        <>
          {waiting && (
            <>
              <Note>{t("kp.step1")}</Note>
              <Note>{t("kp.step2")}</Note>
              <Note>{t("kp.step3")}</Note>
              <Note>{t("kp.same_wifi")}</Note>
              <div style={{ color: C.white, fontFamily: "monospace", fontSize: 18, margin: "8px 0" }}>{t("kp.manual", { addr })}</div>
              <Note>{t("kp.left", { time: fmtLeft(ph.left) })}</Note>
            </>
          )}
          <div style={{ color: ph.state === "done" && ph.check === "ok" ? C.ok : C.white, fontWeight: 700, fontSize: 16, margin: "6px 0" }}>
            {ph.state === "starting" ? t("kp.starting") : t(phoneMessage(ph), { mask: keyMask(ph.tail) })}
          </div>
        </>
      )}
      <Focusable style={{ display: "flex", gap: 12, margin: "8px 0 16px" }}>
        {!qrOn && <DialogButton style={{ flex: 1 }} onClick={startQr}>{t("key.show_qr")}</DialogButton>}
        {qrOn && phoneEnded(ph.state) && ph.state !== "done" && <DialogButton style={{ flex: 1 }} onClick={startQr}>{t("kp.again")}</DialogButton>}
        {qrOn && <DialogButton style={{ flex: 1 }} onClick={hideQr}>{t("key.hide_qr")}</DialogButton>}
      </Focusable>

      <Label>{t("key.file")}</Label>
      <Note>{t("key.file_where")}</Note>
      <Focusable style={{ display: "flex", gap: 12, margin: "8px 0 16px" }}>
        <DialogButton style={{ flex: 1 }} onClick={fromFile}>{t("sgdb.from_file")}</DialogButton>
      </Focusable>

      <Focusable style={{ display: "flex", gap: 12, marginTop: 8 }}>
        {tail && <DialogButton style={{ flex: 1 }} onClick={clear}>{t("sgdb.clear")}</DialogButton>}
        <DialogButton style={{ flex: 1 }} onClick={() => Navigation.NavigateBack()}>{t("kp.close")}</DialogButton>
      </Focusable>
    </Screen>
  );
}
