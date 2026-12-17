// スマホの単体デモ。PC版と同じ文字1〜3グラム・対数TF・平滑化IDFを使う。
function rank(rules, query) {
  function terms(text) {
    const s = Array.from(text.normalize("NFKC").toLowerCase().replace(/[\s、。，「」・！？（）]+/gu, ""));
    const counts = new Map();
    for (let n=1; n<=3; n++) for(let i=0; i<=s.length-n; i++){
      const part = s.slice(i,i+n).join("");
      counts.set(part,(counts.get(part)||0)+1);
    }
    return counts;
  }
  const docs = rules.map(r=>terms(r.text)), df = new Map();
  for (const doc of docs) for(const key of doc.keys()) df.set(key,(df.get(key)||0)+1);
  function weights(doc) {
    let len = 0;
    const vec = new Map();
    for (const [key,n] of doc) if(df.has(key)){
      const score = (1+Math.log(n))*(1+Math.log((1+docs.length)/(1+df.get(key))));
      vec.set(key,score); len+=score*score;
    }
    for(const [key,x] of vec) vec.set(key,x/Math.sqrt(len));
    return vec;
  }
  const q = weights(terms(query));
  return docs.map((doc,i)=>{
    let score=0;
    const v=weights(doc);
    for (const [key,x] of q) score+=x*(v.get(key)||0);
    return {score, rule:rules[i]};
  }).filter(item=>item.score>0).sort((a,b)=>b.score-a.score).slice(0,3).map(item=>item.rule);
}

function offline(path, input) {
  const key = "kayui-v1";
  const db = JSON.parse(localStorage.getItem(key)) || {
    rules: window.KAYUI.manual.map(r=>({...r,version:1})), notes:[]
  };
  const lookup = id=>db.rules.find(row=>row.id===id);
  db.drafts ??= [];
  if(path==="/state") return {rules:db.rules,drafts:db.drafts,notes:db.notes.map(n=>{
    const r=lookup(n.rule); return {...n,latest:r.version,text:r.text};
  })};
  if(path==="/search") return rank(db.rules,input.text);
  if(path==="/drafts"){
    db.counter=(db.counter||0)+1;
    db.drafts.unshift({id:db.counter,diary:input.text});
  } else if(path==="/notes" || path==="/revisions"){
    const r=lookup(input.rule);
    if(r.version!==input.version) throw Error("手順を再読み込みしてください。");
    if(path==="/notes" && input.draft!=null){
      const i=db.drafts.findIndex(d=>d.id===input.draft && d.diary===input.text);
      if(i<0) throw Error("日報を再読み込みしてください。");
      db.drafts.splice(i,1);
    }
    if(path==="/notes") db.notes.unshift({id:db.notes.length+1,diary:input.text,
      rule:r.id,version:r.version,original:r.text});
    else {
      if(!input.text || input.text===r.text) throw Error("変更した手順を入力してください。");
      r.version++; r.text=input.text;
    }
  } else if (path.endsWith("/review")){
    const note=db.notes.find(n=>n.id===Number(path.split("/")[2]));
    const r=lookup(note.rule);
    if(r.version!==input.version) throw Error("手順を再読み込みしてください。");
    note.version=r.version; note.original=r.text;
  } else throw Error("端末版では利用できません。");
  localStorage.setItem(key,JSON.stringify(db));
  return {};
}
