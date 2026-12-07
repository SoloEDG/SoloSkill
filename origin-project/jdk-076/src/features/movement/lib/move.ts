import type {Entry,Move,World} from '../../../shared/world'
import {shifted} from '../../../shared/world'
import {passable} from '../../map'
import {blockedGate} from '../../mechanisms'
export function move(world:World,command:Move):Entry {
  const next=shifted(world.player,command)
  const crossing=command.axis==='w'
  if(!passable(next)||blockedGate(world,next)){
    const event=blockedGate(world,next)?'联锁门尚未打开':crossing
      ?world.holding?'跨切片受阻，目标格无法容纳邮匣':'跨切片受阻，目标格不存在'
      :'目标格不可通行'
    return {frame:world,event,accepted:false,axis:command.axis}
  }
  const frame={...world,player:next,cargo:world.holding?next:world.cargo}
  return {frame,event:crossing?`W ${world.player.w} → W ${next.w}`:`移动至 ${next.x}, ${next.y}, ${next.z}`,accepted:true,axis:command.axis}
}
