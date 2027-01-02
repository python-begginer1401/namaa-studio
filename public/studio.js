'use strict'
const $=id=>document.getElementById(id)
const en=new URLSearchParams(location.search).has('en')
const t=(a,b)=>en?b:a
if(en){
 document.documentElement.dir='ltr'
 document.documentElement.lang='en'
 document.querySelectorAll('[data-en]').forEach(el=>el.textContent=el.dataset.en)
 $('language').textContent='العربية'
}
$('language').onclick=()=>location.search=en?'':'?en'
function button(parent,label,action){
 const b=document.createElement('button')
 b.type='button'
 b.textContent=label
 b.onclick=action
 parent.append(b)
 return b
}
const names=t(['السبورة البيضاء','العاجي الأنيق','الطباشيرية','دفتر الملاحظات','نور المعرفة','التعليم الحديث','الأكاديمي الداكن'],
 ['Whiteboard','Ivory','Chalkboard','Notebook','Light of knowledge','Modern','Dark academia'])
names.forEach((name,i)=>$('theme').add(new Option(name,i)))
$('theme').value=localStorage.getItem('namaa.theme')||1
let scenes=[],sceneNumber=0
const patterns=window.illustrations.topics.map(([key,pattern])=>[key,new RegExp(pattern,'i')])
function matchIcons(text){
 const words=text.replace(/[\u0640\u064b-\u065f\u0670\u06d6-\u06ed]/g,'').replace(/[أإآٱ]/g,'ا')
 return patterns.filter(([,pattern])=>pattern.test(words)).map(([key])=>key)
}
function planScenes(text){
 const context=matchIcons($('title').value)
 let previous=''
 scenes=[]
 for(const phrase of text.split(/(?<=[.!?؟،,؛])\s+|\n+/)){
  let current=''
  for(const word of phrase.split(/\s+/)){
   if(current&&current.length+word.length>61){scenes.push({text:current});current=''}
   current=(current+' '+word).trim()
  }
  if(current)scenes.push({text:current})
 }
 for(const scene of scenes){
  const direct=matchIcons(scene.text)
  const choices=direct.length?direct:context
  scene.icon=choices.find(x=>x!==previous)||choices[0]||previous||'book'
  previous=scene.icon
 }
 sceneNumber=0
 showScene()
}
function showScene(){
 const preview=$('preview'),scene=scenes[sceneNumber]
 $('sceneControls').hidden=scenes.length<2
 $('sceneIndex').textContent=(sceneNumber+1)+' / '+scenes.length
 $('prevScene').disabled=sceneNumber===0
 $('nextScene').disabled=sceneNumber>=scenes.length-1
 preview.replaceChildren()
 if(!scene){preview.textContent=$('title').value||t('معاينة الدرس','Lesson preview');return}
 const text=document.createElement('span')
 text.textContent=scene.text
 const ns='http://www.w3.org/2000/svg'
 const svg=document.createElementNS(ns,'svg')
 svg.setAttribute('viewBox','-10 -12 320 230')
 svg.setAttribute('aria-hidden','true')
 svg.dataset.icon=scene.icon
 const strokes=window.illustrations.paths[scene.icon]
 strokes.forEach((d,i)=>{
  const path=document.createElementNS(ns,'path')
  path.setAttribute('d',d)
  path.setAttribute('pathLength','1')
  path.style.animationDelay=(.25+1.55*i/strokes.length)+'s'
  path.style.animationDuration=(1.8/strokes.length)+'s'
  svg.append(path)
 })
 preview.append(text,svg)
}
$('prevScene').onclick=()=>{if(sceneNumber>0){sceneNumber--;showScene()}}
$('nextScene').onclick=()=>{if(sceneNumber+1<scenes.length){sceneNumber++;showScene()}}
function edit(){
 const text=$('script').value.trim()
 const n=text?text.split(/\s+/).length:0
 $('count').textContent=n+t(' كلمة · نحو ',' words · about ')+Math.ceil(n/130)+t(' د',' min')
 const theme=$('theme').value
 localStorage.setItem('namaa.theme',theme)
 $('preview').style.backgroundColor='#'+['fffefa','fffbf1','163f39','fff6e6','fbf8ec','ffffff','13233d'][theme]
 $('preview').style.color=[2,6].includes(+theme)?'white':'#23483e'
 planScenes(text)
 $('phrases').replaceChildren()
 for(const phrase of text.split(/(?<=[.!?؟،,؛])\s+|\n+/)){
  const li=document.createElement('li')
  li.textContent=phrase
  $('phrases').append(li)
 }
}
for(const id of ['title','script','theme'])$(id).oninput=edit
$('file').onchange=async()=>{
 const file=$('file').files[0]
 if(!file)return
 const ext=file.name.split('.').pop().toLowerCase()
 let content
 try{
  if(file.size>5000000)throw Error()
  if(ext==='txt')content=await file.text()
  else if(ext==='docx'){
   const data=fflate.unzipSync(new Uint8Array(await file.arrayBuffer()),{
    filter:entry=>entry.name==='word/document.xml'&&entry.originalSize<8000000
   })['word/document.xml']
   if(!data)throw Error()
   const xml=new DOMParser().parseFromString(new TextDecoder().decode(data),'application/xml')
   const ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
   content=[...xml.getElementsByTagNameNS(ns,'p')].map(p=>
    [...p.getElementsByTagNameNS(ns,'t')].map(n=>n.textContent).join('')
   ).join('\n')
  }else if(ext==='pdf'){
   const pdfjs=await import('./vendor/pdf.min.mjs')
   pdfjs.GlobalWorkerOptions.workerSrc=new URL('./vendor/pdf.worker.min.mjs',location.href).href
   const pdf=await pdfjs.getDocument({data:await file.arrayBuffer(),isEvalSupported:false}).promise
   try{
    if(pdf.numPages>100)throw Error()
    const pages=[]
    for(let i=1;i<=pdf.numPages;i++){
     const page=await pdf.getPage(i)
     const result=await page.getTextContent()
     pages.push(result.items.map(item=>item.str+(item.hasEOL?'\n':' ')).join(''))
    }
    content=pages.join('\n')
   }finally{await pdf.destroy()}
   alert(t('راجعي ترتيب النص المستخرج من ملف PDF','Check the extracted PDF text order'))
  }else throw Error()
  if(!content.trim())throw Error()
 }catch{
  return alert(t('تعذّرت قراءة الملف. الصقي النص مباشرةً.','Could not read this file. Paste the text directly.'))
 }
 if(content.length>100000)return alert(t('الملف طويل جدًا','File too long'))
 $('script').value=content
 edit()
}
edit()
const api=window.NAMAA_API
let token=''
let currentPreview,poll
// Store an encrypted credential only after a successful family login.
async function deviceStore(action,record){
 const db=await new Promise((resolve,reject)=>{
  const req=indexedDB.open('namaa-studio-device-v1',1)
  req.onupgradeneeded=()=>req.result.createObjectStore('login')
  req.onsuccess=()=>resolve(req.result)
  req.onerror=()=>reject(req.error)
 })
 try{
  return await new Promise((resolve,reject)=>{
   const tx=db.transaction('login',action==='read'?'readonly':'readwrite')
   const store=tx.objectStore('login')
   const op=action==='read'?store.get(api):action==='save'?store.put(record,api):store.delete(api)
   tx.oncomplete=()=>resolve(op.result)
   tx.onabort=()=>reject(tx.error)
  })
 }finally{db.close()}
}
async function saveLogin(value){
 const key=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt'])
 const iv=crypto.getRandomValues(new Uint8Array(12))
 const data=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,new TextEncoder().encode(value))
 await deviceStore('save',{key,iv,data})
}
async function readLogin(){
 const saved=await deviceStore('read')
 if(!saved)return ''
 return new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:saved.iv},saved.key,saved.data))
}
const tabs=typeof BroadcastChannel==='function'?new BroadcastChannel('namaa-studio-auth'):null
if(tabs)tabs.onmessage=()=>location.reload()
window.addEventListener('pageshow',event=>{if(event.persisted)location.reload()})
$('logout').onclick=async()=>{
 try{await deviceStore('clear')}
 catch{alert(t('امسحي بيانات الموقع لإزالة تسجيل الدخول المحفوظ','Clear site data to remove the saved login'))}
 tabs?.postMessage('logout')
 location.reload()
}
const voiceNames={'ar-SA-ZariyahNeural':'زريّة · السعودية','ar-IQ-RanaNeural':'رنا · العراق','ar-EG-SalmaNeural':'سلمى · مصر','ar-AE-FatimaNeural':'فاطمة · الإمارات','ar-KW-NouraNeural':'نورة · الكويت','ar-LB-LaylaNeural':'ليلى · لبنان'}
$('listen').disabled=true
$('notice').textContent=t('خدمة إنشاء الفيديو غير متصلة حاليًا. يمكنكِ تجربة رفع النص ومعاينته فقط. لن يُحفظ عند إغلاق الصفحة.','Preview available. New video creation requires the cloud service. Closing this page clears the draft.')
async function request(path,method='GET',data){
 const r=await fetch(api+path,{method,headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(data),cache:'no-store',redirect:'error'})
 if([401,403].includes(r.status)){
  await deviceStore('clear').catch(()=>{})
  if(!$('logout').hidden)location.reload()
 }
 if(!r.ok)throw Error(String(r.status))
 return r
}
function guard(fn){return async e=>{
 try{await fn(e)}catch(err){$('notice').textContent=t('تعذّر إتمام الطلب ','Request failed ')+err.message}
}}
let library=[],version=0
const active=job=>['queued','rendering'].includes(job.status)
async function refresh(partial=false){
 const current=++version
 clearTimeout(poll)
 let jobs
 try{
  if(partial){
   jobs=await Promise.all(library.map(async job=>active(job)?
    (await request('/jobs/'+job.id)).json():job))
  }else jobs=await (await request('/jobs')).json()
 }catch(error){
  if(current===version&&partial){
   $('notice').textContent=t('جارٍ إعادة الاتصال لتحديث حالة الفيديو','Reconnecting to check video status')
   poll=setTimeout(guard(()=>refresh(false)),10000)
   return
  }
  if(current===version&&library.some(active))poll=setTimeout(guard(()=>refresh(false)),15000)
  throw error
 }
 if(current!==version)return
 if(jobs.some(active)&&!document.hidden)poll=setTimeout(()=>refresh(true),5000)
 if(partial&&jobs.every((j,i)=>j.status===library[i].status&&j.progress===library[i].progress))return
 if(partial&&jobs.some((j,i)=>j.status==='ready'&&active(library[i]))){
  $('notice').textContent=t('الفيديو جاهز للتحميل من دروسي','Your video is ready in My lessons')
 }
 library=jobs
 $('jobs').replaceChildren()
 if(jobs.some(active)){
  const note=document.createElement('p')
  note.textContent=t('يمكنكِ إغلاق الصفحة والعودة لاحقًا. يستمر إنشاء الفيديو على السحابة.','You can close the page. Rendering continues in the cloud.')
  $('jobs').append(note)
 }
 for(const job of jobs){
  const base='/jobs/'+job.id
  const card=document.createElement('article')
  card.textContent=job.title+' · '+(t({ready:'مكتمل',failed:'تعذّر الإنشاء',queued:'بالانتظار',rendering:'قيد الإنشاء'}, {})[job.status]||job.status)+' '+job.progress+'%'
  if(active(job)){
   const bar=document.createElement('progress')
   bar.max=100
   bar.value=job.progress
   bar.setAttribute('aria-label',t('تقدم إنشاء الفيديو','Video progress'))
   card.append(bar)
  }
  const row=document.createElement('div')
  row.className='row'
  card.append(row)
  $('jobs').append(card)
  if(job.status==='ready'){
   button(row,t('مشاهدة','Play'),guard(async()=>{
    const player=$('privateMovie')
    if(player.src)URL.revokeObjectURL(player.src)
    player.src=URL.createObjectURL(await (await request(base+'/mp4')).blob())
    player.hidden=false
    player.scrollIntoView({block:'center'})
    await player.play()
   }))
   for(const ext of ['mp4','srt','vtt'])button(row,'↓ '+ext,guard(async()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(await (await request(base+'/'+ext)).blob())
    a.download='lesson.'+ext
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),60000)
   }))
  }
  button(row,t('تعديل نسخة','Edit copy'),guard(async()=>{
   const item=await (await request(base+'/script')).json()
   for(const k of ['title','theme','voice'])$(k).value=item[k]
   $('script').value=item.text
   edit()
   location.hash='create'
  }))
  button(row,t('حذف','Delete'),guard(async()=>{
   if(confirm(t('حذف الدرس؟','Delete lesson?'))){await request(base,'DELETE');await refresh()}
  }))
 }
}
if(/^https:\/\//.test(api)){
 document.addEventListener('visibilitychange',()=>{
  clearTimeout(poll)
  if(!document.hidden&&token&&!$('logout').hidden)guard(()=>refresh())()
 })
 // Accept a private link only in the fragment. Remove it before any API calls.
 function takeInvite(){
  if(!location.hash.startsWith('#join='))return ''
  const value=location.hash.slice(6)
  history.replaceState(null,'',location.pathname+location.search)
  return /^[A-Za-z0-9_-]{43}$/.test(value)?value:''
 }
 const invite=takeInvite()
 const prompt=t('لإنشاء الفيديو وفتح دروسكِ، افتحي الرابط الخاص الذي أُرسل إليكِ.','Open your private link to create videos and view your lessons.')
 let connecting=false
 async function login(value,restore){
  if(connecting||!$('logout').hidden)return
  connecting=true
  token=value
  $('retry').hidden=true
  $('retry').onclick=null
  try{
  $('notice').textContent=t('يمكنكِ كتابة الدرس أثناء الاتصال بالخدمة.','You can start writing while the studio connects.')
  const [voices]=await Promise.all([request('/voices').then(r=>r.json()),refresh()])
  $('voice').replaceChildren(...voices.map(v=>new Option(t(voiceNames[v]||v,v),v)))
  const preferred=localStorage.getItem('namaa.voice')||'ar-SA-ZariyahNeural'
  if(voices.includes(preferred))$('voice').value=preferred
  $('voice').onchange=()=>localStorage.setItem('namaa.voice',$('voice').value)
  $('library').hidden=$('myLessons').hidden=false
  $('file').accept='.txt,.docx,.pdf'
  $('file').previousElementSibling.textContent=t('استيراد مستند','Import document')
  $('make').disabled=$('listen').disabled=false
  $('notice').textContent=t('اختاري ملفًا أو الصقي النص ثم اضغطي إنشاء الفيديو. سيظهر الفيديو في دروسي.','Choose a file or paste text, then select Create video. Find the result in My lessons.')

  if(!restore){
   try{await saveLogin(value)}
   catch{$('notice').textContent=t('تم تسجيل الدخول لكن تعذّر حفظه على هذا الجهاز','Signed in, but this browser could not remember you.')}
  }
  $('logout').hidden=false
  }catch(err){
   token=''
   clearTimeout(poll)
   if(['401','403'].includes(err.message)){
    $('notice').textContent=prompt
   }else{
    $('notice').textContent=t('تعذّر الاتصال. حاولي مرة أخرى.','Unable to connect. Please try again.')
    $('retry').hidden=false
    $('retry').onclick=()=>login(value,restore)
   }
  }finally{connecting=false}
 }
 window.addEventListener('hashchange',()=>{
  const value=takeInvite()
  if(value)login(value,false)
 })
 if(invite)login(invite,false)
 else readLogin().catch(()=>'').then(value=>{
  if(connecting||token)return
  if(value)return login(value,true)
  $('notice').textContent=prompt
 })
}
$('listen').onclick=guard(async()=>{
 const r=await request('/preview','POST',{text:$('script').value.trim()||t('مرحبًا بكم في درس اليوم.','Welcome to today’s lesson.'),voice:$('voice').value})
 if(currentPreview)currentPreview.pause()
 const sound=currentPreview=new Audio(URL.createObjectURL(await r.blob()))
 sound.onended=()=>URL.revokeObjectURL(sound.src)
 await sound.play()
})
$('make').onclick=guard(async()=>{
 if(!$('script').value.trim())return $('script').focus()
 $('make').disabled=true
 try{
  const submitted=await request('/jobs','POST',{title:$('title').value||$('script').value.trim().slice(0,50),text:$('script').value,theme:+$('theme').value,voice:$('voice').value,pen:$('pen').checked,captions:$('captions').checked})
  const {id}=await submitted.json()
  library.unshift({id,status:'queued',progress:0,title:$('title').value||$('script').value.trim().slice(0,50)})
  await refresh()
  $('notice').textContent=t('تم استلام الدرس. يمكنكِ إغلاق الصفحة والعودة إلى دروسي لاحقًا.','Submitted. You can close the page and return to My lessons later.')
  location.hash='library'
  $('library').scrollIntoView()
 }finally{$('make').disabled=false}
})
