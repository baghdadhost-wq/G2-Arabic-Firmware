'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),{verify}=require('./fetch-arabic-font.cjs');
test('asset integrity checks exact size and Git blob identity',()=>{
 const bytes=Buffer.from('hello\n'),asset={local:'fixture',size:6,gitBlob:'ce013625030ba8dba906f756967f9e9ca394464a'};
 a.doesNotThrow(()=>verify(bytes,asset));
 a.throws(()=>verify(Buffer.from('jello\n'),asset),/incorrect pinned Git blob/);
 a.throws(()=>verify(Buffer.from('hello'),asset),/incorrect asset size/);
});
