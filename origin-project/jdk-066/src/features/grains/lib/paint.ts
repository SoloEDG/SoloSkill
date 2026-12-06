import type { Session } from '../../../shared/types';
import { WIDTH,HEIGHT } from '../../../shared/grid';

export function paint(ctx:CanvasRenderingContext2D,session:Session) {
  const s=16,w=WIDTH*s,h=HEIGHT*s;
  ctx.clearRect(0,0,w,h);
  ctx.fillStyle='#122c3b';ctx.fillRect(0,0,w,h);
  ctx.strokeStyle='#99c0cd0a';ctx.lineWidth=.5;
  for(let x=0;x<w;x+=s){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}
  for(const bin of session.level.bins) {
    ctx.fillStyle=bin.color==='coral'?'#f28e6b19':'#7ec7f21c';
    ctx.fillRect(bin.x*s,bin.y*s,bin.width*s,bin.height*s);
    ctx.fillStyle=bin.color==='coral'?'#ffc3a3':'#b7e5ff';ctx.font='12px sans-serif';
    ctx.fillText(bin.label,bin.x*s+10,(bin.y+1)*s);
    ctx.strokeStyle=bin.color==='coral'?'#d6906c':'#74b2d0';ctx.setLineDash([4,5]);ctx.strokeRect(bin.x*s+3,bin.y*s+3,bin.width*s-6,bin.height*s-6);ctx.setLineDash([]);
  }
  for(const wall of session.level.walls) {
    ctx.fillStyle='#62818c';ctx.fillRect(wall.x*s,wall.y*s,s,s);
    ctx.fillStyle='#94b0b9';ctx.fillRect(wall.x*s,wall.y*s,s,2);
  }
  for(const gate of session.gates)for(const p of gate.cells) {
    ctx.fillStyle=gate.open?'#d0b57333':'#f3ce7a';
    ctx.fillRect(p.x*s+1,p.y*s+1,s-2,s-2);
    if(gate.open){ctx.strokeStyle='#f3ce7a';ctx.strokeRect(p.x*s+4,p.y*s+4,s-8,s-8);}
  }
  for(const grain of session.grains) {
    ctx.beginPath();ctx.arc((grain.x+.5)*s,(grain.y+.5)*s,6.6,0,Math.PI*2);
    ctx.fillStyle=grain.color==='coral'?'#f29673':'#8cccea';ctx.fill();
    ctx.fillStyle='#ffffff63';ctx.beginPath();ctx.arc((grain.x+.35)*s,(grain.y+.32)*s,2,0,Math.PI*2);ctx.fill();
  }
  const angle={down:Math.PI/2,left:Math.PI,up:-Math.PI/2,right:0}[session.gravity];
  ctx.save();ctx.translate(w/2,14*s);ctx.rotate(angle);
  ctx.strokeStyle='#d4e9f1';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(-18,0);ctx.lineTo(18,0);ctx.lineTo(10,-7);ctx.moveTo(18,0);ctx.lineTo(10,7);ctx.stroke();ctx.restore();
}
