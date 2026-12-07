import type { Side } from '../../../shared/document';
import { sideNames } from '../model/inspection';

export function SideSwitch({ side, onSide }: { side: Side; onSide: (side: Side) => void }) {
  return (
    <div className="segmented" aria-label="检查织样面">
      {(['face', 'back'] as const).map(value => (
        <button type="button" key={value} aria-pressed={side === value} onClick={() => onSide(value)}>
          {sideNames[value]}
        </button>
      ))}
    </div>
  );
}
