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
 for(const p of plants.filter(p=>[p.name,p.field_id,p.crop_type,t(p.crop_type.toLowerCase())].join(' ').toLowerCase().includes(q)).reverse().slice(0,20)){
 const b=line(el('matches'),'button',[t(p.crop_type.toLowerCase()),p.field_id,p.name].filter(Boolean).join(' · '))
 b.className='secondary';b.onclick=()=>{reset();crop.value=p.crop_type.toLowerCase();plant.value=p.name;form.elements.field_id.value=p.field_id||'';stages();historyView().catch(()=>fail())}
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
