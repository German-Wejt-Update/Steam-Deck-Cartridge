// 0.3.9: «Ввести ключ с телефона» — чистая логика окна (tests/keyphone.test.mjs).

// Тексты страницы на телефоне — на языке плагина (бэкенд их экранирует; {link} → ссылка на страницу API SGDB).
export const PAGE_KEYS = ["title", "step1", "link", "step2", "send", "bad_format", "ok", "bad", "net", "got", "err",
                          "closed", "not_found"] as const;

export function phoneTexts(t: (k: string, v?: Record<string, string | number>) => string, lang: string): Record<string, string> {
  const out: Record<string, string> = { lang: /^[a-z]{2}$/.test(lang) ? lang : "en" };
  for (const k of PAGE_KEYS) out[k] = t("pg." + k, { link: "{link}" });
  return out;
}

// Остаток времени → «4:52».
export function fmtLeft(sec: number): string {
  const s = Math.max(0, Math.floor(sec || 0));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

// Состояние сервера → строка перевода окна. done — итог проверки ключа (как в настройках).
export function phoneMessage(st: { state: string; check?: string; error?: string }): string {
  if (st.state === "done") {
    if (st.error) return "kp.err";
    return ({ ok: "sgdb.st_ok", bad: "sgdb.st_bad", net: "sgdb.st_net" } as Record<string, string>)[st.check ?? ""] ?? "sgdb.st_saved";
  }
  return ({ waiting: "kp.waiting", checking: "kp.checking", expired: "kp.expired", closed: "kp.closed",
            locked: "kp.locked", no_lan: "kp.no_lan", off: "kp.closed" } as Record<string, string>)[st.state] ?? "kp.closed";
}

// Можно ли запустить заново (кнопка «Ещё раз»).
export const phoneEnded = (state: string) => !["waiting", "checking", "starting"].includes(state);

// Матрица QR ("0101…" по строкам) → путь SVG из квадратиков 1×1 (рамка 4 модуля добавляется в viewBox).
export function qrPath(rows: string[]): string {
  let d = "";
  rows.forEach((row, y) => {
    for (let x = 0; x < row.length; x++) if (row[x] === "1") d += `M${x + 4} ${y + 4}h1v1h-1z`;
  });
  return d;
}
