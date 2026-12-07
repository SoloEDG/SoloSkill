import { useState } from 'react';
import { ArrowDownToLine, FileImage, FileJson2 } from 'lucide-react';
import type { LoomDocument, Side } from '../../../shared/document';
import { downloadDraft, downloadSample } from '../lib/sampleFiles';
import { sampleDimensions } from '../model/sampleExport';

export function ExportPanel({ document, side }: { document: LoomDocument; side: Side }) {
  const [status, setStatus] = useState<'idle' | 'saving' | 'failed'>('idle');
  const { width, height } = sampleDimensions(document);

  async function savePng() {
    setStatus('saving');
    try {
      await downloadSample(document, side);
      setStatus('idle');
    } catch {
      setStatus('failed');
    }
  }

  return (
    <section className="panel export-panel" aria-labelledby="export-heading">
      <header className="panel-head">
        <div><p className="kicker">EXPORT</p><h2 id="export-heading">织样导出</h2></div>
        <ArrowDownToLine size={18} aria-hidden="true" />
      </header>
      <button className="export-action" type="button" disabled={status === 'saving'} onClick={() => void savePng()}>
        <FileImage size={17} />
        <span><strong>当前{side === 'face' ? '正面' : '反面'} PNG</strong><small>{width} × {height} px</small></span>
        <ArrowDownToLine size={15} />
      </button>
      <button className="export-action" type="button" onClick={() => downloadDraft(document, side)}>
        <FileJson2 size={17} />
        <span><strong>提花指令 JSON</strong><small>经线、纬色与逐行抬起位置</small></span>
        <ArrowDownToLine size={15} />
      </button>
      {status === 'failed' && <p role="alert">织样导出失败，请重试。</p>}
    </section>
  );
}
