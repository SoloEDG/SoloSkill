import type {Flower} from '../../../shared/document'
export function FlowerList({flowers}:{flowers:Flower[]}) {
  return <section className="flowerList"><div className="sectionHead"><h2>花源采集</h2><span>每次最多采 18 单位</span></div>
    {flowers.map(flower=><div key={flower.id} className="flowerRow">
      <i style={{background:flower.verified?flower.color:'#d2d7c7'}}/>
      <div><b>{flower.verified?flower.name:'待验证花源'}</b><small>{flower.verified?flower.bearing+'° · '+flower.distance+' m':'根据舞蹈寻找真实落点'}</small></div>
      <span>{flower.verified?flower.nectar+' / '+flower.capacity:'—'}</span>
    </div>)}
  </section>
}
