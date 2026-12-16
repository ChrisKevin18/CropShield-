const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm')
const context={}
vm.runInNewContext(fs.readFileSync('src/api/field.js','utf8'),context)
const shades=[[184,202,88],[156,180,70],[125,158,56],[87,133,51],[55,103,46],[32,73,35]]
for(let i=0;i<6;i++){
 const patches=shades.concat([shades[i]]).map(rgb=>[rgb])
 assert.equal(context.matchChart(patches),i+1)
 assert.equal(context.matchChart(patches.map(p=>[p[0].map(x=>Math.round(.9*x))])),i+1)
}
assert.equal(context.matchChart([]),null)
assert.equal(context.matchChart(shades.concat([[255,255,255]]).map(c=>[c])),null)
assert.equal(context.matchChart(shades.concat([[126,157,55]]).map(c=>[c,[10,12,11]])),null)
function sample(rgb){return Array(120*90).fill([...rgb,255]).flat()}
assert.equal(context.qualityGuide(sample([8,7,9]),120,90).hint,'poor_lighting')
assert.equal(context.qualityGuide(sample([77,146,35]),120,90).hint,'blur')
assert.equal(context.qualityGuide(sample([77,146,35]),120,90,new Float32Array(10800)).hint,'steady')
assert.equal(context.qualityGuide(sample([140,140,140]),120,90).hint,'low_resolution')
function blade(x){
 const pixels=sample([140,140,140])
 for(let y=8;y<82;y++)for(let j=x;j<x+18;j++)
  pixels.splice(4*(120*y+j),3,77,y%2?146:110,35)
 return context.qualityGuide(pixels,120,90).hint
}
assert.equal(blade(6),'tip')
assert.equal(blade(51),'ready')
for(const leaf of [[171,137,26],[122,68,24],[36,48,15]]){
 const pixels=sample([0,0,0])
 for(let y=8;y<82;y++)for(let j=38;j<82;j++)pixels.splice(4*(120*y+j),3,...leaf)
 assert.equal(context.qualityGuide(pixels,120,90).hint,'ready')
 for(let y=34;y<56;y++)for(let j=45;j<75;j++)pixels.splice(4*(120*y+j),3,0,0,0)
 assert.equal(context.qualityGuide(pixels,120,90).hint,'tip')
}
assert.equal(context.comparisonLabels(['capture_distance_mismatch','brightness_changed',
 'capture_lighting_mismatch','diagnosis_uncertain']).join(','),'distance_cm,lighting,diagnosis_uncertain')
console.log('Six shade matches, common illumination, missing reference, clipping, shadows, motion, blur, placement and exposure checks passed')
const w=400,h=240
const chart=new Uint8ClampedArray(w*h*4).fill(242)
function rect(x0,y0,x1,y1,color){
 for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)chart.set(color,(y*w+x)*4)
}
shades.forEach((rgb,i)=>rect(36+60*i,56,65+60*i,79,rgb))
rect(70,151,338,167,shades[2])
assert.equal(context.autoChart(chart,w,h),3)
rect(36,56,65,79,[255,255,255])
assert.equal(context.autoChart(chart,w,h),null)
const memory=new Map(), notices=[]
const box={children:[],replaceChildren(){this.children=[]}}
const toggle={}
Object.assign(context,{
 el:id=>id==='weatherAlerts'?box:toggle,
 localStorage:{csWeatherNotify:'1',getItem:k=>memory.get(k),setItem:(k,v)=>memory.set(k,v)},
 Notification:class {static permission='granted';constructor(_title,notice){notices.push(notice.body)}},
 plants:[{crop_type:'rice',profile:{stage:'flowering'}}],token:'fixture',
 t:key=>key,lang:0,locales:['en-IN'],line:(parent,_,value)=>parent.children.push(value)
})
context.window=context
const now=Date.now()
const reading={retrieved:new Date(now).toISOString(),location:'Fixture',forecast:{hours:Array.from({length:24},(_,i)=>({
 time:Math.trunc(now/1000)+3600*i,temperature:34,wind:36,rain_mm:8,humidity:96,probability:95
}))}}
context.showCropAlerts(reading)
assert.equal(notices.length,4)
context.showCropAlerts(reading)
assert.equal(notices.length,4)
reading.retrieved=new Date(now-3600000).toISOString()
context.showCropAlerts(reading)
assert.equal(box.children.length,0)
