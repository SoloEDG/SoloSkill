import { FILM_FPS } from '../../../shared/timeline'
import { clip } from '../model/clip'
import { performer } from './figure'
import { floor, station } from './station'

export function drawFrame(context: CanvasRenderingContext2D, seconds: number) {
  const time = Math.min(clip.duration, Math.floor(seconds * FILM_FPS) / FILM_FPS)
  const { width, height } = clip
  const shift = 16 + time * 36
  context.save()
  station(context, time, shift)
  floor(context, time, shift)
  performer(context, time)

  const vignette = context.createRadialGradient(465, 258, 170, 465, 258, 561)
  vignette.addColorStop(0, '#15212200')
  vignette.addColorStop(1, '#05080aa1')
  context.fillStyle = vignette
  context.fillRect(0, 0, width, height)

  context.fillStyle = '#0b1118'
  context.fillRect(0, 0, width, 28)
  context.fillRect(0, height - 28, width, 28)
  context.restore()
}
