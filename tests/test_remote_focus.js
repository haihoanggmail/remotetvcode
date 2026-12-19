// Test offline: exercise actual focus-mode logic using browser API stubs.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const js=html.slice(html.indexOf('// Chỉ hiện remote: chế độ CSS'),html.indexOf('// Thu gọn tất cả:'));
assert.equal((html.match(/class="remote-focus-toggle"/g)||[]).length,2);
assert.match(html,/body\.only #onlyTarget,body\.only #onlyApps\{display:none!important\}/);
const make=(options={})=>{
 const attrs={};const style={zoom:1,setProperty(k,v){this[k]=v},removeProperty(k){delete this[k]}};
 const classList={values:new Set(),toggle(k,v){v?this.values.add(k):this.values.delete(k)}};
 const button=()=>({setAttribute(k,v){this[k]=v},addEventListener(){}});
 const buttons=[button(),button()],elems={login:{hidden:true},only:button(),back:button(),lang:button()};
 const viewport={width:390,height:700,addEventListener(){}};
 const p={style:{zoom:1},offsetWidth:330,offsetHeight:810,getBoundingClientRect:()=>({width:330,height:810})};
 const root={classList:{...classList,values:new Set()}},doc={
  body:{style,classList},documentElement:root,fullscreenEnabled:true,
  querySelector(s){return s==='main'?{}:p},querySelectorAll(s){return s==='.remote-focus-toggle'?buttons:[p]},
  addEventListener(n,f){attrs[n]=f},getElementById(){return {offsetHeight:60}}
 };
 const messages=[];let calls=0,exits=0;
 if(options.native)root.requestFullscreen=()=>{calls++;if(options.reject)return Promise.reject(Error('Denied'));doc.fullscreenElement=root;attrs.fullscreenchange();return Promise.resolve()};
 if(options.vendor)root.webkitRequestFullscreen=()=>{calls++;doc.webkitFullscreenElement=root;attrs.webkitfullscreenchange()};
 doc.exitFullscreen=()=>{exits++;doc.fullscreenElement=null;doc.webkitFullscreenElement=null;attrs.fullscreenchange();return Promise.resolve()};
 const c={document:doc,window:{visualViewport:viewport},navigator:{standalone:!!options.standalone},matchMedia(s){return{matches:s.includes('pointer')?true:false}},get:()=> '1',put(){},local:false,token:'test',popup:false,lang:'vi',innerWidth:390,innerHeight:700,
 tab:'remote',show(){},say(s){messages.push(s)},scrollTo(){},requestAnimationFrame:()=>1,cancelAnimationFrame(){},getComputedStyle:()=>({paddingLeft:'6px',paddingRight:'6px',paddingTop:'8px',paddingBottom:'8px'}),$:id=>elems[id],addEventListener(){},setTimeout};
 vm.createContext(c);vm.runInContext(js,c);const getOnly=()=>vm.runInContext('only',c);
 return {c,doc,root,p,style,attrs,buttons,elems,viewport,messages,getOnly,calls:()=>calls,exits:()=>exits};
};
(async()=>{
 let t=make({native:true});
 assert.equal(t.getOnly(),false,'mobile must not get stuck in saved focus mode');
 t.buttons[0].onclick();
 assert.equal(t.calls(),1);assert.equal(t.getOnly(),true);assert.equal(t.doc.fullscreenElement,t.root);
 assert.match(t.buttons[0].textContent,/Thoát/);
 assert.ok(t.p.style.zoom*810<=684+0.1);
 assert.equal(t.style['--remote-visible-height'],'700px');
 // Clicking from the other remote layout has the same state/action.
 t.buttons[1].onclick();assert.equal(t.getOnly(),false);assert.equal(t.exits(),1);
 t.buttons[1].onclick();t.doc.fullscreenElement=null;t.attrs.fullscreenchange();assert.equal(t.getOnly(),false,'system exit restores menus');
 t=make({vendor:true});t.buttons[1].onclick();assert.equal(t.getOnly(),true);assert.equal(t.calls(),1);t.buttons[1].onclick();assert.equal(t.getOnly(),false);
 t=make();t.buttons[0].onclick();assert.equal(t.getOnly(),true);assert.match(t.messages[0],/không cho ẩn thanh địa chỉ/);t.buttons[0].onclick();assert.equal(t.getOnly(),false);
 t=make({native:true,reject:true});t.buttons[0].onclick();await new Promise(r=>setImmediate(r));assert.equal(t.getOnly(),true);assert.ok(t.messages.length);
 t=make({standalone:true,native:true});t.buttons[0].onclick();assert.equal(t.calls(),0);assert.equal(t.messages.length,0);assert.equal(t.getOnly(),true);
 t.viewport.width=700;t.viewport.height=390;t.c.innerWidth=700;vm.runInContext('fit()',t.c);assert.ok(t.p.style.zoom*810<=374+.1);
 t=make();t.elems.login.hidden=false;t.buttons[0].onclick();assert.equal(t.getOnly(),false);assert.match(t.messages[0],/kết nối/);
 console.log('PASS: entry/exit, browser/system exit, vendor API, unsupported/rejected fullscreen, standalone, rotation sizing, login guard, both remote layouts.');
})().catch(e=>{console.error(e);process.exitCode=1});
