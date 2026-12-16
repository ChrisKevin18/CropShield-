const el=id=>document.getElementById(id), crop=el('crop'), plant=el('plant'), file=el('file'), result=el('result'), btn=el('submit');
let token=localStorage.getItem('csFarmer'), plants=[], preview, revision=0;
function line(parent,tag,value){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n}
async function api(path,options={}){
 const headers={'X-CropShield':'dashboard',...options.headers};
 if(token) headers.Authorization='Bearer '+token;
 const r=await fetch(path,{...options,headers}),data=await r.json();
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check the image and photo details.');
 return data
}

Object.assign(messages,{
 stage:['Growth stage','विकास अवस्था','ಬೆಳವಣಿಗೆ ಹಂತ','వృద్ధి దశ','വളർച്ചാ ഘട്ടം'],
 irrigation:['Irrigation history','सिंचाई इतिहास','ನೀರಾವರಿ ವಿವರ','నీటి చరిత్ర','ജലസേചന വിവരം'],
 fertilizer:['Fertilizer used','दी गई खाद','ಬಳಸಿದ ಗೊಬ್ಬರ','వేసిన ఎరువు','ഉപയോഗിച്ച വളം'],
 soil_notes:['Soil information','मिट्टी का विवरण','ಮಣ್ಣಿನ ಮಾಹಿತಿ','నేల వివరాలు','മണ്ണിന്റെ വിവരം'],
 recent_weather:['Recent weather','हाल का मौसम','ಇತ್ತೀಚಿನ ಹವಾಮಾನ','ఇటీవలి వాతావరణం','സമീപകാല കാലാവസ്ഥ'],
 excess_nitrogen:['Excess nitrogen','अधिक नाइट्रोजन','ಹೆಚ್ಚು ಸಾರಜನಕ','అధిక నత్రజని','അധിക നൈട്രജൻ'],
 checkCrop:['Use suggested crop','सुझाई फसल चुनें','ಸೂಚಿಸಿದ ಬೆಳೆ ಬಳಸಿ','సూచించిన పంట ఎంచుకోండి','നിർദ്ദേശിച്ച വിള തിരഞ്ഞെടുക്കുക'],
 waterlogged:['Standing water','जलभराव','ನೀರು ನಿಂತಿದೆ','నీరు నిలిచింది','വെള്ളക്കെട്ട്'],
 wet_leaves:['Leaves stay wet','पत्ते गीले रहते हैं','ಎಲೆ ಒದ್ದೆಯಾಗಿರುತ್ತದೆ','ఆకులు తడిగా ఉంటాయి','ഇല നനഞ്ഞിരിക്കുന്നു'],
 evidence:['Reported risk','बताया गया जोखिम','ತಿಳಿಸಿದ ಅಪಾಯ','తెలిపిన ప్రమాదం','അറിയിച്ച സാധ്യത'],
 listening:['Listening…','सुन रहे हैं…','ಆಲಿಸುತ್ತಿದೆ…','వింటోంది…','കേൾക്കുന്നു…']
})
const form=el('scan'), language=el('language'), video=el('video'), start=el('start')
let lang=Number(localStorage.csLang)||0, latest, photo, stream, timer, generation=0, lastKey, state, weather, place, recognition, review, refit=false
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
for(const key of ['stage','irrigation','fertilizer','soil_notes','recent_weather']){
 field('context',key);form.elements[key].maxLength=key==='stage'?120:400
}
for(const key of ['spreading','other_leaves_affected','waterlogged','wet_leaves','excess_nitrogen'])field('context',key,'yes no')
field('match','leaf_tag');field('match','distance_cm');field('match','lighting','indirect_daylight direct_sun artificial')
field('match','view','face_on oblique');field('match','leaf_side','upper lower')
function capture(){
 const data=Object.fromEntries([...new FormData(form)].filter(([k,v])=>v.trim()))
 for(const k of ['spreading','other_leaves_affected','waterlogged','wet_leaves','excess_nitrogen'])if(data[k])data[k]=data[k]==='yes'
 for(const k of ['distance_cm','duration_days'])if(data[k])data[k]=Number(data[k])
 return data
}
function label(p){return t(p.classification?.label.split('::')[1]||'unknown')}
function area(s){return s.status==='estimated'?s.affected_area_percent+'% '+(s.category==='Healthy'?'':t(s.category)):t('na')}
function render(){
 result.replaceChildren()
 if(!latest)return
 const {prediction:p,severity:s}=latest,a=p.analysis,rec=p.recommendation
 const add=(k,v)=>line(result,'p',t(k)+' · '+v)
 line(result,'small',t(state))
 const detected=p.detected_crop||p.classification?.crop.toLowerCase()||crop.value
 if(detected!=='auto')add('crop',t(detected)+(p.crop_confidence!=null?' '+(p.crop_confidence>.999?' >99':(p.crop_confidence*100).toFixed(1))+'%':''))
 line(result,'h3',t('ai')+' · '+label(p))
 if(p.confidence!=null)add('confidence',(100*p.confidence).toFixed(1)+'%')
 if(!p.classification){
 const reason=p.reasons?.[0]
 line(result,'p',t(messages[reason]?reason:reason==='crop_uncertain'?'choose':'tip'))
 }
 add('area',area(s))
 if(rec){
 const fields=['symptoms','possible_causes','management','prevention']
 ;['check','cause','action','prevent'].forEach((key,i)=>add(key,lang===0?rec[fields[i]].join(' '):t(a?.summary?.[i])))
 for(const url of rec.sources)if(url.startsWith('https://')){
 const link=line(result,'a',new URL(url).hostname+' ↗ ');link.href=url;link.target='_blank';link.rel='noreferrer'
 }
 }else if(p.classification)line(result,'p',t('watch'))
 for(const hint of a?.context_checks||[])add('evidence',t(hint))
 const reading=state==='preview'?weather:p.reported_weather
 if(reading)line(result,'p',reading.celsius+' °C · '+t('temperature'))
 if(!p.classification||rec)line(result,'p',t('verify'))
 if(photo&&crop.value==='auto'){
  line(result,'b',t('choose'))
  if(p.detected_crop){
   const use=line(result,'button',t('checkCrop')+' · '+t(p.detected_crop))
   use.type='button';use.onclick=()=>{crop.value=p.detected_crop;crop.onchange()}
  }
 }
 btn.disabled=crop.value==='auto'||!photo
}
function current(){return plants.find(p=>p.crop_type.toLowerCase()===crop.value&&p.name===plant.value.trim())}
function showReview(){
 el('case').hidden=!review
 if(review){
 el('consent').checked=review.consent_for_training
 el('review').textContent=review.verified_label?t('expert')+' · '+t(review.verified_label.split('::')[1])+' '+(review.expert_comments||''):review.case_id
 }
}
let pageOffset=0
async function historyView(offset=0){
 pageOffset=offset
 const id=++revision,p=current(),h=el('history'),note=el('progress')
 h.replaceChildren();note.textContent=''
 el('newer').hidden=el('older').hidden=true
 if(!p)return
 const base='/crop-monitoring/'
 const part=await api(base+'history/'+p.crop_id+'?newest=true&limit=10&offset='+offset),records=part.records
 const prog=await api(base+'progress/'+p.crop_id)
 if(id!==revision)return
 if(prog.previous_comparison)note.textContent=t('previous')+' · '+t(prog.previous_comparison.status)+' / '+t('baseline')+' · '+t(prog.baseline_comparison.status)
 el('newer').hidden=offset===0;el('older').hidden=offset+10>=part.total
 for(const row of records){
 const b=line(h,'button',new Date(row.captured_at).toLocaleString(locales[lang])+' · '+label(row.prediction)+' · '+area(row.severity))
 b.className='secondary'
 if(row.review_status)b.append(' · '+t(row.review_status))
 b.onclick=async()=>{
 reset();latest=row;state='saved';render();result.scrollIntoView()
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
 for(const k of ['symptoms','duration_days','previous_treatment','observations','spreading','other_leaves_affected']){
 const v=item[k];form.elements[k].value=typeof v==='boolean'?(v?'yes':'no'):v??''
 }
 }
 }catch{fail()}
 }
 }
}
function translate(){
 language.selectedIndex=lang;document.documentElement.lang=locales[lang]
 document.querySelectorAll('[data-t]').forEach(n=>n.textContent=t(n.dataset.t))
 el('city').placeholder=t('city');el('risk').textContent=t('risk')+' · '+['rice','maize','wheat'].map((k,i)=>t(k)+' '+(refit?[70.6,73.5,97.9]:[65.3,65.3,97.2])[i]+'%').join(' · ')
 el('status').textContent='● '+[...crop.options].filter(o=>o.value!=='auto').map(o=>o.text).join(' · ')
 el('notice').textContent=el('error').textContent=''
 el('search').placeholder=t('search');el('search').oninput()
 chartText();render();showReview();showWeather();historyView().catch(()=>fail())
}
language.onchange=()=>{recognition?.abort();stopAudio();lang=language.selectedIndex;localStorage.csLang=lang;translate()}
function stop(){
 coachEnd()
 generation++;clearTimeout(timer);stream?.getTracks().forEach(track=>track.stop());stream=null
 video.srcObject=null;el('camera').hidden=true;start.hidden=false;lastKey=null
}
function reset(){
 el('samples').hidden=true;resetChart()
 stop();stopAudio();latest=photo=review=null;showReview();render()
 el('photo').hidden=el('store').hidden=true;el('error').textContent=''
 if(preview)URL.revokeObjectURL(preview)
 file.value=''
}
function display(blob){
 if(preview)URL.revokeObjectURL(preview)
 el('photo').src=preview=URL.createObjectURL(blob);el('photo').hidden=false
}
function frame(width){
 const c=document.createElement('canvas')
 if(!video.videoWidth)throw Error()
 c.width=Math.min(width,video.videoWidth);c.height=Math.round(c.width*video.videoHeight/video.videoWidth)
 c.getContext('2d').drawImage(video,0,0,c.width,c.height)
 return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error()),'image/jpeg',.93))
}
async function analyze(blob,id,live=false){
 const body=new FormData();body.set('file',blob,'scan.jpg');body.set('crop_type',crop.value);body.set('capture',JSON.stringify(capture()))
 const row=await api('/scan/preview',{method:'POST',body})
 if(id!==generation)return
 const p=row.prediction,key=[p.detected_crop,p.classification?.label,p.reasons?.[0]].join('|')
 if(live&&key!==lastKey){lastKey=key;latest=null;result.textContent=t('wait');return}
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
 result.textContent=t('wait');coachStart();tick(id)
 }catch{if(id===generation){reset();fail('camera')}}
}
el('close').onclick=reset
window.addEventListener('pagehide',stop)
document.addEventListener('visibilitychange',()=>{if(document.hidden&&stream)reset()})
async function select(blob){
 reset()
 if(!blob||blob.size>12582912)return fail()
 display(blob);photo=blob;btn.disabled=true;el('store').hidden=false;result.textContent=t('wait')
 try{await analyze(blob,generation)}catch{result.replaceChildren();fail()}
}
file.onchange=()=>select(file.files[0])
el('snap').onclick=async()=>{try{const id=generation,b=await frame(1600);if(id===generation)select(b)}catch{fail('camera')}}
crop.onchange=()=>{if(photo)select(photo);else reset();historyView().catch(()=>fail())}
plant.oninput=()=>{if(!photo)reset();historyView().catch(()=>fail())}
form.onchange=e=>{if(e.target.name&&photo)select(photo)}

form.onsubmit=async e=>{
 e.preventDefault()
 if(!photo||!plant.value.trim()||crop.value==='auto'||btn.disabled)return fail('choose')
 const body=new FormData()
 const details=capture()
 if(weather&&el('includeWeather').checked){
 details.weather_celsius=weather.celsius;details.weather_time=weather.time
 }
 body.set('file',photo,'leaf.jpg');body.set('capture',JSON.stringify(details))
 btn.disabled=crop.disabled=plant.disabled=file.disabled=start.disabled=true
 try{
 let p=current()
 if(!p){
 p=await api('/crops',json({name:plant.value.trim(),crop_type:crop.value}))
 plants.push(p);el('plants').append(new Option(p.name,p.name))
 }
 body.set('crop_id',p.crop_id)
 latest=await api('/crop-monitoring/upload',{method:'POST',body})
 state='saved';photo=null;el('store').hidden=true;render()
 if(latest.case_id){review=await api('/unknown-cases/'+latest.case_id);showReview()}
 await historyView()
 }catch{fail()}
 finally{crop.disabled=plant.disabled=file.disabled=start.disabled=false;btn.disabled=!photo}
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
 place=location;weather=null;render();el('weather').textContent=t('wait')
 try{
 const reading=await api('/weather/current',json({...location,language:locales[lang].slice(0,2)}))
 if(id!==weatherId)return
 weather=reading;showWeather();render()
 }catch{if(id===weatherId)el('weather').textContent=t('retry')}
}
el('gps').onclick=()=>{
 const denied=()=>{weather=null;place=null;render();el('weather').textContent=t('denied');el('city').focus()}
 if(!navigator.geolocation)return denied()
 navigator.geolocation.getCurrentPosition(({coords})=>{
 el('city').value='';lookup({latitude:+coords.latitude.toFixed(2),longitude:+coords.longitude.toFixed(2)})
 },denied,{timeout:12000,maximumAge:60000})
}
el('refresh').onclick=()=>el('city').value.trim()?lookup({city:el('city').value.trim()}):place?lookup(place):el('gps').click()
setInterval(()=>{if(place&&!document.hidden)lookup(place)},900000)
function voiceError(){el('notice').textContent=t('nospeech')}
let audio, speechId=0
function stopAudio(){
 speechId++;window.speechSynthesis?.cancel()
 if(audio){audio.pause();URL.revokeObjectURL(audio.src);audio=null}
}
async function localAudio(text,id){
 try{
 const r=await fetch('/speech',{...json({language:locales[lang].slice(0,2),text:text.slice(0,3000)}),
 headers:{'Content-Type':'application/json',Authorization:'Bearer '+token}})
 if(!r.ok)throw Error()
 const blob=await r.blob()
 if(id!==speechId)return
 audio=new Audio(URL.createObjectURL(blob));await audio.play()
 }catch{if(id===speechId)voiceError()}
}
function speak(){
 stopAudio()
 const id=speechId
 const synth=window.speechSynthesis
 synth?.resume()
 const text=[el('error').textContent||result.innerText||[t('scan'),t('tip'),t('upload'),t('capture'),t('choose'),t('save')].join('. '),el('weather').innerText,el('progress').textContent,el('chart').open?el('chart').innerText:''].join('. ')
 const voices=synth?.getVoices()||[],voice=voices.find(v=>v.lang.replace('_','-')===locales[lang])||voices.find(v=>v.lang.startsWith(locales[lang].slice(0,2)))
 if(!voice)return localAudio(text,id)
 for(const part of text.split(/\n|(?<=[.।])\s+/).filter(Boolean)){
 const u=new SpeechSynthesisUtterance(part);u.lang=locales[lang];if(voice)u.voice=voice
 u.onerror=e=>{if(id===speechId&&!['interrupted','canceled'].includes(e.error)){stopAudio();localAudio(text,speechId)}}
 synth.speak(u)
 }
}
el('listen').onclick=el('replay').onclick=speak
el('pause').onclick=()=>audio?audio.pause():window.speechSynthesis?.pause()
el('resume').onclick=()=>audio?audio.play().catch(voiceError):window.speechSynthesis?.resume()
el('voice').onclick=()=>{
 if(recognition)return recognition.stop()
 const Mic=window.SpeechRecognition||window.webkitSpeechRecognition
 if(!Mic)return voiceError()
 try{
 window.speechSynthesis?.cancel()
 recognition=new Mic();recognition.lang=locales[lang]
 recognition.onstart=()=>el('notice').textContent=t('listening')
 recognition.onerror=voiceError
 recognition.onend=()=>{recognition=null;if(el('notice').textContent===t('listening'))el('notice').textContent=''}
 recognition.onresult=e=>{form.elements.symptoms.value=e.results[0][0].transcript;if(photo)select(photo)}
 recognition.start()
 }catch{recognition=null;voiceError()}
}
setupTools()
translate()
;(async()=>{
 const health=await api('/health')
 refit=health.model_versions?.rice==='rice-refit-002'
 if(!health.model_configured)throw Error()
 for(const k of ['auto',...Object.keys(health.model_versions)]){
 const o=new Option(t(k),k);o.dataset.t=k;crop.add(o)
 }
 if(!token){token=(await api('/local/session',{method:'POST'})).token;localStorage.setItem('csFarmer',token)}
 plants=await api('/crops')
 for(const p of plants)el('plants').append(new Option(p.name,p.name))
 start.disabled=file.disabled=false;translate()
})().catch(()=>fail())
