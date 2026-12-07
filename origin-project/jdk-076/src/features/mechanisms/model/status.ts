import type {Point,World} from '../../../shared/world'
import {equal} from '../../../shared/world'
import {destination,gate,plates} from '../../map'
export function isGate(point:Point) {return equal(point,gate)}
export function isGoal(point:Point) {return equal(point,destination)}
export function unlocked(world:World) {return world.plates.length===plates.length&&world.plates.every(Boolean)}
export function activePlate(point:Point) {
  return plates.findIndex(plate=>equal(plate.position,point))
}
