import { ArrowUpRight, Check, ScanLine } from 'lucide-react';
import type { FloatIssue, Side } from '../../../shared/document';
import { issueLabel, issueLocation, limits, sideNames } from '../model/inspection';

interface Props {
  issues: FloatIssue[];
  side: Side;
  limit: number;
  selected: string | null;
  onLimit: (limit: number) => void;
  onIssue: (issue: FloatIssue) => void;
}

export function InspectionPanel({ issues, side, limit, selected, onLimit, onIssue }: Props) {
  const face = issues.filter(issue => issue.side === 'face').length;
  const back = issues.length - face;

  return (
    <section className="panel inspection-panel" aria-labelledby="inspection-heading">
      <header className="panel-head">
        <div><p className="kicker">INSPECTION</p><h2 id="inspection-heading">浮线检查</h2></div>
        <ScanLine size={18} aria-hidden="true" />
      </header>
      <div className="counts" aria-live="polite">
        <div><b>{face}</b><span>正面</span></div><div><b>{back}</b><span>反面</span></div>
      </div>
      <label className="field">
        <span>允许浮线</span>
        <select value={limit} onChange={event => onLimit(Number(event.target.value))}>
          {limits.map(value => <option key={value} value={value}>{value} 个织点</option>)}
        </select>
      </label>
      <p className="field-label issues-caption">{issues.length ? '点选浮线，回到起始织造行' : '所有浮线均在设定范围内'}</p>
      {issues.length ? (
        <ul className="issue-list">
          {issues.map(issue => (
            <li key={issue.id}>
              <button type="button" className="issue-button" onClick={() => onIssue(issue)}
                aria-current={selected === issue.id ? 'true' : undefined} data-side={issue.side}
                data-length={issue.length} data-row={issue.start.row + 1}>
                <span className="issue-length">{issue.length}</span>
                <span><strong>{issueLabel(issue)}</strong><small>{issueLocation(issue)}</small></span>
                <ArrowUpRight size={14} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      ) : <div className="issue-empty"><Check size={18} /> 当前织样无告警</div>}
      <p className="current-side">画布正在查看{sideNames[side]}</p>
    </section>
  );
}
