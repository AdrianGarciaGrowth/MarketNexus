const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync('static/event.js','utf8');
async function test(code,expected,disabled){
 const button={setAttribute(){},removeAttribute(){}},status={},form={elements:{country:{add(){}},topic:{value:'stocks'}},querySelector:()=>button};
 const ctx={document:{querySelector:s=>s==='#form'?form:s==='#status'?status:{}},
 location:{search:''},Option:class{},FormData:class extends Map{constructor(){super()}},URLSearchParams,
 fetch:async(url,opts)=>opts?{status:code,ok:false}:{json:async()=>({open:true})}};
 vm.runInNewContext(source,ctx);
 await new Promise(setImmediate);
 assert.equal(button.disabled,false);
 await form.onsubmit({preventDefault(){}});
 assert.match(status.textContent,expected);
 assert.equal(button.disabled,disabled);
}
Promise.all([test(409,/cerradas/,true),test(503,/cerradas/,true),test(429,/intentos/,false),test(500,/procesar/,false)]).catch(e=>{console.error(e);process.exitCode=1});

const preview={document:{querySelector:()=>({elements:{country:{add(){}}},querySelector:()=>({})})},
 location:{pathname:'/masterclass',search:'?utm_source=demo',hash:'#form'},
 history:{replaceState(state,title,url){assert.equal(url,'/masterclass?utm_source=demo');preview.location.hash=''}},
 window:{matchMedia:()=>({matches:true}),addEventListener(){},scrollTo({top}){preview.top=top}},
 Option:class{},fetch:()=>new Promise(()=>{})};
vm.runInNewContext(source,preview);
assert.equal(preview.top,0);
assert.equal(preview.history.scrollRestoration,'manual');
assert.deepEqual([...preview.colombiaSchedule('2026-12-29T01:00:00+00:00')],['Lunes, 28 de diciembre de 2026','8:00 PM']);
