import type { LoomDocument, Side } from '../../../shared/document';
import { drawCloth } from '../../weave';
import { pixelsPerCrossing, sampleDimensions, sampleName } from '../model/sampleExport';

function download(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = window.document.createElement('a');
  link.download = name;
  link.href = url;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadSample(document: LoomDocument, side: Side) {
  const canvas = window.document.createElement('canvas');
  const { width, height } = sampleDimensions(document);
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('无法绘制织样');
  drawCloth(context, document, side, pixelsPerCrossing);
  const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/png'));
  if (!blob) throw new Error('无法生成 PNG');
  download(blob, sampleName(document.title, 'png', side));
}

export function downloadDraft(document: LoomDocument, side: Side) {
  const draft = { format: 'loomwork-draft', version: 1, ...document };
  download(new Blob([JSON.stringify(draft, null, 2)], { type: 'application/json' }), sampleName(document.title, 'json', side));
}
