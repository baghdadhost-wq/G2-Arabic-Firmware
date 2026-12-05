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

/** Crop transparent vertical padding before sending a raster to the glasses.
 * Keep the original advance width and baseline. A blank raster has no draw.
 * Quantized ink bounds, rather than raw alpha, match the 4-bit display.
 */
export function visibleArabicRows(line: ArabicLine): {top:number; first:number; height:number} | null {
  let first=0,last=line.height-1;
  const hasInk=(row:number)=>{
    for(let x=0;x<line.width;x++) if(line.coverage[row*line.width+x]!>=9) return true;
    return false;
  };
  while(first<=last&&!hasInk(first)) first++;
  if(first>last) return null;
  while(last>first&&!hasInk(last)) last--;
  return {top:line.top+first,first,height:last-first+1};
}
