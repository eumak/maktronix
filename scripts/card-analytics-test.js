// Run using Node; no network or GA4 requests leave the process.
const assert=require("node:assert/strict"), vm=require("node:vm"), fs=require("node:fs");
const source=fs.readFileSync("assets/analytics.js","utf8");
function harness(path,query,preference="yes",hostname="www.maktronix.ca",referrer="",pending=null){
 const listeners={}, scripts=[], store=new Map(), data=[];
 if(preference!==null)store.set("maktronix-analytics",preference);
 const make=(tagName="DIV")=>({tagName:tagName.toUpperCase(),children:[],attrs:{},setAttribute(k,v){this.attrs[k]=v},append(...x){this.children.push(...x)},querySelector(){return this.children.find(x=>x.tagName==="BUTTON")},focus(){this.focused=true}});
 const body=make(),footer=make(),main=make("main");
 const doc={referrer,body,head:{append(x){scripts.push(x)}},createElement:make,querySelector(){return footer},getElementById(){return main},addEventListener(n,fn){listeners[n]=fn}};
 const ctx={location:{hostname,protocol:"https:",origin:"https://"+hostname,pathname:path,search:query},document:doc,URL,URLSearchParams,localStorage:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)},sessionStorage:{getItem(){return pending},setItem(k,v){pending=v},removeItem(){pending=null}},Date,console};
 ctx.window=ctx;ctx.dataLayer=data;vm.runInNewContext(source,ctx);
 const calls=()=>data.map(x=>Array.from(x));
 const click=(event)=>listeners.click({target:{closest:()=>({dataset:{conversion:event}})}});
 const panel=body.children[0],settings=footer.children[0];
 const actions=panel?.children.find(x=>x.className==="analytics-actions");
 const consent=(value)=>actions.children.find(x=>x.textContent===value).onclick();
 return {calls,click,consent,scripts,ctx,panel,settings,actions,store,main,listeners};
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
 assert.equal(decline.panel.hidden,false);
 assert.equal(decline.panel.attrs["aria-labelledby"],"analytics-preferences-title");
 assert.equal(decline.panel.attrs["aria-describedby"],"analytics-preferences-description");
 assert.deepEqual(Array.from(decline.actions.children,x=>x.textContent),["Decline","Allow analytics"]);
 assert(decline.actions.children.every(x=>x.className==="analytics-choice"));
 assert.equal(decline.settings.attrs["aria-controls"],decline.panel.id);
 assert.equal(decline.settings.attrs["aria-expanded"],"true");
 decline.consent("Decline"); decline.click("vcard_download");assert.equal(decline.calls().length,0);
 assert.equal(decline.store.get("maktronix-analytics"),"no");
 assert.equal(decline.panel.hidden,true);assert.equal(decline.settings.attrs["aria-expanded"],"false");
 assert(decline.main.focused);
 decline.settings.onclick();assert.equal(decline.panel.hidden,false);assert(decline.actions.children[0].focused);
 decline.consent("Allow analytics");assert(decline.settings.focused);assert.equal(decline.store.get("maktronix-analytics"),"yes");assert.equal(decline.scripts.length,1);assert(decline.calls().some(x=>x[1]==="business_card_landing"));
 decline.consent("Decline");decline.consent("Allow analytics");assert.equal(decline.calls().filter(x=>x[1]==="business_card_landing").length,1);assert.equal(decline.scripts.length,1);
const local=harness("/connect/",utm("contact_qr"),"yes","localhost");assert.equal(local.scripts.length,0);assert.equal(local.panel,undefined);
const preview=harness("/","?preview-consent=1",null,"localhost");
assert.equal(preview.panel.hidden,false);preview.consent("Allow analytics");
assert.equal(preview.scripts.length,0);assert.equal(preview.calls().length,0);assert.equal(preview.store.size,0);
const invalid=harness("/","", "invalid");
assert.equal(invalid.panel.hidden,false);assert.equal(invalid.scripts.length,0);
const known=harness("/","", "no");
assert.equal(known.panel.hidden,true);assert.equal(known.scripts.length,0);
// Marketing links are accepted only when all identifiers are registered.
const campaign="?utm_source=linkedin&utm_medium=organic_social&utm_campaign=maktronix_launch&utm_content=post";
const config=h=>h.calls().find(x=>x[0]==="config")[2];
const marketing=harness("/small-business/",campaign+"&email=test@example.com&gclid=private","yes","www.maktronix.ca","https://www.linkedin.com/feed/?token=private#test");
assert.equal(config(marketing).page_location,"https://www.maktronix.ca/small-business/"+campaign);
assert.equal(config(marketing).page_referrer,"https://www.linkedin.com/");
assert.equal(config(marketing).campaign_source,"linkedin");
assert.equal(config(marketing).campaign_medium,"organic_social");
assert.equal(config(marketing).campaign_name,"maktronix_launch");
assert.equal(config(marketing).campaign_content,"post");
assert(!marketing.calls().some(x=>x[1]==="business_card_landing"));
for(const q of [campaign+"&utm_campaign=erp",campaign.replace("utm_content=post","utm_content=private-name"),campaign.replace("utm_source=linkedin","utm_source=constructor"),campaign.replace("organic_social","email"),campaign.replace("maktronix_launch","private@example.com")]){
 const h=harness("/",q);
 assert.equal(config(h).page_location,"https://www.maktronix.ca/");
 assert.equal(config(h).campaign_source,undefined);
}
const paid=harness("/erp/","?utm_source=google&utm_medium=cpc&utm_campaign=erp");
assert.equal(config(paid).campaign_name,"erp");
assert.equal(config(paid).campaign_content,undefined);
const direct=harness("/","?secret=private","yes","www.maktronix.ca","https://www.google.ca/search?q=private");
assert.equal(config(direct).page_referrer,"https://www.google.ca/");
const internal=harness("/erp/","","yes","www.maktronix.ca","https://www.maktronix.ca/contact/?private=1");
assert.equal(config(internal).page_referrer,"");
const invalidRef=harness("/","","yes","www.maktronix.ca","file:///private");
assert.equal(config(invalidRef).page_referrer,"");
const protectedTool=harness("/resources/subscription-finder/",campaign,"yes","www.maktronix.ca","https://www.linkedin.com/feed/?private=1");
assert.equal(config(protectedTool).page_location,"https://www.maktronix.ca/resources/subscription-finder/");
assert.equal(config(protectedTool).page_referrer,"");
assert.equal(config(protectedTool).campaign_source,undefined);
assert(protectedTool.calls().some(x=>x[1]==="page_view"));
const consentedLead=harness("/thank-you/","","yes","www.maktronix.ca","",String(Date.now()));
assert.equal(consentedLead.calls().filter(x=>x[1]==="generate_lead").length,1);
for(const pending of [null,String(Date.now()-1800001)]){
 assert(!harness("/thank-you/","","yes","www.maktronix.ca","",pending).calls().some(x=>x[1]==="generate_lead"));
}
assert(!harness("/thank-you/","","no","www.maktronix.ca","",String(Date.now())).calls().some(x=>x[1]==="generate_lead"));
console.log("Marketing attribution acceptance passed: approved campaigns, origin-only referral, duplicate and unknown rejection, SpendIQ exclusion and consented lead return");
console.log("Card analytics acceptance passed: both UTM paths, query allowlist, decline/opt-in, conversion, non-production hostname and duplicate event guard");
