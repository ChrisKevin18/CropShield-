let hostedUploads=false
const el=id=>document.getElementById(id), crop=el('crop'), plant=el('plant'), file=el('file'), result=el('result'), btn=el('submit');
let token=localStorage.getItem('csFarmer'), plants=[], preview, revision=0;
const weeklyForm=el('weeklyForm'), weeklyFiles=el('weeklyFiles'), weeklyPhotoFields=el('weeklyPhotoFields');
let weeklyURLs=[],weeklyPhotos=[],weeklyCaptureMode='manual',weeklyStream,weeklyCaptureRevision=0;
let weeklyGPS=Promise.resolve(null),weeklyNewId=null,weeklySaving=false;

function line(parent,tag,value){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n}
async function api(path,options={}){
 const headers={'X-CropShield':'dashboard',...options.headers};
 if(token) headers.Authorization='Bearer '+token;
 const r=await fetch(path,{...options,headers});
 if(r.status===204)return null
 const data=await r.json()
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check the image and photo details.');
 return data
}

const form=el('scan'), language=el('language'), video=el('video'), start=el('start')
let lang=Number(localStorage.csLang)||0, latest, photo, stream, timer, generation=0, lastKey, state, weather, place, recognition, review, modelVersions={}
const t=k=>messages[k]?.[lang]||messages[k]?.[0]||messages.na[lang]
const json=(body,method='POST')=>({method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
function fail(key='error'){el('error').textContent=t(key)}
function field(parent,name,options){
 const label=line(el(parent),'label','')
 line(label,'span','').dataset.t=name
 const n=line(label,options?'select':'input','');n.name=name
 if(options){
 n.add(new Option('—',''))
 options.split(' ').forEach(key=>{const o=new Option('',key);o.dataset.t=key;n.add(o)})
 }else if(['duration_days','distance_cm'].includes(name)){
 n.type='number';n.min=name==='distance_cm'?1:0;n.max=name==='distance_cm'?10000:36500
 }else n.maxLength=name==='leaf_tag'?100:4000
}
for(const key of ['observations','duration_days','previous_treatment'])field('context',key)
for(const key of ['irrigation','fertilizer','soil_notes','recent_weather']){
 field('context',key);form.elements[key].maxLength=key==='stage'?120:400
}
for(const key of ['spreading','other_leaves_affected','waterlogged','wet_leaves','excess_nitrogen'])field('context',key,'yes no')
field('match','leaf_tag');field('match','distance_cm');field('match','lighting','indirect_daylight direct_sun artificial')
field('match','view','face_on oblique');field('match','leaf_side','upper lower')
let photoCapturedAt=null,activeHistoryKind='disease';
function capture(){
 const data=Object.fromEntries([...new FormData(form)].filter(([k,v])=>v.trim()))
 for(const k of ['spreading','other_leaves_affected','waterlogged','wet_leaves','excess_nitrogen'])if(data[k])data[k]=data[k]==='yes'
 for(const k of ['distance_cm','duration_days','age_days'])if(data[k])data[k]=Number(data[k])
 if(photoCapturedAt)data.captured_at=photoCapturedAt
 return data
}
function label(p){return t(p.classification?.label.split('::')[1]||'unknown')}
function area(s){return s.status==='estimated'?s.affected_area_percent+'% '+(s.category==='Healthy'?'':t(s.category)):t('na')}
let predictionSpeech=''
function render(){
 predictionSpeech=''
 el('askPrediction').hidden=!latest
 el('speech').hidden=!latest
 result.replaceChildren()
 stages()
 el('priority').textContent='';el('share').checked=false
 el('cloudAdvice').hidden=true
 el('analyse').hidden=!photo
 el('growth').hidden=state==='saved'
 el('plant').readOnly=state==='saved'
 el('cropChoice').hidden=state==='saved'
 el('retake').hidden=el('photo').hidden
 el('plantInfo').hidden=!photo&&state!=='saved'
 if(!latest)return
 const p=latest.prediction
 result.dataset.state=p.status
 const spoken=[]
 const add=(key,value)=>{const text=t(key)+' · '+value;line(result,'p',text);spoken.push(text)}
 const detected=p.detected_crop||p.classification?.crop.toLowerCase()||crop.value
 if(detected&&detected!=='auto')add('crop',t(detected))
 const condition=p.classification?t('ai')+' · '+label(p):t('unknown')
 line(result,'h3',condition)
 spoken.push(condition)
 if(p.classification){
  const cause=p.analysis?.summary?.[1]
  if(cause&&messages[cause])add('cause',t(cause))
  if(Number.isFinite(p.confidence))add('confidence',new Intl.NumberFormat(locales[lang],{style:'percent',maximumFractionDigits:1}).format(p.confidence))
 }else line(result,'p',t('verify'))
 predictionSpeech=spoken.join('. ')
 if(photo&&crop.value==='auto'){
  line(result,'b',t('choose'))
  if(p.detected_crop){
  const use=line(result,'button',t('checkCrop')+' · '+t(p.detected_crop))
   use.type='button';use.onclick=()=>{crop.value=p.detected_crop;crop.onchange()}
  }else{
   const options=line(result,'div','');options.className='row'
   for(const option of [...crop.options].filter(o=>o.value!=='auto')){
    const pick=line(options,'button',option.text);pick.type='button';pick.className='secondary'
    pick.onclick=()=>{crop.value=option.value;crop.onchange()}
   }
  }
 }
 btn.disabled=crop.value==='auto'||!photo
}
const routes={home:'scanner',pastNav:'past',weeklyNav:'weekly',skyNav:'sky',helpNav:'help'}
let page='scanner',historyURLs=[]
const growthSets={rice:'seedling tillering elongation booting heading flowering filling maturity',maize:'emergence vegetative tasseling silking filling maturity',wheat:'germination tillering elongation booting heading flowering filling maturity'}
const signals={maize:'tassel silk softGrain',rice:'shoots swollen headOut pollen softGrain',wheat:'shoots swollen headOut pollen softGrain'}
for(const key of ['growth_sign','stage'])field('growthFields',key,'na')
for(const key of ['field_id','variety','planting_date','age_days']){
 field('growthFields',key)
 const input=form.elements[key];input.maxLength=100
 if(key==='planting_date'){input.type='date';input.max=new Date().toLocaleDateString('sv-SE')}
 if(key==='age_days'){input.type='number';input.min=0;input.max=36500}
}
let suggestedCrop
function stages(){
 const scope=crop.value==='auto'?latest?.prediction.detected_crop||suggestedCrop:crop.value
 for(const [key,list] of [['stage',growthSets],['growth_sign',signals]]){
  const input=form.elements[key],old=input.value
  input.replaceChildren(new Option('—',''))
  for(const v of (list[scope]||'').split(' ').filter(Boolean))input.add(new Option(t(v),v))
  input.value=[...input.options].some(o=>o.value===old)?old:''
  input.disabled=!list[scope]||state==='saved'
 }
}
function stageText(g){
 if(!g?.stage)return t('needStage')
 return t(g.origin)+' · '+(messages[g.stage]?t(g.stage):g.stage)
}
function go(view,openRecord=false){
 if(btn.dataset.saving||weeklySaving)return
 if(view!=='weekly')stopWeeklyCamera()
 stopAudio();recognition?.abort()
 if(stream||page!==view&&(page==='chart'||view==='chart')||page===view&&view==='scanner'&&!openRecord)reset()
 if(view==='scanner'&&!openRecord&&state==='saved')reset()
 page=view
 for(const [id,key] of Object.entries(routes)){
  el(key).hidden=key!==view
  el(id).setAttribute('aria-current',key===view?'page':'false')
 }
 el(view==='chart'?'chartCapture':'scanner').append(form)
 crop.querySelector('[value=auto]')?.toggleAttribute('disabled',view==='chart')
 if(view==='chart'&&crop.value==='auto')crop.value='rice'
 if(view==='past'){
  if(photo)reset()
  if(!current()&&plants.length){
   const p=plants.at(-1);crop.value=p.crop_type.toLowerCase();plant.value=p.name;form.elements.field_id.value=p.field_id||''
  }
  el('search').oninput();historyView().catch(()=>fail())
 }
 if(view==='weekly'){
  if(photo)reset()
  populateWeeklyCrops()
  weeklyHistoryView(el('weeklyCrop').value).catch(()=>fail())
 }
 if(view==='scanner'&&!photo&&!latest&&!openRecord){
  crop.value='auto';suggestedCrop=null
  for(const input of form.querySelectorAll('[name]'))input.value=''
 }
 chartText();stages();window.scrollTo(0,0)
}
el('analyse').onclick=()=>{if(photo)select(photo)}
el('advise').onclick=async()=>{
 const row=latest,owner=current(),locale=lang
 if(!row?.id||!owner)return
 const box=el('priority');box.textContent=t('wait')
 try{
  const data=await api('/crop-monitoring/'+owner.crop_id+'/advice/'+row.id,json({share:el('share').checked,language:locales[lang].split('-')[0]}))
  if(row===latest&&locale===lang)box.textContent=[data.source==='local'?t('local'):'OpenAI',...data.steps.map(k=>t(k))].join(' · ')
 }catch{if(row===latest)box.textContent=t('verify')}
}
function current(){
 return plants.find(p=>p.crop_type.toLowerCase()===crop.value&&p.name===plant.value.trim()
  &&(p.field_id||'')===form.elements.field_id.value.trim())
}
function showReview(){
 el('case').hidden=!review
 if(!review)el('review').textContent=''
 if(review){
 el('consent').checked=review.consent_for_training
 el('review').textContent=review.verified_label?t('expert')+' · '+t(review.verified_label.split('::')[1])+' '+(review.expert_comments||''):review.case_id
 }
}
for(const [id,kind] of [['historyDisease','disease'],['historyHealth','health']]){
 el(id).onclick=()=>{
  activeHistoryKind=kind
  el('historyDisease').setAttribute('aria-pressed',String(kind==='disease'))
  el('historyHealth').setAttribute('aria-pressed',String(kind==='health'))
  historyView().catch(()=>fail())
 }
}
let pageOffset=0
async function historyView(offset=0){
 if(page!=='past')return
 pageOffset=offset
 const id=++revision,p=current(),h=el('history')
 historyURLs.forEach(url=>URL.revokeObjectURL(url));historyURLs=[]
 h.replaceChildren()
 el('newer').hidden=el('older').hidden=true
 if(!p){h.textContent=t('empty');return}
 const base='/crop-monitoring/'
 const part=await api(base+'history/'+p.crop_id+'?newest=true&limit=10&offset='+offset),records=part.records
 if(id!==revision)return
 el('newer').hidden=offset===0;el('older').hidden=offset+10>=part.total
 const selectedRecords=records.filter(row=>{
 const classification=row.prediction?.classification
 const label=(classification?.label||'').toLowerCase()
 const disease=row.prediction?.status==='identified'&&classification&&!label.endsWith('healthy')
 return activeHistoryKind==='disease'?disease:!disease
 })
 if(!selectedRecords.length){h.textContent=t('historyEmpty');return}
 for(const row of selectedRecords){
 const date=row.captured_at?new Date(row.captured_at).toLocaleDateString(locales[lang]):''
 const unresolved=row.prediction?.status!=='identified'||!row.prediction?.classification
 const b=line(h,'button',t('plant')+' · '+p.name+' · '+date+(unresolved?' · '+t('unableToAssess'):''))
 b.className='secondary'
 b.onclick=async()=>{
 go('scanner',true);reset();latest=row;state='saved';render();result.scrollIntoView()
 const stamp=generation
 try{
 const res=await fetch('/images/'+row.image_id,{headers:{Authorization:'Bearer '+token}})
 if(!res.ok)throw Error()
 const image=await res.blob()
 if(stamp!==generation)return
 display(image)
 for(const input of form.querySelectorAll('[name]')){
 const v=row.capture[input.name];input.value=typeof v==='boolean'?(v?'yes':'no'):v??''
 }
 if(row.case_id){
 const item=await api('/unknown-cases/'+row.case_id)
 if(stamp!==generation)return
 review=item;showReview()
 Object.assign(latest.capture,{symptoms:item.symptoms,observations:item.observations,previous_treatment:item.previous_treatment,duration_days:item.duration_days})
 render()
 for(const k of ['symptoms','duration_days','previous_treatment','observations','spreading','other_leaves_affected']){
 const v=item[k];form.elements[k].value=typeof v==='boolean'?(v?'yes':'no'):v??''
 }
 }
 }catch(error){el('error').textContent=error.message||t('error')}
 }
 }
}
async function weeklyHistoryView(cropId){
 const id=++revision,container=el('weeklyHistory')
 historyURLs.forEach(url=>URL.revokeObjectURL(url));historyURLs=[]
 container.replaceChildren()
 if(!cropId){container.textContent=t('weeklyNoHistory');return}
 const result=await api('/crop-monitoring/weekly/'+cropId)
 if(id!==revision)return
 if(!result.reports.length){container.textContent=t('weeklyNoHistory');return}
 const plant=plants.find(item=>item.crop_id===cropId)
 const values={
  'Looking healthy':'weeklyLookingHealthy',
  'Needs attention':'weeklyNeedsAttention',
  'Unable to assess':'weeklyUnable',
  'No visible symptoms':'weeklyNoSymptoms',
  'Possible disease detected':'weeklyPossibleDisease',
  Improving:'weeklyImproving',
  Stable:'weeklyStable',
  'Insufficient data':'weeklyInsufficient'
 }
 for(const item of result.reports){
  const card=line(container,'details','');card.className='weekly-report'
  const captureDate=item.captured_at?new Date(item.captured_at):new Date(item.week_start+'T00:00:00')
  line(card,'summary',t('plant')+' · '+(plant?.name||cropId)+' · '+captureDate.toLocaleDateString(locales[lang]))
  const detail=line(card,'div','')
  const report=item.report
  line(detail,'p',t('crop')+' · '+t(plant?.crop_type.toLowerCase()||'na'))
  line(detail,'p',t('weeklyLocation')+' · '+t('weeklyLocation_'+(report.location_status||'unavailable')))
  const diagnosis=report.diagnosis
  const condition=diagnosis?t(diagnosis.label.split('::')[1]):t('weeklyUncertain')
  const spoken=[t(plant?.crop_type.toLowerCase()||'na'),condition]
  line(detail,'h3',condition)
  if(diagnosis){
   if(diagnosis.cause){
    line(detail,'p',t('cause')+' · '+t(diagnosis.cause))
    spoken.push(t(diagnosis.cause))
   }
   const confidence=new Intl.NumberFormat(locales[lang],{style:'percent',maximumFractionDigits:1}).format(diagnosis.confidence)
   line(detail,'p',t('confidence')+' · '+confidence)
   spoken.push(t('confidence')+' · '+confidence)
  }
  const listen=line(detail,'button',t('listen'))
  listen.type='button';listen.className='secondary';listen.onclick=()=>speak(spoken.join('. '))
  line(detail,'p',t('capturedOn')+' · '+captureDate.toLocaleString(locales[lang]))
  line(detail,'p',t('weekStart')+' · '+new Date(item.week_start+'T00:00:00').toLocaleDateString(locales[lang]))
  line(detail,'p',t('reportCreated')+' · '+new Date(item.created_at).toLocaleString(locales[lang]))
  for(const [field,key] of [
   ['crop_condition','weeklyCropCondition'],['disease','weeklyDisease'],['growth','weeklyGrowth']
  ]){
   line(detail,'b',t(key));line(detail,'p',t(values[report[field]]||'weeklyUnable'))
  }
  line(detail,'b',t('weeklyNext'))
  const next=report.crop_condition==='Looking healthy'?'weeklyNextHealthy':
   report.crop_condition==='Needs attention'?'weeklyNextAttention':'weeklyNextAssess'
  line(detail,'p',t(next))
  const thumbs=line(detail,'div','');thumbs.className='weekly-thumbnails'
  if(item!==result.reports[0]){
   const compare=line(detail,'button',t('weeklyCompare'))
   compare.type='button';compare.className='secondary'
   compare.onclick=()=>{
    container.firstElementChild.open=true
    card.open=true
    if(compare.dataset.open)return
    compare.dataset.open='true'
    const latestThumbs=line(detail,'div','')
    line(latestThumbs,'p',t('latest')+' · '+(result.reports[0].captured_at||result.reports[0].week_start).slice(0,10))
    const strip=line(latestThumbs,'div','');strip.className='weekly-thumbnails'
    for(const imageId of result.reports[0].photo_ids)weeklyHistoryImage(imageId,strip,id).catch(()=>{})
    line(latestThumbs,'p',t('talkChangeCaution'))
   }
  }
  card.addEventListener('toggle',()=>{
   if(!card.open||card.dataset.loaded)return
   card.dataset.loaded='true'
   for(const imageId of item.photo_ids)weeklyHistoryImage(imageId,thumbs,id).catch(()=>{})
  })
 }
}
async function weeklyHistoryImage(imageId,parent,id){
 const response=await fetch('/images/'+imageId,{headers:{Authorization:'Bearer '+token}})
 if(!response.ok||id!==revision)return
 const image=await response.blob()
 if(id!==revision)return
 const img=document.createElement('img');img.alt=t('weeklyPhotos');img.src=URL.createObjectURL(image)
 historyURLs.push(img.src);parent.append(img)
}
function populateWeeklyCrops(){
 const select=el('weeklyCrop'),selected=select.value
 select.replaceChildren()
 for(const item of plants){
  const option=new Option(t(item.crop_type.toLowerCase())+' · '+item.name,item.crop_id)
  select.add(option)
 }
 select.value=plants.some(item=>item.crop_id===selected)?selected:plants[0]?.crop_id||''
 select.disabled=!plants.length
 el('weeklyOpen').disabled=!plants.length
}
function weeklyField(parent,key,options,value){
 const label=line(parent,'label',''),caption=line(label,'span',t(key));caption.dataset.t=key
 let input
 if(options){
  input=document.createElement('select')
  for(const optionKey of options.split(' ')){
   const option=new Option(t(optionKey),optionKey);option.dataset.t=optionKey;input.add(option)
  }
 }else{
  input=document.createElement('input')
  input.type=key==='distance_cm'?'number':'text'
  if(key==='distance_cm'){input.min='1';input.max='10000';input.step='any'}
  else input.maxLength=key==='leaf_tag'?100:4000
 }
 input.name=key;input.required=key!=='symptoms';input.value=value
 label.append(input)
 return input
}
function weeklyCountValid(){
 return weeklyCaptureMode==='fixed_burst' ? weeklyPhotos.length===5 : weeklyPhotos.length>=2&&weeklyPhotos.length<=4
}
function renderWeeklyFields(){
 weeklyURLs.forEach(url=>URL.revokeObjectURL(url));weeklyURLs=[]
 weeklyPhotoFields.replaceChildren()
 const valid=weeklyCountValid()&&weeklyPhotos.every(photo=>photo.file.size<=12582912)
 el('weeklySubmit').disabled=!valid
 el('weeklyError').textContent=weeklyPhotos.length&&!valid?t('weeklyCountError'):''
 el('weeklyCaptureStatus').textContent=valid?t('weeklyCaptureDone'):''
 el('weeklyRetake').hidden=!weeklyPhotos.length
 if(!valid)return
 weeklyPhotos.forEach((item,index)=>{
  const file=item.file
  const card=line(weeklyPhotoFields,'fieldset','');card.className='weekly-photo'
  const legend=line(card,'legend',t('weeklyPhoto')+' '+(index+1))
  legend.dataset.t='weeklyPhoto';legend.dataset.number=index+1
  const preview=document.createElement('img');preview.alt=file.name
  preview.src=URL.createObjectURL(file);weeklyURLs.push(preview.src);card.append(preview)
  if(weeklyCaptureMode==='fixed_burst'){
   const retake=line(card,'button',t('retake'))
   retake.type='button';retake.className='secondary'
   retake.onclick=()=>captureWeeklyBurst(index)
  }
  if(weeklyCaptureMode==='manual'){
   weeklyField(card,'leaf_tag',null,'frame-'+(index+1))
   const row=line(card,'div','');row.className='row'
   weeklyField(row,'view','face_on oblique','face_on')
   weeklyField(row,'leaf_side','upper lower','upper')
   weeklyField(card,'lighting','indirect_daylight direct_sun artificial','indirect_daylight')
   weeklyField(card,'distance_cm',null,'30')
   weeklyField(card,'symptoms',null,'')
  }
 })
}
function stopWeeklyCamera(){
 weeklyCaptureRevision++
 weeklyStream?.getTracks().forEach(track=>track.stop());weeklyStream=null
 const weeklyVideo=el('weeklyVideo');weeklyVideo.srcObject=null;el('weeklyCamera').hidden=true
 el('weeklyStop').hidden=true;el('weeklyProgress').hidden=true
 el('weeklyCaptureStart').disabled=false

}
function clearWeeklyCapture(){
 stopWeeklyCamera()
 el('weeklyPhotoFields').hidden=false
 weeklyFiles.value='';weeklyPhotos=[];weeklyCaptureMode='manual';weeklyGPS=Promise.resolve(null);weeklyNewId=null
 el('weeklyPhotoFields').replaceChildren();el('weeklyCaptureStatus').textContent=''
 el('weeklyError').textContent='';el('weeklySubmit').disabled=true;el('weeklyRetake').hidden=true
}
function weeklyWait(ms){return new Promise(resolve=>setTimeout(resolve,ms))}
function readWeeklyGPS(){
 return new Promise(resolve=>{
  if(!navigator.geolocation)return resolve(null)
  navigator.geolocation.getCurrentPosition(({coords})=>resolve({
   latitude:coords.latitude,longitude:coords.longitude,accuracy_m:coords.accuracy
  }),()=>resolve(null),{timeout:6500,maximumAge:0})
 })
}
async function captureWeeklyBurst(retakeIndex=null){
 if(el('weeklyCaptureStart').disabled||weeklySaving)return
 const id=++weeklyCaptureRevision,button=el('weeklyCaptureStart'),video=el('weeklyVideo')
 const progress=el('weeklyProgress'),status=el('weeklyCaptureStatus')
 const retake=Number.isInteger(retakeIndex)
 button.disabled=true
 el('weeklyError').textContent=''
 if(!retake){
  weeklyPhotos=[];weeklyNewId=null;weeklyCaptureMode='fixed_burst';weeklyFiles.value=''
  weeklyGPS=readWeeklyGPS()
  el('weekStart').value=thisWeekMonday()
 }
 el('weeklySubmit').disabled=true
 el('weeklyPhotoFields').hidden=true
 el('weeklyStop').hidden=false
 progress.value=0;progress.hidden=false
 try{
  const media=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false})
  if(id!==weeklyCaptureRevision){media.getTracks().forEach(track=>track.stop());return}
  weeklyStream=media;el('weeklyCamera').hidden=false;video.srcObject=media;await video.play()
  for(let attempt=0;attempt<(retake?1:5);attempt++){
   if(attempt||retake){
    const deadline=performance.now()+5000
    while(performance.now()<deadline){
     if(id!==weeklyCaptureRevision)return
     status.textContent=t('weeklyCaptureStep').replace('{current}',String(attempt)).replace('{total}','5')+
      ' · '+Math.ceil((deadline-performance.now())/1000)+' s'
     await weeklyWait(Math.min(200,Math.max(0,deadline-performance.now())))
    }
   }
   if(id!==weeklyCaptureRevision)return
   const blob=await fitUpload(await frameFrom(video,1600))
   if(id!==weeklyCaptureRevision)return
   const index=retake?retakeIndex:attempt
   weeklyPhotos[index]={file:new File([blob],`weekly-frame-${index+1}.jpg`,{type:'image/jpeg'}),capturedAt:new Date().toISOString()}
   progress.value=weeklyPhotos.length
   status.textContent=t('weeklyCaptureStep').replace('{current}',String(weeklyPhotos.length)).replace('{total}','5')
  }
  stopWeeklyCamera();renderWeeklyFields()
 }catch{
  if(id===weeklyCaptureRevision){
   stopWeeklyCamera();renderWeeklyFields();el('weeklyError').textContent=t('camera')
  }
 }finally{if(id===weeklyCaptureRevision||!weeklyStream)el('weeklyPhotoFields').hidden=false}
}
function populateWeeklyPlants(){
 const source=plants.find(p=>p.crop_id===el('weeklyCrop').value)
 const select=el('weeklyPlant'), prior=select.value
 select.replaceChildren()
 if(!source)return
 for(const item of plants.filter(p=>p.crop_type===source.crop_type&&(p.field_id||'')===(source.field_id||''))){
  select.add(new Option(item.name,item.crop_id))
 }
 select.add(new Option(t('weeklyNewPlant'),'new'))
 select.value=[...select.options].some(option=>option.value===prior)?prior:source.crop_id
}
function thisWeekMonday(){
 const monday=new Date();monday.setHours(0,0,0,0)
 monday.setDate(monday.getDate()-((monday.getDay()+6)%7))
 return monday.toLocaleDateString('sv-SE')
}
el('weeklyOpen').onclick=()=>{
 populateWeeklyCrops()
 populateWeeklyPlants()
 el('weekStart').value=thisWeekMonday()
 el('weeklyError').textContent=''
 clearWeeklyCapture()
 weeklyForm.hidden=false
 weeklyForm.scrollIntoView({behavior:'smooth',block:'start'})
}
el('weeklyCrop').onchange=()=>{
 clearWeeklyCapture();populateWeeklyPlants()
 if(page==='weekly')weeklyHistoryView(el('weeklyPlant').value||el('weeklyCrop').value).catch(()=>fail())
}
el('weeklyClose').onclick=()=>{
 weeklyForm.hidden=true;clearWeeklyCapture()
}
el('weeklyPlant').onchange=()=>{
 clearWeeklyCapture()
 weeklyHistoryView(el('weeklyPlant').value==='new'?'':el('weeklyPlant').value).catch(()=>fail())
}
el('weeklyStop').onclick=()=>{
 stopWeeklyCamera();el('weeklyPhotoFields').hidden=false
 if(weeklyPhotos.length!==5)clearWeeklyCapture()
 else renderWeeklyFields()
}
el('weeklyCaptureStart').onclick=()=>captureWeeklyBurst()

el('weeklyRetake').onclick=clearWeeklyCapture
weeklyFiles.onchange=async()=>{
 stopWeeklyCamera();weeklyGPS=Promise.resolve(null);weeklyCaptureMode='manual'
 const id=weeklyCaptureRevision
 try{
  const photos=await Promise.all([...weeklyFiles.files].slice(0,5).map(async file=>({file:await fitUpload(file),capturedAt:new Date().toISOString()})))
  if(id!==weeklyCaptureRevision)return
  weeklyPhotos=photos
  renderWeeklyFields()
 }catch{if(id===weeklyCaptureRevision){clearWeeklyCapture();el('weeklyError').textContent=t('weeklyCountError')}}
}
weeklyForm.onsubmit=async event=>{
 event.preventDefault()
 const cards=[...weeklyPhotoFields.querySelectorAll('.weekly-photo')]
 if(weeklySaving)return
 if(!weeklyCountValid()||cards.length!==weeklyPhotos.length)return renderWeeklyFields()
 if(!weeklyForm.reportValidity())return
 const captures=weeklyPhotos.map((item,index)=>{
  const card=cards[index]
  const capture=weeklyCaptureMode==='fixed_burst'
   ?{leaf_tag:'frame-'+(index+1)}
   :Object.fromEntries([...card.querySelectorAll('[name]')].map(input=>[input.name,input.value.trim()]))
  if(weeklyCaptureMode==='manual')capture.distance_cm=Number(capture.distance_cm)
  capture.captured_at=item.capturedAt
  return capture
 })
 if(new Set(captures.map(capture=>capture.leaf_tag.toLowerCase())).size!==captures.length){
  el('weeklyError').textContent=t('weeklyUniqueTags');return
 }
 const source=el('weeklyCrop'),plantSelect=el('weeklyPlant')
 const isNew=plantSelect.value==='new'
 if(isNew&&weeklyCaptureMode!=='fixed_burst'){
  el('weeklyError').textContent=t('weeklyNewCamera');return
 }
 weeklySaving=true
 const controls=[source,plantSelect,el('weeklyOpen'),el('weeklySubmit'),el('weeklyClose'),
  el('weeklyCaptureStart'),el('weeklyRetake'),weeklyFiles,...weeklyPhotoFields.querySelectorAll('button')]
 controls.forEach(control=>control.disabled=true)
 el('weeklyError').textContent=t('weeklyWorking')
 try{
  const payload=new FormData()
  payload.set('crop_id',isNew?source.value:plantSelect.value)
  if(isNew&&!weeklyNewId)weeklyNewId=crypto.randomUUID()
  payload.set('metadata',JSON.stringify({week_start:el('weekStart').value,capture_mode:weeklyCaptureMode,
   captures,gps:await weeklyGPS,new_plant_id:isNew?weeklyNewId:null}))
  weeklyPhotos.forEach((item,index)=>payload.append('files',item.file,item.file.name||`weekly-frame-${index+1}.jpg`))
  const saved=await api('/crop-monitoring/weekly',{method:'POST',body:payload})
  if(isNew){
   plants=await api('/crops')
   const created=plants.find(item=>item.crop_id===saved.crop_id)
   if(created)el('plants').append(new Option(created.name,created.name))
  }
  clearWeeklyCapture();weeklyForm.hidden=true
  populateWeeklyCrops();el('weeklyCrop').value=saved.crop_id
  populateWeeklyPlants();el('weeklyPlant').value=saved.crop_id
  if(page==='weekly'){
   await weeklyHistoryView(saved.crop_id)
   const card=el('weeklyHistory').querySelector('details')
   if(card)card.open=true
  }
 }catch(error){
  el('weeklyError').textContent=error.message||t('error')
 }finally{
  weeklySaving=false
  controls.forEach(control=>control.disabled=false)
  el('weeklySubmit').disabled=!weeklyCountValid()
 }

}
function translate(){
 el('talkOpen').setAttribute('aria-label',messages.talk? t('talk') : 'Talk to CropShield')
 el('alertsBell').setAttribute('aria-label',t('notifications'))
 el('fallback').hidden=lang!==6
 el('fallback').textContent='ತುಳು · Limited Tulu text. English fallback. Tulu audio unavailable.'
 language.selectedIndex=lang;document.documentElement.lang=locales[lang]
 document.querySelectorAll('[data-t]').forEach(n=>n.textContent=t(n.dataset.t)+(n.dataset.number?' '+n.dataset.number:''))
 const baselineAccuracy=[65.3,65.3,97.2],refitAccuracy=[70.6,73.5,97.9]
 el('city').placeholder=t('city');el('risk').textContent=t('risk')+' · '+['rice','maize','wheat'].map((k,i)=>
  t(k)+' '+(modelVersions[k]===k+'-refit-002'?refitAccuracy[i]:baselineAccuracy[i])+'%').join(' · ')
 crop.setAttribute('aria-label',t('crop'))
 el('status').textContent='● '+[...crop.options].filter(o=>o.value!=='auto').map(o=>o.text).join(' · ')
 el('notice').textContent=el('error').textContent=''
 el('search').placeholder=t('search');el('search').oninput()
 plant.placeholder=t('plantIdAuto')
 populateWeeklyCrops()
 chartText();render();showReview();showWeather()
 if(page==='past')historyView().catch(()=>fail())
 if(page==='weekly')weeklyHistoryView(el('weeklyPlant').value||el('weeklyCrop').value).catch(()=>fail())
}
language.onchange=()=>{recognition?.abort();stopAudio();lang=language.selectedIndex;localStorage.csLang=lang;translate()}
function stop(){
 coachEnd()
 generation++;clearTimeout(timer);stream?.getTracks().forEach(track=>track.stop());stream=null
 video.srcObject=null;el('camera').hidden=true;start.hidden=false;lastKey=null
}
function reset(){
 state=null;el('photo').hidden=true;el('samples').hidden=true;resetChart()
 stop();stopAudio();latest=photo=review=null;photoCapturedAt=null;showReview();render()
 el('photo').hidden=el('store').hidden=true;el('error').textContent=''
 if(preview)URL.revokeObjectURL(preview)
 file.value=''
}
function display(blob){
 el('retake').hidden=false
 if(preview)URL.revokeObjectURL(preview)
 el('photo').src=preview=URL.createObjectURL(blob);el('photo').hidden=false
}
function frameFrom(source,width){
 const c=document.createElement('canvas')
 if(!source.videoWidth)throw Error()
 c.width=Math.min(width,source.videoWidth);c.height=Math.round(c.width*source.videoHeight/source.videoWidth)
 c.getContext('2d').drawImage(source,0,0,c.width,c.height)
 return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error()),'image/jpeg',.93))
}
async function fitUpload(blob){
 if(!hostedUploads||blob.size<=700000)return blob
 const image=await createImageBitmap(blob)
 try{
  const canvas=document.createElement('canvas')
  for(const maxSide of [1600,1280,960,720]){
   const scale=Math.min(1,maxSide/Math.max(image.width,image.height))
   canvas.width=Math.max(1,Math.round(image.width*scale))
   canvas.height=Math.max(1,Math.round(image.height*scale))
   const context=canvas.getContext('2d')
   context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height)
   context.drawImage(image,0,0,canvas.width,canvas.height)
   const data=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.83))
   if(data?.size<=700000)return new File([data],'scan.jpg',{type:'image/jpeg'})
  }
  throw Error('Image exceeds upload budget')
 }finally{image.close()}
}
const frame=width=>frameFrom(video,width)
async function analyze(blob,id,live=false){
 const body=new FormData();body.set('file',blob,'scan.jpg');body.set('crop_type',crop.value);body.set('capture',JSON.stringify(capture()))
 const row=await api('/scan/preview',{method:'POST',body})
 if(id!==generation)return
 if(live&&['steady','blur','poor_lighting'].includes(lastCoach)){
  latest=null;lastKey=null;result.textContent=t(lastCoach);return
 }
 const p=row.prediction,key=[p.detected_crop,p.classification?.label,p.reasons?.[0]].join('|')
 if(live&&key!==lastKey){lastKey=key;latest=null;result.textContent=t('wait');return}
 suggestedCrop=p.detected_crop
 latest=row;state='preview';render()
}
async function tick(id){
 if(!stream||generation!==id)return
 if(['steady','blur','poor_lighting'].includes(lastCoach)){
  lastKey=null;latest=null;result.textContent=t(lastCoach)
  timer=setTimeout(()=>tick(id),800);return
 }
 try{
  const blob=await frame(640)
  if(generation!==id)return
  await analyze(blob,id,true)
 }catch{if(id===generation){reset();fail()}return}
 if(generation===id)timer=setTimeout(()=>tick(id),2000)
}
start.onclick=async()=>{
 reset();const id=generation
 try{
 const media=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false})
 if(id!==generation){media.getTracks().forEach(track=>track.stop());return}
 stream=media;start.hidden=true;el('camera').hidden=false;video.srcObject=stream;await video.play()
 result.textContent=t('wait');coachStart();if(page!=='chart')tick(id);else result.replaceChildren()
 }catch{if(id===generation){reset();fail('camera')}}
}
el('retake').onclick=()=>{if(state==='saved')go('scanner');start.click()}
el('close').onclick=reset
window.addEventListener('pagehide',stop)
window.addEventListener('pagehide',stopWeeklyCamera)
document.addEventListener('visibilitychange',()=>{if(document.hidden&&stream)reset();if(document.hidden&&weeklyStream)stopWeeklyCamera()})
async function select(blob,capturedAt=photoCapturedAt||new Date().toISOString()){
 const stamp=generation+1
 reset()
 if(!blob||blob.size>12582912)return fail()
 try{blob=await fitUpload(blob)}catch{if(stamp===generation)fail();return}
 if(stamp!==generation)return
 photoCapturedAt=capturedAt
 display(blob)
 if(page==='chart')return
 photo=blob;btn.disabled=true;el('store').hidden=false;result.textContent=t('wait')
 try{await analyze(blob,generation)}catch{if(stamp===generation){result.replaceChildren();fail()}}
}
file.onchange=()=>{
 const picked=file.files[0]
 if(state==='saved')go('scanner')
 select(picked,new Date().toISOString())
}
el('snap').onclick=async()=>{try{const id=generation,b=await frame(1600);if(id===generation)select(b,new Date().toISOString())}catch{fail('camera')}}
crop.onchange=()=>{
 if(page==='chart')el('chartStage').value=''
 stages()
 if(photo)select(photo)
 else if(!stream)reset()
 else{lastKey=null;latest=null;result.textContent=t('wait');const id=++generation;clearTimeout(timer);if(page!=='chart')tick(id)}
}
plant.oninput=()=>{if(!photo)reset();historyView().catch(()=>fail())}
form.onchange=e=>{
 if(!e.target.name||!photo||page!=='scanner')return
 if(!form.reportValidity())return
 if(['growth_sign','stage'].includes(e.target.name)&&crop.value==='auto'&&suggestedCrop)crop.value=suggestedCrop
 select(photo)
}

form.onsubmit=async e=>{
 e.preventDefault()
 if(page==='chart'||!photo||crop.value==='auto'||btn.disabled)return fail('choose')
 if(weather&&Date.now()-Date.parse(weather.retrieved)>1800000){weather=null;showWeather();render()}
 let selected=current()
 if(!selected){
  const matches=plants.filter(p=>p.crop_type.toLowerCase()===crop.value&&p.name===plant.value.trim())
  if(matches.length!==1)return fail('weeklySelectRegistered')
  selected=matches[0]
  form.elements.field_id.value=selected.field_id||''
 }
 if(!photoCapturedAt)photoCapturedAt=new Date().toISOString()
 const body=new FormData()
 const details=capture()
 btn.dataset.saving='1'
 if(weather&&el('includeWeather').checked){
 details.weather_celsius=weather.celsius;details.weather_time=weather.time
 }
 body.set('file',photo,'leaf.jpg');body.set('capture',JSON.stringify(details))
 btn.disabled=crop.disabled=plant.disabled=file.disabled=start.disabled=el('retake').disabled=true
 try{
 body.set('crop_id',selected.crop_id)
 latest=await api('/crop-monitoring/upload',{method:'POST',body})
 state='saved';photo=null;el('store').hidden=true;render()
 if(latest.case_id){review=await api('/unknown-cases/'+latest.case_id);showReview()}
 await historyView()
 }catch{fail()}
 finally{delete btn.dataset.saving;crop.disabled=plant.disabled=file.disabled=start.disabled=el('retake').disabled=false;btn.disabled=!photo}
}
el('update').onclick=async()=>{
 const data=capture(),changes={revision:review.revision,consent_for_training:el('consent').checked}
 if(!['Verified','Unusable Image'].includes(review.status)){
 for(const k of ['symptoms','duration_days','spreading','other_leaves_affected','previous_treatment','observations'])changes[k]=data[k]??null
 }
 try{review=await api('/unknown-cases/'+review.case_id,json(changes,'PATCH'));showReview();el('review').textContent+=' ✓ '+t('saved')}
 catch{fail()}
}
function showWeather(){
 el('weather').textContent=weather?weather.celsius+' °C · '+weather.location+' · '+new Date(weather.time).toLocaleString(locales[lang]):''
 weatherDetails()
}
let weatherId=0
async function lookup(location){
 const id=++weatherId
 place=location;weather=null;showWeather();render();el('weather').textContent=t('wait')
 try{
 const reading=await api('/weather/current',json({...location,language:lang===6?'en':locales[lang].slice(0,2)}))
 if(id!==weatherId)return
 weather=reading;showWeather();render()
 }catch{if(id===weatherId)el('weather').textContent=t('retry')}
}
el('gps').onclick=()=>{
 const ticket=++weatherId
 const denied=()=>{if(ticket!==weatherId)return;weather=null;place=null;render();showWeather();el('weather').textContent=t('denied');el('city').focus()}
 if(!navigator.geolocation)return denied()
 navigator.geolocation.getCurrentPosition(({coords})=>{
 if(ticket!==weatherId)return
 el('city').value='';lookup({latitude:+coords.latitude.toFixed(2),longitude:+coords.longitude.toFixed(2)})
 },denied,{timeout:12000,maximumAge:60000})
}
el('refresh').onclick=()=>el('city').value.trim()?lookup({city:el('city').value.trim()}):place?lookup(place):el('gps').click()
function refreshWeather(){
 if(!document.hidden&&place&&(!weather||Date.now()-Date.parse(weather.retrieved)>=900000))lookup(place)
}
setInterval(refreshWeather,900000)
document.addEventListener('visibilitychange',refreshWeather)
function voiceError(){el(el('talkDialog').open?'talkStatus':'notice').textContent=t('nospeech')}
let audio, speechId=0
function stopAudio(){
 el('speech').classList.remove('playing')
 el('speakPage').classList.remove('playing')
 el('speakPage').title=t('chatListen')
 el('speakPage').setAttribute('aria-label',t('chatListen'))
 if(el('chatMessages')&&!el('chatMessages').hidden)el('talkRepeat').textContent=t('chatListen')
 speechId++;window.speechSynthesis?.cancel()
 if(audio){audio.pause();URL.revokeObjectURL(audio.src);audio=null}
}
async function localAudio(text,id){
 try{
 const r=await fetch('/speech',{...json({language:lang===6?'en':locales[lang].slice(0,2),text:text.slice(0,3000)}),
 headers:{'Content-Type':'application/json',Authorization:'Bearer '+token}})
 if(!r.ok)throw Error()
 const blob=await r.blob()
 if(id!==speechId)return
 audio=new Audio(URL.createObjectURL(blob));audio.onended=()=>{if(id===speechId)stopAudio()};await audio.play()
 }catch{if(id===speechId){stopAudio();voiceError()}}
}
function speak(text, assistant=false){
 stopAudio()
 const id=speechId
 el(assistant?'speakPage':'speech').classList.add('playing')
 if(assistant){
  el('speakPage').title=t('stop')
  el('speakPage').setAttribute('aria-label',t('stop'))
  el('talkRepeat').textContent=t('stop')
 }
 const synth=window.speechSynthesis
 synth?.resume()
 if(lang===6){stopAudio();return voiceError()}
 text=text.slice(0,3000)
 const voices=synth?.getVoices()||[],voice=voices.find(v=>v.lang.replace('_','-')===locales[lang])||voices.find(v=>v.lang.startsWith(locales[lang].slice(0,2)))
 if(!voice)return localAudio(text,id)
 const parts=text.split(/\n|(?<=[.।])\s+/).filter(Boolean)
 for(const [index,part] of parts.entries()){
 const u=new SpeechSynthesisUtterance(part);u.lang=locales[lang];if(voice)u.voice=voice
 if(index===parts.length-1)u.onend=()=>{if(id===speechId)stopAudio()}
 u.onerror=e=>{if(id===speechId&&!['interrupted','canceled'].includes(e.error)){stopAudio();el(assistant?'speakPage':'speech').classList.add('playing');localAudio(text,speechId)}}
 synth.speak(u)
 }
}
el('listen').onclick=el('replay').onclick=()=>{if(predictionSpeech){talkStop();speak(predictionSpeech)}}
el('speakPage').onclick=()=>{
 if(el('speakPage').classList.contains('playing'))return stopAudio()
 const answer=latestChatAnswer()
 if(answer){talkStop();speak(answer,true)}
 else{el('talkOpen').click();el('talkStatus').textContent=t('chatNoAnswer')}
}
el('askPrediction').onclick=()=>el('talkOpen').click()

el('pause').onclick=()=>audio?audio.pause():window.speechSynthesis?.pause()
el('resume').onclick=()=>audio?audio.play().catch(voiceError):window.speechSynthesis?.resume()
el('voice').onclick=()=>{
 if(lang===6)return voiceError()
 if(recognition)return recognition.stop()
 const Mic=window.SpeechRecognition||window.webkitSpeechRecognition
 if(!Mic)return voiceError()
 try{
 stopAudio()
 recognition=new Mic();recognition.lang=locales[lang]
 recognition.onstart=()=>el('notice').textContent=t('listening')
 recognition.onerror=voiceError
 recognition.onend=()=>{recognition=null;if(el('notice').textContent===t('listening'))el('notice').textContent=''}
 recognition.onresult=e=>{form.elements.symptoms.value=e.results[0][0].transcript;if(photo)select(photo)}
 recognition.start()
 }catch{recognition=null;voiceError()}
}
setupTools()
go('scanner')
translate()
;(async()=>{
 const health=await api('/health')
 hostedUploads=Boolean(health.hosted_uploads)
 modelVersions=health.model_versions||{}
 if(!health.model_configured)throw Error()
 for(const k of ['auto',...Object.keys(health.model_versions)]){
 const o=new Option(t(k),k);o.dataset.t=k;crop.add(o)
 }
 if(!token){
  token=health.dashboard_auth==='local'
   ?(await api('/local/session',{method:'POST'})).token
   :window.prompt('Enter your CropShield farmer access token. An administrator can create one with: python main.py account farmer <handle>')?.trim()
  if(!token)throw Error('A farmer access token is required.')
  localStorage.setItem('csFarmer',token)
 }
 plants=await api('/crops')
 populateWeeklyCrops()
 for(const p of plants)el('plants').append(new Option(p.name,p.name))
 start.disabled=file.disabled=false;translate()
})().catch(()=>fail())
if('serviceWorker' in navigator)navigator.serviceWorker.register('/service-worker.js').catch(error=>console.error('PWA service worker registration failed.',error))

const alertsDialog=el('alertsDialog')
el('alertsBell').onclick=()=>{
 el('alertsBell').setAttribute('aria-label',t('notifications'))
 const list=el('alertsList')
 list.replaceChildren()
 for(const item of el('weatherAlerts').querySelectorAll('p'))line(list,'p',item.textContent)
 if(!el('weeklyReminders').hidden){
  for(const item of el('weeklyReminderItems').children)line(list,'p',item.textContent)
 }
 if(!list.childElementCount)line(list,'p',t('notificationsEmpty'))
 alertsDialog.showModal()
}
el('alertsClose').onclick=()=>alertsDialog.close()
el('alertsWeather').onclick=()=>{alertsDialog.close();go('sky')}
