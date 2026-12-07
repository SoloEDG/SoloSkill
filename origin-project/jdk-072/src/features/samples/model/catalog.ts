import type {Timber} from '../../../shared/document'
const climate = [2.4,1.1,3.7,2.8,1.8,4.2,2.0,3.3,1.3,2.5,3.9,1.6,2.9,4.1,1.2,3.5,2.2,1.7,4.4,2.6,1.4,3.8,2.1,3.1,1.0,2.7,4.0,1.8,3.4,2.3,1.5,4.3,2.8,1.1,3.6,2.0,3.2,1.6,4.1,2.5,1.3,3.7,2.2,3.0,1.9,4.2,2.6,1.4]
function cut(first:number,count:number,scale:number,skip:number[] = []) {
  return Array.from({length:count},(_,index)=>index).filter(index=>!skip.includes(index)).map(index=>({width:climate[first-1170+index]*scale,observed:climate[first-1170+index]*scale,damage:false}))
}
export function catalog():Timber[] {
  return [
    {id:'A',name:'钟楼梁木',source:'锚定样本 · 树皮年 1197',color:'#9b5b27',rings:cut(1180,18,1),start:1180,missingAfter:[],fixed:true},
    {id:'B',name:'河岸栈柱',source:'一处极窄轮 · 外缘完好',color:'#47827b',rings:cut(1188,18,.85,[6]),start:1186,missingAfter:[],fixed:false},
    {id:'C',name:'旧仓门楣',source:'外缘三轮有虫蚀',color:'#b06b65',rings:cut(1196,17,1.18).map((r,i)=>({...r,damage:i>=14})),start:1193,missingAfter:[],fixed:false},
    {id:'D',name:'山寺屋椽',source:'早段样本 · 内缘残缺',color:'#657c9b',rings:cut(1174,16,.95),start:1175,missingAfter:[],fixed:false},
  ]
}
