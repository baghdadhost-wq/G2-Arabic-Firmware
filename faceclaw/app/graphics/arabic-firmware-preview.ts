/** Private /4 display-list encoder for offline emulator qualification only.
 * No BLE/OTA method, no device extension acceptance. Logical UTF-8.
 */
export type ArabicPreviewLine={text:string;right:number;baseline:number;clip?:{x:number;y:number;width:number;height:number}};
function u16(v:number):number[]{if(!Number.isInteger(v)||v<0||v>65535)throw Error("u16");return [v&255,v>>>8];}
function s16(v:number):number[]{if(!Number.isInteger(v)||v< -32768||v>32767)throw Error("s16");return u16(v&65535);}
function payload(text:string):number[]{
  const a:number[]=[];let count=0;
  for(const ch of text){
    const c=ch.codePointAt(0)!;count++;
    const allowed=(c>=0x621&&c<=0x63a)||(c>=0x640&&c<=0x652)||(c>=0x660&&c<=0x669)||(c>=0x6f0&&c<=0x6f9)||[0x60c,0x61b,0x61f,0x66b,0x66c].includes(c)||/^[A-Za-z0-9 .,;:/+!?()-]$/.test(ch);
    if(!allowed)throw Error("unsupported preview character");
    if(c<128)a.push(c);else a.push(0xc0|(c>>6),0x80|(c&63));
  }
  if(!count||count>64||a.length>128)throw Error("preview text bound");
  return a;
}
export function encodeArabicPreview(lines:readonly ArabicPreviewLine[],clear=0):Uint8Array{
  if(!Number.isInteger(clear)||clear<0||clear>15||lines.length>64)throw Error("preview bound");
  const bytes=[...u16(lines.length+1),...u16(3),9,0,clear];
  for(const line of lines){
    const text=payload(line.text);
    const c=line.clip;
    const op=[11,c?4:0,...(c?[...s16(c.x),...s16(c.y),...u16(c.width),...u16(c.height)]:[]),...s16(line.right),...s16(line.baseline),text.length,...text];
    bytes.push(...u16(op.length),...op);
  }
  return Uint8Array.from(bytes);
}
