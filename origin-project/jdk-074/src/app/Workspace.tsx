import {OriginalPanel} from '../features/original'
import {MirrorPanel} from '../features/mirror'
import {ViewPanel} from '../features/viewpoint'
import {MappingPanel} from '../features/mapping'
import {PrintPanel} from '../features/print'
import {useStudio} from './useStudio'
export function Workspace() {
 const studio=useStudio()
 return <main><header className="mast"><div><small>ANAMORPHIC PRINT LAB</small><h1>镜中图室</h1></div><button onClick={studio.reset}>重置实验</button></header>
 <div className="workspace"><aside><OriginalPanel drawing={studio.drawing} update={studio.setDrawing}/><div className="parameterGrid"><MirrorPanel mirror={studio.mirror} update={studio.setMirror}/><ViewPanel view={studio.view} update={studio.setView} locked={studio.locked} toggleLock={studio.toggleLock}/></div></aside>
 <div className="result"><MappingPanel paper={studio.paper} preview={studio.preview} mirror={studio.mirror} mapping={studio.mapping}/><PrintPanel paper={studio.paper} mirror={studio.mirror} view={studio.designView}/></div></div>
 </main>
}
