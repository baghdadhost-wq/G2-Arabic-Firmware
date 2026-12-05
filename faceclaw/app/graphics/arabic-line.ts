/** Strict decoder for a monochrome contextual line. Bounded allocations. */
export type ArabicLine = {top:number;width:number;height:number;coverage:Uint8Array};
export function decodeArabicLine(bytes: Uint8Array): ArabicLine | null {
  if (bytes.length < 6) return null;
  const u16=(i:number)=>bytes[i]! | bytes[i+1]!<<8;
  const top=(u16(0)<<16)>>16, width=u16(2), height=u16(4);
  if (!width || !height || width>2048 || height>256 || top>0 || top < -256 ||
      bytes.length!==6+width*height) return null;
  return {top,width,height,coverage:bytes.slice(6)};
}
