// Вызовы бэкенда (main.py). Ошибки бэкенд отдаёт как {error: код}.
import { callable } from "@decky/api";

export interface Card {
  uuid: string; label: string; manifest: boolean; foreign: boolean; games_on_card: number; ask: boolean;
  used?: number; total?: number;      // байты (statvfs), 0 — неизвестно
  bus?: string;                       // 0.3.6: "usb" — USB-накопитель / док
  new_count?: number;                 // 0.3.8: новых игр к добавлению (кнопка «Новые игры: N → Добавить»)
  removed_count?: number;             // 0.3.26: игр «удалена вами» (кнопка «Удалённые вами: N → вернуть»)
  approved?: boolean;                 // 0.3.18: false — внешний накопитель без согласия (не картридж)
  pc_unclear?: string[];              // 0.3.24: ПК-игры с двумя .exe и больше в корне папки — «непонятно, что запускать»
}
export interface Settings {
  language: string; family: boolean; ask_foreign: boolean; art_card: boolean; sgdb: boolean; migrated: boolean;
  observe: boolean; sgdb_has_key: boolean;
  shelf_refresh?: boolean;            // 0.3.26: «Обновлять полку после смены карты» (по умолчанию да)
  sgdb_key_tail?: string;             // 0.3.8: только 4 последних символа ключа (целиком ключ не приходит никогда)
}
export interface MakeGame { rel: string; name: string; system: string; art: string[] }
export interface MakePreview {
  label: string; games: MakeGame[]; with_art: number; systems: string[];
  unsupported?: { name: string; exe: string }[];   // 0.3.0: эмулятор не из белого списка — в картридж не попадут
  external?: boolean;                               // 0.3.20: внешний накопитель → подписи «drive», а не «card»
}
export interface Shortcut { name: string; exe: string; start_dir: string; launch_options: string }
export interface ForeignGame {
  name: string; system: string; rom: string; shortcut: Shortcut | null; needs_emulator: boolean; art?: Record<string, string>;
  existing_appid?: number | null;   // у аккаунта уже есть ярлык на этот ROM (свой/SRM) — новый не создаём
  removed?: boolean;                // пользователь сам удалил ярлык — без явного выбора не возвращаем
  emulator?: string | null;         // 0.3.0: id эмулятора из таблицы (готовый или ближайший к готовности)
  missing?: string[];               // чего не хватает: emulator / bios:ps2 / keys:citron / fw:rpcs3 / core:… / install
  install_only?: boolean;           // «требует установки в эмулятор» — автоматически не добавляется
}
export interface NeedsSummary { name: string; missing: string[]; count: number }
export interface MigrateInfo { total: number; from_cards: number[]; others: number }
export type Err = { error: string };

export const isErr = (x: unknown): x is Err => !!x && typeof x === "object" && "error" in (x as object);

export const getSettings = callable<[], Settings>("get_settings");
export const setSetting = callable<[string, unknown], null | Err>("set_setting");
// 0.3.8: ключ SteamGridDB — ответ: 4 последних символа + итог проверки (ok / bad / net / none / skip)
export interface KeyResult { tail: string; check: string; file?: string; why?: string }
export const sgdbKeySet = callable<[string], KeyResult | Err>("sgdb_key_set");
export const sgdbKeyFromFile = callable<[], KeyResult | Err>("sgdb_key_from_file");
export const sgdbKeyCheck = callable<[], KeyResult | Err>("sgdb_key_check");
export const sgdbKeyClear = callable<[], KeyResult | Err>("sgdb_key_clear");
// 0.3.9: ключ с телефона — QR (строки "0101…"), адрес; опрос состояния; остановка. Ключ сюда не приходит никогда.
export interface PhoneStart { state: string; url?: string; short?: string; expires?: number; qr?: string[] }
export interface PhoneStatus { state: string; left: number; tail?: string; check?: string; why?: string; error?: string }
export const keyPhoneStart = callable<[Record<string, string>], PhoneStart | Err>("key_phone_start");
export const keyPhoneStatus = callable<[], PhoneStatus | Err>("key_phone_status");
export const keyPhoneStop = callable<[], PhoneStatus | Err>("key_phone_stop");
export const cardsInfo = callable<[], Card[] | Err>("cards_info");
export const makePreview = callable<[string], MakePreview | Err>("make_preview");
export const makeWrite = callable<[string, string[], boolean], { games: number; art: number; written: number } | Err>("make_write");
export const getLog = callable<[], { id: number; t: number; code: string; n: number | null }[]>("get_log");
// Вставленные, но не смонтированные карты: checking (fsck SteamOS) / not_mounted (SteamOS отказался) / unreadable.
export interface SlotPending { dev: string; state: "checking" | "not_mounted" | "unreadable" | "system"; fstype: string; label: string; seconds: number;
  reason?: string; bus?: string }     // 0.3.6: reason — почему SteamOS не смонтировала (fs / encrypted / no_fs / not_data)
export const slotsPending = callable<[], SlotPending[] | Err>("slots_pending");
export const isWriting =callable<[], boolean>("is_writing");   // идёт запись на карту → «не вынимай»
export const foreignGames = callable<[string], { label: string; games: ForeignGame[]; needs?: NeedsSummary[] } | Err>("foreign_games");
export const cardArt = callable<[string, string], { b64: string; ext: string } | null | Err>("card_art");
export const registerShortcut = callable<[string, string, number, string | null, string, (string | null)?], number | Err>("register_shortcut");
// 0.3.2: один живой ярлык на игру на аккаунт — резерв перед AddShortcut; лишние копии; обложки уже добавленных.
export const claimAdd = callable<[string, string], { existing?: number; token?: string } | Err>("claim_add");
export const markCreated = callable<[number, string | null], boolean | Err>("mark_created");   // сборка 1
export const releaseClaim = callable<[string], boolean | Err>("release_claim");
export interface DupGroup {
  uuid: string; rel: string; name: string; keep: number | null; remove: number[]; kind: "same_rom" | "same_game";
  candidates?: { rel: string; appid: number }[];
}
export const duplicates = callable<[], DupGroup[] | Err>("duplicates");
export const planRemoveDuplicates = callable<[number[]], number[] | Err>("plan_remove_duplicates");
export interface ArtItem { appid: number; kind: string; b64: string; ext: string; src: string }
export const artTodo = callable<[], ArtItem[] | Err>("art_todo");
export const recordArt = callable<[number, number], boolean>("record_art");
export const recordWindow = callable<[string, string, string], boolean>("record_window");   // 0.3.21
export const forgetRemoved = callable<[string, string], boolean | Err>("forget_removed");
export const removedGames = callable<[], { uuid: string; rel: string; name: string }[] | Err>("removed_games");
export const sgdbArt = callable<[string, string[]], Record<string, { b64: string; ext: string }> | Err>("sgdb_art");
export const newGames = callable<[string], { label: string; foreign: boolean; games: ForeignGame[]; needs?: NeedsSummary[];
  other_deck?: boolean; external?: boolean; card_art?: boolean } | Err>("new_games");   // 0.3.18: подписи по правде
// 0.3.18: внешний накопитель — согласие (навсегда, для всех аккаунтов) и список ждущих согласия
export interface DriveWaiting { uuid: string; label: string; mount_id: string; games: number; total: number; used: number }
export const driveApprove = callable<[string], { ok: boolean; new: boolean } | Err>("drive_approve");
export const drivesPending = callable<[], DriveWaiting[] | Err>("drives_pending");
export const decline = callable<[string, string[]], null | Err>("decline");
export const forgotDone = callable<[string, string[]], boolean | Err>("forgot_done");   // 0.4.0 §7
export const snooze = callable<[string, string[]?], null | Err>("snooze");   // 0.3.19: + снятые галочки
export const remember = callable<[string, string], null | Err>("remember");
export const migrateInfo = callable<[number[]], MigrateInfo | Err>("migrate_info");
export const migrateTrust = callable<[number[]], number | Err>("migrate_trust");
export const migrateSkip = callable<[], null | Err>("migrate_skip");

// Выбранная карта для экранов Make / Prompt (маршруты Decky без параметров).
export const selected = { uuid: "" };
export const repairKeep = callable<[number[]], number | Err>("repair_keep");   // 0.3.24 окно «Скрытые игры»
export const repairShown = callable<[number], boolean>("repair_shown");

// 0.3.24 «Менеджер игр» (CORE_LOGIC §7): файлы игр — только по команде пользователя в этом окне.
export interface ManagerGame { rel: string; name: string; system: string; size?: number; files?: number; unclear?: string; exists_on?: string[] }
export interface ManagerList {
  uuid: string; label: string; external: boolean; games: ManagerGame[]; observe: boolean; busy: boolean; cleaned: number; used: number;
  targets: { uuid: string; label: string; free: number; external: boolean }[];
}
export interface MoveStatus { state: string; id?: string; done?: number; total?: number; error?: string; rels?: string[]; moved?: number; mode?: "move" | "copy" }
export const isMoving = callable<[], boolean>("is_moving");
export const managerList = callable<[string], ManagerList | Err>("manager_list");
export const managerMove = callable<[string, string[], string, number], { ok: boolean; total: number } | Err>("manager_move");
export const managerCopy = callable<[string, string[], string, number], { ok: boolean; total: number } | Err>("manager_copy");   // 0.3.24
export const managerStatus = callable<[], MoveStatus>("manager_status");
export const managerCancel = callable<[], { ok: boolean }>("manager_cancel");
export const managerPlanDelete = callable<[string, string[], number], { token: string; files: number; size: number } | Err>("manager_plan_delete");
export const managerDelete = callable<[string, number], { ok: boolean; games: number; files: number } | Err>("manager_delete");

// 0.3.3: ручной выбор эмулятора (окно при переносе + раздел «Эмуляторы»; общий код — scm/emupick.py)
import type { EmuPlatform, EmuRow } from "./offers";
export interface EmuCheck { error: string | null; emulator: string | null; warnings: string[] }
export const emuMissing = callable<[string], { uuid: string; label: string; platforms: EmuPlatform[]; external?: boolean } | Err>("emu_missing");
export const emuPromptDone = callable<[string, string], boolean | Err>("emu_prompt_done");
export const emuCheck = callable<[string, string], EmuCheck | Err>("emu_check");
export const emuSet = callable<[string, string, boolean], { saved: boolean; emulator: string | null; warnings: string[] } | Err>("emu_set");
export const emuReset = callable<[string], boolean | Err>("emu_reset");
export const emuPlatforms = callable<[], EmuRow[] | Err>("emu_platforms");
export const emuRescan = callable<[], EmuRow[] | Err>("emu_rescan");

// 0.3.16: раздел «Помощь» (scm/helpinfo.py). Ссылка и QR — из бэкенда; журнал — очищенный файл в ~/Downloads.
export const helpInfo = callable<[], import("./help").HelpInfo | Err>("help_info");
export const helpSaveLog = callable<[string, string], { file: string; name: string } | Err>("help_save_log");

// 0.4.0 «Менеджер игр» — вкладки «Обложки» и «Накопители»
export type CoverKind = "grid_p" | "grid" | "hero" | "logo";
export type CoverSrc = "user" | "sgdb" | "drive" | "none";
export interface CoverGame { rel: string; name: string; system: string; appid: number | null; removed: boolean;
                             kinds: Partial<Record<CoverKind, CoverSrc>> }
export interface CoverItem { src: CoverSrc; w?: number; h?: number; anim?: boolean; size?: number; b64?: string; mime?: string }
export interface CoverCard { rel: string; appid: number | null; removed: boolean; pc: boolean; foreign: boolean;
                             kinds: Record<CoverKind, CoverItem> }
export type CoverSet = { ok: true; appid: number | null; removed: boolean; drive: boolean; src: string; anim: boolean; w: number; h: number;
                         b64: string; ext: string; mime: string } | { ask: [number, number]; want: [number, number] };
export interface DriveKnown { uuid: string; label: string; mounted: boolean; external: boolean; foreign: boolean; cartridge: boolean;
                              last_seen: number; count: number;
                              games: { name: string; system: string }[] }
export const coversList = callable<[string], { uuid: string; label: string; external: boolean; games: CoverGame[] } | Err>("covers_list");
export const coverCard = callable<[string, string], CoverCard | Err>("cover_card");
export const coverSet = callable<[string, string, string, string, boolean], CoverSet | Err>("cover_set");
export const coverRemove = callable<[string, string, string], { ok: boolean; appid: number | null } | Err>("cover_remove");
export const coverInfo = callable<[], { qr: string[]; url: string; start: string } | Err>("cover_info");
export const artApplied = callable<[{ appid: number; kind: string; src: string }[]], number | Err>("art_applied");
export const drivesList = callable<[], DriveKnown[] | Err>("drives_list");
export const driveForget = callable<[string], { ok: boolean; tiles: number } | Err>("drive_forget");
export const driveReset = callable<[string], { ok: boolean; tiles: number; now: number[] } | Err>("drive_reset");
