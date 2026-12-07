import { ChevronLeft, ChevronRight, Rows3 } from 'lucide-react';
import type { LoomDocument } from '../../../shared/document';
import { pickSummary } from '../lib/pickSummary';
import { LiftStrip } from './LiftStrip';

interface Props {
  document: LoomDocument;
  row: number;
  end: number;
  onRow: (row: number) => void;
  onLift: (end: number) => void;
  onWeft: (yarn: number) => void;
  onPlain: () => void;
}

export function DraftPanel({ document, row, end, onRow, onLift, onWeft, onPlain }: Props) {
  const pick = document.picks[row];
  const { raised, lowered } = pickSummary(pick);

  return (
    <section className="panel draft-panel" aria-labelledby="draft-heading">
      <header className="panel-head">
        <div><p className="kicker">LIFT PLAN</p><h2 id="draft-heading">提花指令</h2></div>
        <Rows3 size={18} aria-hidden="true" />
      </header>
      <div className="pick-controls">
        <button type="button" aria-label="上一行" disabled={row === 0} onClick={() => onRow(row - 1)}><ChevronLeft size={17} /></button>
        <label><span className="sr-only">提花行</span>
          <select id="draft-row" value={row} onChange={event => onRow(Number(event.target.value))}>
            {document.picks.map((_, index) => <option value={index} key={index}>第 {String(index + 1).padStart(2, '0')} 行</option>)}
          </select>
        </label>
        <button type="button" aria-label="下一行" disabled={row === document.picks.length - 1} onClick={() => onRow(row + 1)}><ChevronRight size={17} /></button>
      </div>
      <fieldset className="punch-card">
        <legend>逐根换位</legend>
        <LiftStrip lift={pick.lift} activeEnd={end} onLift={onLift} />
      </fieldset>
      <div className="lift-count"><span><i />抬起 {raised}</span><span><i />落下 {lowered}</span></div>
      <label className="field weft-picker"><span>本行纬线</span>
        <select value={pick.yarn} onChange={event => onWeft(Number(event.target.value))}>
          {document.yarns.map((yarn, index) => <option key={yarn.name} value={index}>{yarn.name}</option>)}
        </select>
      </label>
      <button className="text-button" type="button" onClick={onPlain}>本行改用平纹</button>
    </section>
  );
}
