// Все строки интерфейса — только здесь, в файлах перевода. Нет строки в языке → английский → сам ключ.
import en from "./en.json";
import ru from "./ru.json";
import de from "./de.json";
import es from "./es.json";
import pt from "./pt.json";
import fr from "./fr.json";
import it from "./it.json";
import pl from "./pl.json";
import uk from "./uk.json";
import tr from "./tr.json";
import zh from "./zh.json";
import ja from "./ja.json";
import ko from "./ko.json";
import names from "./languages.json";

import { Dict, format, resolveLanguage } from "./core";

export const LANGS: Record<string, Dict> = { en, ru, de, es, pt, fr, it, pl, uk, tr, zh, ja, ko };
export const LANGUAGE_NAMES: Record<string, string> = names;
export const SUPPORTED = ["steam", ...Object.keys(names)];
let current: Dict = en;
let currentCode = "en";

export function setLanguage(code: string) {
  const system = (globalThis as any).navigator?.language ?? "en";
  currentCode = resolveLanguage(code, Object.keys(LANGS), system);
  current = LANGS[currentCode];
}

// 0.3.9: код текущего языка (страница на телефоне — на языке плагина).
export const currentLang = () => currentCode;

export function t(key: string, vars: Record<string, string | number> = {}): string {
  return format(current, en, key, vars);
}
