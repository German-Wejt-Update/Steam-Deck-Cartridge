// 0.3.19 (решение пользователя 04.12.2026): предупреждение о внешнем накопителе читается ЦЕЛИКОМ без прокрутки.
// Модель строк для моноширинного шрифта окна (IBM Plex Mono: латиница/кириллица — 1 клетка 0.6em; иероглифы,
// хангыль, кана из запасного шрифта — шире, ~1.7 клетки). Ширины в клетках сняты с экрана Деки 1280×800
// (живая проверка 0.3.18, 04.12.2026) с запасом. Проверяет tests/drive.test.mjs; итог — снимок на Деке.
const WIDE = /[ᄀ-ᇿ⺀-鿿가-힯豈-﫿＀-￯　-〿]/;
const cells = (ch: string) => (WIDE.test(ch) ? 1.7 : 1);

// Перенос по словам (по пробелам); слово шире строки и иероглифы — по знакам. → число строк.
export function lines(text: string, width: number): number {
  let n = 1, cur = 0;
  for (const word of text.split(" ")) {
    const parts = [...word];
    const w = parts.reduce((s, ch) => s + cells(ch), 0);
    const sep = cur > 0 ? 1 : 0;
    if (cur + sep + w <= width) { cur += sep + w; continue; }
    if (w <= width && !parts.some((ch) => WIDE.test(ch))) { n++; cur = w; continue; }
    if (cur > 0) cur += sep;
    for (const ch of parts) {
      const c = cells(ch);
      if (cur + c > width) { n++; cur = 0; }
      cur += c;
    }
  }
  return n;
}

// Размеры окна «EXTERNAL DRIVE» (Drive.tsx): строк вступления, строк пунктов, строк подписи слева.
export const DRIVE_FIT = { intro: { width: 54, max: 2 }, points: { width: 48, max: 5, each: 2 }, side: { width: 30, max: 4 } };
