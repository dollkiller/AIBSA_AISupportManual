const $ = id=>document.getElementById(id);
const cfg=window.KAYUI;
const nav=document.querySelectorAll("nav button");
let state={rules:[],notes:[]}, editing, view="home", generation=0;
$("mode").textContent=cfg.offline?"端末内デモ":cfg.base?"API 接続版":"PC 版";
$("storage").textContent=cfg.offline?"この端末だけに保存します。PC版とは同期しません。":cfg.base?"設定済みの研修用サーバーに保存します。":"このPCのデータベースに保存します。";
$("pdf").hidden=cfg.offline;

async function api(path, body){
  if(cfg.offline) return offline(path,body);
  const form=body instanceof FormData;
  const opts=body?{method:"POST",body:form?body:JSON.stringify(body),
    headers:form?{}:{"Content-Type":"application/json"}}:{};
  const res=await fetch(cfg.base+"/api"+path,{...opts,cache:"no-store"});
  if(!res.ok){
    const msg=await res.json().catch(()=>({}));
    throw Error(typeof msg.detail==="string"?msg.detail:"処理に失敗しました。入力を確認してください。");
  }
  return res.json();
}
function notice(msg,error=false){
  $("notice").textContent=msg; $("notice").classList.toggle("error",error);
  $("notice").hidden=!msg;
  if(msg) window.scrollTo(0,0);
}
async function act(job,button){
  if(button) button.disabled=true;
  try {await job();}
  catch(err){notice(err instanceof TypeError?"接続できません。サーバーの起動を確認してください。":err.message,true);}
  finally{if(button) button.disabled=false;}
}
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
function button(text,fn){
  const el=node("button",text); el.type="button";
  el.onclick=()=>act(fn,el); return el;
}
function card(rule){
  const item=node("article");
  item.append(node("small",rule.id+"　／　第"+rule.version+"版"),node("strong",rule.text));
  return item;
}
function renderManual(){
  const term=$("filter").value.trim().toLowerCase();
  const list=state.rules.filter(r=>(r.id+r.text).toLowerCase().includes(term));
  $("rules").replaceChildren(...list.map(rule=>{
    const item=card(rule);
    item.append(button("改訂する",()=>edit(rule,rule.text))); return item;
  }));
  if(!list.length) $("rules").append(node("p","一致する手順がありません。"));
}
function edit(rule,text){
  editing=rule; $("before").textContent=rule.id+"　現在の内容　"+rule.text;
  $("newText").value=text; if ($("edit").showModal) $("edit").showModal(); else $("edit").setAttribute("open","");
}
function renderNotes(){
  const pending=state.notes.filter(n=>n.latest!==n.version).length;
  $("badge").textContent=pending; $("badge").hidden=!pending;
  $("noteInfo").textContent=state.notes.length?
    "保存済み "+state.notes.length+" 件　／　再確認 "+pending+" 件":"日報から手順を選んで保存すると、ここで復習できます。";
  $("entries").replaceChildren(...state.notes.map(n=>{
    const item=node("article"), changed=n.version!==n.latest;
    const head=node("div",null,"row");
    head.append(node("small",n.rule+"　／　第"+n.latest+"版"),node("span",changed?"要再確認":"確認済み",changed?"chip alert":"chip"));
    item.append(head,node("p","日報　"+n.diary));
    if(changed) item.append(node("p","以前の手順　"+n.original));
    item.append(node("strong","現行の手順　"+n.text));
    if(changed) item.append(button("変更を確認しました",async()=>{
      await api("/notes/"+n.id+"/review",{version:n.latest});
      await refresh(); notice("確認済みにしました。");
    }));
    return item;
  }));
}
async function refresh(){
  state=await api("/state"); renderManual(); renderNotes();
}
function change(page){
  view=page; notice(""); window.scrollTo(0,0);
  for(const b of nav){
    const active=page===b.dataset.page;
    b.classList.toggle("active",active);
    b.setAttribute("aria-current",active?"page":"false");
    $(b.dataset.page).hidden=!active;
  }
}
function reset(){
  generation++; $("results").hidden=true; $("count").textContent=$("diary").value.length+" / 500";notice("");
}
for(const b of nav) b.onclick=()=>act(async()=>{change(b.dataset.page);await refresh();});
$("diary").oninput=reset;
const examples=["詰め替え袋の個別包装を無料と案内した。","のしに書くお名前の漢字と読み方を確認し忘れた。","発送日と受け取り希望日を混同した。"];
document.querySelectorAll(".examples button").forEach((b,i)=>b.onclick=()=>{
  $("diary").value=examples[i]; reset(); $("diary").blur();
});
$("diaryForm").onsubmit=e=>{
  e.preventDefault();
  const text=$("diary").value.trim();
  if(!text) return notice("日報を入力してください。",true);
  const request=++generation;
  act(async()=>{
    await refresh();
    const top=await api("/search",{text});
    if(generation!==request || view!=="home") return;
    function choice(rule){
      const item=card(rule);
      item.append(button("この手順を個人メモに保存",async()=>{
        if(request!==generation) return;
        generation++;
        try {await api("/notes",{rule:rule.id,version:rule.version,text});}
        catch(error){$("results").hidden=true;throw error;}
        $("diary").value="";reset();change("notes");await refresh();notice("日報と手順を保存しました。");
      }));return item;
    }
    $("matches").replaceChildren(...top.map(choice));
    if(!top.length) $("matches").append(node("p","候補が見つかりません。手順一覧から選んでください。"));
    $("others").replaceChildren(...state.rules.filter(r=>!top.some(t=>t.id===r.id)).map(choice));
    $("results").hidden=false; $("results").querySelector("h2").focus();
    $("results").scrollIntoView({block:"start"});
  },$("find"));
};
$("filter").oninput=renderManual;
function closeEdit(){if($("edit").close) $("edit").close();else $("edit").removeAttribute("open"); $("newText").setCustomValidity("");}
$("cancel").onclick=()=>closeEdit();
$("editForm").onsubmit=e=>{
  e.preventDefault();
  const text=$("newText").value.trim();
  if(!text||text===editing.text){$("newText").setCustomValidity("変更した内容を入力してください。");$("newText").reportValidity();return;}
  closeEdit();
  act(async()=>{
    await api("/revisions",{rule:editing.id,version:editing.version,text});
    reset(); $("preview").replaceChildren(); $("upload").value="";
    await refresh(); notice("手順を改訂しました。個人メモで再確認できます。");
  });
};
$("newText").oninput=()=>$("newText").setCustomValidity("");
$("edit").onclose=()=>$("newText").setCustomValidity("");
$("upload").onchange=()=>act(async()=>{
  $("preview").replaceChildren(); notice("");
  const file=$("upload").files[0];if(!file)return;
  const data=new FormData();data.append("file",file);
  const rows=await api("/preview",data);
  $("preview").append(node("p",rows.length+" 件読み取りました。"));
  for(const row of rows){
    const item=node("article");
    const target=state.rules.find(r=>r.id===row.id);
    item.append(node("small",row.id+"　p."+row.page),node("p",row.text));
    if(target&&target.text!==row.text) item.append(button("改訂案として確認",()=>edit(target,row.text)));
    else item.append(node("small",target?"現行と同じ":"未登録の手順"));
    $("preview").append(item);
  }
},$("upload"));
act(refresh);

