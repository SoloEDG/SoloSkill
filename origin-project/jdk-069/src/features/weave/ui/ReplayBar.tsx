import { Pause, Play, SkipForward, X } from 'lucide-react';
import type { Replay } from '../model/replay';

interface Props {
  replay: Replay | null;
  row: number;
  rows: number;
  onRow: (row: number) => void;
  onPlay: (scope: Replay['scope']) => void;
  onStep: () => void;
  onClose: () => void;
}

export function ReplayBar({ replay, row, rows, onRow, onPlay, onStep, onClose }: Props) {
  const running = replay?.running ?? false;
  const fullRunning = running && replay?.scope === 'full';
  const sectionRunning = running && replay?.scope === 'section';
  const rowLabel = String(row + 1).padStart(2, '0');
  const description = replay
    ? `第 ${replay.first + 1}–${replay.last + 1} 行 · 已织 ${replay.woven - replay.first + 1}/${replay.last - replay.first + 1} 行`
    : `当前第 ${rowLabel} / ${rows} 行`;

  return (
    <div className="replay-bar">
      <section aria-label="逐行织造">
        <div className="replay-title">
          <div><h3>逐行织造</h3><p data-testid="replay-progress" aria-live="off">{description}</p></div>
          {replay && <button className="icon-button" type="button" onClick={onClose} aria-label="退出织造预览"><X size={16} /></button>}
        </div>
        <div className="pick-ruler" aria-label="织造行尺">
          {Array.from({ length: rows }, (_, index) => (
            <button
              type="button"
              key={index}
              onClick={() => onRow(index)}
              className={replay && index >= replay.first && index <= replay.woven ? 'woven' : ''}
              aria-current={index === row ? 'true' : undefined}
              aria-label={`定位织造第 ${index + 1} 行`}
              title={`第 ${index + 1} 行`}
            />
          ))}
        </div>
      </section>
      <div className="replay-actions">
        <button className="button" type="button" onClick={() => onPlay('full')}>
          {fullRunning ? <Pause size={15} /> : <Play size={15} />}{fullRunning ? '暂停织造' : '全幅织造'}
        </button>
        <button className="button primary" type="button" onClick={() => onPlay('section')}>
          {sectionRunning ? <Pause size={15} /> : <Play size={15} />}{sectionRunning ? '暂停重放' : '局部重放'}
        </button>
        <button className="icon-button" type="button" onClick={onStep} aria-label="单步织造" disabled={running}>
          <SkipForward size={17} />
        </button>
      </div>
    </div>
  );
}
