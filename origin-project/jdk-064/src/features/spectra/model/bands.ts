import type {Band} from '../../../shared/document';
export const bands:{id:Band;name:string;wavelength:string;description:string}[]=[
  {id:'visible',name:'可见光',wavelength:'550 nm',description:'观察覆写与纸面形态'},
  {id:'infrared',name:'近红外',wavelength:'850 nm',description:'透过覆写，寻找残墨'},
  {id:'ultraviolet',name:'紫外荧光',wavelength:'365 nm',description:'区分纸面荧光与浅色墨'},
];
export function bandName(id:Band){return bands.find(b=>b.id===id)!.name;}
