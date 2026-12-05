import { containsRtl, paragraphDirection, shapeArabic, visualOrderWithIndices } from "../../graphics/rtl-text";
import { isCombiningMark } from "../../graphics/textwrap";
import type { TokenizedScript } from "./script-tracker";

export type LayoutSpan = { tokenIndex: number; x: number; width: number; text: string };
export type LayoutLine = { spans: LayoutSpan[] };
type Font = { measureText(text: string): number; usesContextualWrap?(text: string): boolean };
type Piece = { tokenIndex: number; text: string; gap: boolean };
type Direction = "ltr" | "rtl";

/** Join marks with their base and keep a lam-alef pair intact at a hard break. */
function clusters(word: string): string[] {
  const result: string[] = [];
  for (const ch of word) {
    const cp = ch.codePointAt(0)!;
    const previous = result[result.length - 1];
    if (previous && (isCombiningMark(cp) || cp === 0x200c || cp === 0x200d
      || (previous.codePointAt(0) === 0x644 && [0x622,0x623,0x625,0x627].includes(cp)
        && [...previous].slice(1).every(c => isCombiningMark(c.codePointAt(0)!))))) {
      result[result.length - 1] = previous + ch;
    } else result.push(ch);
  }
  return result;
}
function invisible(cp: number): boolean {
  return cp === 0x200c || cp === 0x200d || cp === 0x200e || cp === 0x200f
    || (cp >= 0x202a && cp <= 0x202e) || (cp >= 0x2066 && cp <= 0x2069);
}
function render(pieces: readonly Piece[], font: Font, direction: Direction, maxWidth: number): {line:LayoutLine;width:number} {
  const owners: number[] = [];
  const chars: string[] = [];
  for (const piece of pieces) {
    if (piece.gap && chars.length) {chars.push(" ");owners.push(-1);}
    for (const ch of shapeArabic(piece.text)) {chars.push(ch);owners.push(piece.tokenIndex);}
  }
  const runs: {tokenIndex:number;text:string}[] = [];
  for (const {cp,index} of visualOrderWithIndices(chars.join(""), direction)) {
    if (invisible(cp)) continue;
    const owner = owners[index]!;
    const previous = runs[runs.length - 1];
    const ch = String.fromCodePoint(cp);
    if (previous && previous.tokenIndex === owner) previous.text += ch;
    else runs.push({tokenIndex:owner,text:ch});
  }
  // Use the logical token when the visual run is exactly one complete pure
  // Arabic fragment. Preserve the independent bidi/token ordering and use
  // legacy visual runs for mixed tokens, punctuation and ambiguous splits.
  const pieceByToken=new Map(pieces.map(piece=>[piece.tokenIndex,piece.text]));
  const counts=new Map<number,number>();
  for(const run of runs) counts.set(run.tokenIndex,(counts.get(run.tokenIndex)??0)+1);
  for(const run of runs){
    const logical=pieceByToken.get(run.tokenIndex);
    if(logical && counts.get(run.tokenIndex)===1 && /^[\u0621-\u063a\u0641-\u065f\u0670-\u06d3]+$/u.test(logical)
      && font.usesContextualWrap?.(logical)) run.text=logical;
  }
  const widths = runs.map(run => Math.max(0,font.measureText(run.text)));
  const width = widths.reduce((sum,w) => sum+w,0);
  let x = direction === "rtl" ? Math.max(0,maxWidth-width) : 0;
  const spans: LayoutSpan[] = [];
  runs.forEach((run,i) => {
    const w=widths[i]!;
    if (run.tokenIndex >= 0) spans.push({tokenIndex:run.tokenIndex,x,width:w,text:run.text});
    x+=w;
  });
  return {line:{spans},width};
}

/** Preserve logical token IDs while drawing RTL paragraphs visually. Re-shape each
 * hard-wrapped fragment independently. Plain LTR paragraphs retain legacy spacing
 * and overflow behavior; no full Unicode bidi or native mark placement claim. */
export function layoutScript(script: TokenizedScript, font: Font, maxWidth: number): {lines:LayoutLine[];wordLines:number[]} {
  const lines: LayoutLine[] = [];
  const wordLines: number[] = [];
  const tokens=script.tokens;
  let start=0;
  let previousParagraph=-1;
  const remember=(tokenIndex:number) => {
    const word=tokens[tokenIndex]!.wordIndex;
    if (word>=0 && wordLines[word]===undefined) wordLines[word]=lines.length;
  };
  const spaceWidth=font.measureText(" ");
  while (start<tokens.length) {
    const paragraph=tokens[start]!.paragraph;
    let end=start+1;
    while(end<tokens.length && tokens[end]!.paragraph===paragraph)end++;
    for(let blank=previousParagraph+1;previousParagraph>=0&&blank<paragraph;blank++)lines.push({spans:[]});
    previousParagraph=paragraph;
    const logical=tokens.slice(start,end).map(t=>t.text).join(" ");
    if (!containsRtl(logical)) {
      let spans:LayoutSpan[]=[];
      let width=0;
      for(let i=start;i<end;i++){
        const text=tokens[i]!.text,w=font.measureText(text);
        if(spans.length && width+spaceWidth+w>maxWidth){lines.push({spans});spans=[];width=0;}
        const x=spans.length?width+spaceWidth:0;
        remember(i);spans.push({tokenIndex:i,x,width:w,text});width=x+w;
      }
      lines.push({spans});
    } else {
      const direction=paragraphDirection(logical);
      let pieces:Piece[]=[];
      const flush=()=>{
        if(!pieces.length)return;
        for(const piece of pieces)remember(piece.tokenIndex);
        lines.push(render(pieces,font,direction,maxWidth).line);pieces=[];
      };
      const fits=(candidate:Piece[])=>render(candidate,font,direction,maxWidth).width<=maxWidth;
      for(let i=start;i<end;i++){
        const text=tokens[i]!.text;
        const whole={tokenIndex:i,text,gap:true};
        if(pieces.length&&!fits([...pieces,whole]))flush();
        if(fits([whole])){pieces.push(whole);continue;}
        // Hard wrap only after exhausting whole-token placement. A single
        // unbreakable cluster may overflow rather than lose a glyph.
        let fragment="";
        for(const cluster of clusters(text)){
          const candidate={tokenIndex:i,text:fragment+cluster,gap:false};
          if(fragment&&!fits([candidate])){
            pieces=[{tokenIndex:i,text:fragment,gap:false}];flush();fragment=cluster;
          }else fragment+=cluster;
        }
        if(fragment)pieces=[{tokenIndex:i,text:fragment,gap:false}];
      }
      flush();
    }
    start=end;
  }
  if(!lines.length)lines.push({spans:[]});
  return {lines,wordLines};
}
