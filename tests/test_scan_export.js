const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const code=html.slice(html.indexOf('// Báo cáo chỉ xuất khi'),html.indexOf('function scanControls('));
const c={result:{devices:[{ip:'192.168.1.2',name:'=HYPERLINK("bad")',ports:[6466,6467]},{ip:'192.168.1.3',name:'TV, "phòng họp"'}],others:[],report_others:[{ip:'192.168.1.4',name:'ARP only'}],networks:['192.168.1.0/24'],scanned:253}};
vm.createContext(c);vm.runInContext(code+'\noutput=scanReportData(result);csv=scanReportCSV(output);',c);
assert.equal(c.output.others.length,1);assert.match(c.csv,/192\.168\.1\.4/);assert.match(c.csv,/"'=HYPERLINK/);assert.match(c.csv,/TV, ""phòng họp""/);assert.ok(c.csv.startsWith('\uFEFF'));
console.log('PASS: CSV report includes all observed devices, Unicode and formula neutralization.');
