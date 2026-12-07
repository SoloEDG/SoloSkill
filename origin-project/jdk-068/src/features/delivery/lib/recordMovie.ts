import { FILM_FPS } from '../../../shared/timeline'
import { clip, drawFrame } from '../../footage'
import { toAudioBuffer } from '../../props'

export async function recordMovie(samples: Float32Array, mimeType: string, onProgress: (progress: number) => void) {
  const screen = document.createElement('canvas')
  screen.width = clip.width
  screen.height = clip.height
  const picture = screen.getContext('2d')
  if (!picture) throw new Error('无法创建导出画面。')

  const context = new AudioContext()
  const audioOutput = context.createMediaStreamDestination()
  const source = context.createBufferSource()
  source.buffer = toAudioBuffer(context, samples)
  source.connect(audioOutput)
  const stream = screen.captureStream(FILM_FPS)
  const tracks = [...stream.getVideoTracks(), ...audioOutput.stream.getAudioTracks()]
  const chunks: Blob[] = []
  let interval = 0
  try {
    await context.resume()
    if (context.state !== 'running') throw new Error('音频设备未开启。')
    const recorder = new MediaRecorder(new MediaStream(tracks), {
      mimeType,
      videoBitsPerSecond: 3_200_000,
      audioBitsPerSecond: 128_000,
    })
    drawFrame(picture, 0)
    const result = new Promise<Blob>((resolve, reject) => {
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data) }
      recorder.onerror = () => reject(new Error('成片编码失败，请重试。'))
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: recorder.mimeType })
        if (blob.size) resolve(blob)
        else reject(new Error('未收到编码数据，请重试。'))
      }
    })
    recorder.start(300)
    const anchor = context.currentTime
    source.start(anchor)
    interval = window.setInterval(() => {
      const elapsed = Math.min(clip.duration, context.currentTime - anchor)
      drawFrame(picture, elapsed)
      onProgress(elapsed / clip.duration)
      if (elapsed >= clip.duration && recorder.state === 'recording') {
        recorder.stop()
        window.clearInterval(interval)
      }
    }, 1000 / FILM_FPS)
    return await result
  } finally {
    window.clearInterval(interval)
    tracks.forEach((track) => track.stop())
    await context.close()
  }
}
