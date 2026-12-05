// Чистая логика переводов (без импорта JSON — тестируется в Node напрямую).
export type Dict = Record<string, string>;

export function resolveLanguage(code: string, available: string[], system = "en"): string {
  const c = (code === "steam" ? system : code).toLowerCase().split(/[-_]/)[0];
  return available.includes(c) ? c : "en";
}

export function format(dict: Dict, fallback: Dict, key: string, vars: Record<string, string | number> = {}): string {
  const s = dict[key] ?? fallback[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (_m, k) => (k in vars ? String(vars[k]) : `{${k}}`));
}
