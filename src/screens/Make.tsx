// «Сделать картридж» (эскиз Make): выбранная своя карта → игры текущего аккаунта с ROM на карте → запись манифеста.
// 0.3.20 (решение пользователя): кнопка записи закреплена внизу над подсказками Steam (тот же приём, что в окне
// «Найден картридж» — Screen footer); для внешнего накопителя подписи «drive», а не «card» (MAKE_DRIVE_KEYS).
import { DialogButton, Focusable, ToggleField } from "@decky/ui";
import { useEffect, useState } from "react";
import { isErr, isWriting, makePreview, MakePreview, makeWrite, selected } from "../backend";
import { t } from "../i18n";
import { Box, C, KV, Label, Note, Primary, Screen, WriteBusy } from "../ui";
import { makeKey } from "../makekeys";
import { QUIET_FOCUS } from "../style";

export default function Make() {
  const [p, setP] = useState<MakePreview | null>(null);
  const [err, setErr] = useState("");
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [withArt, setWithArt] = useState(true);
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);       // идёт запись на карту (своя кнопка или уже идущая)

  useEffect(() => {
    makePreview(selected.uuid).then((r) => {
      if (isErr(r)) { setErr(r.error); return; }
      setP(r);
      setPicked(new Set(r.games.map((g) => g.rel)));
    });
    isWriting().then((w) => { if (w) setBusy(true); });
  }, []);

  const toggle = (rel: string, on: boolean) => {
    const s = new Set(picked);
    if (on) s.add(rel); else s.delete(rel);
    setPicked(s);
  };

  const write = async () => {
    if (busy) return;
    setBusy(true);
    setDone("");
    try {
      const r = await makeWrite(selected.uuid, [...picked], withArt);
      setDone(isErr(r) ? t("error.generic", { code: r.error }) : t("make.done", { games: r.games, art: r.art }));
    } finally {
      setBusy(false);
    }
  };

  const artPct = p && p.games.length ? Math.round((p.with_art / p.games.length) * 100) : 0;
  const k = (key: string) => makeKey(key, p?.external);
  const footer = (
    <Primary>
      <DialogButton disabled={!p || picked.size === 0 || busy} onClick={write}>{t(k("make.write"))}</DialogButton>
    </Primary>
  );
  return (
    <Screen kicker={t(k("make.step1"))} title={t("make.title")} footer={footer}
            note={done || undefined}>                 {/* итог записи — над кнопкой, виден без прокрутки */}
      {busy && <WriteBusy drive={p?.external} />}
      {err && <Note>{t("error.generic", { code: err })}</Note>}
      {p && (
        <>
          <div style={{ background: C.panel, border: `3px solid ${C.accent}`, padding: "10px 12px", fontWeight: 700 }}>{p.label}</div>
          <Label>{t(k("make.step2"))}</Label>
          <Box>
            <KV k={t("make.found")} v={p.games.length} big />
            <KV k={t("make.with_art")} v={p.with_art} big />
            <KV k={t("make.systems")} v={p.systems.join(" · ").toUpperCase() || "—"} />
            <div style={{ height: 12, background: C.deep, border: `2px solid ${C.line}` }} aria-hidden="true">
              <div style={{ width: `${artPct}%`, height: "100%", background: C.ok }} />
            </div>
          </Box>
          {p.games.length === 0 && <Note>{t(k("make.none"))}</Note>}
          {!!p.unsupported?.length && (
            <Note>{t(k("make.unsupported"), { list: p.unsupported.map((u) => `${u.name} (${u.exe})`).join(", ") })}</Note>
          )}
          <Focusable style={{ display: "flex", flexDirection: "column", marginTop: 8 }}>
            <ToggleField label={t("make.with_art")} checked={withArt} onChange={setWithArt} />
          </Focusable>
          <Label>{t("make.games")}</Label>
          <Focusable style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {p.games.map((g) => (
              <ToggleField key={g.rel} label={g.name} description={g.system.toUpperCase()}
                           checked={picked.has(g.rel)} onChange={(v: boolean) => toggle(g.rel, v)} />
            ))}
            {/* 0.3.22: крестовиной вниз Steam перескакивал с последней игры на кнопку мимо этой строки — теперь она
                тихая точка фокуса в том же столбце (без рамки, A ничего не делает): «вниз» докручивает до конца */}
            <Focusable {...QUIET_FOCUS}><Note>{t(k("make.note"))}</Note></Focusable>
          </Focusable>
        </>
      )}
    </Screen>
  );
}
