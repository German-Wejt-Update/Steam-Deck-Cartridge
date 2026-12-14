// 0.4.0 (живая проверка 14.12): вкладки «Накопители» и «Обложки» — вставили / вынули накопитель → обновляются сами,
// как «Менеджмент игр» с 0.3.25 (mgrdrives.ts): по событию бэкенда «cartridge_state» (сверка после вставки / извлечения),
// без своего опроса. Набор вставленных накопителей сравнивается (driveKey); изменился → onChange.
import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useRef } from "react";
import { cardsInfo, isErr } from "./backend";
import { driveKey } from "./mgrdrives";

// waiting — «жду накопитель в списке» (забытый вставленный: сверка вернёт его чуть позже, набор вставленных не меняется):
// пока true — onChange на каждом событии сверки, тоже без опроса.
export function useDriveChange(onChange: () => void, waiting?: () => boolean) {
  const cb = useRef(onChange);
  cb.current = onChange;
  const wait = useRef(waiting);
  wait.current = waiting;
  useEffect(() => {
    let alive = true;
    let key: string | null = null;
    cardsInfo().then((c) => { if (alive && !isErr(c) && key === null) key = driveKey(c); });
    const on = async () => {
      const c = await cardsInfo();
      if (!alive || isErr(c)) return;
      const k = driveKey(c);
      if (k === key && !wait.current?.()) return;
      key = k;
      cb.current();
    };
    const listener = addEventListener<[unknown]>("cartridge_state", on);
    return () => { alive = false; removeEventListener("cartridge_state", listener); };
  }, []);
}
