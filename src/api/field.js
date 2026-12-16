// Camera coaching operates entirely in the browser, independently of classification.
function qualityGuide(rgba,w,h,previous){
 const light=new Float32Array(w*h)
 let dark=0,white=0,n=0,border=0,motion=0,texture=0,shade=0,bright=0,centre=0,blocked=0
 for(let i=0;i<w*h;i++){
 const r=rgba[4*i],g=rgba[4*i+1],b=rgba[4*i+2],v=(r*3+g*6+b)/10
 light[i]=v
 if(v<18)dark++
 if(v>248)white++
 if(previous)motion+=Math.abs(v-previous[i])
 if(i%w>w*.4&&i%w<w*.6&&i>=w*h*.4&&i<w*h*.6&&(v<12||v>250))blocked++
 if((g>b+9&&g>r*.45&&v>16)||(r>g&&g>b+6&&r>b+23&&v>20)){
 n++
 if(i%w>w*.25&&i%w<w*.75&&i>=w*h*.25&&i<w*h*.75)centre++
 if(i%w<2||i%w>=w-2||i<w*2||i>=(h-2)*w)border++
 if(v<55)shade++
 if(v>150)bright++
 }
 }
 for(let i=w+1;i<light.length-w-1;i++)if(i%w&&i%w<w-1)
 texture+=(4*light[i]-light[i-1]-light[i+1]-light[i-w]-light[i+w])**2
 const size=light.length
 const hint=(dark/size>.65||white/size>.89)&&n/size<.04?'poor_lighting':
 motion/size>17?'steady':n/size<.045?'low_resolution':blocked/size>.031?'tip':texture/size<28?'blur':
 shade/n>.22&&bright/n>.18?'shadow':centre/n<.12||n/size>.88||border>Math.sqrt(n)*2?'tip':'ready'
 return {light,hint,grade:hint==='ready'?'good':['poor_lighting','blur','low_resolution'].includes(hint)?'bad':'near'}
}
let coachTimer, previousFrame, lastCoach
function coachStart(){
 coachEnd()
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true})
 canvas.width=120;canvas.height=90
 function draw(){
 if(!video.videoWidth)return
 ctx.drawImage(video,0,0,120,90)
 const q=qualityGuide(ctx.getImageData(0,0,120,90).data,120,90,previousFrame)
 previousFrame=q.light;lastCoach=q.hint
 if(page!=='chart'&&['steady','blur','poor_lighting'].includes(q.hint)){
  lastKey=null;latest=null;result.textContent=t(q.hint)
 }
 el('coach').textContent=t(q.hint);el('coach').dataset.grade=q.grade
 }
 draw();coachTimer=setInterval(draw,350)
}
function coachEnd(){clearInterval(coachTimer);previousFrame=null;lastCoach=null}

// CIE L*a*b* relative to D65, for comparing samples from a single exposure.
function lab(rgb){
 const [r,g,b]=rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
 const f=x=>x>.008856?Math.cbrt(x):7.787*x+16/116
 const x=f((.4124564*r+.3575761*g+.1804375*b)/.95047)
 const y=f(.2126729*r+.7151522*g+.072175*b)
 const z=f((.0193339*r+.119192*g+.9503041*b)/1.08883)
 return [116*y-16,500*(x-y),200*(y-z)]
}
const distance=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]))
function matchChart(patches){
 if(patches.length!==7||patches.some(p=>!p.length))return null
 const means=[]
 for(const patch of patches){
 if(patch.some(rgb=>rgb.some(v=>v<=3||v>=252)))return null
 const values=patch.map(lab)
 const mean=[0,1,2].map(k=>values.reduce((s,p)=>s+p[k],0)/values.length)
 if(mean[1]>-3||mean[2]<3||values.some(p=>distance(p,mean)>10))return null
 means.push(mean)
 }
 const leaf=means.pop()
 if(means.some((p,i)=>i&&(means[i-1][0]-p[0]<2||distance(means[i-1],p)<4)))return null
 const ranked=means.map((v,i)=>[distance(leaf,v),i+1]).sort((a,b)=>a[0]-b[0])
 return ranked[0][0]<=8&&ranked[1][0]-ranked[0][0]>=2?ranked[0][1]:null
}
// A guided layout keeps the strip separate from the leaf. Reject ambiguous framing.
function autoChart(rgb,w,h){
 if(w<240||h<180)return null
 const get=(x,y)=>Array.from(rgb.slice(4*(y*w+x),4*(y*w+x)+3))
 const green=([r,g,b])=>g>b+10&&g>r*.85
 const patch=(x,y,rx,ry)=>{
  const samples=[]
  for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)samples.push(get(Math.round(x+i*rx/2),Math.round(y+j*ry/2)))
  return samples
 }
 const reference=[]
 for(let i=0;i<6;i++)reference.push(patch(w*(.125+i*.15),h*.28,w*.022,h*.023))
 if(reference.some(samples=>!samples.every(green)))return null
 const bins=[]
 for(let i=0;i<9;i++){
  const candidates=[]
  for(let j=0;j<10;j++){
   const samples=patch(w*(.22+i*.07),h*(.54+j*.031),w*.009,h*.005)
   if(samples.every(green))candidates.push(samples)
  }
  if(candidates.length!==1&&candidates.length!==2&&candidates.length!==3)continue
  bins.push(candidates[Math.floor(candidates.length/2)])
 }
 if(bins.length<5)return null
 const matches=bins.map(samples=>matchChart([...reference,samples]))
 const ranked=[1,2,3,4,5,6].map(k=>[matches.filter(x=>x===k).length,k]).sort((a,b)=>b[0]-a[0])
 return ranked[0][0]>=Math.ceil(bins.length*.75)?ranked[0][1]:null
}
let patches=[],chartScore
function chartText(){
 el('chartStage').placeholder=t('stage')
 el('leafGuide').textContent=crop.value==='rice'?t('riceGuide'):crop.value==='auto'?t('choose'):t('localGuide')
 el('sampleStep').textContent=el('samples').hidden?'':patches.length<6?t('card')+' '+(patches.length+1):patches.length===6?t('leafTap'):t('reset')
 el('estimate').textContent=!chartScore?'':chartScore.error?t(chartScore.error):
 [t(chartScore.mode),t(chartScore.crop),chartScore.stage,chartScore.score+'/6',new Date(chartScore.when).toLocaleDateString(locales[lang]),t(chartScore.crop==='wheat'?'test':'balance')].join(' · ')
}
function scoreChart(value,mode){
 const stage=el('chartStage').value.trim()
 chartScore=crop.value==='auto'?{error:'choose'}:!stage?{error:'stage'}:!value?{error:'manual'}:
 {mode,stage,crop:crop.value,score:value,when:Date.now()}
 chartText()
}
function resetChart(){
 patches=[];chartScore=null;chartText()
}
function setupTools(){
 const canvas=el('samples'),ctx=canvas.getContext('2d',{willReadFrequently:true})
 el('photo').onload=()=>{
 const img=el('photo')
 if(img.hidden||page!=='chart')return
 const scale=Math.min(1,900/Math.max(img.naturalWidth,img.naturalHeight))
 canvas.width=Math.round(scale*img.naturalWidth);canvas.height=Math.round(scale*img.naturalHeight);canvas.style.maxHeight="none"
 ctx.drawImage(img,0,0,canvas.width,canvas.height);canvas.hidden=false;resetChart()
 }
 canvas.onclick=e=>{
 if(patches.length>=7)return
 const r=canvas.getBoundingClientRect(),x=Math.round((e.clientX-r.left)*canvas.width/r.width),y=Math.round((e.clientY-r.top)*canvas.height/r.height)
 const a=ctx.getImageData(x-4,y-4,9,9).data
 patches.push(Array.from({length:81},(_,i)=>Array.from(a.slice(i*4,i*4+3))))
 if(patches.length===7)scoreChart(matchChart(patches),'estimate')
 else chartText()
 }
 el('chartAuto').onclick=()=>{
  if(canvas.hidden)return
  const score=autoChart(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height)
  if(score)scoreChart(score,'estimate')
  else{chartScore={error:'chartRetry'};chartText()}
 }
 el('clearSamples').onclick=resetChart
 el('chartStage').oninput=resetChart
 ;['#b8ca58','#9cb446','#7d9e38','#578533','#37672e','#204923'].forEach((shade,i)=>{
 const b=line(el('shades'),'button',String(i+1));b.style.background=shade;b.onclick=()=>scoreChart(i+1,'manual')
 if(i<3)b.style.color='#142310'
 })
 line(el('camera'),'span','').id='coach'
 el('newer').setAttribute('aria-label','←');el('older').setAttribute('aria-label','→')

 for(const [id,view] of Object.entries(routes))el(id).onclick=()=>go(view)
 el('search').oninput=()=>{
 const q=el('search').value.trim().toLowerCase();el('matches').replaceChildren()
 const matching=plants.filter(p=>[p.name,p.field_id,p.crop_type,t(p.crop_type.toLowerCase())].join(' ').toLowerCase().includes(q))
 if(!matching.length)line(el('matches'),'p',t('historyEmpty'))
 for(const p of matching.reverse()){
 const row=line(el('matches'),'div','');row.className='saved-plant'
 const details=line(row,'div','')
 line(details,'strong',t('plant')+' · '+p.name)
 const registered=p.created_at?new Date(p.created_at):null
 const date=registered&&Number.isFinite(+registered)?registered.toLocaleDateString(locales[lang]):t('na')
 line(details,'p',[t(p.crop_type.toLowerCase()),p.field_id,t('plantSavedDate')+' · '+date].filter(Boolean).join(' · '))
 const actions=line(row,'div','');actions.className='saved-plant-actions'
 const b=line(actions,'button',t('history'))
 b.className='secondary';b.onclick=()=>{reset();crop.value=p.crop_type.toLowerCase();plant.value=p.name;form.elements.field_id.value=p.field_id||'';stages();historyView().catch(()=>fail())}
 const remove=line(actions,'button',t('deletePlant'))
 remove.type='button';remove.className='delete-plant'
 remove.onclick=async()=>{
  if(!window.confirm(t('deletePlantConfirm')+' '+p.name))return
  remove.disabled=true
  try{
   await api('/crops/'+encodeURIComponent(p.crop_id),{method:'DELETE'})
   if(current()?.crop_id===p.crop_id){reset();plant.value='';form.elements.field_id.value=''}
   plants=plants.filter(item=>item.crop_id!==p.crop_id)
   el('plants').replaceChildren(...plants.map(item=>new Option(item.name,item.name)))
   el('search').oninput()
   await historyView()
  }catch{line(row,'p',t('error'));remove.disabled=false}
 }
 }
 }
 el('older').onclick=()=>historyView(pageOffset+10).catch(()=>fail())
 el('newer').onclick=()=>historyView(Math.max(0,pageOffset-10)).catch(()=>fail())
 const stopButton=line(el('speech'),'button','');stopButton.type='button';stopButton.dataset.t='stop';stopButton.onclick=stopAudio
}
function comparisonLabels(reasons){
 const fields={capture_field_id_mismatch:'field_id',capture_planting_date_mismatch:'planting_date',
  capture_variety_mismatch:'variety',capture_leaf_tag_mismatch:'leaf_tag',capture_distance_mismatch:'distance_cm',
  capture_view_mismatch:'view',capture_leaf_side_mismatch:'leaf_side',
  capture_lighting_mismatch:'lighting',brightness_changed:'lighting'}
 return [...new Set(reasons.map(key=>fields[key]||(/^(framing_|leaf_shape)/.test(key)?'view':key)))]
}
function weatherDetails(){
 el('shareWeather').hidden=!weather
 showCropAlerts(weather)
 if(!weather)return
 const code=weather.code,f=weather.forecast,local=stamp=>new Date(stamp*1000).toLocaleString(locales[lang],{weekday:'short',hour:'2-digit',minute:'2-digit'})
 line(el('weather'),'p',t(code==null?'na':code===0?'clear':code<=3?'cloud':code<=48?'fog':code>=95?'storm':[71,73,75,77,85,86].includes(code)?'snow':'rain'))
 if(!f){line(el('weather'),'p',t('retry'));return}
 line(el('weather'),'b',t('now')+' · '+t(f.status))
 line(el('weather'),'p',t('now')+' · '+f.hours[0].wind+' km/h · '+t('rain')+' '+f.hours[0].probability+'%')
 line(el('weather'),'p',t('peakRain')+' · '+f.rain_chance+'% '+(f.rain_at?local(f.rain_at)+' · '+t('wash'):''))
 line(el('weather'),'p',t('wind')+' · '+f.peak_wind+' km/h '+(f.drift?t('drift'):''))
 line(el('weather'),'p',t('window')+' · '+(f.window?f.window.map(local).join(' – '):t('na')))
 const hourly=line(el('weather'),'details','')
 line(hourly,'summary',t('shortWeather')+' · 24 h')
 for(const h of f.hours)line(hourly,'p',local(h.time)+' · '+h.temperature+' °C · '+h.wind+' km/h · '+t('rain')+' '+h.probability+'%')
 line(el('weather'),'small',t('labelRule')+' · '+new Date(weather.retrieved).toLocaleTimeString(locales[lang]))
}

function showCropAlerts(reading){
 const box=el('weatherAlerts'), toggle=el('weatherNotify')
 toggle.checked=localStorage.csWeatherNotify==='1'
 toggle.onchange=async()=>{
  if(toggle.checked&&'Notification' in window&&Notification.permission==='default'){
   try{await Notification.requestPermission()}catch{}
  }
  localStorage.csWeatherNotify=toggle.checked?'1':'0'
  showCropAlerts(weather)
 }
 box.replaceChildren()
 const hours=reading?.forecast?.hours
 if(!hours?.length||Date.now()-Date.parse(reading.retrieved)>30*60*1000)return
 const heat={rice:35,maize:36,wheat:32}, flowering={rice:34,maize:35,wheat:30}
 const events=new Map()
 for(const plant of plants){
  const crop=plant.crop_type.toLowerCase(), stage=plant.profile?.stage
  const limit=(['flowering','silking'].includes(stage)?flowering:heat)[crop]
  const hot=hours.find(h=>h.temperature>=limit)
  if(hot)events.set('heatAlert:'+crop,[hot,t(crop)+' · '+t('heatAlert')])
 }
 const wet=hours.find(h=>h.rain_mm>=7.5),gust=hours.find(h=>h.wind>=35)
 const damp=hours.find((h,i)=>hours.slice(i,i+4).length===4&&hours.slice(i,i+4).every(x=>x.humidity>=90))
 if(wet)events.set('rainAlert',[wet,t('rainAlert')])
 if(gust)events.set('windAlert',[gust,t('windAlert')])
 if(damp)events.set('dampAlert',[damp,t('dampAlert')])
 if(hours.every(h=>h.rain_mm===0&&h.probability<20))events.set('dryAlert',[hours[0],t('dryAlert')])
 for(const [type,[hour,label]] of events){
  const stamp=new Date(hour.time*1000)
  const localDay=stamp.toLocaleDateString('sv-SE')
  const message=label+' · '+stamp.toLocaleString(locales[lang],{dateStyle:'medium',timeStyle:'short'})
  line(box,'p',message)
  const key='csWeatherEvent:'+JSON.stringify([token?.slice(-12),reading.location,type])
  if(!toggle.checked||!('Notification' in window)||Notification.permission!=='granted'||localStorage.getItem(key)===localDay)continue
  try{new Notification('CropShield AI',{body:message});localStorage.setItem(key,localDay)}catch{}
 }
}
