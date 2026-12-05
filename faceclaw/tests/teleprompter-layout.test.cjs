const test = require("node:test");
const assert = require("node:assert/strict");
const {layoutScript} = require("../.test-build/app/apps/teleprompter/script-layout.js");
const {tokenizeScript} = require("../.test-build/app/apps/teleprompter/script-tracker.js");
const font={measureText:t=>[...t].reduce((n,ch)=>n+(/\p{M}/u.test(ch)?0:1),0)};
const layout=(text,width)=>layoutScript(tokenizeScript(text),font,width);
test("Arabic teleprompter aligns right and keeps logical tracking identities",()=>{
 const r=layout("اب جد",7);
 assert.deepEqual(r.lines[0].spans,[{tokenIndex:1,x:2,width:2,text:"\ufeaa\ufe9f"},{tokenIndex:0,x:5,width:2,text:"\ufe8f\ufe8d"}]);
 assert.deepEqual(r.wordLines,[0,0]);
});
test("hard wrap re-shapes at line boundaries and never detaches a mark",()=>{
 const r=layout("بَبَت",2);
 assert.deepEqual(r.lines.map(l=>l.spans[0].text),["\ufe90\u064e\ufe91\u064e","\ufe95"]);
 assert.deepEqual(r.wordLines,[0]);
 assert.equal(layout("لا",1).lines[0].spans[0].text,"\ufefb");
});
test("mixed numbers keep order, subsequent English line inherits RTL paragraph",()=>{
 assert.deepEqual(layout("اب 123 جد",10).lines[0].spans.map(s=>s.text),["\ufeaa\ufe9f","123","\ufe8f\ufe8d"]);
 assert.equal(layout("اب abc.",4).lines[1].spans[0].text,".abc");
});
test("English layout and blank lines retain original behavior",()=>{
 const r=layout("hello world\n\nnext",7);
 assert.deepEqual(r.lines.map(l=>l.spans.map(s=>[s.text,s.x])),[[["hello",0]],[["world",0]],[],[["next",0]]]);
 assert.deepEqual(r.wordLines,[0,1,3]);
 assert.equal(layout("oversize",3).lines[0].spans[0].width,8);
});
