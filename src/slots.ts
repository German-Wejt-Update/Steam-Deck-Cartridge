// 0.3.6: строки панели про вставленные накопители (чистая логика, tests/slots.test.mjs).
export interface PendingLike { dev: string; state: string; fstype: string; label: string; seconds: number; reason?: string; bus?: string }

// Какая строка перевода и подстановки для накопителя, который вставлен, но не смонтирован.
export function pendingText(p: PendingLike): { key: string; vars: Record<string, string | number> } {
  const usb = p.bus === "usb";
  const name = p.label || p.dev;
  // 0.3.9: загрузочный носитель ОС (флешка восстановления SteamOS) — не картридж; говорим почему, а не молчим
  if (p.state === "system") return { key: usb ? "slot.boot_media_usb" : "slot.boot_media", vars: { name } };
  if (p.state === "checking") return { key: usb ? "slot.checking_usb" : "slot.checking", vars: { n: p.seconds } };
  if (p.state === "unreadable") return { key: usb ? "slot.unreadable_usb" : "slot.unreadable", vars: {} };
  switch (p.reason) {
    case "fs": return { key: "slot.why_fs", vars: { name, fs: p.fstype || "?" } };
    case "encrypted": return { key: "slot.why_encrypted", vars: { name, fs: p.fstype || "?" } };
    case "no_fs": return { key: "slot.why_no_fs", vars: { name } };
    case "not_data": return { key: "slot.why_not_data", vars: { name } };
    default: return { key: "slot.not_mounted", vars: { fs: p.fstype || "?" } };
  }
}

// «Вставь SD-карту или USB-накопитель» — только когда не вставлено ничего.
export const showEmpty = (cards: number, pending: number) => cards + pending === 0;

// Уведомление «вынут во время игры» — один раз на запущенную игру; игра больше не удерживается → можно снова.
export function pulledToast(held: number | null, shown: Set<number>): number | null {
  if (held === null) { shown.clear(); return null; }
  if (shown.has(held)) return null;
  shown.add(held);
  return held;
}
