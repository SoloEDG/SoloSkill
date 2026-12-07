import { useLayoutEffect, useRef, type KeyboardEvent, type PointerEvent } from 'react';
import type { FabricCell, FloatIssue, LoomDocument, Side } from '../../../shared/document';
import { boundCell, screenEnd } from '../../../shared/coordinates';
import { drawCloth } from '../lib/cloth';
import { drawOverlay } from '../lib/overlay';
import type { Replay } from '../model/replay';

const unit = 24;

interface Props {
  document: LoomDocument;
  side: Side;
  active: FabricCell;
  issues: FloatIssue[];
  replay: Replay | null;
  onSelect: (cell: FabricCell) => void;
}

export function FabricCanvas({ document, side, active, issues, replay, onSelect }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const overlay = useRef<HTMLCanvasElement>(null);
  const ends = document.warp.length;
  const rows = document.picks.length;

  useLayoutEffect(() => {
    const context = canvas.current?.getContext('2d');
    if (context) drawCloth(context, document, side, unit);
  }, [document, side]);

  useLayoutEffect(() => {
    const context = overlay.current?.getContext('2d');
    if (context) drawOverlay(context, active, issues, side, ends, unit, replay);
  }, [active, ends, issues, replay, rows, side]);

  function select(event: PointerEvent<HTMLButtonElement>) {
    const bounds = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - bounds.left) / bounds.width;
    const y = (event.clientY - bounds.top) / bounds.height;
    const cell = boundCell({ row: Math.floor(y * rows), end: Math.floor(x * ends) }, rows, ends);
    onSelect({ row: cell.row, end: screenEnd(cell.end, ends, side) });
  }

  function move(event: KeyboardEvent<HTMLButtonElement>) {
    const xDirection = side === 'face' ? 1 : -1;
    const offsets: Record<string, [number, number]> = {
      ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -xDirection], ArrowRight: [0, xDirection],
    };
    const offset = offsets[event.key];
    if (!offset) return;
    event.preventDefault();
    onSelect(boundCell({ row: active.row + offset[0], end: active.end + offset[1] }, rows, ends));
  }

  return (
    <button type="button" className="cloth" aria-label="织样画布，使用方向键定位织点"
      onPointerDown={select} onKeyDown={move} style={{ aspectRatio: ends / rows }}>
      <canvas ref={canvas} width={ends * unit} height={rows * unit} aria-hidden="true" className="fabric-raster" />
      <canvas ref={overlay} width={ends * unit} height={rows * unit} aria-hidden="true" className="fabric-overlay" />
    </button>
  );
}
