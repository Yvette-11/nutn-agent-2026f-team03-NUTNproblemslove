const $=id=>document.getElementById(id)
const icons={
school:'M2 9 12 3l10 6M4 10h16M3 21h18M6 13v5m6-5v5m6-5v5',
home:'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
tool:'M14 6a6 6 0 0 0-7 7l-5 5 4 4 5-5a6 6 0 0 0 7-7l-4 4-4-4Z',
clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
edit:'M12 4H4v16h16v-8M18 2l4 4-11 11H7v-4Z',
route:'M8 5h9a4 4 0 0 1 0 8H7a3 3 0 0 0 0 6h9M8 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
pin:'M20 10q0 5-8 12Q4 15 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
layers:'M2 7 12 2l10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5',
search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0M16 16l6 6',
shield:'M12 2 3 6q0 12 9 16 9-4 9-16ZM8 12l3 3 5-6'}
document.querySelectorAll('i').forEach(i=>i.innerHTML='<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[i.dataset.i]+'"/></svg>')
const names={models:'檢查模型',read:'本機知識庫',multi:'多代理離線',live:'Gemini Live',multiLive:'多代理 Live',tools:'MCP 工具',invalid:'空白輸入',boundary:'評估器邊界',draft:'建立草稿',replay:'同 ID 重送'}
let session,last,pending
const records=[]
const sessionReady=fetch('/session').then(r=>r.json()).then(s=>{session=s;$('status').textContent='本機已連線'}).catch(()=>$('status').textContent='連線失敗')
function add(parent,tag,text,cls=''){
 const el=document.createElement(tag);el.textContent=text;el.className=cls;parent.append(el);return el
}
function detail(parent,title,data){
 const box=add(parent,'details','');add(box,'summary',title);add(box,'pre',JSON.stringify(data,null,2))
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('nav button').forEach(x=>{x.classList.toggle('active',x===b);$(x.dataset.page).hidden=x!==b})
})
function reset(){
 last=null;$('answer').hidden=true;$('guide').hidden=false
 $('count').textContent=$('problem').value.length+' / 500'
}
$('problem').oninput=$('location').oninput=reset
document.querySelectorAll('.examples button').forEach(b=>b.onclick=()=>{$('problem').value='宿舍'+b.textContent;reset();$('problem').focus()})
$('mode').onchange=async()=>{
 reset();const m=$('mode').value
 $('models').hidden=!/live/i.test(m)
 $('available').replaceChildren()
 await sessionReady
 if(m!==$('mode').value)return
 $('hint').textContent=(m==='multi'||m==='multiLive'?'多代理僅供查詢，建立草稿請用本機知識庫。':'')+(/live/i.test(m)?(session?.[m]?'Live 會將輸入傳送至 Gemini，可能產生費用，請勿輸入個資。':(session?.hint||'請檢查設定，再按檢查模型。')):'')
}
$('models').onclick=async()=>{
 const out=$('available')
 out.textContent='正在讀取模型清單…'
 const r=await run('models')
 out.replaceChildren()
 if(r.error){$('hint').textContent=r.error;return}
 session.live=session.multiLive=true
 $('hint').textContent='Live 會將輸入傳送至 Gemini，可能產生費用，請勿輸入個資。'
 add(out,'p',r.backend+' · '+r.selected+'。'+r.note)
 detail(out,'查看模型清單（'+r.models.length+'）',r.models)
}
async function run(mode,data={}){
 document.querySelectorAll('button,input,select,textarea').forEach(x=>x.disabled=true)
 $('status').textContent='處理中…'
 try{
  await sessionReady
  const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Session':session.sid},body:JSON.stringify({mode,...data})})
  const r=await response.json()
  const {ticket,...safe}=r
  records.unshift([new Date().toLocaleTimeString()+'　'+names[mode]+'　'+(r.error?'失敗':r.passed===false?'未通過':'完成')+'　'+(r.seconds??0)+' 秒',safe])
  records.splice(30);$('history').replaceChildren()
  records.forEach(([title,obj])=>detail($('history'),title,obj))
  $('status').textContent='本機已連線'
  return r
 }catch{$('status').textContent='連線失敗';return {error:'無法連線，請確認本機服務已啟動。'}}
 finally{document.querySelectorAll('button,input,select,textarea').forEach(x=>x.disabled=false)}
}
const answer=$('answer'),diag=$('diagnostic')
function err(el,r){
 if(!r.error)return false
 let msg=r.error
 try{msg=JSON.parse(msg).message||msg}catch{}
 add(el,'p',msg,'error');return true
}
$('query').onsubmit=async e=>{
 e.preventDefault();reset();$('guide').hidden=true;answer.hidden=false
 answer.textContent='正在查詢修繕資訊…'
 const r=await run($('mode').value,{problem:$('problem').value,location:$('location').value})
 answer.replaceChildren();add(answer,'h2',r.error?'查詢未完成':'查詢結果')
 if(matchMedia('(max-width:780px)').matches)answer.scrollIntoView({block:'start'})
 if(err(answer,r))return
 if(r.model&&/live/i.test(r.mode))add(answer,'p','Gemini · '+r.model)
 if(r.final_answer)add(answer,'pre',r.final_answer)
 if(!r.info){
  detail(answer,'多代理分工與來源',r.board)
  add(answer,'button','改用本機查詢並準備草稿').onclick=()=>{$('mode').value='read';$('mode').onchange();$('query').requestSubmit()}
  return
 }
 last=r
 const info=r.info
 add(answer,'b',info.repair_system);add(answer,'p',info.repair_category)
 add(answer,'p','必填項目：'+info.required_information.join('、'))
 detail(answer,'查看資料來源與原文',info.evidence)
 const f=add(answer,'form','')
 for(const [id,label] of [['unit','申請單位'],['building','所在建築／棟別']]){
  add(f,'label',label).htmlFor=id
  const input=add(f,'input','');Object.assign(input,{id,required:true,maxLength:100,placeholder:id==='unit'?'例：學生':'例：宿舍 A 棟'})
 }
 add(f,'button','預覽報修草稿','primary')
 f.onsubmit=e=>{e.preventDefault();preview(false)}
}
function preview(test){
 if(!last){diag.textContent='請先在修繕查詢使用本機知識庫或 Gemini Live 成功查詢。';return}
 const unit=test?'學生':$('unit').value.trim(),building=test?'測試用棟別':$('building').value.trim()
 pending={test,unit,building,ticket:last.ticket}
 $('summary').textContent=['故障：'+last.query.problem_description,'地點：'+last.query.location,'類別：'+last.info.repair_category,'單位：'+unit,'建築：'+building].join('\n')
 $('warning').textContent=test?'將用同一編號寫入兩次，預期僅建立一份本機測試草稿。':'只建立本機 Markdown 草稿，不會送出正式報修。'
 $('phrase').value='';$('preview').showModal()
}
$('cancel').onclick=()=>$('preview').close()
$('replay').onclick=()=>preview(true)
$('confirm').onsubmit=async e=>{
 e.preventDefault();$('preview').close()
 const {test,...data}=pending
 const r=await run(test?'replay':'draft',{...data,confirm:$('phrase').value})
 const target=test?diag:answer
 target.replaceChildren()
 if(err(target,r))return
 add(target,'h2',test?(r.passed?'重送測試通過':'重送測試未通過'):'本機草稿已建立')
 add(target,'p',r.result.file+' · 尚未送出')
 add(target,'pre',r.content)
 const copy=add(target,'button','複製草稿','primary')
 copy.onclick=async()=>{try{await navigator.clipboard.writeText(r.content);copy.textContent='已複製'}catch{copy.textContent='請選取上方文字複製'}}
 if(test)detail(target,'兩次寫入結果',[r.result,r.second])
 else add(target,'button','開始新查詢').onclick=()=>{$('query').reset();$('mode').onchange()}
}
async function check(mode){
 if(mode==='invalid')reset()
 diag.textContent='執行中…';const r=await run(mode);diag.replaceChildren()
 if(!err(diag,r))add(diag,'pre',JSON.stringify(r,null,2))
}
$('boundary').onclick=()=>check('boundary')
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>check(b.dataset.tool))
