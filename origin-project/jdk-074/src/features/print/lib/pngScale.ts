function crc32(bytes:Uint8Array<ArrayBuffer>) {
 let crc=0xffffffff
 for(const byte of bytes){
  crc^=byte
  for(let bit=0;bit<8;bit++) crc=(crc>>>1)^((crc&1)?0xedb88320:0)
 }
 return (crc^0xffffffff)>>>0
}
export async function withPhysicalScale(blob:Blob,pixelsPerMeter:number) {
 const bytes=new Uint8Array(await blob.arrayBuffer())
 const view=new DataView(bytes.buffer)
 const pixels=Math.round(pixelsPerMeter)
 const unitChunk=new Uint8Array(21)
 const meta=new DataView(unitChunk.buffer)
 meta.setUint32(0,9)
 unitChunk.set([112,72,89,115],4)
 meta.setUint32(8,pixels);meta.setUint32(12,pixels);unitChunk[16]=1
 meta.setUint32(17,crc32(unitChunk.subarray(4,17)))
 const chunks:Uint8Array<ArrayBuffer>[]=[bytes.subarray(0,8)]
 for(let offset=8;offset<bytes.length;){
  const next=offset+view.getUint32(offset)+12
  const kind=view.getUint32(offset+4)
  if(kind!==0x70485973)chunks.push(bytes.subarray(offset,next))
  if(kind===0x49484452)chunks.push(unitChunk)
  offset=next
 }
 return new Blob(chunks,{type:'image/png'})
}
