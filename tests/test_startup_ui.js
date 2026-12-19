const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const src=html.slice(html.indexOf('// Lúc mở app:'),html.indexOf('async function hienQR()'));
const all=[
 {id:1,name:'Box 1',mode:'remote',state:'connected'},
 {id:2,name:'Box lỗi',mode:'remote',state:'error',error:'InvalidAuth: no cert'},
 {id:3,name:'TCL',mode:'tcl',state:'connected'},
 {id:4,name:'Cast',mode:'cast',state:'cast'}
];
async function simulate(old,opts={},devices=all,added=false){
 const calls=[],messages=[],selected=new Set();let stored=JSON.stringify(old);
 const c={selected,get:()=>stored,put:(k,v)=>{stored=v},t:k=>k,tr:s=>s,say:s=>messages.push(s),load:async()=>{},pair:async()=>{},
    async api(path,method){calls.push(path);if(path==='auto')return {added};if(path==='devices')return devices;if(path==='startup/connect')return {results:[]};if(path.includes('/connect')){if(path.includes('/2/'))throw Error('InvalidAuth: failed');return {}}throw Error(path)}};
 vm.createContext(c);vm.runInContext(src,c);await vm.runInContext('start('+JSON.stringify(opts)+')',c);
 return {calls,sel:[...selected],messages,stored};
}
(async()=>{
 let r=await simulate([2,3]);assert.deepEqual(r.sel,[3]);assert.equal(r.calls.filter(p=>p==='startup/connect').length,1);assert.ok(!r.calls.some(p=>p.startsWith('devices/')));assert.ok(r.messages.at(-1).includes('Box lỗi'));
 r=await simulate([]);assert.deepEqual(r.sel,[1]); // never auto select a group
 r=await simulate([1,3]);assert.deepEqual(r.sel,[1,3]);
 r=await simulate([2],{},[all[1]]);assert.equal(r.sel.length,0);
 r=await simulate([],{},[all[0]],true);assert.equal(r.calls.filter(p=>p==='devices/1/connect').length,1);
 r=await simulate([3],{ghep:true});assert.ok(r.calls.includes('devices/3/connect'));assert.ok(!r.calls.includes('startup/connect'));
 assert.match(html,/body\[data-theme=day\]\{\s*--bg:#e8f2ff;--card:#fff/);
 console.log('PASS: restores saved selection, skips failed devices, selects one working target, preserves manual add and first-found Box, blue/white day theme.');
})().catch(e=>{console.error(e);process.exitCode=1});
