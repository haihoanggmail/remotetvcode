const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const src=html.slice(html.indexOf('// Một menu chức năng'),html.indexOf("const rail=E('section','','v23-rail')"));
class El{
 constructor(tag,text='',cls=''){this.tagName=tag.toUpperCase();this.textContent=text;this.className=cls;this.dataset={};this.attrs={};this.children=[];this.events={};const vals=new Set(cls.split(' ').filter(Boolean));this.classList={add:k=>vals.add(k),remove:k=>vals.delete(k),contains:k=>vals.has(k)}}
 append(...x){this.children.push(...x)}
 replaceChildren(...x){this.children=x}
 setAttribute(k,v){this.attrs[k]=String(v)}
 removeAttribute(k){delete this.attrs[k]}
 querySelectorAll(s){const result=[];for(const c of this.children){if((s==='[data-page]'&&c.dataset.page)||(s==='[data-theme-choice]'&&c.dataset.themeChoice))result.push(c);result.push(...c.querySelectorAll(s))}return result}
 querySelector(s){return this.children.find(c=>s==='.theme-check'&&c.className==='theme-check')}
 addEventListener(k,f){this.events[k]=f}
 dispatchEvent(e){if(e.type==='change'){if(this.id==='theme')this.save(this.value);this.events.change?.(e)}}
 closest(){return null}
 scrollIntoView(){}
 click(){this.onclick?.({stopPropagation(){}})}
}
function build(local){
 const nodes={};const $=id=>{if(!nodes[id])nodes[id]=new El('div');return nodes[id]};
 for(const k of ['tools','theme','home','chip','back','feedback','qrTitle243','qrHint243','quickSummary','sceneSummary','sleepSummary','stateSummary'])$(k);
 $('theme').id='theme';
 const events={},route=[];let saved='day',fullCalls=0,feedback=0;
 $('theme').save=v=>saved=v;$('feedback').onclick=()=>feedback++;
 const doc={body:{classList:{contains:()=>false}},addEventListener:(k,fn)=>events[k]=fn};
 const E=(tag,txt='',cls='')=>new El(tag,txt,cls),B=(txt,fn,cls='')=>{const e=E('button',txt,cls);e.onclick=fn;return e};
 const c={E,B,$,local,document:doc,lang:'vi',vi:(a,b)=>a,tab:'remote',only:false,
    show(n){route.push(n);c.tab=n},enterRemoteOnly(){fullCalls++},exitRemoteOnly(){c.only=false},get:()=>saved,Event:class{constructor(type){this.type=type}},expanded:false,render(){},scrollTo(){},setTimeout:()=>0};
 vm.createContext(c);vm.runInContext(src+'\nnavLabel();',c);
 const [more,theme,full]=$('tools').children;
 return {c,more,theme,full,events,route,nodes,saved:()=>saved,fullscreen:()=>fullCalls,feedback:()=>feedback};
}
let x=build(true);
assert.equal(x.full.id,'fullQuick');
assert.equal(x.more.id,'v23More');
x.more.children[0].click();
assert.equal(x.more.classList.contains('open'),true);
x.theme.children[0].click();
assert.equal(x.more.classList.contains('open'),false);
assert.equal(x.theme.classList.contains('open'),true);
const themeChoices=x.theme.children[1].children;
assert.deepEqual(themeChoices.map(x=>x.dataset.themeChoice),['day','night','dawn','dusk','auto']);
for(const b of themeChoices){b.click();assert.equal(x.saved(),b.dataset.themeChoice);assert.equal(b.attrs['aria-checked'],'true');assert.equal(themeChoices.filter(c=>c.attrs['aria-checked']==='true').length,1)}
x.more.children[0].click();x.events.keydown({key:'Escape'});assert.equal(x.more.classList.contains('open'),false);
x.more.children[0].click();x.events.click({target:{closest:()=>null}});assert.equal(x.more.classList.contains('open'),false);
x.full.click();assert.equal(x.fullscreen(),1);
for(const page of ['remote','dev','cast','auto','time','settings','help']){
 const b=x.more.children[1].children.find(b=>b.dataset.page===page);assert.ok(b,page);b.click();assert.equal(x.route.at(-1),page)
}
assert.ok(x.more.children[1].children.some(b=>b.textContent.includes('QR')));
assert.ok(!x.more.children[1].children.some(b=>b.dataset.page==='adv'));
assert.doesNotMatch(html,/Kết nối từ xa|Cloudflare Tunnel|Tailscale|rMethod|rQr/);
x.more.children[1].children.at(-1).click();assert.equal(x.feedback(),1);
x=build(false);
assert.ok(!x.more.children[1].children.some(b=>b.textContent.includes('QR')));
assert.ok(!x.more.children[1].children.some(b=>b.dataset.page==='adv'));
assert.match(html,/#qrCard #qr\{[^}]*width:min\(100%,300px\)/);
assert.match(html,/const qc=E\('section','','cd'\);qc.id='qrCard';qc.hidden=!local/);
assert.match(html,/id="quickDetails"/);
assert.match(html,/id="sleepDetails"/);
assert.match(html,/body\.only #back\{\s*display:grid!important/);
console.log('PASS: menu routes, local-only actions, theme options, mutually exclusive dropdowns, dismissal, fullscreen shortcut, QR/panels.');
