import type { Level } from '../../../shared/types';
import { containerWalls,initialBins } from '../../container';
import { initialGates } from '../../gates';
import { seedGrains } from '../../grains';

export function loadLevel(id:number):Level {
  const name=['双仓分流','倾转再分配','封存回流'][id-1];
  const story=['让两种砂各回本仓。先放流，再用闸门锁住已到位的砂。','两种砂的初始位置交换了。用倾转将它们送回各自的计量仓。','定量收集后关闸，转向检验计量仓是否仍达标。'][id-1];
  const bins=initialBins.map(bin=>({...bin,target:id===3?38:32}));
  return {id,name,story,walls:containerWalls(),gates:initialGates(),bins,grains:seedGrains(id)};
}
