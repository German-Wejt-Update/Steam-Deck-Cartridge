// 0.3.18: подписи окна «Найден картридж» по правде (эскиз, утверждён 04.12.2026). Чистая логика (tests/drive.test.mjs).
//   «Картридж с другого Дека» — только при манифесте ДРУГОГО Дека; иначе «Ваша SD-карта» / «Ваш USB-накопитель»;
//   «с карты» (SD) / «с накопителя» (USB); обложки — «с карты», если они на накопителе есть и включено;
//   иначе «недостающие — со SteamGridDB», если он включён и есть ключ; иначе про обложки ни слова.
export interface PromptInfo { other_deck?: boolean; external?: boolean; card_art?: boolean }
export interface ArtSettings { art_card: boolean; sgdb: boolean; sgdb_has_key: boolean }
export interface PromptKeys { sub: string; question: string; explain: string; art: string; remember: string; usb: boolean }

export function promptKeys(r: PromptInfo, st: ArtSettings): PromptKeys {
  const usb = !!r.external;
  return {
    sub: r.other_deck ? "prompt.sub" : usb ? "prompt.sub_usb" : "prompt.sub_sd",
    question: usb ? "prompt.question_drive" : "prompt.question",
    explain: usb ? "prompt.explain_drive" : "prompt.explain_card",
    art: r.card_art && st.art_card ? "prompt.art_card" : st.sgdb && st.sgdb_has_key ? "prompt.art_sgdb" : "",
    remember: usb ? "prompt.remember_drive" : "prompt.remember",          // 0.3.19: «…с этого накопителя»
    usb,
  };
}
