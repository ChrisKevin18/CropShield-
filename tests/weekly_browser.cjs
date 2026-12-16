const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')

;(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
  const context=await browser.newContext({viewport:{width:360,height:800},serviceWorkers:'block'})
  const page=await context.newPage()
  const errors=[]
  let saved=null,posted=false
  const scan={
   image_id:'scan-1',
   captured_at:'2026-12-16T00:00:00Z',
   capture:{field_id:'plot-a'},
   prediction:{
    status:'identified',
    classification:{label:'wheat::leaf rust',crop:'wheat',category:'disease'},
    confidence:.93,
    confidence_band:'high',
    quality:{issues:[]}
   },
   severity:{status:'estimated',affected_area_percent:12},
   growth:{stage:'tillering',origin:'farmer'}
  }
  page.on('pageerror',error=>errors.push(error.message))
  page.setDefaultTimeout(15000)
  await page.addInitScript(()=>localStorage.setItem('csFarmer','test-token'))
  await page.route('http://127.0.0.1:8199/**',async route=>{
   const request=route.request(),url=new URL(request.url()),pathname=url.pathname
   const json=(body,status=200)=>route.fulfill({status,contentType:'application/json',body:JSON.stringify(body)})
   if(pathname==='/'){
    return route.fulfill({contentType:'text/html',body:fs.readFileSync('src/api/dashboard.html','utf8')})
   }
   const staticFiles={
    '/ui/languages.js':'src/api/languages.js',
    '/ui/field.js':'src/api/field.js',
    '/ui/dashboard.js':'src/api/dashboard.js',
    '/ui/icon-192.png':'src/api/icon-192.png',
    '/ui/icon-512.png':'src/api/icon-512.png',
    '/manifest.webmanifest':'src/api/manifest.webmanifest',
    '/service-worker.js':'src/api/service-worker.js'
   }
   if(staticFiles[pathname]){
    const file=staticFiles[pathname]
    return route.fulfill({status:200,body:fs.readFileSync(file),contentType:file.endsWith('.png')?'image/png':
     file.endsWith('.webmanifest')?'application/manifest+json':'text/javascript'})
   }
   if(pathname==='/health')return json({status:'ok',model_configured:true,
    model_versions:{wheat:'wheat-cpu-001'},dashboard_auth:'token'})
   if(pathname==='/crops')return json([{crop_id:'crop-1',name:'North plot',crop_type:'wheat',field_id:'plot-a'}])
   if(pathname==='/crop-monitoring/history/crop-1')return json({crop_id:'crop-1',baseline:null,total:1,records:[scan]})
   if(pathname==='/crop-monitoring/progress/crop-1')return json({crop_id:'crop-1',status:'Insufficient history'})
   if(pathname==='/crop-monitoring/weekly/crop-1')return json({crop_id:'crop-1',reports:saved?[saved]:[]})
   if(pathname==='/crop-monitoring/weekly'&&request.method()==='POST'){
    const body=request.postDataBuffer().toString('latin1')
    assert.equal((body.match(/name="files"; filename=/g)||[]).length,2)
    assert(body.includes('"leaf_tag":"leaf-1"')&&body.includes('"leaf_tag":"leaf-2"'))
    posted=true
    saved={id:'weekly-1',week_start:'2026-12-14',created_at:'2026-12-17T00:00:00Z',
     photo_ids:['image-1','image-2'],report:{
      crop_condition:'Unable to assess',
      disease:'Possible disease detected',
      growth:'Insufficient data',
      what_to_do_next:'Retake clear photos of the same tagged leaves with matching viewing conditions.'
     }}
    return json({id:saved.id,crop_id:'crop-1',week_start:saved.week_start,
     photo_count:2,report:saved.report},201)
   }
   if(pathname.startsWith('/images/')){
    return route.fulfill({status:200,body:fs.readFileSync('src/api/icon-192.png'),contentType:'image/png'})
   }
   return route.fulfill({status:404,contentType:'application/json',body:'{"detail":"not found"}'})
  })
  await page.goto('http://127.0.0.1:8199/')
  await page.waitForSelector('#start:enabled')
  await page.click('#pastNav')
  await page.waitForSelector('#history button')
  const historyEntry=page.locator('#history button')
  const historySummary=await historyEntry.innerText()
  assert(historySummary.startsWith('Plant ID · North plot ·'))
  assert(!historySummary.includes('leaf rust')&&!historySummary.includes('12%'))
  await historyEntry.click()
  await page.waitForSelector('#photo:not([hidden])')
  assert((await page.locator('#result').innerText()).toLowerCase().includes('leaf rust'))
  await page.click('#weeklyNav')
  await page.waitForSelector('#weeklyOpen:enabled')
  assert.equal(await page.locator('#past #weeklyOpen').count(),0)
  await page.click('#weeklyOpen')
  await page.setInputFiles('#weeklyFiles',['src/api/icon-192.png','src/api/icon-512.png'])
  await page.waitForFunction(()=>document.querySelectorAll('.weekly-photo').length===2)
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=360))
  await page.click('#weeklySubmit')
  await page.waitForSelector('#weeklyHistory details.weekly-report summary')
  assert(posted)
  const weeklyEntry=page.locator('#weeklyHistory details.weekly-report')
  const weeklySummary=await weeklyEntry.locator('summary').innerText()
  assert(weeklySummary.startsWith('Plant ID · North plot ·'))
  assert.equal(await weeklyEntry.locator('img').count(),0)
  await weeklyEntry.locator('summary').click()
  await page.waitForSelector('#weeklyHistory .weekly-report img')
  assert.equal(await weeklyEntry.locator('img').count(),2)
  const report=await weeklyEntry.innerText()
  for(const label of ['Crop condition','Disease','Growth','What to do next'])assert(report.includes(label))
  assert(report.includes('Unable to assess')&&report.includes('Possible disease detected'))
  assert.deepEqual(errors,[])
  console.log('weekly mobile UI passed',report.replace(/\n+/g,' · '))
 }finally{
  await browser.close()
 }
})().catch(error=>{console.error(error);process.exitCode=1})
