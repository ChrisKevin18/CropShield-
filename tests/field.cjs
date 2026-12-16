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
console.log('Six shade matches, common illumination, missing reference, clipping, shadows, motion, blur, placement and exposure checks passed')
