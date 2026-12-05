const fs=require('node:fs');
const {encodeArabicPreview}=require('../.test-build/app/graphics/arabic-firmware-preview.js');
const {arabicAppLabel}=require('../.test-build/app/graphics/arabic-app-labels.js');
const font={path:'/fonts/Amiri-Regular.ttf'};
const lines=[{text:arabicAppLabel('Timers',font,'ar'),right:120,baseline:24},{text:'سلام G2 ١٢٣',right:120,baseline:48,clip:{x:15,y:25,width:105,height:45}}];
fs.writeFileSync(process.argv[2],JSON.stringify({lines,packet:Buffer.from(encodeArabicPreview(lines,1)).toString('hex')}));
