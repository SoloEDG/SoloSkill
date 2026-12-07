import type { Tool } from '../../../shared/timeline'

export const tools = [
  { id: 'step', label: '脚步', choice: '鞋跟', hint: '随画面切换地面材质', key: 'A' },
  { id: 'cloth', label: '衣料', choice: '粗布', hint: '按住拖动，速度决定力度', key: 'S' },
  { id: 'drop', label: '落物', choice: '纸包', hint: '轻撞后带一声短促回弹', key: 'D' },
] as const satisfies ReadonlyArray<{ id: Tool; label: string; choice: string; hint: string; key: string }>

export const soundLengths: Record<Tool, number> = { step: 0.31, cloth: 0.145, drop: 0.67 }

export function toolForKey(key: string) {
  return tools.find((tool) => tool.key.toLowerCase() === key.toLowerCase())?.id
}
