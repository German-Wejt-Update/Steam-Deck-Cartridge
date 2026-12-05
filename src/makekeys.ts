// 0.3.20 (решение пользователя 04.12.2026): «Make cartridge» для внешнего накопителя — «drive», а не «card».
// Чистая логика без @decky (tests/answer.test.mjs).
export const MAKE_DRIVE_KEYS = ["make.step1", "make.step2", "make.note", "make.write", "make.none", "make.unsupported"];
export const makeKey = (key: string, external?: boolean) =>
  (external && MAKE_DRIVE_KEYS.includes(key) ? key + "_drive" : key);
