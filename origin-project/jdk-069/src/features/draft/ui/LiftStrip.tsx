interface Props {
  lift: boolean[];
  activeEnd: number;
  onLift: (end: number) => void;
}

export function LiftStrip({ lift, activeEnd, onLift }: Props) {
  return (
    <div className="lift-strip" aria-label="经线抬起指令">
      {lift.map((raised, end) => (
        <button type="button" key={end}
          title={`第 ${end + 1} 根经线 · ${raised ? '已抬起' : '已落下'}`}
          aria-label={`第 ${end + 1} 根经线`}
          aria-current={activeEnd === end ? 'true' : undefined}
          aria-pressed={raised}
          onClick={() => onLift(end)}
        >{end + 1}</button>
      ))}
    </div>
  );
}
