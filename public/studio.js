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
const movie=$('movie')
const chapters=[0,17.215,22.610,27.493,36.848,49.359]
const topics=t(['المقدمة','ما هو الإخلاص؟','الإخلاص والرياء','مساعدة المحتاج','آثار الإخلاص','لنتأمل'],
 ['Introduction','What is sincerity?','Sincerity and showing off','Helping others','Effects of sincerity','Reflection'])
chapters.forEach((time,i)=>button($('chapters'),'0'+(i+1)+'　'+topics[i],()=>{
 movie.currentTime=time
 movie.play()
}))
const questions=[
 [27.2,'ما المقصود بالإخلاص؟',['طلب مدح الآخرين','قصد وجه الله تعالى'],1],
 [36.55,'هل ينتظر المخلص الشكر على مساعدته؟',['لا','نعم'],0],
 [49.1,'من آثار الإخلاص',['طلب الثناء','طمأنينة القلب'],1]]
let previous=0,results=new Map()
movie.onseeking=()=>previous=movie.currentTime
movie.ontimeupdate=()=>{
 const now=movie.currentTime
 Array.from($('chapters').children).forEach((el,i)=>el.classList.toggle('current',now>=chapters[i]&&now<(chapters[i+1]||Infinity)))
 const q=questions.find(([time])=>time>previous&&time<=now&&!results.has(time))
 previous=now
 if(!q||!$('quiz').checked||$('question').open)return
 movie.pause()
 $('ask').textContent=q[1]
 $('answers').replaceChildren()
 $('feedback').textContent=''
 $('resume').disabled=true
 q[2].forEach((answer,i)=>button($('answers'),answer,()=>{
  results.set(q[0],i===q[3])
  $('feedback').textContent=i===q[3]?t('أحسنتِ','Correct'):t('الإجابة الصحيحة هي ','Correct answer is ')+q[2][q[3]]
  for(const b of $('answers').children)b.disabled=true
  $('resume').disabled=false
  $('score').textContent=t('الإجابات الصحيحة ','Correct answers ')+[...results.values()].filter(Boolean).length+' / '+questions.length
 }))
 $('question').showModal()
}
$('question').onclose=()=>movie.play()
movie.onended=()=>{results.clear();previous=0}
const names=t(['السبورة البيضاء','العاجي الأنيق','الطباشيرية','دفتر الملاحظات','نور المعرفة','التعليم الحديث','الأكاديمي الداكن'],
 ['Whiteboard','Ivory','Chalkboard','Notebook','Light of knowledge','Modern','Dark academia'])
names.forEach((name,i)=>$('theme').add(new Option(name,i)))
$('theme').value=localStorage.getItem('namaa.theme')||1
function edit(){
 const text=$('script').value.trim()
 const n=text?text.split(/\s+/).length:0
 $('count').textContent=n+t(' كلمة · نحو ',' words · about ')+Math.ceil(n/130)+t(' د',' min')
 const theme=$('theme').value
 localStorage.setItem('namaa.theme',theme)
 $('preview').style.backgroundColor='#'+['fffefa','fffbf1','163f39','fff6e6','fbf8ec','ffffff','13233d'][theme]
 $('preview').style.color=[2,6].includes(+theme)?'white':'#23483e'
 const sample=document.createElement('span')
 sample.textContent=$('title').value||text.slice(0,65)||t('من كلماتكِ تبدأ المعرفة','Knowledge begins with your words')
 $('preview').replaceChildren(sample)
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
$('logout').onclick=()=>location.reload()
const voiceNames={'ar-SA-ZariyahNeural':'زريّة · السعودية','ar-IQ-RanaNeural':'رنا · العراق','ar-EG-SalmaNeural':'سلمى · مصر','ar-AE-FatimaNeural':'فاطمة · الإمارات','ar-KW-NouraNeural':'نورة · الكويت','ar-LB-LaylaNeural':'ليلى · لبنان'}
$('listen').disabled=true
$('notice').textContent=t('خدمة إنشاء الفيديو غير متصلة حاليًا. يمكنكِ تجربة رفع النص ومعاينته فقط. لن يُحفظ عند إغلاق الصفحة.','Preview available. New video creation requires the cloud service. Closing this page clears the draft.')
async function request(path,method='GET',data){
 const r=await fetch(api+path,{method,headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(data),cache:'no-store',redirect:'error'})
 if(!r.ok)throw Error(String(r.status))
 return r
}
function guard(fn){return async e=>{
 try{await fn(e)}catch(err){$('notice').textContent=t('تعذّر إتمام الطلب ','Request failed ')+err.message}
}}
async function refresh(){
 const jobs=await (await request('/jobs')).json()
 clearTimeout(poll)
 if(jobs.some(j=>['queued','rendering'].includes(j.status)))poll=setTimeout(guard(refresh),15000)
 $('jobs').replaceChildren()
 for(const job of jobs){
  const base='/jobs/'+job.id
  const card=document.createElement('article')
  card.textContent=job.title+' · '+(t({ready:'مكتمل',failed:'تعذّر الإنشاء',queued:'بالانتظار',rendering:'قيد الإنشاء'}, {})[job.status]||job.status)+' '+job.progress+'%'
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
 $('access').hidden=false
 $('notice').textContent=t('أدخلي رمز العائلة لإنشاء الفيديو وفتح دروسكِ','Enter your family key to create videos and open your library')
 $('access').onsubmit=guard(async e=>{
  e.preventDefault()
  token=e.target.elements[0].value.trim()
  const voices=await (await request('/voices')).json()
  $('voice').replaceChildren(...voices.map(v=>new Option(t(voiceNames[v]||v,v),v)))
  const preferred=localStorage.getItem('namaa.voice')||'ar-SA-ZariyahNeural'
  if(voices.includes(preferred))$('voice').value=preferred
  $('voice').onchange=()=>localStorage.setItem('namaa.voice',$('voice').value)
  await refresh()
  $('access').hidden=true
  $('file').accept='.txt,.docx,.pdf'
  $('file').previousElementSibling.textContent=t('استيراد مستند','Import document')
  $('make').disabled=$('listen').disabled=false
  $('notice').textContent=t('تم الاتصال','Connected')
  $('logout').hidden=false
  e.target.reset()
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
  await request('/jobs','POST',{title:$('title').value||$('script').value.trim().slice(0,50),text:$('script').value,theme:+$('theme').value,voice:$('voice').value,pen:$('pen').checked,captions:$('captions').checked})
  await refresh()
  location.hash='library'
  $('library').scrollIntoView()
 }finally{$('make').disabled=false}
})
