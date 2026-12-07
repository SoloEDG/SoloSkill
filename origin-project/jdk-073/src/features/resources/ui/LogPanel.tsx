import type {Log} from '../../../shared/document'
import {timeLabel} from '../../hive'
export function LogPanel({logs}:{logs:Log[]}) {
  return <section className="logPanel"><h2>采集手记</h2><ol>{logs.slice(-6).reverse().map((log,index)=><li key={logs.length-index}><time>{timeLabel(log.at)}</time><span>{log.text}</span></li>)}</ol></section>
}
