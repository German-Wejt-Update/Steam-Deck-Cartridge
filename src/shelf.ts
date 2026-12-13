// 0.3.26 (задание владельца 13.12.2026): полка на главной — обновление «на всякий случай» после смены набора игр.
// Воспроизвести залипание не удалось; перерисовка («Библиотека» и обратно) его лечит. Поэтому — тихо, без переходов:
//   1) ряд навигации полки: флаг «дети отсортированы» снимается — Steam заново упорядочит плитки при следующем
//      нажатии (фокус не двигается, ничего не нажимается);
//   2) сама карусель полки перерисовывается (forceUpdate того же компонента, без пересоздания: фокус и прокрутка
//      остаются).
// Срабатывает только если плагин правда скрыл / показал / убрал хоть одну игру; в игре — откладывается до выхода.
// Своей прокрутки и своих обработчиков крестовины нет (закон §11). Нет нужных полей (обновление Steam) — тихо ничего.
const g = globalThis as any;

let pending = "";

export function shelfChanged(why: string) { pending = why || "change"; }
export function shelfPending(): string { return pending; }

// Ряды полки: в деревьях навигации Steam — ряд (layout 2) с плитками-картинками, у которого есть карусель.
function rows(): { node: any; carousel: any }[] {
  const out: { node: any; carousel: any }[] = [];
  const seen = new Set<any>();
  const trees: any[] = [];
  const addT = (t: any) => { if (!t || seen.has(t)) return; seen.add(t); trees.push(t); (t.m_rgChildNavTrees || []).forEach(addT); };
  for (const c of (g.FocusNavController?.m_rgAllContexts || [])) {
    for (const k of Object.keys(c)) {
      const v = c[k];
      if (Array.isArray(v)) v.forEach((x: any) => x && x.m_Root && addT(x)); else if (v && v.m_Root) addT(v);
    }
  }
  const carousel = (el: any) => {
    const fk = el && Object.keys(el).find((k) => k.startsWith("__reactFiber$"));
    let f = fk ? el[fk] : null;
    for (let i = 0; f && i < 40; i++, f = f.return) {
      const p = f.memoizedProps;
      if (p && typeof p === "object" && ("nNumItems" in p || "fnItemRenderer" in p)) {
        const sn = f.stateNode;
        return sn && typeof sn === "object" && sn.nodeType !== 1 && typeof sn.forceUpdate === "function" ? sn : null;
      }
    }
    return null;
  };
  const walk = (n: any, d: number) => {
    if (!n || d > 40) return;
    const ch = n.m_rgChildren || [];
    if (ch.length >= 2 && n.m_Properties?.layout === 2
        && ch.filter((c: any) => c.m_element?.querySelector?.("img")).length >= 2) {
      const cr = carousel(n.m_element);
      if (cr) out.push({ node: n, carousel: cr });
    }
    ch.forEach((c: any) => walk(c, d + 1));
  };
  trees.forEach((t) => walk(t.m_Root, 0));
  return out;
}

// → строка для журнала: «nav+render N» / «none» (полки сейчас нет) / «error».
export function refreshShelf(): string {
  try {
    const rs = rows();
    for (const r of rs) {
      if (typeof r.node.m_bChildrenSorted === "boolean") r.node.m_bChildrenSorted = false;
      r.carousel.forceUpdate();
    }
    return rs.length ? "nav+render " + rs.length : "none";
  } catch {
    return "error";
  }
}

// Вызов на каждой сверке/опросе: есть отложенное обновление и игра не идёт → обновить. → {how, why} или null.
export function shelfTick(enabled: boolean, inGame: boolean): { how: string; why: string } | null {
  if (!pending) return null;
  if (!enabled) { pending = ""; return null; }
  if (inGame) return null;
  const why = pending;
  pending = "";
  return { how: refreshShelf(), why };
}
