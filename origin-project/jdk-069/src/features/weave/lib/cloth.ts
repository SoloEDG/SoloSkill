import type { LoomDocument, Side } from '../../../shared/document';
import { screenEnd } from '../../../shared/coordinates';
import { threadAt } from '../model/crossings';

const film = '#3a3930';

function strand(
  context: CanvasRenderingContext2D,
  x: number,
  y: number,
  unit: number,
  color: string,
  warp: boolean,
  connectsBefore: boolean,
  connectsAfter: boolean,
) {
  context.save();
  context.translate(x, y);
  if (warp) {
    context.translate(unit, 0);
    context.rotate(Math.PI / 2);
  }
  const lead = connectsBefore ? 0 : unit * 0.035;
  const tail = connectsAfter ? unit : unit * 0.965;
  const width = tail - lead;
  const gradient = context.createLinearGradient(0, unit * 0.08, 0, unit * 0.92);
  gradient.addColorStop(0, '#0005');
  gradient.addColorStop(0.42, '#fff2');
  gradient.addColorStop(0.65, '#ffffff08');
  gradient.addColorStop(1, '#0007');

  context.beginPath();
  context.roundRect(lead, unit * 0.08, width, unit * 0.84, Math.min(lead || 0.25, unit * 0.12));
  context.fillStyle = color;
  context.fill();
  context.fillStyle = gradient;
  context.fill();

  for (let fiber = 1; fiber <= 5; fiber++) {
    const fy = unit * (0.13 + fiber * 0.12);
    const kink = Math.sin((x + y + fiber) * 2) * unit * 0.04;
    context.beginPath();
    context.moveTo(lead, fy);
    context.lineTo(unit * 0.55, fy + kink);
    context.lineTo(tail, fy);
    context.lineWidth = Math.max(0.35, unit * 0.035);
    context.strokeStyle = fiber % 2 ? '#fff2' : '#0003';
    context.stroke();
  }
  context.restore();
}

export function drawCloth(
  context: CanvasRenderingContext2D,
  document: LoomDocument,
  side: Side,
  unit: number,
) {
  const ends = document.warp.length;
  const rows = document.picks.length;
  const cells = document.picks.map((_, row) =>
    document.warp.map((_, screen) => threadAt(document, { row, end: screenEnd(screen, ends, side) }, side)),
  );
  context.fillStyle = film;
  context.fillRect(0, 0, ends * unit, rows * unit);
  for (let row = 0; row < rows; row++) {
    for (let end = 0; end < ends; end++) {
      const { warp, color } = cells[row][end];
      const before = warp ? cells[row - 1]?.[end] : cells[row][end - 1];
      const after = warp ? cells[row + 1]?.[end] : cells[row][end + 1];
      strand(context, end * unit, row * unit, unit, color, warp, before?.warp === warp, after?.warp === warp);
    }
  }
}
