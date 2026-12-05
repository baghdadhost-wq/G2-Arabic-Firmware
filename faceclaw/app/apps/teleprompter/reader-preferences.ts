export const SCROLL_KEY="teleprompter.scrollLines";
export const ANCHOR_KEY="teleprompter.anchorRow";
export type AnchorMode="top"|"third"|"middle";
export function scrollLines(raw:string):number { return raw==="1"?1:raw==="4"?4:2; }
export function anchorMode(raw:string):AnchorMode {return raw==="top"||raw==="middle"?raw:"third";}
export function nextScroll(raw:string):string {return String(scrollLines(raw)===1?2:scrollLines(raw)===2?4:1);}
export function nextAnchor(raw:string):AnchorMode {const m=anchorMode(raw);return m==="top"?"third":m==="third"?"middle":"top";}
export function readingAnchor(rows:number,mode:AnchorMode):number {const n=Math.max(1,Math.floor(rows));return mode==="top"?0:mode==="middle"?Math.floor(n/2):Math.floor(n/3);}
