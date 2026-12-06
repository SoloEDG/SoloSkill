import assert from 'node:assert/strict';
import {loadLevel,evaluate} from '../../origin-project/jdk-066/src/features/goals';
import {transport} from '../../origin-project/jdk-066/src/features/grains';
import {gateSolids,switchGate} from '../../origin-project/jdk-066/src/features/gates';
import {key} from '../../origin-project/jdk-066/src/shared/grid';
const level=loadLevel(1);
const gates=level.gates.map(g=>({...g,open:true}));
let grains=level.grains;
const solid=new Set([...level.walls,...gateSolids(gates)].map(key));
assert.ok(grains.every(g=>!solid.has(key(g))));
for(let tick=0;tick<100;tick++){
 const result=transport(grains,solid,'down',tick);
 grains=result.grains;
 assert.equal(grains.length,84);
 assert.equal(new Set(grains.map(key)).size,84);
 assert.ok(grains.every(g=>!solid.has(key(g))));
}
const state={level,grains,gates,gravity:'down' as const,tick:100,moved:0,running:false,solved:false,history:[]};
const down=evaluate(state);
console.log('settled',down.counts.map(c=>[c.count,c.foreign]));
assert.ok(down.success);
for(let tick=100;tick<220;tick++) grains=transport(grains,solid,'up',tick).grains;
assert.equal(evaluate({...state,grains}).counts.reduce((s,b)=>s+b.count,0),0);
const occupied=[{id:999,color:'coral' as const,x:12,y:18}];
assert.equal(switchGate(gates,'A',occupied).gates[0].open,true);
console.log('84 particles conserved, no wall overlap, correct bins filled, reverse flow leaves bins, occupied gate refuses closure');
