const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')

;(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
  const page=await browser.newPage({viewport:{width:320,height:800},serviceWorkers:'block'})
  const errors=[], asks=[], audio=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.addInitScript(()=>{
   localStorage.csFarmer='fixture'
   window.SpeechRecognition=class{
    start(){this.onresult({results:[[{transcript:'How do I prevent it?'}]]});this.onend()}
    abort(){}
   }
   Object.defineProperty(speechSynthesis,'getVoices',{value:()=>[]})
  })
  await page.route('**/crops',r=>r.fulfill({json:[{crop_id:'one',name:'Plot A',crop_type:'maize'}]}))
  await page.route('**/assistant/chat',r=>{
   const request=r.request().postDataJSON()
   asks.push(request)
   const answer=request.language==='ta'?'இலைகளை கவனியுங்கள்.':'Check the undersides of nearby leaves.'
   return r.fulfill({json:{answer,source:'web',sources:[{title:'University Extension',url:'https://extension.example.edu/aphids'}]}})
  })
  await page.route('**/speech',r=>{
   audio.push(r.request().postDataJSON())
   return r.fulfill({status:503})
  })
  await page.route('**/scan/preview',r=>r.fulfill({json:{
   prediction:{detected_crop:'maize',status:'identified',classification:{crop:'Maize',label:'maize::aphid'},confidence:.998,
    analysis:{summary:['colonies','sap','watch','protect']}},
   severity:{status:'estimated',affected_area_percent:12},growth:{stage:'flowering',origin:'reported'},capture:{}
  }}))
  await page.goto(process.env.CHECK_URL||'http://127.0.0.1:8000/')
  await page.waitForSelector('#start:enabled')
  assert.equal(await page.locator('#chartNav').count(),0)
  assert(!(await page.locator('#chart').isVisible()))
  const rects=await Promise.all(['#talkOpen','#speakPage','#alertsBell','#language'].map(s=>page.locator(s).boundingBox()))
  assert(rects.every((r,i)=>r&&r.x+r.width<=320&&(!i||r.x>=rects[i-1].x+rects[i-1].width-1)))
  await page.setInputFiles('#file',{name:'leaf.png',mimeType:'image/png',buffer:Buffer.from('fixture')})
  await page.locator('#result h3').waitFor()
  assert.match(await page.innerText('#result'),/99.8%/)
  assert.doesNotMatch(await page.innerText('#result'),/flowering|12%/i)
  await page.click('#listen')
  await page.waitForFunction(()=>document.querySelector('#notice').textContent.length>0)
  assert.match(audio.at(-1).text,/99.8%/)
  assert.doesNotMatch(audio.at(-1).text,/flowering|12%|Confirm/i)
  await page.click('#talkOpen')
  assert(await page.locator('#chatMessages').isVisible())
  await page.check('#chatShare')
  await page.fill('#talkAnswer','What can I do about aphids?')
  await page.click('#talkConfirm')
  await page.getByText('Check the undersides of nearby leaves.').waitFor()
  assert.equal(asks[0].scan_label,'maize::aphid')
  assert.equal(await page.getByRole('link',{name:'University Extension'}).getAttribute('href'),'https://extension.example.edu/aphids')
  await page.click('#talkMic')
  assert.equal(await page.inputValue('#talkAnswer'),'How do I prevent it?')
  assert.equal(asks.length,1)
  await page.press('#talkAnswer','Enter')
  await page.waitForFunction(()=>document.querySelectorAll('.chat-assistant').length===2)
  assert.equal(asks[1].turns.length,2)
  await page.click('#talkRepeat')
  await page.waitForFunction(()=>document.querySelector('#talkStatus').textContent.length>0)
  await page.click('#talkRegister')
  assert.match(await page.innerText('#talkQuestion'),/What crop/)
  await page.click('#talkPause')
  await page.click('#alertsBell')
  assert(await page.isVisible('#alertsDialog'))
  await page.click('#alertsClose')
  await page.selectOption('#language',{label:'தமிழ்'})
  await page.click('#talkOpen')
  await page.fill('#talkAnswer','பூச்சியை எப்படிக் கட்டுப்படுத்துவது?')
  await page.click('#talkConfirm')
  await page.getByText('இலைகளை கவனியுங்கள்.').waitFor()
  assert.equal(asks.at(-1).language,'ta')
  assert.equal(asks.at(-1).turns.length,0)
  await page.click('#talkPause')
  await page.click('#speakPage')
  await page.waitForFunction(()=>document.querySelector('#notice').textContent.length>0)
  assert.equal(audio.at(-1).language,'ta')
  assert.equal(audio.at(-1).text,'இலைகளை கவனியுங்கள்.')
  await page.setViewportSize({width:1280,height:800})
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=1280))
  assert.deepEqual(errors,[])
  console.log('Mobile and desktop header, simplified scan audio, typed and simulated voice chat, Tamil, citations, registration and bell passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
