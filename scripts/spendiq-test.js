const assert=require('node:assert/strict');const s=require('../assets/spendiq.js');
assert.deepEqual(s.csv('Date,Description,Amount\r\n2026-01-01,"Netflix, CA",-20'),[['Date','Description','Amount'],['2026-01-01','Netflix, CA','-20']]);
assert.equal(s.amount('($1,234.50)'),-1234.5);assert.equal(s.date('31/02/2026','DMY'),null);assert.equal(s.normalize('POS NETFLIX 123456'),'netflix');
const tx=['2026-08-15','2026-09-15','2026-10-15'].map((d,i)=>({date:new Date(d),merchant:'Netflix '+(123456+i),amount:20,currency:'CAD'}));
let r=s.analyze(tx)[0];assert.equal(r.frequency,'Monthly');assert.equal(r.annual,240);assert.equal(r.confidence,'High');assert.equal(s.analyze(tx.slice(0,1))[0].annual,null);assert.equal(s.analyze([{...tx[0],merchant:'Transfer'}]).length,0);assert.equal(s.analyze([{...tx[0],merchant:'Hydro'}])[0].kind,'Recurring bill');console.log('10 SpendIQ assertions passed');
