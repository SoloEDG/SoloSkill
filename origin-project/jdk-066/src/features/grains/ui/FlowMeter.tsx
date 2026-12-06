import type { Grain } from '../../../shared/types';

export function FlowMeter({ moved, grains, tick }: { moved: number; grains: Grain[]; tick: number }) {
  const coral = grains.filter(p => p.color === 'coral').length;
  return (
    <div className="flow-strip">
      <span>珊瑚 <strong>{coral}</strong></span>
      <span>蓝砂 <strong>{grains.length - coral}</strong></span>
      <span>本拍移动 <strong>{moved}</strong></span>
      <span>拍数 <strong>{tick}</strong></span>
    </div>
  );
}
