// Run using Node; no network or GA4 requests leave the process.
const assert=require("node:assert/strict"), vm=require("node:vm"), fs=require("node:fs");
const source=fs.readFileSync("assets/analytics.js","utf8");
function harness(path,query,preference="yes",hostname="www.maktronix.ca"){
 const listeners={}, scripts=[], store=new Map(), data=[];
 if(preference!==null)store.set("maktronix-analytics",preference);
 const make=()=>({children:[],setAttribute(){},append(...x){this.children.push(...x)},querySelector(){return this.children.find(x=>x.onclick)},focus(){}});
 const body=make(),footer=make();
 const doc={body,head:{append(x){scripts.push(x)}},createElement:make,querySelector(){return footer},addEventListener(n,fn){listeners[n]=fn}};
 const ctx={location:{hostname,origin:"https://"+hostname,pathname:path,search:query},document:doc,URLSearchParams,localStorage:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)},sessionStorage:{getItem(){return null},setItem(){},removeItem(){}},Date,console};
 ctx.window=ctx;ctx.dataLayer=data;vm.runInNewContext(source,ctx);
 const calls=()=>data.map(x=>Array.from(x));
 const click=(event)=>listeners.click({target:{closest:()=>({dataset:{conversion:event}})}});
 const consent=(value)=>body.children[0].children.find(x=>x.textContent===value).onclick();
 return {calls,click,consent,scripts,ctx};
}
const utm=(content)=>"?utm_source=business_card&utm_medium=print&utm_campaign=small_business&utm_content="+content;
for(const [path,content] of [["/connect/","contact_qr"],["/small-business/","services_qr"]]){
 const h=harness(path,utm(content)+"&secret=ignored");
 const cfg=h.calls().find(x=>x[0]==="config")[2];
 assert.equal(cfg.page_location,"https://www.maktronix.ca"+path+utm(content));
 assert.equal(cfg.campaign_source,"business_card");assert.equal(cfg.campaign_medium,"print");assert.equal(cfg.campaign_name,"small_business");assert.equal(cfg.campaign_content,content);
 const evt=h.calls().find(x=>x[1]==="business_card_landing");assert.equal(evt[2].qr_destination,content);
 h.click("vcard_download");assert(h.calls().some(x=>x[1]==="vcard_download"));
}
for(const [path,query] of [["/connect/",utm("services_qr")],["/connect/",utm("contact_qr")+"&utm_source=other"],["/resources/subscription-finder/",utm("contact_qr")],["/connect/","?email=test@example.com"]]){
 const h=harness(path,query);
 assert.equal(h.calls().find(x=>x[0]==="config")[2].page_location,"https://www.maktronix.ca"+path);
 assert(!h.calls().some(x=>x[1]==="business_card_landing"));
}
const decline=harness("/connect/",utm("contact_qr"),null);
 assert.equal(decline.scripts.length,0); assert.equal(decline.calls().length,0);
 decline.consent("Decline"); decline.click("vcard_download");assert.equal(decline.calls().length,0);
 decline.consent("Allow analytics");assert.equal(decline.scripts.length,1);assert(decline.calls().some(x=>x[1]==="business_card_landing"));
 decline.consent("Decline");decline.consent("Allow analytics");assert.equal(decline.calls().filter(x=>x[1]==="business_card_landing").length,1);assert.equal(decline.scripts.length,1);
const local=harness("/connect/",utm("contact_qr"),"yes","localhost");assert.equal(local.scripts.length,0);
console.log("Card analytics acceptance passed: both UTM paths, query allowlist, decline/opt-in, conversion, non-production hostname and duplicate event guard");
