// 0.3.24 окно хода переноса / копирования / удаления (эскиз владельца 12.12.2026,
// docs/design/progress_window/: cartridge_progress_animation.html + Cartridge_okno_progress.gif).
// Небольшое окно с оранжевой рамкой поверх «Менеджера игр»: контурный Steam Deck, на экране — значок файла с дышащими
// кольцами (зелёный → оранжевый → жёлтый), «ИДЁТ ПЕРЕНОС / КОПИРОВАНИЕ / УДАЛЕНИЕ» с тремя точками по одной, «N из M»;
// перенос и копирование — цветные файлы вылетают из USB-порта, удаление — файл рвётся на две половинки;
// подпись: «<игра> · не вынимайте накопитель». ТОЛЬКО ОФОРМЛЕНИЕ: ни нажатий, ни фокуса, логику §7 не меняет.
import { t } from "./i18n";
import { ART_CUT, ART_FLY, ART_STATIC, progressCount } from "./progressArt";

export type ProgressMode = "move" | "copy" | "delete";
const VIEW = "110 0 1124 610";
const MONO = "ui-monospace,Menlo,Consolas,monospace";
const CSS = ".cartp-ln{fill:none;stroke:#e9f2e4;stroke-width:2.4;stroke-linejoin:round;stroke-linecap:round}";


export function ProgressWindow(props: { mode: ProgressMode; done: number; total: number; name: string }) {
  const { n, m } = progressCount(props.done, props.total);
  const art = ART_STATIC + (props.mode === "delete" ? ART_CUT : ART_FLY);
  const dot = (k: string) => (
    <tspan>.<animate attributeName="opacity" values={k} keyTimes="0;0.25;0.5;0.75;1" calcMode="discrete" dur="2s" repeatCount="indefinite" /></tspan>
  );
  return (
    <div className="cart-progress" role="status" aria-live="polite"
         style={{ position: "fixed", inset: 0, zIndex: 9000, display: "flex", alignItems: "center", justifyContent: "center",
                  pointerEvents: "none" }}>
      <div style={{ width: 420, background: "#050706", border: "4px solid #ffb341", padding: "4px 4px 10px", color: "#d7f5b8",
                    textAlign: "center", boxShadow: "4px 4px 0 #050806", fontFamily: MONO }}>
        <style>{CSS}</style>
        <div style={{ position: "relative" }}>
          {/* key: смена режима — новый рисунок с начала анимации; «N из M» рисунок не перезапускает */}
          <svg key={props.mode} viewBox={VIEW} width="100%" style={{ display: "block" }} aria-hidden="true"
               dangerouslySetInnerHTML={{ __html: art }} />
          <svg viewBox={VIEW} width="100%" style={{ position: "absolute", inset: 0 }} aria-hidden="true">
            <text x="672" y="470" textAnchor="middle" fontFamily={MONO} fontSize="26" fontWeight="700" fill="#ffb341" letterSpacing="2">
              <tspan>{t("progress." + props.mode)}</tspan>
              {dot("0;1;1;1;0")}{dot("0;0;1;1;0")}{dot("0;0;0;1;0")}
            </text>
            <text x="672" y="504" textAnchor="middle" fontFamily={MONO} fontSize="20" fill="#8fbf86">{t("progress.count", { n, m })}</text>
          </svg>
        </div>
        <div style={{ fontSize: 12, color: "#8fbf86", marginTop: 2, wordBreak: "break-word" }}>
          {t("progress.note", { name: props.name })}
        </div>
      </div>
    </div>
  );
}
