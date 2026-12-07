const width = 960
const height = 540

function windows(context: CanvasRenderingContext2D, shift: number) {
  for (let index = 0; index < 7; index++) {
    const px = 103 + index * 222 - (shift * 0.8 % 222)
    context.fillStyle = '#163134'
    context.fillRect(px - 7, 107, 165, 193)
    const glass = context.createLinearGradient(0, 118, 0, 292)
    glass.addColorStop(0, '#28555a')
    glass.addColorStop(0.64, '#487b7a')
    glass.addColorStop(1, '#8b9990')
    context.fillStyle = glass
    context.fillRect(px, 114, 151, 173)
    context.fillStyle = '#78a7a1'
    context.fillRect(px + 3, 118, 143, 2)
    context.fillStyle = '#294748'
    for (const divider of [49, 100]) context.fillRect(px + divider, 114, 4, 173)
    context.fillRect(px, 208, 151, 4)
    context.fillStyle = '#50625a'
    for (let bar = 0; bar < 7; bar++) {
      const x = px + 5 + bar * 21
      const top = 262 - (bar * 17 + index * 41) % 32
      context.fillRect(x, top, 16, 287 - top)
    }
    context.fillStyle = '#263c38'
    context.fillRect(px - 12, 286, 177, 8)

    context.save()
    context.globalAlpha = 0.12
    context.fillStyle = '#e0caaa'
    context.beginPath()
    context.moveTo(px + 3, 293)
    context.lineTo(px + 144, 293)
    context.lineTo(px + 121, 510)
    context.lineTo(px - 88, 510)
    context.fill()
    context.restore()
  }
}

function columns(context: CanvasRenderingContext2D, shift: number) {
  const offset = shift % 275
  for (let index = 0; index < 6; index++) {
    const x = index * 275 - offset
    const beam = context.createLinearGradient(x, 0, x + 40, 0)
    beam.addColorStop(0, '#142527')
    beam.addColorStop(0.22, '#455753')
    beam.addColorStop(1, '#263a37')
    context.fillStyle = beam
    context.fillRect(x, 40, 38, 338)
    context.fillRect(x - 6, 84, 49, 17)
    context.fillRect(x - 5, 354, 48, 27)
    context.fillStyle = '#597069'
    context.fillRect(x + 8, 106, 2, 241)
    context.fillStyle = '#182829'
    context.fillRect(x - 3, 377, 45, 7)

    const lampX = x + 137
    context.fillStyle = '#1a2a2b'
    context.fillRect(lampX, 0, 2, 63)
    context.beginPath()
    context.moveTo(lampX - 3, 58)
    context.lineTo(lampX + 4, 58)
    context.lineTo(lampX + 17, 75)
    context.lineTo(lampX - 18, 75)
    context.fill()
    context.fillStyle = '#d4ab70'
    context.fillRect(lampX - 14, 75, 28, 3)

    const light = context.createRadialGradient(lampX, 76, 2, lampX, 78, 63)
    light.addColorStop(0, '#eabf72a1')
    light.addColorStop(1, '#eabf7200')
    context.fillStyle = light
    context.fillRect(lampX - 66, 69, 132, 79)
  }
}

export function station(context: CanvasRenderingContext2D, time: number, shift: number) {
  const ambient = context.createLinearGradient(0, 0, 0, height)
  ambient.addColorStop(0, '#172d30')
  ambient.addColorStop(0.26, '#345254')
  ambient.addColorStop(0.66, '#57706a')
  ambient.addColorStop(1, '#283f3a')
  context.fillStyle = ambient
  context.fillRect(0, 0, width, height)
  context.fillStyle = '#a4a08a1a'
  for (let y = 96; y < 395; y += 34) context.fillRect(0, y, width, 1)
  context.fillStyle = '#142528'
  context.fillRect(0, 90, width, 9)
  context.fillStyle = '#294240'
  context.fillRect(0, 324, width, 72)
  context.fillStyle = '#73867b'
  context.fillRect(0, 324, width, 4)
  context.fillStyle = '#637970'
  context.fillRect(0, 376, width, 2)
  windows(context, shift)
  columns(context, shift)

  context.fillStyle = '#bcbda338'
  for (let index = 0; index < 87; index++) {
    const x = (index * 143.43 + time * (index % 3 + 2)) % width
    const y = (index * 37.81 + time * 3.6) % 397
    context.fillRect(x, y, index % 6 ? 1 : 2, 1)
  }
}

export function floor(context: CanvasRenderingContext2D, time: number, shift: number) {
  const material = Math.floor(time / 4)
  const ground = context.createLinearGradient(0, 393, 0, 540)
  const colors = [['#71877e', '#223939'], ['#7d6a55', '#312f28'], ['#637d82', '#28383f']][Math.min(2, material)]
  ground.addColorStop(0, colors[0])
  ground.addColorStop(1, colors[1])
  context.fillStyle = ground
  context.fillRect(0, 397, width, height - 397)
  context.fillStyle = '#afae9544'
  context.fillRect(0, 397, width, 3)
  for (let index = 0; index < 22; index++) {
    const x = index * 104 - 340 - shift % 104
    context.strokeStyle = index % 3 === 0 ? '#2526227f' : '#222c2950'
    context.beginPath()
    context.moveTo((x - 480) * 0.5 + 480, 397)
    context.lineTo(x, 540)
    context.stroke()
  }
  for (const y of [414, 445, 483, 538]) {
    context.fillStyle = '#171e205d'
    context.fillRect(0, y, width, 2)
    context.fillStyle = '#d9c09c31'
    context.fillRect(0, y - 1, width, 1)
  }
}
