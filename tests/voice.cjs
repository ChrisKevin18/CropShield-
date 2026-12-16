const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
const context=vm.createContext({assert,el:()=>({addEventListener(){}})})
vm.runInContext(fs.readFileSync('src/api/languages.js','utf8')+`
let lang=0
const t=k=>messages[k]?.[lang]||messages[k]?.[0]
const growthSets={rice:'tillering flowering'},signals={rice:'shoots'}
`+fs.readFileSync('src/api/assistant.js','utf8')+`
for(const [index,sentence] of [[0,'I grow rice'],[2,'ನಾನು ಅಕ್ಕಿ ಬೆಳೆಯುತ್ತೇನೆ'],[3,'నేను వరి పండిస్తున్నాను'],[4,'ഞാൻ നെല്ല് കൃഷി ചെയ്യുന്നു'],[5,'நெல் பயிரிடுகிறேன்']]){
 lang=index
 const candidate=index===2?'ನಾನು '+t('rice')+' ಬೆಳೆಯುತ್ತೇನೆ':index===4?'ഞാൻ '+t('rice')+' കൃഷി ചെയ്യുന്നു':sentence
 assert.equal(talkValue('crop',candidate),'rice',candidate)
 talkDraft.answers.crop='rice'
 assert.equal(talkValue('stage',t('flowering')),'flowering')
}
assert.equal(talkValue('planting_date','last month'),null)
assert.equal(talkValue('planting_date','31/02/2025'),null)
assert.equal(talkValue('planting_date','௧௦/௧௨/௨௦௨௫'),'2025-12-10')
assert.equal(talkValue('crop','rice and wheat'),null)
`,context)
vm.runInContext(`
let prompt,reply,confirmed=0
const controls={}
el=id=>controls[id]??=(id==='talkQuestion'?{textContent:'What crop are you growing?'}:{click(){confirmed++}})
talkRead=(text,next)=>{prompt=text;reply=next}
lang=0
talkDraft={step:0,answers:{}}
talkHeard('I grow rice')
assert.match(prompt,/Rice/)
assert.equal(confirmed,0)
reply('no')
assert.equal(prompt,'What crop are you growing?')
assert.equal(confirmed,0)
talkHeard('I grow rice')
reply('yes')
assert.equal(confirmed,1)
talkYes('maybe')
assert.equal(confirmed,1)
talkYes('yes')
assert.equal(confirmed,2)
`,context)
vm.runInContext(`
for(const [question,intent] of [
 ['What did my last scan say?','latest'],['What should I do next?','advice'],
 ['How does this compare with before?','compare'],['முந்தைய ஆய்வு','compare'],
 ['ఆకు పరిస్థితి ఏంటి?','latest'],['ಏನು ಮಾಡಬೇಕು?','advice'],['മാറ്റം ഉണ്ടോ?','compare']
])assert.equal(historyIntent(question),intent,question)
assert.equal(historyIntent('Tell me a joke'),undefined)
assert.equal(answerFromScans('latest',[]),t('talkNoScans'))
const sample={captured_at:'2026-01-11T00:00:00Z',prediction:{status:'unknown'}}
assert.match(answerFromScans('compare',[sample]),/Save another scan/)
assert.match(answerFromScans('compare',[sample,sample]),/matched photos/)
`,context)
