import { Settings2 } from 'lucide-react';
import type { LoomDocument } from '../../../shared/document';
import { widths } from '../model/threads';

interface Props {
  document: LoomDocument;
  end: number;
  onEnd: (end: number) => void;
  onSize: (size: number) => void;
  onDye: (yarn: number) => void;
}

export function WarpPanel({ document, end, onEnd, onSize, onDye }: Props) {
  return (
    <section className="panel warp-panel" aria-labelledby="warp-heading">
      <header className="panel-head">
        <div><p className="kicker">WARP</p><h2 id="warp-heading">经线配置</h2></div>
        <Settings2 size={18} aria-hidden="true" />
      </header>
      <label className="field">
        <span>经线根数</span>
        <select value={document.warp.length} onChange={event => onSize(Number(event.target.value))}>
          {widths.map(size => <option value={size} key={size}>{size} 根</option>)}
        </select>
      </label>
      <label className="field">
        <span>定位经线</span>
        <select value={end} onChange={event => onEnd(Number(event.target.value))}>
          {document.warp.map((_, index) => <option value={index} key={index}>第 {index + 1} 根</option>)}
        </select>
      </label>
      <div className="yarn-area">
        <p className="field-label">第 {end + 1} 根纱线颜色</p>
        <div className="yarn-swatches">
          {document.yarns.map((yarn, index) => (
            <button type="button" key={yarn.name} className="yarn-choice" onClick={() => onDye(index)}
              aria-pressed={document.warp[end] === index} aria-label={`经线 ${yarn.name}`}
              title={yarn.name} style={{ backgroundColor: yarn.color }} />
          ))}
        </div>
      </div>
    </section>
  );
}
