import type {Stroke} from '../../../shared/document'
export function pointInCanvas(canvas:HTMLCanvasElement,event:{clientX:number;clientY:number}) {
 const box=canvas.getBoundingClientRect()
 return {x:Math.max(0,Math.min(300,(event.clientX-box.left)*300/box.width)),y:Math.max(0,Math.min(300,(event.clientY-box.top)*300/box.height))}
}
export function appendPoint(stroke:Stroke,point:{x:number;y:number}):Stroke {
 const previous=stroke.points.at(-1)
 if(previous&&Math.hypot(point.x-previous.x,point.y-previous.y)<1)return stroke
 return {...stroke,points:[...stroke.points,point]}
}
