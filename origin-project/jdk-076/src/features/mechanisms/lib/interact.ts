import type {World} from '../../../shared/world'
import {equal} from '../../../shared/world'
import {activePlate,isGate,isGoal,unlocked} from '../model/status'
export const blockedGate=(world:World,point:World['player'])=>isGate(point)&&!unlocked(world)
export function interact(world:World):{frame:World;event:string;accepted:boolean} {
  const {player,cargo,holding}=world
  const index=activePlate(player)
  if(index>=0&&!world.plates[index]){
    const plates=world.plates.map((on,i)=>on||i===index)
    return {frame:{...world,plates},accepted:true,event:plates.every(Boolean)?'两处触点接通，W 2 的门已打开':'已接通当前切片触点'}
  }
  if(holding){
    const done=isGoal(player)&&unlocked(world)
    return {frame:{...world,holding:false,cargo:player,done},event:done?'已交付邮匣':'邮匣已放在当前位置',accepted:true}
  }
  if(equal(player,cargo))return {frame:{...world,holding:true},event:'已携带邮匣',accepted:true}
  return {frame:world,event:'当前位置没有可用机关或邮匣',accepted:false}
}
