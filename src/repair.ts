// 0.3.24, причина Б — разовая починка (решение владельца 11.12.2026, вариант (б), эскиз docs/design/Repair.png):
// окно «Скрытые игры». Плитки игр со вставленного накопителя, которые сверка показала бы, но их нет в записи
// «скрыто плагином» и в «Оставить скрытыми» (бэкенд: daemon.repair_groups), — и они правда скрыты в Steam (BIsHidden).
// Сами такие плитки плагин НЕ показывает никогда — только по «Показать отмеченные».
//   «Показать отмеченные» — отмеченные показать, неотмеченные — как скрытые вручную (больше не спрашиваем);
//   «Оставить скрытыми»   — все в списке как скрытые вручную;
//   «Назад»               — ничего не меняем, спросим при следующей вставке.
// Чистая логика без @decky (tests/repair.test.mjs).

export interface RepairGame { appid: number; name: string; kind: "emu" | "pc" | "foreign" }
export interface RepairGroup { uuid: string; label: string; mount_id: string; games: RepairGame[] }

/** Только плитки, которые правда скрыты в Steam сейчас; пустые группы — прочь. */
export function repairCandidates(groups: RepairGroup[] | undefined, isHidden: (a: number) => boolean | null): RepairGroup[] {
  return (groups ?? []).map((g) => ({ ...g, games: g.games.filter((x) => isHidden(x.appid) === true) }))
    .filter((g) => g.games.length > 0);
}

/** Ключ окна: аккаунт + накопители и их вставки. «Назад» → до следующей вставки любого из них. */
export const repairKey = (account: string | null, groups: RepairGroup[]) =>
  (account ?? "") + "\n" + groups.map((g) => g.uuid + "#" + g.mount_id).sort().join("\n");

export const allIds = (groups: RepairGroup[]) => groups.flatMap((g) => g.games.map((x) => x.appid));

/** «Показать отмеченные»: что показать и что запомнить как скрытое вручную. */
export function repairSplit(groups: RepairGroup[], checked: Set<number>): { show: number[]; keep: number[] } {
  const ids = allIds(groups);
  return { show: ids.filter((a) => checked.has(a)), keep: ids.filter((a) => !checked.has(a)) };
}

/** «<накопитель> · отмечено X из Y» — числа для строки группы. */
export const groupCount = (g: RepairGroup, checked: Set<number>) =>
  ({ x: g.games.filter((x) => checked.has(x.appid)).length, y: g.games.length });

/** Модуль-«почтовый ящик»: план кладёт группы, экран берёт (как selected.uuid). */
export const repairBox: { groups: RepairGroup[] } = { groups: [] };
