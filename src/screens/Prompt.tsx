// «Чужая карта» (эскиз Prompt) = окно «Найдены новые игры» (0.3.0, шаг 6): игры из манифеста И найденные по папкам
// Emulation/roms; ярлыки создаёт сам Steam (AddShortcut) с НАШИМ эмулятором.
//   «Добавить»   — отмеченные. 0.3.8 (правило пользователя): снятые галочки — как «Не сейчас»: до следующей вставки
//                  (НЕ навсегда). «Запомнить» (только если отмечено всё) → дальше добавлять с карты без вопроса.
//   «Не сейчас» / «Назад» — только до следующей вставки (snooze по номеру вставки). Навсегда ничего не запоминается.
//   «Удалено вручную» — не отмечается само, вернуть можно галочкой (как раньше).
// 0.3.18 (эскиз): подписи по правде — «с другого Дека» только при манифесте другого Дека, иначе «Ваша SD-карта» /
// «Ваш USB-накопитель»; «с карты» / «с накопителя»; про обложки — с карты, если они там есть (и включено), иначе
// SteamGridDB (если включено), иначе ни слова. Фокус по умолчанию — «Все / ничего»; кнопки закреплены внизу.
import { DialogButton, Focusable, Navigation, ToggleField } from "@decky/ui";
import { noteArt } from "../artsrc";
import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useRef, useState } from "react";
import { cardArt, claimAdd, forgotDone, markCreated, sgdbArt, ForeignGame, forgetRemoved, getSettings, isErr, newGames, registerShortcut, releaseClaim, remember, selected, snooze } from "../backend";
import { promptKeys, PromptKeys } from "../drive";
import { t } from "../i18n";
import { applyArtwork, ArtDeps, ensureShortcut, LibraryDeps } from "../library";
import { addShortcut, ART_TYPE, currentAccount, removeShortcut, setArtwork } from "../steam";

// 0.3.0: без дублей (существующий ярлык/SRM), AppID сразу в базу, удалённые вручную — только по явной галочке.
const deps: LibraryDeps = { addShortcut, register: registerShortcut, forgetRemoved, account: currentAccount,
                            claim: claimAdd, release: releaseClaim, removeShortcut,
                            created: (id: number) => markCreated(id, currentAccount()) };
const artDeps: ArtDeps = { kinds: ART_TYPE, cardArt, sgdbArt, setArtwork, onApplied: (m) => noteArt(m) };
import { BigCart, BigUsb, C, Label, Note, Screen } from "../ui";
import { answer } from "../answer";
// 0.3.18: фокус по умолчанию — «Все / ничего» (случайное A только переключит галочку). Свойство узла навигации Steam.
const AUTO_FOCUS = { autoFocus: true } as any;

export default function Prompt() {
  const [games, setGames] = useState<ForeignGame[]>([]);
  const [label, setLabel] = useState("");
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [keep, setKeep] = useState(false);
  const [keys, setKeys] = useState<PromptKeys>(promptKeys({}, { art_card: false, sgdb: false, sgdb_has_key: false }));
  const [msg, setMsg] = useState("");
  // 0.3.2: пока идёт добавление — кнопки и галочки неактивны, видно «Добавляю i/N»; после — список заново
  // из бэкенда (уже добавленные из него уходят). Повторное нажатие дубль не создаст и без этого (claim в бэкенде).
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<{ i: number; n: number } | null>(null);
  const busyRef = useRef(false);
  // 0.3.26 (владелец 13.12.2026): после выбора пользователя — только итог и одна кнопка «Готово» (фокус на ней);
  // список и «Добавить» / «Не сейчас» уходят. «Готово» и B закрывают окно. Список больше не перечитывается.
  const [done, setDone] = useState(false);
  const doneRef = useRef(false);

  // 0.3.19: initial — всё отмечено; none — после «Добавить» ничего не отмечено; keep — список обновился сам
  // (сверка бэкенда: игра добавлена / накопитель вынут) — отметки остаются только у тех, что ещё в списке.
  const load = async (how: "initial" | "none" | "keep") => {
    const r = await newGames(selected.uuid);
    if (isErr(r)) { setMsg(t("error.generic", { code: r.error })); return; }
    setGames(r.games);
    setLabel(r.label);
    setKeys(promptKeys(r, await getSettings()));
    const roms = new Set(r.games.map((g) => g.rom));
    if (how === "initial") setPicked(new Set(r.games.filter((g) => !g.needs_emulator && !g.removed).map((g) => g.rom)));
    else if (how === "none") setPicked(new Set());
    else setPicked((prev) => new Set([...prev].filter((x) => roms.has(x))));
  };
  useEffect(() => {
    load("initial");
    // 0.3.19: окно показывает правду — после каждой сверки бэкенда список перечитывается (не во время добавления)
    const l = addEventListener<[unknown]>("cartridge_state", () => { if (!busyRef.current && !doneRef.current) load("keep"); });
    return () => { removeEventListener("cartridge_state", l); };
  }, []);

  const toggle = (rom: string, on: boolean) => {
    const s = new Set(picked);
    if (on) s.add(rom); else s.delete(rom);
    setPicked(s);
  };
  // 0.4.0 (владелец 13.12.2026, замечание тестера): «Все» = все показанные игры, включая «удалена вами» (кроме
  // ждущих эмулятор). При открытии удалённые по-прежнему без галочки — вернуть их можно только явным выбором.
  const usable = games.filter((g) => !g.needs_emulator);
  const allOn = usable.length > 0 && usable.every((g) => picked.has(g.rom));

  const add = async () => {
    if (busy) return;
    answer();
    // 0.3.20 (решение пользователя): «Наблюдение» — «Добавить» ничего не меняет в Steam, как и всё в этом режиме
    if ((await getSettings()).observe) { setMsg(t("prompt.observe_nothing")); finish(); return; }
    setBusy(true);
    busyRef.current = true;
    setMsg("");
    const todo = games.filter((g) => picked.has(g.rom));
    const keepAll = keep && allOn;               // «Запомнить» — только когда отмечено всё
    let n = 0, linked = 0, skipped = 0;
    try {
      // 0.3.8: сначала «не сейчас» на эту вставку — неотмеченные и несозданные не вызовут окно снова, пока карта
      // вставлена (кнопка в панели остаётся); при следующей вставке спросим про них снова.
      // 0.3.19: снятые галочки — «не сейчас» до следующей вставки, и для семейного режима тоже (бэкенд их держит)
      if (!keepAll) await snooze(selected.uuid, games.filter((g) => !picked.has(g.rom)).map((g) => g.rom));
      const st = await getSettings();
      for (let i = 0; i < todo.length; i++) {
        const g = todo[i];
        setProgress({ i: i + 1, n: todo.length });
        const r = await ensureShortcut(selected.uuid, g, deps, true);   // галочка в этом списке = явный выбор
        if (r.result === "linked" || r.result === "busy") { linked++; continue; }
        const appid = r.appid;
        if (r.result !== "created" || appid === null) { skipped++; continue; }
        n++;
        await applyArtwork(selected.uuid, appid, g, st, artDeps);          // карта → SteamGridDB (шаг 8)
      }
      if (keepAll) await remember(selected.uuid, "yes");
      // 0.4.0 (решение владельца 14.12.2026, CORE_LOGIC §7): забытый накопитель — пометку снимает только окно, когда
      // всё добавлено; снятые галочки семейный режим потом сам не добавит. Ничего не добавили — пометка остаётся.
      if (n + linked > 0) await forgotDone(selected.uuid, games.filter((g) => !picked.has(g.rom)).map((g) => g.rom));
      setMsg(t("prompt.added_full", { n, linked, skipped }));
      finish();
    } finally {
      setProgress(null);
      busyRef.current = false;
      setBusy(false);
    }
  };

  const finish = () => { doneRef.current = true; setDone(true); };
  const close = () => { answer(); Navigation.NavigateBack(); };

  const later = async () => {
    answer();
    await snooze(selected.uuid);                  // 0.3.8: только до следующей вставки, без «больше не спрашивать»
    Navigation.NavigateBack();
  };

  const side = (
    <>
      {keys.usb ? <BigUsb /> : <BigCart />}
      <div style={{ textAlign: "center", display: "flex", flexDirection: "column", gap: 8 }}>
        <span style={{ fontWeight: 700, fontSize: 16, color: C.white, wordBreak: "break-word" }}>{label}</span>
        <span style={{ fontSize: 14, color: C.dim }}>
          {t(keys.sub, { n: games.length })}
        </span>
      </div>
    </>
  );
  const footer = (
    <Focusable style={{ display: "flex", gap: 14 }}>
      <div className="cart-primary" style={{ flex: 1 }}>
        <DialogButton disabled={picked.size === 0 || busy} onClick={add}>
          {progress ? t("prompt.adding", { i: progress.i, n: progress.n }) : t("prompt.add")}
        </DialogButton>
      </div>
      <div style={{ flex: 1 }}>
        <DialogButton disabled={busy} onClick={later}>{t("prompt.later")}</DialogButton>
      </div>
    </Focusable>
  );
  const explain = t(keys.explain) + (keys.art ? " " + t(keys.art) : "");
  if (done) return (
    <Screen kicker={t("prompt.title")} title={msg} side={side} onClose={answer} auto
            footer={<Focusable style={{ display: "flex" }}>
                      <div className="cart-primary" style={{ flex: 1 }}>
                        <DialogButton {...AUTO_FOCUS} onClick={close}>{t("prompt.done")}</DialogButton>
                      </div>
                    </Focusable>}>
      <span />
    </Screen>
  );
  return (
    <Screen kicker={t("prompt.title")} title={t(keys.question)} side={side}
            footer={footer} onClose={answer} auto note={msg || undefined}>
      <Note>{explain}</Note>
      <Label>{t("prompt.pick")}</Label>
      <Focusable style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        <Focusable {...AUTO_FOCUS}>
          <ToggleField label={t("prompt.all")} checked={allOn} disabled={busy}
                       onChange={(v: boolean) => setPicked(new Set(v ? usable.map((g) => g.rom) : []))} />
        </Focusable>
        {games.map((g) => (
          <ToggleField key={g.rom} label={g.name} disabled={g.needs_emulator || busy}
                       description={g.needs_emulator ? `${g.system.toUpperCase()} · ${t("prompt.needs_emu")}`
                         : g.removed ? `${g.system.toUpperCase()} · ${t("prompt.removed")}`
                         : g.existing_appid ? `${g.system.toUpperCase()} · ${t("prompt.in_library")}` : g.system.toUpperCase()}
                       checked={picked.has(g.rom)} onChange={(v: boolean) => toggle(g.rom, v)} />
        ))}
        <ToggleField label={t(keys.remember)} checked={keep && allOn} disabled={busy || !allOn} onChange={setKeep} />
      </Focusable>
    </Screen>
  );
}
