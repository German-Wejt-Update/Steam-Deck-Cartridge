// 0.3.16: раздел «Помощь» — чистая логика страницы «Сообщить об ошибке» (tests/help.test.mjs).
// Ссылка на формы GitHub — ТОЛЬКО в бэкенде (scm/helpinfo.py REPORT_URL); сюда приходит готовой вместе с QR.
export interface HelpInfo { url: string; qr: string[]; versions: { cartridge: string; steamos: string; decky: string } }

export const isHelpInfo = (x: unknown): x is HelpInfo =>
  !!x && typeof x === "object" && typeof (x as HelpInfo).url === "string" && /^https:\/\//.test((x as HelpInfo).url)
  && Array.isArray((x as HelpInfo).qr) && !!(x as HelpInfo).versions;

// Строки «Укажите в форме»: названия программ не переводятся.
export function versionRows(info: HelpInfo | null): [string, string][] {
  const v = info?.versions;
  return [["Cartridge", v?.cartridge || "…"], ["SteamOS", v?.steamos || "…"], ["Decky Loader", v?.decky || "…"]];
}

// Короткий вид ссылки под QR: github.com/<владелец>/…/issues
export function shortUrl(url: string): string {
  const m = /^https:\/\/([^/]+)\/([^/]+)\/[^/]+\/(issues)/.exec(url || "");
  return m ? `${m[1]}/${m[2]}/…/${m[3]}` : url || "";
}

// 0.3.17: куски ссылки для переноса ТОЛЬКО после «/» (не посреди слова): каждый кусок — без переноса внутри.
export function urlParts(s: string): string[] {
  return (s || "").split(/(?<=\/)/).filter((x) => x.length > 0);
}

// Итог «Сохранить журнал» → строка перевода.
export function saveMessage(r: { file?: string; error?: string } | null): { key: string; vars: Record<string, string> } {
  if (r && typeof r.file === "string") return { key: "help.saved", vars: { file: r.file } };
  return { key: "help.save_err", vars: { code: (r && r.error) || "?" } };
}
