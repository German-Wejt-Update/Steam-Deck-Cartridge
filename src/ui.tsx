// Ретро-стиль по эскизам scm/docs/design/*.html.
// Компоненты Decky (ToggleField, ButtonItem, DropdownItem, DialogButton…) остаются — на них держится навигация
// с геймпада. Перекрашиваем их CSS ТОЛЬКО внутри корня .cartridge-root: каждое правило начинается с него,
// глобальные стили Steam не меняются. @font-face — свои имена семейств (Cartridge*), со Steam не пересекаются.
import { DialogButton, Focusable, gamepadDialogClasses as gd, Navigation, quickAccessControlsClasses as qa } from "@decky/ui";
import { createContext, ReactNode, RefObject, useContext, useEffect, useRef, useState } from "react";
import { mounted, unmounted } from "./answer";
import { sideMenuOpen } from "./steam";
import { FONT_FACES } from "./fonts.gen";
import { C, css, MONO, PIXEL, QUIET_FOCUS, ROOT } from "./style";
import { holdTop, scrollerOf } from "./panel";
import { t } from "./i18n";
import { sizePart } from "./units";

export { C };

// <style> внутри корня: работает в любом окне Steam, где отрисован корень, и исчезает вместе с ним.
// 0.2.5: своей прокрутки нет (scroll.ts 0.2.4 убран) — прокручивает только Steam (см. ScrollGroup и
// scroll-margin в style.ts).
export function Root(props: { children: ReactNode; screen?: boolean; fixed?: boolean; embedded?: boolean }) {
  // 0.3.18: fixed — экран с кнопками внизу (окно не прокручивается целиком; прокручивается список над кнопками,
  // снизу место под строку подсказок Steam). Без fixed — как раньше.
  // 0.4.0: внутри родной строки вкладок Steam контейнер без своей высоты — «100%» схлопывал рамку. Высота меряется:
  // от верха рамки до низа окна Steam (и при смене размера окна).
  const embRef = useRef<HTMLDivElement>(null);
  const [embH, setEmbH] = useState<number | string>("calc(100vh - 120px)");
  useEffect(() => {
    if (!props.embedded) return;
    const el = embRef.current; const win = el?.ownerDocument?.defaultView;
    if (!el || !win) return;
    // 0.4.0 (живая проверка 14.12): низ — не окно, а область прокрутки вкладок Steam (_TabContentsScroll, она на 40 px
    // короче окна: снизу подсказки). Рамка выше неё — Steam прокручивал её при переходе фокуса («окно двигается»).
    const fit = () => {
      let a: HTMLElement | null = el.parentElement;
      while (a && !/auto|scroll/.test(win.getComputedStyle(a).overflowY)) a = a.parentElement;
      const bottom = a ? a.getBoundingClientRect().top + a.clientHeight - (parseFloat(win.getComputedStyle(a).paddingBottom) || 0)
                       : win.innerHeight;
      setEmbH(Math.max(200, Math.floor(bottom - el.getBoundingClientRect().top) - 2));   // −2: дробные пиксели Steam
    };
    fit();
    win.addEventListener("resize", fit);
    return () => win.removeEventListener("resize", fit);
  }, [props.embedded]);
  const screen = props.fixed
    ? { marginTop: props.embedded ? 0 : 40, height: props.embedded ? embH : "calc(100% - 40px)", overflow: "hidden" as const,
        // 0.4.0 (владелец): во вкладках — на весь экран, место только под строку вкладок сверху и подсказки снизу
        padding: props.embedded ? "4px 12px 8px" : "16px 24px 64px",   // во вкладках подсказки Steam уже вне области
        boxSizing: "border-box" as const, display: "flex", flexDirection: "column" as const }
    : props.screen
    ? { marginTop: 40, height: "calc(100% - 40px)", overflowY: "auto" as const, padding: "16px 24px" }
    : {};
  return (
    <div className={ROOT} style={screen} ref={props.embedded ? embRef : undefined}>
      <style>{FONT_FACES + "\n" + css(gd as any, qa as any)}</style>
      {props.children}
    </div>
  );
}

// 0.2.5: невидимая группа родной навигации Steam. При фокусе на любом элементе внутри Steam сначала доводит
// в видимость всю группу, потом сам элемент (scrollIntoViewWhenChildFocused — свойство узла навигации Steam,
// в типах @decky/ui его нет). Не остановка (нет onActivate), без рамки и без класса/стиля — вид не меняется.
// Если группа выше экрана, Steam её не двигает — тогда всё как без группы.
const SCROLL_GROUP = { "flow-children": "column", noFocusRing: true, scrollIntoViewWhenChildFocused: true } as any;
export function ScrollGroup(props: { children: ReactNode }) {
  return <Focusable {...SCROLL_GROUP}>{props.children}</Focusable>;
}

export function CartIcon(props: { size?: number; color?: string }) {
  const c = props.color ?? C.accent;
  return (
    <svg width={props.size ?? 24} height={props.size ?? 24} viewBox="0 0 14 14" aria-hidden="true"
         style={{ imageRendering: "pixelated", flex: "none" }}>
      <path d="M2 1h8l2 2v10H2z" fill="none" stroke={c} strokeWidth="1.5" />
      <rect x="4" y="3" width="6" height="4" fill={c} />
      {[3, 5, 7, 9].map((x) => <rect key={x} x={x} y="10" width="1" height="2" fill={c} />)}
    </svg>
  );
}

// Заголовок Decky (titleView) вместо стандартного «Cartridge»: иконка + CARTRIDGE пиксельным шрифтом + версия.
// Он вне корня панели → шрифт задан прямо в style (@font-face CartridgePixel подключает <style> корня; пока его
// нет — запасной моноширинный). Шапки внутри панели больше нет.
export function TitleView(props: { className?: string; version: string }) {
  return (
    <div className={props.className} style={{ display: "flex", alignItems: "center", gap: 10, flex: 1, minWidth: 0 }}>
      <CartIcon size={20} />
      <span style={{ fontFamily: PIXEL, fontSize: 13, letterSpacing: 1, color: C.accent, whiteSpace: "nowrap" }}>CARTRIDGE</span>
      <span style={{ marginLeft: "auto", fontFamily: MONO, fontWeight: 700, fontSize: 12, color: C.dim }}>v{props.version}</span>
    </div>
  );
}

// 0.3.17: строка аккаунта — «тихая» точка фокуса (QUIET_FOCUS): фокус есть, рамки нет, A ничего не делает.
// 0.3.24 (вариант 1, решение пользователя 08.12.2026): вход в плагин из пролистанного списка Decky — фокуса в панели
// нет, прокрутка осталась от списка. autoFocus — фокус при входе встаёт на эту строку (свойство узла навигации Steam,
// как «Все / ничего» в Prompt); фокус на ней (вход, крестовина вверх) → после анимации Steam панель в самый верх
// (panel.ts). Только эта точка.
const STATUS_AUTO = { autoFocus: true } as any;
const statusToTop = (e: any) => {
  const el = (e?.currentTarget ?? e?.target) as HTMLElement | null;
  const doc = el?.ownerDocument, win = doc?.defaultView;
  if (!el || !doc || !win) return;
  const sc = scrollerOf(el as any, (n: any) => win.getComputedStyle(n).overflowY) as unknown as HTMLElement | null;
  holdTop(sc as any, () => doc.activeElement === el || el.contains(doc.activeElement),
          { set: (f, ms) => win.setTimeout(f, ms), clear: (id) => win.clearTimeout(id as number), now: () => win.performance.now() },
          (f) => { sc?.addEventListener("scroll", f); return () => sc?.removeEventListener("scroll", f); });
};
export function Status(props: { ok: boolean; children: ReactNode }) {
  const col = props.ok ? C.ok : C.accent;
  return (
    <Focusable {...(QUIET_FOCUS as any)} {...STATUS_AUTO} onGamepadFocus={statusToTop} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, color: C.dim, margin: "4px 0 10px" }}>
      <span aria-hidden="true" style={{ width: 10, height: 10, flex: "none", background: col, boxShadow: `0 0 6px ${col}` }} />
      <span>{props.children}</span>
    </Focusable>
  );
}

// Полоска заполненности из 8 делений (как в эскизе).
export function Fill(props: { used: number; total: number }) {
  const n = props.total > 0 ? Math.max(0, Math.min(8, Math.round((props.used / props.total) * 8))) : 0;
  return (
    <div style={{ display: "flex", gap: 5, height: 18, margin: "8px 0" }} aria-hidden="true">
      {Array.from({ length: 8 }, (_, i) => (
        <span key={i} style={{ width: 10, height: 18, background: i < n ? C.ok : C.line }} />
      ))}
    </div>
  );
}

export function size(bytes: number): string {
  const gb = bytes / 1e9;
  if (gb >= 1000) return t("unit.tb", { n: (gb / 1000).toFixed(1) });
  return t("unit.gb", { n: gb >= 100 ? Math.round(gb) : gb.toFixed(1) });
}

// 0.3.25 (владелец 12.12.2026): «Менеджер игр» — КБ / МБ / ГБ / ТБ (units.ts); от 1 ГБ — как size()
export function sizeFine(bytes: number): string {
  const p = sizePart(bytes);
  return t(p.key, { n: p.n });
}

// Карточка вставленной карты в форме картриджа: вырез сверху, метка СВОЯ/ЧУЖАЯ, заполненность.
export function CartCard(props: { label: string; foreign: boolean; used: number; total: number; usb?: boolean; tag?: string;
                                  children?: ReactNode }) {
  return (
    <div className={`cart-card${props.foreign ? " foreign" : ""}`}>
      <div className="cart-notch" />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
        <span style={{ fontWeight: 700, fontSize: 15, color: C.white, overflow: "hidden", textOverflow: "ellipsis" }}>
          {props.label}
          {props.usb && <span className="cart-tag cart-usb">{t("slot.tag_usb")}</span>}
        </span>
        <span className="cart-tag">{props.tag ?? (props.foreign ? t("slot.tag_foreign") : t("slot.own"))}</span>
      </div>
      {props.total > 0 && (
        <>
          <Fill used={props.used} total={props.total} />
          <div style={{ fontSize: 12, color: C.dim }}>
            {t("slot.usage", { used: size(props.used), total: size(props.total) })}
          </div>
        </>
      )}
      {props.children}
    </div>
  );
}

export interface LogItem { id: number; t: number; code: string; n: number | null }

const hhmm = (sec: number) => {
  const d = new Date(sec * 1000);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};

// Журнал событий внизу в виде консоли: последние строки. Курсора нет (0.2.2): он выглядел как поле ввода.
// 0.3.17: «тихая» точка фокуса (QUIET_FOCUS): крестовиной панель доезжает до низа; рамки нет, A ничего не делает.
export function Console(props: { items: LogItem[]; tail?: string }) {
  const last = props.items.slice(-6);
  return (
    <Focusable {...(QUIET_FOCUS as any)} className="cart-console" aria-label={t("log.title")}>
      {last.length === 0 && <div>&gt; {t("log.empty")}</div>}
      {last.map((e) => (
        <div key={e.id}>&gt; {hhmm(e.t)} {t(`log.${e.code}`, e.n === null ? {} : { n: e.n })}</div>
      ))}
      {props.tail && <div>&gt; {props.tail}</div>}
    </Focusable>
  );
}

// Экран-маршрут (Make / Prompt / Migrate): тот же корень; окно с янтарной рамкой и тенью «8px 8px 0», как в эскизах.
// kicker — маленькая янтарная строка над заголовком; side — левая колонка (картридж на «Чужой карте»).
// 0.3.20: onClose — пользователь закрыл окно сам: ◀ или B (событие Steam «vgp_oncancel» всплывает от элемента
// в фокусе через корень окна; мы только слушаем — назад Steam уходит как раньше). Для окон, открытых САМИ (answer.ts).
// 0.3.21: auto — окно открыто планом само (answer.ts): его рамка — «правда ли окно на экране»; note — строка
// итога («Добавлено…», «Наблюдение…») над закреплёнными кнопками: видна без прокрутки.
// 0.3.24: onStep — на странице открыт внутренний шаг (подтверждение, QR…): «Назад» закрывает его и возвращает true.
type ScreenProps = { title: string; kicker?: string; side?: ReactNode; children: ReactNode; footer?: ReactNode;
                     onClose?: () => void; auto?: boolean; note?: ReactNode; onStep?: () => boolean;
                     rowNav?: boolean; bare?: boolean };
// 0.4.0 bare — без нижней полосы (подвала) рамки: экран сам раскладывает своё место (карточка «Обложек»).
// 0.3.24 rowNav (решение владельца 09.12.2026, только «Менеджер игр»): проба — Steam видит страницу одним столбиком,
// «влево» / «вправо» между колонкой и списком ему некуда. С rowNav рамка страницы — ряд Steam (flow-children
// "row"): колонка | правая часть (столбик: список и кнопки). Влево / вправо Steam делает сам, без обработчиков.
// Без rowNav — как было (обычные div), другие страницы не меняются.
const ROW_NAV = { "flow-children": "row" } as any;
const COL_NAV = { "flow-children": "column" } as any;
// 0.3.24 (решение пользователя 08.12.2026): «Назад» (B и ◀) — ровно на один шаг, туда, откуда пришёл.
//   внутренний шаг страницы открыт (onStep) → закрыть его, со страницы не уходить;
//   страница открыта из панели → назад и снова панель Cartridge (вкладка Decky меню быстрого доступа);
//   страница открыта планом сама (не из панели) → только назад, как раньше.
// Причина старого поведения: go() перед открытием страницы закрывает боковое меню, а «Назад» лишь возвращает
// предыдущий маршрут игрового режима — меню быстрого доступа оставалось закрытым. Фокус в панели — как раньше.
const DECKY_TAB = 999;                              // QuickAccessTab.Decky (@decky/ui)
export const origin = { panel: false };             // go(): страница открыта кнопкой панели
// 0.4.0: уйти со страницы на панель, как B: сначала «назад» Steam, потом панель (сразу открытая — терялась)
export const leaveToPanel = () => { Navigation.NavigateBack(); window.setTimeout(() => toPanel(), 0); };
export const toPanel = () => { try { Navigation.OpenQuickAccessMenu(DECKY_TAB as any); } catch { /* нет API */ } };
function useCancel(onClose?: () => void, onStep?: () => boolean, fromPanel = false, inTabs = false) {
  const ref = useRef<HTMLDivElement>(null);
  const step = useRef(onStep);
  step.current = onStep;
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const f = (e: Event) => {
      if (step.current?.()) { e.stopPropagation(); e.preventDefault(); return; }   // шаг внутри страницы
      if (inTabs) return;                             // 0.4.0: во вкладках «назад» — одно место, экран вкладок (ManagerTabs)
      (e as any).cartBack = true;                     // 0.4.0: «назад» уже обработан страницей (ManagerTabs не повторяет)
      onClose?.();
      if (fromPanel) window.setTimeout(toPanel, 0);   // назад уходит сам Steam, затем — панель
    };
    el.addEventListener("vgp_oncancel", f);
    return () => el.removeEventListener("vgp_oncancel", f);
  }, [onClose, fromPanel, inTabs]);
  return ref;
}
const back = (onClose?: () => void, onStep?: () => boolean, fromPanel = false) => () => {
  if (onStep?.()) return;
  onClose?.(); Navigation.NavigateBack();
  if (fromPanel) toPanel();
};

// 0.3.20: окно, открытое планом само, — на экране / ушло с экрана (answer.ts: без ответа откроется снова).
// 0.3.21: + элемент окна — по нему answer.showing() проверяет, что окно правда на экране.
function useAutoWindow(on: boolean | undefined, box: RefObject<HTMLDivElement>) {
  useEffect(() => {
    if (!on) return;
    mounted(box.current);
    return () => unmounted(sideMenuOpen());                       // меню открыто → ушёл сам
  }, []);
}

// 0.3.21 (предложение пользователя): невидимые «тихие» точки фокуса в начале и в конце прокручиваемой части, как
// в панели (QUIET_FOCUS): крестовина доезжает до самого верха и низа — до подписей и строк, где кнопок нет.
const EDGE = { ...QUIET_FOCUS, style: { height: 2, flex: "none" } } as any;

export function Screen(props: ScreenProps) {
  const [fromPanel] = useState(() => origin.panel);   // запомнить при открытии: следующая страница его сменит
  const ref = useCancel(props.onClose, props.onStep, fromPanel, useContext(TabsCtx));
  const box = useRef<HTMLDivElement>(null);
  useAutoWindow(props.auto, box);
  if (props.footer) return <FixedScreen {...props} cancelRef={ref} boxRef={box} fromPanel={fromPanel} />;
  return (
    <Root screen>
      <div ref={ref} style={{ display: "contents" }}>
      <Focusable style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
        <DialogButton style={{ width: 44, minWidth: 44, padding: 0 }} aria-label={t("btn.back")}
                      onClick={back(props.onClose, props.onStep, fromPanel)}>◀</DialogButton>
        <CartIcon size={24} />
        <span className="cart-pixel" style={{ fontSize: 12, color: C.accent }}>CARTRIDGE</span>
      </Focusable>
      <div ref={box} style={{ maxWidth: 1000, margin: "0 auto", background: C.bg, border: `4px solid ${C.accent}`,
                    boxShadow: "8px 8px 0 #000000", display: "flex" }}>
        {props.side && (
          <div style={{ width: 300, flex: "none", background: C.panel, borderRight: `4px solid ${C.line}`,
                        padding: "32px 24px", boxSizing: "border-box", display: "flex", flexDirection: "column",
                        alignItems: "center", gap: 20 }}>
            {props.side}
          </div>
        )}
        <div style={{ flex: 1, minWidth: 0, padding: "28px 32px", display: "flex", flexDirection: "column", gap: 6 }}>
          {props.kicker && <div style={{ color: C.accent, fontWeight: 700, fontSize: 14, letterSpacing: 1 }}>{props.kicker}</div>}
          {props.title && <div style={{ color: C.white, fontWeight: 700, fontSize: 24, lineHeight: "32px", marginBottom: 6 }}>{props.title}</div>}
          {props.children}
        </div>
      </div>
      </div>
    </Root>
  );
}

// 0.3.18 (эскиз «внешний накопитель»): тот же экран, но кнопки (footer) закреплены внизу над строкой подсказок
// Steam и видны всегда; заголовок и список прокручиваются над ними.
// 0.4.0 (решение владельца 13.12.2026): «Менеджер игр» — три вкладки на РОДНОЙ строке вкладок Steam (Tabs из @decky/ui):
// значки L1 / R1 и переключение бамперами — её, своих значков и обработчиков бамперов нет. TabsCtx — только флаг
// «экран внутри вкладки»: рамка встаёт под строку Steam (без своего отступа сверху), разметка внутри — прежняя.
export const TAB_IDS = ["games", "covers", "drives"] as const;
export type TabId = typeof TAB_IDS[number];
export const TabsCtx = createContext<boolean>(false);

function FixedScreen(props: ScreenProps & { cancelRef: RefObject<HTMLDivElement>; boxRef: RefObject<HTMLDivElement>; fromPanel: boolean }) {
  const tabs = useContext(TabsCtx);
  const Box: any = props.rowNav ? Focusable : "div";
  const Col: any = props.rowNav ? Focusable : "div";
  return (
    <Root screen fixed embedded={tabs}>
      <div ref={props.cancelRef} style={{ display: "contents" }}>
      {/* 0.4.0 (владелец 13.12.2026, вариант 1): во вкладках строки «◀ CARTRIDGE» нет — её место занимает родная строка
          вкладок Steam, рамка прежней высоты; назад — кнопкой B */}
      {!tabs && <Focusable style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14, flex: "none" }}>
        <DialogButton style={{ width: 44, minWidth: 44, padding: 0 }} aria-label={t("btn.back")}
                      onClick={back(props.onClose, props.onStep, props.fromPanel)}>◀</DialogButton>
        <CartIcon size={24} />
        <span className="cart-pixel" style={{ fontSize: 12, color: C.accent }}>CARTRIDGE</span>
      </Focusable>}
      <Box ref={props.boxRef} {...(props.rowNav ? ROW_NAV : {})} style={{ maxWidth: tabs ? "none" : 1000, width: "100%", margin: "0 auto", background: C.bg, border: `4px solid ${C.accent}`,
                    boxShadow: "8px 8px 0 #000000", display: "flex", flex: 1, minHeight: 0, boxSizing: "border-box",
                    position: "relative" }}>   {/* 0.4.0: опора для панели поверх экрана (памятка «Обложек»); вид не меняет */}
        {props.side && (
          <div style={{ width: 300, flex: "none", background: C.panel, borderRight: `4px solid ${C.line}`,
                        padding: tabs ? "18px 22px" : "32px 24px",   /* 0.4.0: во вкладках — плотнее, всё влезает */
                        boxSizing: "border-box", display: "flex", flexDirection: "column",
                        alignItems: "center", gap: 20, overflowY: "auto" }}>
            {props.side}
          </div>
        )}
        <Col {...(props.rowNav ? COL_NAV : {})} style={{ flex: 1, minWidth: 0, minHeight: 0, display: "flex", flexDirection: "column" }}>
          <div className="cart-scroll" style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: tabs ? "18px 28px 14px" : "28px 32px 12px",
                                                display: "flex", flexDirection: "column", gap: 6 }}>
            {!props.rowNav && <Focusable {...EDGE} />}
            {props.kicker && <div style={{ color: C.accent, fontWeight: 700, fontSize: 14, letterSpacing: 1 }}>{props.kicker}</div>}
            {props.title && <div style={{ color: C.white, fontWeight: 700, fontSize: 24, lineHeight: "32px", marginBottom: 6 }}>{props.title}</div>}
            {props.children}
            {!props.rowNav && <Focusable {...EDGE} />}   {/* §11: в «Менеджере» (rowNav) невидимых точек нет */}
          </div>
          {!props.bare && <div style={{ flex: "none", padding: "14px 32px 18px", borderTop: `4px solid ${C.line}`, background: C.bg }}>
            {props.note && <div className="cart-note-footer" style={{ color: C.dim, fontSize: 13, lineHeight: "18px", marginBottom: 10 }}>{props.note}</div>}
            {props.footer}
          </div>}
        </Col>
      </Box>
      </div>
    </Root>
  );
}

// 0.3.18: большая флешка в том же пиксельном стиле, что картридж (эскиз «EXTERNAL DRIVE»).
export function BigUsb(props: { scale?: number }) {
  const k = props.scale ?? 1;                // 0.3.19: в окне «EXTERNAL DRIVE» — меньше (место для подписи слева)
  return (
    <svg width={160 * k} height={192 * k} viewBox="0 0 50 60" aria-hidden="true" style={{ imageRendering: "pixelated" }}>
      <rect x="13" y="2" width="24" height="14" fill={C.text} stroke={C.accent} strokeWidth="2" />
      <rect x="18" y="6" width="5" height="5" fill={C.deep} />
      <rect x="27" y="6" width="5" height="5" fill={C.deep} />
      <rect x="6" y="16" width="38" height="42" fill={C.line} stroke={C.accent} strokeWidth="2" />
      <rect x="11" y="21" width="28" height="19" fill={C.bg} stroke={C.ok} strokeWidth="1" />
      <rect x="14" y="25" width="21" height="3" fill={C.ok} />
      <rect x="14" y="30" width="15" height="3" fill={C.ok} />
      <rect x="14" y="35" width="9" height="2" fill={C.accent} />
      <text x="25" y="52" textAnchor="middle" fontSize="7" fontWeight="700" fill={C.white}
            style={{ fontFamily: "inherit" }}>{t("slot.tag_usb")}</text>
    </svg>
  );
}

// Большой картридж для левой колонки «Чужой карты» (эскиз Prompt).
export function BigCart() {
  return (
    <svg width="160" height="192" viewBox="0 0 50 60" aria-hidden="true" style={{ imageRendering: "pixelated" }}>
      <path d="M4 2h34l8 8v48H4z" fill={C.line} stroke={C.accent} strokeWidth="2" />
      <rect x="10" y="10" width="30" height="24" fill={C.bg} stroke={C.ok} strokeWidth="1" />
      <rect x="14" y="16" width="22" height="3" fill={C.ok} />
      <rect x="14" y="22" width="16" height="3" fill={C.ok} />
      <rect x="14" y="28" width="10" height="2" fill={C.accent} />
      {[10, 16, 22, 28, 34].map((x) => <rect key={x} x={x} y="48" width="3" height="8" fill={C.text} />)}
    </svg>
  );
}

// Плитка-счётчик (эскиз Migrate).
export function Stat(props: { n: number; label: string; accent?: boolean }) {
  return (
    <div style={{ flex: 1, minWidth: 0, background: C.panel, border: `3px solid ${props.accent ? C.accent : C.line}`,
                  padding: 14, display: "flex", flexDirection: "column", gap: 8 }}>
      <span style={{ fontWeight: 700, fontSize: 28, color: props.accent ? C.accent : C.white }}>{props.n}</span>
      <span style={{ fontSize: 14, color: C.dim }}>{props.label}</span>
    </div>
  );
}

export function Label(props: { children: ReactNode }) {
  return <div style={{ color: C.dim, fontWeight: 700, fontSize: 13, letterSpacing: 1, margin: "14px 0 6px" }}>{props.children}</div>;
}

export function Note(props: { children: ReactNode }) {
  return <div style={{ color: C.dim, fontSize: 13, lineHeight: "19px", margin: "8px 0" }}>{props.children}</div>;
}

// Плашка «панель» как в эскизе (ШАГ 2, сводка).
export function Box(props: { children: ReactNode; accent?: boolean }) {
  return (
    <div style={{ background: C.panel, border: `3px solid ${props.accent ? C.accent : C.line}`, padding: 12,
                  display: "flex", flexDirection: "column", gap: 8, boxShadow: `4px 4px 0 ${C.deep}` }}>
      {props.children}
    </div>
  );
}

export function KV(props: { k: ReactNode; v: ReactNode; big?: boolean }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
      <span>{props.k}</span>
      <span style={props.big ? { fontWeight: 700, fontSize: 16, color: C.white } : { fontSize: 13, color: C.dim }}>{props.v}</span>
    </div>
  );
}

// Обёртка для главной кнопки: янтарная заливка + тень (стиль через .cart-primary).
export function Primary(props: { children: ReactNode }) {
  return <div className="cart-primary">{props.children}</div>;
}

// Пока плагин пишет на карту (только «Сделать картридж»): крупно, красным, без кнопки «Безопасно извлечь».
export function WriteBusy(props: { drive?: boolean; moving?: boolean }) {   // 0.3.21: флешка — «drive»; 0.3.24: перенос
  return (
    <div style={{ background: "#5a1010", color: "#ffd9d9", fontWeight: 700, padding: "8px 10px", margin: "6px 0",
                  borderLeft: "4px solid #ff4d4d", boxShadow: `4px 4px 0 ${C.deep}`, marginRight: 4 }}>
      {props.moving ? t("move.busy") : t(props.drive ? "write.busy_drive" : "write.busy")}
    </div>
  );
}
