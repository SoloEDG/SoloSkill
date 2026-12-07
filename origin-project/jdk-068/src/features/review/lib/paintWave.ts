export function paintWave(canvas: HTMLCanvasElement, samples: Float32Array, color: string) {
  const context = canvas.getContext('2d')
  if (!context) return
  const { width, height } = canvas
  context.clearRect(0, 0, width, height)
  context.fillStyle = color
  const bucketSize = Math.ceil(samples.length / (width / 3))
  for (let x = 0; x < width; x += 3) {
    const start = Math.floor(x / 3) * bucketSize
    const end = Math.min(start + bucketSize, samples.length)
    let peak = 0
    for (let i = start; i < end; i++) peak = Math.max(peak, Math.abs(samples[i]))
    const bar = Math.max(1, Math.sqrt(peak) * height * 0.84)
    context.fillRect(x, (height - bar) / 2, 2, bar)
  }
}
