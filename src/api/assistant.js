const talkCopy = [
['Talk to CropShield','Hello! Let’s register your crop.','What crop are you growing?','What name or number identifies this plant?','What do you see on the whole plant?','What is its growth stage?','What is your field ID?','What variety are you growing?','When did you plant it? Say the exact date, including the year.','How many days old is it?','What symptoms do you see?','Is everything correct?','Say or type your answer','Confirm','Confirm and save','Try again or type your answer.','Speak','Saved'],
[],
['ಕ್ರಾಪ್‌ಶೀಲ್ಡ್ ಜೊತೆ ಮಾತನಾಡಿ','ನಮಸ್ಕಾರ! ನಿಮ್ಮ ಬೆಳೆಯನ್ನು ನೋಂದಾಯಿಸೋಣ.','ಯಾವ ಬೆಳೆ ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?','ಗಿಡದ ಹೆಸರು ಅಥವಾ ಸಂಖ್ಯೆ ಏನು?','ಇಡೀ ಗಿಡದಲ್ಲಿ ಏನು ಕಾಣುತ್ತಿದೆ?','ಬೆಳವಣಿಗೆಯ ಹಂತ ಯಾವುದು?','ಹೊಲದ ಗುರುತು ಏನು?','ಯಾವ ತಳಿ ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?','ಯಾವಾಗ ನಾಟಿ ಮಾಡಿದಿರಿ? ವರ್ಷ ಸಹಿತ ದಿನಾಂಕ ಹೇಳಿ.','ಗಿಡಕ್ಕೆ ಎಷ್ಟು ದಿನ ವಯಸ್ಸು?','ಯಾವ ಲಕ್ಷಣಗಳು ಕಾಣುತ್ತಿವೆ?','ಎಲ್ಲವೂ ಸರಿಯಾಗಿದೆಯೇ?','ಉತ್ತರ ಹೇಳಿ ಅಥವಾ ಬರೆಯಿರಿ','ದೃಢಪಡಿಸಿ','ದೃಢಪಡಿಸಿ ಉಳಿಸಿ','ಮತ್ತೆ ಹೇಳಿ ಅಥವಾ ಉತ್ತರ ಬರೆಯಿರಿ.','ಮಾತನಾಡಿ','ಉಳಿಸಲಾಗಿದೆ'],
['క్రాప్‌షీల్డ్‌తో మాట్లాడండి','నమస్కారం! మీ పంటను నమోదు చేద్దాం.','మీరు ఏ పంట పండిస్తున్నారు?','మొక్క పేరు లేదా సంఖ్య ఏంటి?','మొక్క మొత్తంలో ఏం కనిపిస్తోంది?','పెరుగుదల దశ ఏంటి?','పొలం గుర్తింపు ఏంటి?','ఏ రకం పండిస్తున్నారు?','ఎప్పుడు నాటారు? సంవత్సరంతో సహా తేదీ చెప్పండి.','మొక్క వయసు ఎన్ని రోజులు?','ఏ లక్షణాలు కనిపిస్తున్నాయి?','అన్నీ సరిగ్గా ఉన్నాయా?','చెప్పండి లేదా టైప్ చేయండి','ఖరారు చేయండి','ఖరారు చేసి భద్రపరచండి','మళ్లీ చెప్పండి లేదా టైప్ చేయండి.','మాట్లాడండి','భద్రపరిచాం'],
['ക്രോപ്പ്‌ഷീൽഡുമായി സംസാരിക്കൂ','നമസ്കാരം! നിങ്ങളുടെ വിള രജിസ്റ്റർ ചെയ്യാം.','ഏത് വിളയാണ് കൃഷി ചെയ്യുന്നത്?','ചെടിയുടെ പേരോ നമ്പറോ എന്താണ്?','ചെടി മുഴുവൻ നോക്കുമ്പോൾ എന്താണ് കാണുന്നത്?','വളർച്ചയുടെ ഘട്ടം ഏതാണ്?','വയലിന്റെ തിരിച്ചറിയൽ എന്താണ്?','ഏത് ഇനമാണ് കൃഷി ചെയ്യുന്നത്?','എന്നാണ് നട്ടത്? വർഷം ഉൾപ്പെടെ തീയതി പറയുക.','ചെടിക്ക് എത്ര ദിവസം പ്രായമായി?','എന്ത് ലക്ഷണങ്ങളാണ് കാണുന്നത്?','എല്ലാം ശരിയാണോ?','പറയുക അല്ലെങ്കിൽ എഴുതുക','സ്ഥിരീകരിക്കുക','സ്ഥിരീകരിച്ച് സൂക്ഷിക്കുക','വീണ്ടും പറയുക അല്ലെങ്കിൽ എഴുതുക.','സംസാരിക്കുക','സൂക്ഷിച്ചു'],
['CropShield உடன் பேசுங்கள்','வணக்கம்! உங்கள் பயிரைப் பதிவு செய்வோம்.','என்ன பயிர் வளர்க்கிறீர்கள்?','செடியின் பெயர் அல்லது எண் என்ன?','முழுச் செடியிலும் என்ன தெரிகிறது?','பயிரின் வளர்ச்சி நிலை என்ன?','வயலின் அடையாளம் என்ன?','எந்த ரகம் பயிரிடுகிறீர்கள்?','எப்போது நட்டீர்கள்? ஆண்டுடன் முழுத் தேதியையும் சொல்லுங்கள்.','செடிக்கு எத்தனை நாள் வயது?','என்ன அறிகுறிகள் தெரிகின்றன?','எல்லாம் சரியா?','சொல்லுங்கள் அல்லது தட்டச்சு செய்யுங்கள்','உறுதிசெய்','உறுதிசெய்து சேமி','மீண்டும் சொல்லுங்கள் அல்லது தட்டச்சு செய்யுங்கள்.','பேசுங்கள்','சேமிக்கப்பட்டது']
]
messages.talk=talkCopy.map(row=>row[0])
const talkKeys=['crop','name','growth_sign','stage','field_id','variety','planting_date','age_days','symptoms']
const talkDialog=el('talkDialog'), talkInput=el('talkAnswer')
let talkDraft={step:0, answers:{}}, talkSpeech, talkAudio, talkRevision=0
const talkWords=()=>talkCopy[lang]?.length ? talkCopy[lang] : talkCopy[0]
let talkMode='register'
const talkStorage=()=> 'csTalkDraft:'+token
const talkSaveDraft=()=>localStorage.setItem(talkStorage(),JSON.stringify(talkDraft))
function talkStop(){
 talkRevision++
 talkSpeech?.abort()
 talkSpeech=null
 talkAudio?.pause()
 if(talkAudio)URL.revokeObjectURL(talkAudio.src)
 talkAudio=null
}
async function talkRead(text, next=talkListen){
 talkStop()
 stopAudio()
 if(![0,2,3,4,5].includes(lang))return
 const revision=talkRevision
 try{
  const response=await fetch('/speech',{...json({language:locales[lang].split('-')[0],text}),headers:{'Content-Type':'application/json',Authorization:'Bearer '+token}})
  if(!response.ok)throw Error()
  const blob=await response.blob()
  if(revision!==talkRevision||!talkDialog.open)return
  talkAudio=new Audio(URL.createObjectURL(blob))
  talkAudio.onended=()=>{if(revision===talkRevision&&talkDialog.open)next()}
  await talkAudio.play()
 }catch{if(revision===talkRevision)el('talkStatus').textContent=t('nospeech')}
}
function talkOptions(key){
 const crop=talkDraft.answers.crop
 if(key==='crop')return ['rice','maize','wheat']
 if(key==='stage')return growthSets[crop]?.split(' ')||[]
 if(key==='growth_sign')return signals[crop]?.split(' ')||[]
 return []
}
function talkValue(key, raw){
 const value=raw.trim().normalize('NFC')
 const options=talkOptions(key)
 if(options.length){
  const hits=options.filter(option=>{
   const labels=[option,t(option),messages[option]?.[0]].filter(Boolean)
   return labels.some(label=>{
    if(value.toLowerCase()===label.toLowerCase())return true
    if(/^[a-z ]+$/i.test(label))return (' '+value.toLowerCase().replace(/[^a-z]+/g,' ')+' ').includes(' '+label.toLowerCase()+' ')
    return value.includes(label)
   })
  })
  return hits.length===1?hits[0]:null
 }
 const digits=value.replace(/[೦-೯౦-౯൦-൯௦-௯]/g,c=>String(c.charCodeAt(0)%128-102))
 if(key==='age_days'){
  const numbers=digits.match(/\d+/g)
  return numbers?.length===1&&+numbers[0]<=36500&&!digits.includes('-')?+numbers[0]:null
 }
 if(key==='planting_date'){
  const iso=digits.match(/^\s*(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\s*$/)
  const local=digits.match(/(?:^|\D)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)/)
  const named=digits.match(/\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:st|nd|rd|th)?[, ]+(\d{4})\b/i)
  let parts=iso?.slice(1)|| (local&&[local[3],local[2],local[1]])
  if(!parts&&named)parts=[named[3],String('january february march april may june july august september october november december'.split(' ').indexOf(named[1].toLowerCase())+1),named[2]]
  if(!parts){
   const localizedMonths=Array.from({length:12},(_,i)=>new Intl.DateTimeFormat(locales[lang],{month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(2020,i,1))).toLowerCase())
   const matching=localizedMonths.map((month,i)=>digits.toLowerCase().includes(month)?i+1:0).filter(Boolean)
   const numbers=digits.match(/\d+/g)||[]
   if(matching.length===1&&numbers.length===2){
    const year=numbers.find(n=>n.length===4),day=numbers.find(n=>n.length<=2)
    if(year&&day)parts=[year,String(matching[0]),day]
   }
  }
  if(!parts)return null
  const date=parts.map((v,i)=>v.padStart(i?2:4,'0')).join('-')
  const stamp=new Date(date+'T00:00:00Z')
  return Number.isFinite(+stamp)&&stamp.toISOString().slice(0,10)===date&&stampAge(date)>=0&&stampAge(date)<=36500?date:null
 }
 return value && value.length<=(key==='symptoms'?4000:100)?value:null
}
function stampAge(date){
 const today=new Date().toLocaleDateString('sv-SE')
 return Math.round((Date.parse(today)-Date.parse(date))/86400000)
}
function talkDisplay(value){return messages[value]?t(value):String(value)}
const talkSummary=()=>talkKeys.filter(k=>talkDraft.answers[k]!=null).map(k=>t(k==='name'?'plant':k)+' · '+talkDisplay(talkDraft.answers[k]))
function talkRender(announce=false){
 const step=talkDraft.step,key=talkKeys[step], words=talkWords()
 el('talkQuestion').textContent=key?words[step+2]:words[11]
 el('talkProgress').textContent=key?(step+1)+' / '+talkKeys.length:''
 el('talkConfirm').textContent=words[key?13:14]
 el('talkStatus').textContent=''
 el('talkMic').textContent='🎙 '+words[16]
 el('talkRepeat').textContent=t('replay')
 el('talkBack').textContent=t('talkBack')
 el('talkSkip').textContent=t('talkSkip')
 el('talkPause').textContent=t('pause')
 el('talkSkip').hidden=step<2||!key
 el('talkBack').hidden=step===0
 talkInput.hidden=!key
 el('talkMic').hidden=false
 talkInput.placeholder=words[12]
 talkInput.setAttribute('aria-label',words[12])
 talkInput.value=key&&talkDraft.answers[key]!=null?talkDisplay(talkDraft.answers[key]):''
 el('talkChoices').replaceChildren()
 el('talkReview').replaceChildren()
 for(const option of talkOptions(key)){
  const button=line(el('talkChoices'),'button',t(option))
  button.className='secondary';button.type='button';button.onclick=()=>{talkInput.value=t(option)}
 }
 if(!key)for(const item of talkSummary())line(el('talkReview'),'p',item)
 if(announce)talkRead((step===0?words[1]+' ':'')+(key?el('talkQuestion').textContent:talkSummary().join('. ')+'. '+words[11]+' '+t('talkYesNo')))
}
el('talkOpen').onclick=()=>{
 if(!token)return
 const saved=localStorage.getItem(talkStorage())
 try{talkDraft=saved?JSON.parse(saved):{step:0,answers:{}}}catch{talkDraft={step:0,answers:{}}}
 talkDialog.showModal();setTalkMode('ask')
}
talkDialog.addEventListener('close',()=>{talkStop();stopAudio()})
el('talkPause').onclick=()=>talkDialog.close()
el('talkRepeat').onclick=()=>talkMode==='ask'?(el('speakPage').classList.contains('playing')?stopAudio():latestChatAnswer()&&speak(latestChatAnswer(),true)):talkRead(talkKeys[talkDraft.step]?el('talkQuestion').textContent:talkSummary().join('. ')+'. '+talkWords()[11]+' '+t('talkYesNo'))
el('talkBack').onclick=()=>{talkDraft.step--;if(talkKeys[talkDraft.step]==='age_days'&&talkDraft.answers.planting_date)talkDraft.step--;talkSaveDraft();talkRender(true)}
function talkNext(){
 talkDraft.step++
 if(talkKeys[talkDraft.step]==='age_days'&&talkDraft.answers.planting_date){
  talkDraft.answers.age_days=stampAge(talkDraft.answers.planting_date)
  talkDraft.step++
 }
 talkSaveDraft();talkRender(true)
}
el('talkSkip').onclick=()=>{if(talkKeys[talkDraft.step]==='planting_date')delete talkDraft.answers.age_days;delete talkDraft.answers[talkKeys[talkDraft.step]];talkNext()}
el('talkMic').onclick=()=>talkListen(talkMode==='ask'?showTranscript:talkKeys[talkDraft.step]?talkHeard:talkYes)
function talkListen(receive=talkKeys[talkDraft.step]?talkHeard:talkYes){
 const Mic=window.SpeechRecognition||window.webkitSpeechRecognition
 talkStop()
 if(!Mic||![0,2,3,4,5].includes(lang)){el('talkStatus').textContent=t('nospeech');talkInput.focus();return}
 try{
  const mic=talkSpeech=new Mic()
  mic.lang=locales[lang]
  mic.onstart=()=>{if(talkSpeech===mic)el('talkStatus').textContent=t('listening')}
  mic.onerror=()=>{if(talkSpeech===mic){el('talkStatus').textContent=talkWords()[15];talkInput.focus()}}
  let transcript
  mic.onresult=e=>{if(talkSpeech===mic)transcript=e.results[0][0].transcript}
  mic.onend=()=>{
   if(talkSpeech!==mic)return
   talkSpeech=null
   if(transcript)receive(transcript)
   else if(el('talkStatus').textContent===t('listening'))el('talkStatus').textContent=talkWords()[15]
  }
  mic.start()
 }catch{el('talkStatus').textContent=talkWords()[15];talkInput.focus()}
}
function spokenCommand(text,key){
 const clean=v=>v.normalize('NFC').toLowerCase().replace(/[.!?,।]/g,'').trim()
 return clean(text)===clean(t(key))
}
function talkYes(text){
 if(spokenCommand(text,'yes'))el('talkConfirm').click()
 else if(spokenCommand(text,'no'))el('talkBack').click()
 else el('talkStatus').textContent=t('talkYesNo')
}
function talkHeard(text){
 const key=talkKeys[talkDraft.step]
 talkInput.value=text
 if(spokenCommand(text,'talkSkip')&&talkDraft.step>=2){el('talkSkip').click();return}
 if(spokenCommand(text,'replay')){el('talkRepeat').click();return}
 const value=talkValue(key,text)
 if(value==null){
  talkRead(talkWords()[15]+' '+el('talkQuestion').textContent,()=>{})
  el('talkStatus').textContent=talkWords()[15]
  return
 }
 const confirmation=talkDisplay(value)+'. '+t('talkYesNo')
 el('talkStatus').textContent=confirmation
 talkRead(confirmation,answer=>{
  if(spokenCommand(answer,'yes'))el('talkConfirm').click()
  else if(spokenCommand(answer,'no')){talkInput.value='';talkRead(el('talkQuestion').textContent)}
  else el('talkStatus').textContent=t('talkYesNo')
 })
}
el('talkConfirm').onclick=async()=>{
 if(talkMode==='ask')return askCrop(talkInput.value)
 const key=talkKeys[talkDraft.step]
 const a=talkDraft.answers
 if(key){
  const value=talkValue(key,talkInput.value)
  if(value==null){
   el('talkStatus').textContent=key==='planting_date'?talkWords()[8]:talkWords()[15]
   talkInput.focus()
   return
  }
  if(key==='planting_date'&&a.planting_date!==value)delete a.age_days
  if(key==='crop'&&a.crop!==value){delete a.stage;delete a.growth_sign}
  a[key]=value
  talkNext();return
 }
 const {crop:cropType,name,...profile}=a
 if(profile.planting_date)profile.age_days=stampAge(profile.planting_date)
 talkStop()
 const controls=[...talkDialog.querySelectorAll('button')]
 controls.forEach(b=>b.disabled=true)
 try{
  const saved=await api('/crops',json({crop_type:cropType,name,profile}))
  plants.push(saved)
  el('plants').append(new Option(name,name))
  crop.value=cropType;plant.value=name;stages()
  for(const [k,v] of Object.entries(profile))if(form.elements[k])form.elements[k].value=v
  if(photo)await select(photo)
  localStorage.removeItem(talkStorage());talkDialog.close()
  el('notice').textContent=talkWords()[17]
 }catch{el('talkStatus').textContent=t('error')}
 finally{controls.forEach(b=>b.disabled=false)}
}

messages.talkSkip=['Skip','','ಬಿಟ್ಟುಬಿಡಿ','దాటవేయండి','ഒഴിവാക്കുക','தவிர்']
messages.talkBack=['Edit previous answer','','ಹಿಂದಿನ ಉತ್ತರ ಬದಲಿಸಿ','మునుపటి జవాబు మార్చండి','മുമ്പത്തെ ഉത്തരം തിരുത്തുക','முந்தைய பதிலைத் திருத்து']

messages.talkYesNo=['Is that right? Say yes or no.','','ಸರಿಯೇ? ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.','సరేనా? అవును లేదా కాదు అని చెప్పండి.','ശരിയാണോ? അതെ അല്ലെങ്കിൽ ഇല്ല എന്ന് പറയുക.','சரியா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.']

const historyQuestions={
 advice:/\b(what (should|can|do) i|help|advice|next|action|treatment|manage|prevent|recommendation)\b|என்ன செய்|ஆலோசனை|చేయాలి|సలహా|ಏನು ಮಾಡ|ಸಲಹೆ|എന്ത് ചെയ്യ|ഉപദേശം/iu,
 compare:/\b(compare|previous|earlier|before|change|better|worse|progress|history)\b|முந்தைய|ஒப்பிட|மாற்றம்|మునుప|పోల్చ|మార్పు|ಹಿಂದಿನ|ಹೋಲಿಸಿ|ಬದಲಾವಣೆ|മുമ്പ|താരതമ്യ|മാറ്റം/iu,
 latest:/\b(result|latest|last|health|healthy|status|scan|disease|condition|confidence|prediction)\b|நிலை|முடிவு|ஆய்வு|நோய்|ఫలితం|పరిస్థితి|స్కాన్|రోగం|ಫಲಿತಾಂಶ|ಸ್ಥಿತಿ|ಸ್ಕ್ಯಾನ್|ರೋಗ|ഫലം|സ്ഥിതി|സ്കാൻ|രോഗം/iu
}
function historyIntent(text){
 return Object.keys(historyQuestions).find(intent=>historyQuestions[intent].test(text))
}
function setTalkMode(mode, announce=false){
 stopAudio()
 talkStop()
 talkMode=mode
 const ask=mode==='ask'
 el('talkAsk').setAttribute('aria-pressed',String(ask))
 el('talkRegister').setAttribute('aria-pressed',String(!ask))
 el('talkPlantLabel').hidden=!ask
 el('chatMessages').hidden=!ask
 el('chatShareLabel').hidden=!ask
 if(!ask){talkInput.maxLength=4000;el('talkConfirm').disabled=false;el('talkRepeat').textContent=t('replay');talkRender(announce);return}
 const select=el('talkPlant'),selected=select.value||current()?.crop_id
 select.replaceChildren(new Option(t('talkChoose'),''))
 for(const crop of plants)select.add(new Option(crop.name+' · '+t(crop.crop_type.toLowerCase()),crop.crop_id))
 select.value=plants.some(c=>c.crop_id===selected)?selected:plants.length===1&&!latest?plants[0].crop_id:''
 for(const id of ['talkBack','talkSkip'])el(id).hidden=true
 el('talkProgress').textContent=''
 el('talkQuestion').textContent=t('chatPrompt')
 el('talkReview').replaceChildren()
 el('talkChoices').replaceChildren()
 el('talkStatus').textContent=''
 el('talkConfirm').textContent=t('chatSend')
 el('talkRepeat').textContent=t('chatListen')
 el('talkPause').textContent=t('close')
 el('talkMic').textContent='🎙 '+talkWords()[16]
 el('talkMic').hidden=false
 talkInput.hidden=false
 talkInput.value=''
 talkInput.placeholder=talkWords()[12]
 talkInput.setAttribute('aria-label',talkWords()[12])
 renderChat()
 el('talkConfirm').disabled=Boolean(chatBusy)
 talkInput.maxLength=1200
 if(announce)talkRead(t('chatPrompt'),()=>{})
}
function scanSentence(row){
 const date=new Date(row.captured_at)
 const stamp=Number.isFinite(+date)?date.toLocaleDateString(locales[lang],{dateStyle:'medium'}):''
 const prediction=row.prediction
 const condition=prediction?.classification?t('ai')+' · '+label(prediction):t('talkScanUnknown')
 const confidence=prediction?.classification&&Number.isFinite(prediction.confidence)
  ?t('confidence')+' · '+new Intl.NumberFormat(locales[lang],{style:'percent',maximumFractionDigits:1}).format(prediction.confidence):''
 return [stamp,condition,confidence].filter(Boolean).join('. ')
}
function answerFromScans(intent,records){
 if(!records.length)return t('talkNoScans')
 const [latest,previous]=records
 const result=scanSentence(latest)
 if(intent==='compare'){
  if(!previous)return result+'. '+t('talkOneScan')
  return t('latest')+'. '+result+'. '+t('previous')+'. '+scanSentence(previous)+'. '+t('talkChangeCaution')
 }
 if(intent==='advice'){
  const prediction=latest.prediction
  const step=prediction?.classification&&prediction.analysis?.summary?.[2]
  return [result,step&&messages[step]?t(step):t('watch'),t('verify')].join('. ')
 }
 return result
}
const chatSessions=new Map()
let chatBusy=false
function chatHistory(){
 const key=JSON.stringify([token,lang])
 if(!chatSessions.has(key))chatSessions.set(key,[])
 return chatSessions.get(key)
}
function latestChatAnswer(){
 return chatHistory().findLast(message=>message.role==='assistant')?.content||''
}
function showTranscript(text){
 talkInput.value=text
 el('talkStatus').textContent=t('chatCheckTranscript')
 talkInput.focus()
}
function renderChat(){
 const log=el('chatMessages')
 log.replaceChildren()
 for(const item of chatHistory()){
  const card=line(log,'div','')
  if(item.source)line(card,'small',t(item.source==='web'?'chatWeb':item.source==='knowledge'?'chatKnowledge':'chatLocal'))
  line(card,'p',item.content).className=item.role==='user'?'chat-user':'chat-assistant'
  for(const citation of item.sources||[]){
   try{
    const url=new URL(citation.url)
    if(url.protocol!=='https:'||url.username||url.password)continue
    const link=line(card,'a',citation.title)
    link.href=url.href;link.target='_blank';link.rel='noopener noreferrer'
   }catch{}
  }
 }
 log.scrollTop=log.scrollHeight
}
async function localChat(question, plant, scan){
 const intent=historyIntent(question)
 const wantsAdvice=intent==='advice'||/aphid|fertili|water|yellow|irrigat|pest|manure|பூச்சி|உரம்|నీరు|ఎరువు|ಹುಳು|ಗೊಬ್ಬರ|കീട|വളം/iu.test(question)
 if(scan&&wantsAdvice){
  const p=scan.prediction
  const summary=p.analysis?.summary||[]
  if(p.classification&&summary.length){
   return {answer:[label(p),...summary.slice(1).map(k=>t(k)),t('verify')].join('. '),
           sources:(p.recommendation?.sources||[]).map(url=>({url,title:t('sources')}))}
  }
  return {answer:t('talkScanUnknown')+'. '+t('verify')}
 }
 if(plant&&intent){
  const data=await api('/crop-monitoring/history/'+encodeURIComponent(plant.crop_id)+'?newest=true&limit=2')
  return {answer:answerFromScans(intent,data.records)}
 }
 return {answer:t('chatUnavailable')}
}
async function askCrop(question){
 if(talkMode!=='ask'||!talkDialog.open||chatBusy)return
 const text=question.trim()
 if(!text||text.length>1200)return
 talkStop();stopAudio()
 const messagesForSession=chatHistory()
 const languageAtSend=lang,tokenAtSend=token
 const turns=messagesForSession.slice(-8).map(({role,content})=>({role,content}))
 const selected=plants.find(p=>p.crop_id===el('talkPlant').value)
 const active=current()
 const preview=page==='scanner'&&(!selected||selected.crop_id===active?.crop_id)?latest:null
 const share=el('chatShare').checked
 const localLanguage=[0,2,3,4,5].includes(lang)
 const weatherIsCurrent=weather&&Date.now()-Date.parse(weather.retrieved)<1800000
 const temperature=weatherIsCurrent?weather.celsius:null
 const forecast=weatherIsCurrent&&weather.forecast?[
  'next 24h peak wind km/h '+weather.forecast.peak_wind,
  'peak rain probability percent '+weather.forecast.rain_chance
 ].join(', '):null
 messagesForSession.push({role:'user',content:text})
 talkInput.value=''
 renderChat()
 chatBusy=true
 el('talkConfirm').disabled=true
 el('talkStatus').textContent=t('wait')
 try{
  let response=share&&localLanguage?await api('/assistant/chat',json({
   language:locales[lang].split('-')[0],question:text,turns,share,crop_id:selected?.crop_id||null,
   scan_label:preview?.prediction.classification?.label||null,temperature,forecast
  })):{source:'local'}
  if(!response.answer){
   if(lang!==languageAtSend||token!==tokenAtSend){messagesForSession.pop();return}
   response={source:'local',...await localChat(text,selected,preview)}
  }
  messagesForSession.push({role:'assistant',content:response.answer,source:response.source,sources:response.sources})
 }catch{
  if(lang===languageAtSend&&token===tokenAtSend){
   messagesForSession.pop()
   if(talkMode==='ask'&&talkDialog.open){talkInput.value=text;el('talkStatus').textContent=t('error')}
  }
 }finally{
  chatBusy=false
  if(talkMode==='ask'&&talkDialog.open){
   el('talkConfirm').disabled=false
   if(el('talkStatus').textContent===t('wait'))el('talkStatus').textContent=''
   el('talkQuestion').textContent=''
   renderChat()
  }
 }
}
el('talkRegister').onclick=()=>setTalkMode('register',true)
el('talkAsk').onclick=()=>setTalkMode('ask',true)
talkInput.onkeydown=event=>{
 if(talkMode==='ask'&&event.key==='Enter'){event.preventDefault();askCrop(talkInput.value)}
}
