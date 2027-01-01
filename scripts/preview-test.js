const assert = require('node:assert/strict'), vm = require('node:vm'), fs = require('node:fs');
const script = fs.readFileSync('assets/local-preview.js', 'utf8');
function harness(protocol, hostname) {
 const links = ['small-business/','../connect/?a=b#card','./','https://maktronix.ca/','mailto:info@maktronix.ca','#main','assets/logo.webp','//example.com/']
  .map(val => ({href:val,getAttribute(){return this.href},setAttribute(k,v){this.href=v}}));
 let prevent;
 const button={disabled:false,textContent:'Send message'};
 const form={querySelector:()=>button,addEventListener:(name,fn)=>{prevent=fn}};
 const context={location:{protocol,hostname},document:{querySelectorAll:()=>links,getElementById:()=>form}};
 vm.runInNewContext(script,context);
 return {links:links.map(l=>l.href),button,prevent};
}
const local=harness('file:','');
assert.deepEqual(local.links,['small-business/index.html','../connect/index.html?a=b#card','./index.html','https://maktronix.ca/','mailto:info@maktronix.ca','#main','assets/logo.webp','//example.com/']);
assert(local.button.disabled);let blocked=false;local.prevent({preventDefault:()=>blocked=true});assert(blocked);
const staging=harness('http:','localhost');assert(staging.button.disabled);assert.equal(staging.links[0],'small-business/');
const live=harness('https:','www.maktronix.ca');assert(!live.button.disabled);assert.equal(live.prevent,undefined);assert.equal(live.links[0],'small-business/');
assert(harness('https:','staging.example.com').button.disabled);
console.log('Local preview link navigation, staging form guard and live form availability passed');
