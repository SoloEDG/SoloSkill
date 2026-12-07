export interface Cell {q:number;r:number;neighbors:number[];edge:boolean}
export interface Seed {shape:'hexagon'|'needle';rotation:number;noise:number}
export interface Environment {temperature:number;humidity:number}
export interface Crystal {
  tick:number
  vapor:Float32Array
  deposit:Float32Array
  frozen:Uint8Array
  birth:Uint16Array
}
export interface Stage extends Environment {tick:number}
export interface Experiment {
  id:number
  name:string
  seed:Seed
  environment:Environment
  history:Stage[]
  crystal:Crystal
}
export interface Record {
  name:string
  experiment:Experiment
  cells:number
}
