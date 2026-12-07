import type {Move} from '../../../shared/document'
import {actionNames} from '../model/controls'
const moves=[['←','left'],['↑','forward'],['↓','back'],['→','right']] as const
export function WalkControls({spend,disabled}:{spend:(move:Move)=>void;disabled:boolean}) {
  return <div className="keypad" aria-label="行走控制">{moves.map(([key,action])=>
    <button key={action} aria-label={actionNames[action]} disabled={disabled} onClick={()=>spend(action)}>{key}</button>
  )}</div>
}
