import { useEffect } from 'react';
export function useClock(running:boolean,speed:number,step:()=>void) {
  useEffect(()=>{
    if(!running)return;
    const timer=setInterval(step,200/speed);
    return()=>clearInterval(timer);
  },[running,speed,step]);
}
