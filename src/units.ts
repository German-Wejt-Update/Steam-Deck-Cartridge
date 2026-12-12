// 0.3.25 (владелец 12.12.2026): размеры игр в «Менеджере игр» — в подходящих единицах (КБ / МБ / ГБ / ТБ), чтобы
// маленькие игры не показывались «0.0 ГБ». Чистая логика без React — тест-закон tests/law_size.test.mjs.
// Десятичные единицы (1 КБ = 1000 байт), как и прежний size() в ui.tsx. От 1 ГБ — ровно как size(): «12.4 GB»,
// «120 GB», «1.2 TB». Число: меньше 100 — один знак после точки, от 100 — целое.
export type SizePart = { key: "unit.kb" | "unit.mb" | "unit.gb" | "unit.tb"; n: string };

const STEPS: [SizePart["key"], number][] = [["unit.kb", 1e3], ["unit.mb", 1e6]];

const num = (v: number) => (v >= 100 ? String(Math.round(v)) : v.toFixed(1));

export function sizePart(bytes: number): SizePart {
  const b = Number.isFinite(bytes) && bytes > 0 ? bytes : 0;
  if (b === 0) return { key: "unit.kb", n: "0" };
  for (const [key, div] of STEPS) {
    const n = num(b / div);
    if (Number(n) < 1000) return { key, n };           // «1000 KB» не бывает — это уже «1.0 MB»
  }
  const gb = b / 1e9;
  if (gb >= 1000) return { key: "unit.tb", n: (gb / 1000).toFixed(1) };
  return { key: "unit.gb", n: num(gb) };
}
