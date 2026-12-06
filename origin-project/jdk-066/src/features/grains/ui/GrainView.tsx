import { useRef,useEffect } from 'react';
import type { Session } from '../../../shared/types';
import { WIDTH,HEIGHT } from '../../../shared/grid';
import { paint } from '../lib/paint';

export function GrainView({session}:{session:Session}) {
  const ref=useRef<HTMLCanvasElement>(null);
  useEffect(()=>{
    const ctx=ref.current?.getContext('2d');
    if(ctx)paint(ctx,session);
  },[session]);
  return <canvas ref={ref} width={WIDTH*16} height={HEIGHT*16} aria-label="重力沙漏颗粒与计量仓"/>;
}
