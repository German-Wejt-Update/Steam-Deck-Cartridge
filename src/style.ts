// CSS панели Cartridge. Чистый модуль (без @decky/ui), чтобы тест мог проверить: каждое правило — внутри
// .cartridge-root, кроме @keyframes cart-* и @property --cart-* (0.3.24, «дышащая» рамка). @font-face (свои имена Cartridge*) добавляет ui.tsx из fonts.gen.ts.

type Classes = Record<string, string | undefined>;

export const C = {
  bg: "#0d1410", panel: "#13201a", deep: "#050806", text: "#d7f5b8", dim: "#8fbf86",
  line: "#2f5d3a", accent: "#ffb341", accentHi: "#ffd28a", ok: "#9bd15a", white: "#ffffff",
};
export const ACCENT = C.accent;
export const MONO = "'CartridgePlexMono', 'IBM Plex Mono', 'DejaVu Sans Mono', monospace";
export const PIXEL = "'CartridgePixel', 'Press Start 2P', monospace";
export const ROOT = "cartridge-root";

const SCAN = "repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0px, rgba(0,0,0,0.18) 1px, transparent 1px, transparent 3px)";

export const LOG_MARGIN = 220;

// 0.3.17: строка аккаунта (вверху) и журнал событий (внизу) — «тихие» точки фокуса для крестовины: фокус на них
// встаёт (focusable — свойство узла навигации Steam, в типах @decky/ui его нет), чтобы панель доезжала до самого
// верха и низа; рамки нет (noFocusRing + в css() нет правила .gpfocus для них); A ничего не делает — ни onActivate,
// ни onOKButton, ни onClick. Чистый объект — проверяется тестом (tests/ui.test.mjs).
export const QUIET_FOCUS: Readonly<{ focusable: true; noFocusRing: true }> = Object.freeze({ focusable: true, noFocusRing: true });

// Класс Decky может отсутствовать в этой версии Steam — тогда правило просто не пишем.
const sel = (cls: string | undefined, rest = "") => (cls ? `.${ROOT} .${cls}${rest}` : "");
const rule = (s: string, body: string) => (s ? `${s}{${body}}` : "");

// 0.3.24 (решение пользователя 08.12.2026): «дышащая» рамка фокуса. Рамка та же (цвет, толщина, свечение, форма) —
// меняется только её размер: плавно наружу на BREATHE_PX и обратно, цикл BREATHE_S, по кругу. Одна переменная
// --cart-breathe двигает рамку (outline-offset) и свечение вместе с ней. Свойства с !important анимация не меняет,
// поэтому анимируется переменная (@property — чтобы шло плавно), а правила рамки берут её через var(…, 0px):
// без поддержки @property рамка просто стоит на месте, как в 0.3.23. «Тихие» точки фокуса рамки не имеют — их не касается.
export const BREATHE_PX = 4;
export const BREATHE_S = 1.7;
const B = "var(--cart-breathe, 0px)";
const BREATHE = `@property --cart-breathe{syntax:'<length>';inherits:false;initial-value:0px}`
  + `@keyframes cart-breathe{0%,100%{--cart-breathe:0px}50%{--cart-breathe:${BREATHE_PX}px}}`;

export function css(gd: Classes, qa: Classes): string {
  const R = `.${ROOT}`;
  const focus = `outline:3px solid ${C.accent} !important;outline-offset:calc(-3px + ${B});`
    + `box-shadow:0 0 0 calc(2px + ${B}) ${C.deep},0 0 10px ${B} ${C.accent}99 !important;`
    + `animation:cart-breathe ${BREATHE_S}s ease-in-out infinite;`;
  return [
    BREATHE,
    `${R}{background-color:${C.bg};background-image:${SCAN};color:${C.text};font-family:${MONO};font-size:14px;`
      + `padding:12px 10px;box-sizing:border-box;min-height:100%;max-width:100%;overflow-x:hidden}`,
    // 0.2.1: рамки и отступы — внутри ширины (border-box везде); width:100% не используем нигде.
    `${R} *,${R} *::before,${R} *::after{box-sizing:border-box}`,
    `${R} *{font-family:${MONO}}`,
    `${R} .cart-pixel,${R} .cart-pixel *{font-family:${PIXEL} !important}`,
    // секции и поля Decky
    rule(sel(qa.PanelSection), "padding:0 !important;margin:0 0 12px 0 !important"),
    rule(sel(qa.PanelSectionTitle), `color:${C.dim} !important;font-weight:700;font-size:13px;letter-spacing:1px;`
      + `text-transform:uppercase;padding:10px 0 6px !important;border-top:4px solid ${C.line};margin:0 !important`),
    rule(sel(qa.PanelSectionRow), "padding:0 !important;margin-left:0 !important;margin-right:0 !important"),
    // 0.2.5: последняя строка перед журналом — отступ для прокрутки (на вид не влияет). Steam доводит элемент с
    // фокусом обычным scrollIntoView, а он учитывает scroll-margin → вместе с последним пунктом виден и журнал
    // (≈7 строк по 19px + поля, с запасом).
    qa.PanelSectionRow
      ? `${R} > :has(+ .cart-console) .${qa.PanelSectionRow}:last-child,${R} > :has(+ .cart-console) .${qa.PanelSectionRow}:last-child *`
        + `{scroll-margin-bottom:${LOG_MARGIN}px}`
      : "",
    // поле Decky в QAM тянется отрицательными боковыми отступами — внутри корня обнуляем, иначе блоки уезжают вправо
    rule(sel(gd.Field), `background:transparent !important;color:${C.text} !important;padding-left:4px !important;padding-right:4px !important;`
      + "margin-left:0 !important;margin-right:0 !important"),
    rule(sel(gd.Field, "::after"), "display:none !important"),
    rule(sel(gd.FieldLabel), `color:${C.text} !important;font-size:14px !important`),
    rule(sel(gd.FieldDescription), `color:${C.dim} !important;font-size:12px !important`),
    rule(sel(gd.Field, ".gpfocus"), `background:${C.panel} !important;${focus}`),
    rule(sel(gd.Field, ".gpfocuswithin"), `background:${C.panel} !important`),
    // §11 (владелец 12.12.2026): неактивная строка «Менеджера» — та же «дышащая» рамка, что у обычной строки
    `${R} .cart-mgr-off.gpfocus{background:${C.panel} !important;${focus}}`,
    // кнопки (ButtonItem, DialogButton, кнопка DropdownItem)
    `${R} .DialogButton{background:transparent !important;color:${C.text} !important;border:3px solid ${C.line} !important;`
      + `border-radius:0 !important;font-weight:700 !important;letter-spacing:.5px;min-height:40px;box-shadow:none !important}`,
    // 0.3.24: рамка кнопки (border 3px) в покое целиком под обводкой (outline 3px, отступ −3px) — на экране её нет.
    // Была янтарной → при «дыхании» обводка уходила наружу, и border оставался второй, неподвижной рамкой. Теперь
    // прозрачный: в покое вид тот же (его закрывает обводка), при «дыхании» рамка одна.
    `${R} .DialogButton.gpfocus,${R} .DialogButton:hover{border-color:transparent !important;color:${C.accent} !important;`
      + `background:${C.panel} !important;${focus}}`,
    `${R} .DialogButton:disabled,${R} .DialogButton.Disabled{opacity:.45 !important}`,
    // 0.4.0 (владелец 14.12): выбранный по A накопитель — светло-зелёная подсветка. Своим правилом: общие правила кнопок
    // выше с !important перебивали стиль на самой кнопке (рамка выбранного не была видна). Фокус Steam — по-прежнему
    // оранжевая обводка (outline) поверх.
    `${R} .DialogButton.cart-sel{border-color:#b8f08a !important;background:rgba(184,240,138,.16) !important;`
      + `box-shadow:0 0 12px #b8f08a !important}`,
    `${R} .cart-primary{margin-right:4px}`,
    `${R} .cart-primary .DialogButton{background:${C.accent} !important;color:${C.bg} !important;border-color:${C.accent} !important;`
      + `box-shadow:4px 4px 0 ${C.deep} !important}`,
    `${R} .cart-primary .DialogButton.gpfocus,${R} .cart-primary .DialogButton:hover{background:${C.accentHi} !important;`
      + `color:${C.bg} !important;outline:3px solid ${C.white} !important;outline-offset:calc(2px + ${B});`
      + `animation:cart-breathe ${BREATHE_S}s ease-in-out infinite}`,
    // переключатели: квадратные, включено — янтарь
    rule(sel(gd.ToggleRail), `background:${C.deep} !important;border:2px solid ${C.line};border-radius:0 !important`),
    rule(sel(gd.ToggleSwitch), `background:${C.dim} !important;border-radius:0 !important;box-shadow:none !important`),
    rule(sel(gd.Toggle, `.${gd.On} .${gd.ToggleRail}`), `background:${C.accent} !important;border-color:${C.accent}`),
    rule(sel(gd.Toggle, `.${gd.On} .${gd.ToggleSwitch}`), `background:${C.bg} !important`),
    rule(sel(gd.Toggle, ".gpfocus"), focus),
    // 0.2.5: рамка фокуса/наведения у переключателя — прямоугольная. Steam (sp.css) скругляет 16px сам .Toggle
    // (по нему идёт наша обводка outline), его .gpfocus:after (подложка) и :hover (кольцо). Цвет и толщина — прежние.
    rule(sel(gd.Toggle), "border-radius:0 !important"),
    rule(sel(gd.Toggle, ":hover"), "border-radius:0 !important"),
    rule(sel(gd.Toggle, ".gpfocus::after"), "border-radius:0 !important"),
    // поле ввода
    `${R} input{background:${C.panel} !important;color:${C.text} !important;border:3px solid ${C.line} !important;border-radius:0 !important}`,
    `${R} input:focus,${R} input.gpfocus{border-color:${C.accent} !important}`,
    // свои блоки
    `${R} .cart-card{position:relative;background:${C.panel};border:3px solid ${C.accent};padding:14px 12px 10px;`
      + `box-shadow:4px 4px 0 ${C.deep};margin:6px 4px 10px 0}`,
    `${R} .cart-card.foreign{border-color:${C.ok}}`,
    `${R} .cart-notch{position:absolute;top:-3px;right:18px;width:40px;height:8px;background:${C.bg};`
      + `border-left:3px solid ${C.accent};border-right:3px solid ${C.accent}}`,
    `${R} .cart-card.foreign .cart-notch{border-color:${C.ok}}`,
    `${R} .cart-tag{font-size:12px;font-weight:700;padding:2px 6px;background:${C.line};color:${C.text}}`,
    `${R} .cart-card.foreign .cart-tag{background:${C.accent};color:${C.bg}}`,
    `${R} .cart-empty{border:3px dashed ${C.line};padding:12px;font-size:13px;color:${C.dim};text-align:center;margin:6px 4px 10px 0}`,
    `${R} .cart-observe{border:3px solid ${C.accent};padding:10px 12px;font-size:13px;color:${C.text};margin:6px 4px 10px 0}`,
    `${R} .cart-observe-title{font-weight:700;color:${C.accent};margin-bottom:4px}`,
    `${R} .cart-usb{margin-left:8px;vertical-align:2px}`,
    `${R} .cart-pending{border:3px dashed ${C.accent};padding:10px 12px;font-size:13px;color:${C.text};margin:6px 4px 10px 0}`,
    `${R} .cart-pending.not_mounted,${R} .cart-pending.unreadable{border-style:solid;border-color:#ff4d4d;color:#ffd9d9}`,
    `${R} .cart-console{background:${C.deep};padding:10px;font-weight:600;font-size:12px;line-height:19px;color:${C.dim};`
      + `margin-top:14px;border-top:4px solid ${C.line};word-break:break-word}`,
  ].join("\n");
}

