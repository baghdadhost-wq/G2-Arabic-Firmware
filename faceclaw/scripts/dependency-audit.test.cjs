'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),{validateAudit}=require('./dependency-audit.cjs');
function report(n){return {auditReportVersion:2,vulnerabilities:n?{example:{severity:'high'}}:{},metadata:{vulnerabilities:{info:0,low:0,moderate:0,high:n,critical:0,total:n}}};}
test('accept clean and non-clean reports without treating advisory counts as an infrastructure failure',()=>{
 a.equal(validateAudit(JSON.stringify(report(0)),0).metadata.vulnerabilities.total,0);
 a.equal(validateAudit(JSON.stringify(report(1)),1).metadata.vulnerabilities.high,1);
});
test('reject missing, inconsistent, or failed audit evidence',()=>{
 for(const [raw,status] of [['not json',1],['{"error":{"code":"503"}}',1],[JSON.stringify(report(0)),1],[JSON.stringify(report(1)),0],[JSON.stringify(report(1)),2],[JSON.stringify(report(2)),1]])a.throws(()=>validateAudit(raw,status));
});
