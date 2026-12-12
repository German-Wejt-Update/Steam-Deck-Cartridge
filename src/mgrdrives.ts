// 0.3.25 (владелец 12.12.2026): «Менеджер игр» открыт → вставили или вынули накопитель → список накопителей обновляется
// сам. По событию бэкенда «cartridge_state» (сверка после вставки / извлечения), без своего опроса: сравниваем набор
// одобренных накопителей (как кнопка «Менеджер игр» в панели — approved !== false); изменился → перечитать список.
// Пока идёт перенос / копирование — не трогаем (по окончании список перечитывается и так). Чистая логика —
// тест-закон tests/law_0325.test.mjs.
export type DriveCard = { uuid: string; approved?: boolean };

export function driveKey(cards: DriveCard[]): string {
  return cards.filter((c) => c.approved !== false).map((c) => c.uuid).sort().join(",");
}

// → reload: перечитать список; src: какой накопитель ОТКУДА (вынули ОТКУДА → первый оставшийся); key — запомнить.
export function afterDrives(prevKey: string | null, cards: DriveCard[], src: string, busy: boolean):
    { key: string | null; reload: boolean; src: string } {
  if (busy) return { key: prevKey, reload: false, src };
  const key = driveKey(cards);
  if (key === prevKey) return { key, reload: false, src };
  const ok = cards.filter((c) => c.approved !== false).map((c) => c.uuid);
  return { key, reload: true, src: ok.includes(src) || !ok.length ? src : ok[0] };
}
