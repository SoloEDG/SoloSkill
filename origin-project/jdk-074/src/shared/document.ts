export interface Vec3 {x:number;y:number;z:number}
export interface Mirror {kind:'cylinder'|'cone';radius:number;height:number;x:number;y:number}
export interface Viewpoint {height:number;distance:number;azimuth:number}
export interface Stroke {points:{x:number;y:number}[];color:string;width:number}
export interface Drawing {preset:'orbit'|'bird'|'type';strokes:Stroke[]}
export interface Hit {point:Vec3;normal:Vec3;paper:Vec3|null}
export interface RayCell {x:number;y:number;px:number;py:number;valid:boolean}
export interface Mapping {width:number;height:number;cells:RayCell[];bounds:{left:number;top:number;right:number;bottom:number};coverage:number}
export const paperMm=420
export const paperPixels=720
