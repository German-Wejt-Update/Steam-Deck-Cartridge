// 0.4.0 (владелец 13.12.2026, CORE_LOGIC §7 «Ручная обложка»): у КАЖДОЙ обложки, которую ставит плагин, — отметка
// источника (card / sgdb / family / user:<версия>) в базе. Ручная обложка с накопителя на другом аккаунте заменяет
// любую плагинную и никогда — обложку без отметки (ручную этого аккаунта). Отметки копятся и уходят одной пачкой.

export type ArtMark = { appid: number; kind: string; src: string };
const pending: ArtMark[] = [];
let timer = 0;
export const FLUSH_MS = 1500;
// отправитель — api.art_applied (задаёт index.tsx при запуске; модуль без зависимостей — его проверяют тесты Node)
export const artSink: { send: ((items: ArtMark[]) => Promise<unknown>) | null } = { send: null };
type Send = (items: ArtMark[]) => Promise<unknown>;

export function noteArt(m: ArtMark, send?: Send) {
  pending.push(m);
  if (!timer) timer = setTimeout(() => { timer = 0; flushArt(send); }, FLUSH_MS) as unknown as number;
}

export async function flushArt(send?: Send) {
  const fn = send ?? artSink.send;
  if (!pending.length || !fn) return 0;
  const items = pending.splice(0, pending.length);
  try { await fn(items); } catch { /* бэкенд недоступен — отметка не записана; следующая обложка запишет свою */ }
  return items.length;
}
