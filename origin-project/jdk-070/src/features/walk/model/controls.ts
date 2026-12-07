import type {Move} from '../../../shared/document'
export const keyActions: Record<string, Move> = {ArrowUp:'forward',ArrowDown:'back',ArrowLeft:'left',ArrowRight:'right',' ':'mail'}
export const actionNames: Record<Move,string> = {forward:'前进一步',back:'后退一步',left:'向左换道',right:'向右换道',mail:'投信'}
