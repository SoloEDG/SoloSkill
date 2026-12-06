import type {Folio} from '../../../shared/document';

export const folios:Folio[]=[
  {id:'b',title:'残页 乙',subtitle:'朱栏双行 · 下缘水蚀',symbol:'灯',hiddenBand:'ultraviolet',
    target:{x:480,y:270,width:91,height:103},originalShift:{x:7,y:-5},companion:'其后乃归',
    visibleLines:['潮退旧汀，石阶未没。','□□□□，舟人候明。','半行漫漶，墨迹重叠。']},
  {id:'c',title:'残页 丙',subtitle:'折痕横贯 · 上缘缺损',symbol:'归',hiddenBand:'infrared',
    target:{x:480,y:270,width:91,height:103},originalShift:{x:-6,y:4},companion:'终章归处',
    visibleLines:['风静夜深，渡口无人。','残行失字，后附小记。','□□□□，旧路复明。']},
  {id:'a',title:'残页 甲',subtitle:'纸面覆写 · 侧缘纤维外露',symbol:'潮',hiddenBand:'infrared',
    target:{x:480,y:270,width:91,height:103},originalShift:{x:8,y:6},companion:'其后见灯',
    visibleLines:['海上初行，未见归岸。','□□先至，石门始开。','后人覆记，旧字仍存。']},
];
export function folioById(id:string) {return folios.find(f=>f.id===id)??folios[0];}
