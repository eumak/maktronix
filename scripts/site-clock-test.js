const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const code=fs.readFileSync('assets/site.js','utf8');
let clock=new Date(2026,11,31,23,59);
const year={textContent:'2026'}, time={tagName:'TIME',textContent:'',setAttribute(k,v){this[k]=v;}};
const historical={textContent:'December 20, 2026'};
let listener;
const context={
  Date:class extends Date {constructor(){super(clock.getTime());}},
  Intl,
  document:{hidden:false,querySelectorAll(selector){return selector==='[data-copyright-year]'?[year]:selector==='[data-current-date]'?[time]:[];},
    addEventListener(event,fn){assert.equal(event,'visibilitychange');listener=fn;}}
};
vm.runInNewContext(code,context);
assert.equal(year.textContent,'2026');
assert.equal(time.datetime,'2026-12-31');
clock=new Date(2027,0,1,0,1);
listener();
assert.equal(year.textContent,'2027');
assert.equal(time.datetime,'2027-01-01');
assert.equal(historical.textContent,'December 20, 2026');
clock=new Date(2028,0,1,12);
listener();
assert.equal(year.textContent,'2028');
assert.equal(time.datetime,'2028-01-01');
console.log('Runtime clock acceptance: year rollover 2026–2028, local current-date hook, unchanged editorial dates.');
