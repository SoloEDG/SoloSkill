import { clip } from '../model/clip'

function oval(context: CanvasRenderingContext2D, x: number, y: number, rx: number, ry: number, color: string) {
  context.fillStyle = color
  context.beginPath()
  context.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2)
  context.fill()
}

function stroke(context: CanvasRenderingContext2D, points: number[], color: string, width: number) {
  context.strokeStyle = color
  context.lineWidth = width
  context.lineCap = 'round'
  context.lineJoin = 'round'
  context.beginPath()
  context.moveTo(points[0], points[1])
  for (let index = 2; index < points.length; index += 2) {
    context.lineTo(points[index], points[index + 1])
  }
  context.stroke()
}

function parcel(context: CanvasRenderingContext2D, x: number, y: number, tilt: number) {
  context.save()
  context.translate(x, y)
  context.rotate(tilt)
  context.fillStyle = '#ad8158'
  context.fillRect(-20, -18, 39, 35)
  context.fillStyle = '#d9b276'
  context.fillRect(-20, -18, 39, 6)
  context.fillStyle = '#e4c185'
  context.fillRect(-3, -18, 5, 35)
  context.fillStyle = '#825b42'
  context.fillRect(-20, 12, 39, 5)
  context.restore()
}

function walkCycle(time: number) {
  const beats = clip.cues.filter((cue) => cue.tool === 'step')
  const next = beats.findIndex((beat) => beat.time > time)
  if (next < 1) return next < 0 ? beats.length : time / beats[0].time
  return next + (time - beats[next - 1].time) / (beats[next].time - beats[next - 1].time)
}

export function performer(context: CanvasRenderingContext2D, time: number) {
  const x = 365 + (time / 12) * 180
  const phase = walkCycle(time) * Math.PI
  const swing = Math.sin(phase)
  const bob = -Math.abs(swing) * 7
  const dropping = time >= 7 && time <= 8.2
  const stoop = dropping ? Math.sin((time - 7) / 1.2 * Math.PI) * 24 : 0
  oval(context, x + 8, 454, 80, 10, '#111a1d75')
  oval(context, x + 9, 453, 55, 6, '#111a1d65')
  context.save()
  context.translate(x, 446)
  if (time >= 7.04 && time < 8.07) {
    const travel = Math.min(1, (time - 7.04) / 0.34)
    parcel(context, 49, -126 + travel * travel * 107, 0.25 + travel * 0.3)
  }
  const stride = swing * 32
  stroke(context, [-12, -95 + bob + stoop, -stride * 0.56, -48, -stride, -8], '#273134', 18)
  stroke(context, [-stride - 5, -6, -stride + 15, -5], '#242629', 12)
  stroke(context, [8, -94 + bob + stoop, stride * 0.57, -46, stride, -7], '#303f41', 20)
  stroke(context, [stride - 7, -5, stride + 15, -4], '#232628', 13)
  stroke(context, [6, -92 + bob + stoop, stride * 0.56, -46, stride, -11], '#596462', 2)

  context.translate(0, bob + stoop)
  context.rotate(stoop * 0.011)
  context.fillStyle = '#9c573e'
  context.beginPath()
  context.moveTo(-22, -181)
  context.quadraticCurveTo(-2, -203, 18, -178)
  context.quadraticCurveTo(29, -157, 24, -134)
  context.lineTo(32 - swing * 5, -89)
  context.quadraticCurveTo(4, -82, -30 - swing * 8, -97)
  context.lineTo(-21, -158)
  context.fill()
  context.fillStyle = '#713b32'
  context.beginPath()
  context.moveTo(-22, -177)
  context.lineTo(-7, -186)
  context.lineTo(-10, -95)
  context.lineTo(-30 - swing * 8, -97)
  context.fill()
  stroke(context, [12, -170, 13, -109, 17, -92], '#c18153', 2)
  stroke(context, [11, -164, 22 + swing * 6, -141, 33 + swing * 7, -121], '#bd774d', 17)
  oval(context, 36 + swing * 7, -121, 7, 7, '#c99468')
  oval(context, 2, -194, 27, 30, '#8f513b')
  oval(context, 10, -201, 20, 24, '#b67651')
  oval(context, 18, -191, 13, 18, '#bd8969')
  stroke(context, [26, -195, 29, -193, 27, -190], '#684d46', 2)
  stroke(context, [-16, -200, -3, -216, 18, -213, 36, -205], '#3e4542', 9)
  stroke(context, [-9, -210, 4, -216, 18, -214], '#6c6e5c', 2)
  if (time < 7.04 || time >= 8.07) parcel(context, 49 + swing * 7, -119, swing * 0.13)
  context.restore()
}
