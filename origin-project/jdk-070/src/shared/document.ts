export type Facing = 1 | -1
export type Lane = -1 | 0 | 1
export type Move = 'forward' | 'back' | 'left' | 'right' | 'mail'
export interface Pose { column: number; lane: Lane; facing: Facing }
export interface Mailbox extends Pose { id: string; name: string; color: string }
export interface Turnstile { id: string; name: string; from: number; to: number; lane: Lane; facing: Facing; key?: string }
export interface RouteStep { from: Pose; to: Pose; action: Move; seam: boolean; message: string; delivered: string[]; spent: number }
export interface Route { pose: Pose; delivered: string[]; spent: number; history: RouteStep[] }
