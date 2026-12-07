import type {Environment,Seed} from '../../../shared/document'
export function attachment(q:number,r:number,environment:Environment,seed:Seed) {
  const x=q+r/2, y=r*Math.sqrt(3)/2
  const angle=Math.atan2(y,x)-seed.rotation*Math.PI/180
  const temperature=environment.temperature
  const needle=temperature>-7
  const anisotropy=needle?Math.abs(Math.cos(angle-Math.PI/2))**12:Math.abs(Math.cos(3*angle))**10
  const isotropic=temperature<-19?.72:.055
  const direction=isotropic+(1-isotropic)*anisotropy
  const hash=Math.sin(q*93.9898+r*37.719+seed.noise*5.341)*43758.5453
  const irregularity=.88+.24*(hash-Math.floor(hash))
  return direction*irregularity*(needle?1.15:1)
}
