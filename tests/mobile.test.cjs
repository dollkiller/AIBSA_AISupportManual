const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const data = JSON.parse(fs.readFileSync("samples/samples.json","utf8"));
const memory = new Map();
const ctx = vm.createContext({window:{KAYUI:data},localStorage:{
  getItem:key=>memory.get(key)||null,setItem:(key,value)=>memory.set(key,value)
}});
vm.runInContext(fs.readFileSync("app/static/offline.js","utf8"),ctx);

test("offline search",()=>{
  const hits=data.diary.filter(d=>ctx.rank(data.manual,d.text).some(r=>r.id===d.expected));
  assert.ok(hits.length>=23);
});
test("only the linked note is marked",()=>{
  const call=ctx.offline;
  for(const rule of ["R01","R02"])call("/notes",{text:"質問",rule,version:1});
  call("/revisions",{rule:"R01",version:1,text:"模擬変更"});
  const changed=()=>call("/state").notes.filter(n=>n.latest!==n.version);
  assert.equal(changed().length,1);
  assert.equal(changed()[0].rule,"R01");
  call("/notes/1/review",{version:2});
  assert.equal(changed().length,0);
});
test("diary can be linked later exactly once",()=>{
  const call=ctx.offline;
  call("/drafts",{text:"包装の練習"});
  const draft=call("/state").drafts[0];
  const link={draft:draft.id,text:draft.diary,rule:"R02",version:1};
  assert.throws(()=>call("/notes",{...link,version:9}));
  assert.equal(call("/state").drafts.length,1);
  call("/notes",link);
  assert.deepEqual(call("/state").drafts.length,0);
  assert.throws(()=>call("/notes",link));
});
