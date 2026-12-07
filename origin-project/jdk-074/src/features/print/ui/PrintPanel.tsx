import {useState} from 'react'
import type {Mirror,Viewpoint} from '../../../shared/document'
import {printable,downloadPng} from '../lib/exportSheet'
export function PrintPanel({paper,mirror,view}:{paper:HTMLCanvasElement;mirror:Mirror;view:Viewpoint}) {
 const [message,setMessage]=useState('')
 return <section className="print"><div><h2>打印输出</h2><p>含 20 mm 标尺、放镜中心与底面轮廓</p></div>
 <button className="primary" onClick={async()=>{try{await downloadPng(printable(paper,mirror,view));setMessage('图稿已导出 · 纸内 420 mm 按标尺等比打印')}catch(error){setMessage(String(error))}}}>下载打印 PNG ↗</button>
 <output aria-live="polite">{message}</output></section>
}
