// 0.4.0 «Менеджмент игр» (владелец 14.12.2026): фокус по умолчанию — на первой игре списка, а сам список — с начала.
// 0.4.0 (живая проверка 14.12): фокус на элемент списка, но список — с начала (Steam, ставя фокус, докручивал к нему,
// и маленький заголовок с подписью группы уезжали вверх). Только scrollTop своей прокрутки — после кадра и через 150 мс.
export function focusKeepTop(el: HTMLElement) {
  el.focus();
  const sc = el.closest(".cart-scroll") as HTMLElement | null;
  if (!sc) return;
  const top = () => { sc.scrollTop = 0; };
  window.requestAnimationFrame(top);
  window.setTimeout(top, 150);
}

