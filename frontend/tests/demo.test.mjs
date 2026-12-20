import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {transformWithEsbuild} from 'vite'
const source=readFileSync(new URL('../src/support.ts',import.meta.url),'utf8')
const {code}=await transformWithEsbuild(source,'support.ts',{define:{'import.meta.env.VITE_SUPPORT_MODE':'"demo"'}})
const {call,read}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))
let storage
Object.defineProperty(globalThis,'localStorage',{value:{getItem:()=>storage,setItem:(k,v)=>{storage=v}}})
test('skip failed steps and preserve them after handoff',async()=>{
 let c=await call('new','',{message:'My lecture keeps buffering. I already lowered the video quality.'})
 assert.match(c.messages.at(-1).content,/another browser/)
 c=await call('send',c.id,{message:'I switched browsers and cleared the cache. I am frustrated.'})
 assert.equal(c.status,'in_progress')
 assert.match(c.messages.at(-1).content,/connection/)
 assert.equal(c.tried_steps.length,3)
 c=await call('send',c.id,{message:'I checked the connection and disabled browser extensions. Still stuck.'})
 assert.equal(c.status,'escalated')
 const id=c.escalation.ticket_id
 assert.match((await call('detail',id)).ticket.handoff_summary,/Switched browsers/)
 await call('claim',id)
 await call('answer',id,{message:'Which lecture is affected?'})
 c=await call('send',c.id,{message:'Lesson 1'})
 assert.equal(c.messages.at(-1).role,'user')
 await call('close',id,{resolution_note:'Fixed'})
 assert.equal(read()[0].status,'resolved')
 assert.equal((await call('insights')).active_tickets,0)
})
test('unknown questions and payments escalate',async()=>{
 for(const message of ['I was charged twice','What is the capital of France?']){
   assert.equal((await call('new','',{message})).status,'escalated')
 }
})
test('three unrelated checks do not create a course ticket',async()=>{
 let c=await call('new','',{message:'I can’t find a course I enrolled in.'})
 c=await call('send',c.id,{message:'cant see the enrolled classes',tried_steps:['Signed out and back in','Refreshed the page','Checked internet connection']})
 assert.match(c.messages.at(-1).content,/same account/)
 assert.equal(c.escalation,undefined)
 c=await call('send',c.id,{message:'Yes, same account'})
 assert.match(c.messages.at(-1).content,/payment confirmation/)
 c=await call('send',c.id,{message:'Payment succeeded'})
 assert.equal(c.status,'escalated')
})
test('acknowledgements wait and solved ends the lecture conversation',async()=>{
 let c=await call('new','',{message:'My lecture keeps buffering.'})
 c=await call('send',c.id,{message:'still cant play it'})
 c=await call('send',c.id,{message:'oakyy'})
 assert.equal(c.answer_origin,'acknowledgement')
 assert.equal(c.status,'needs_user')
 c=await call('send',c.id,{message:'solved'})
 assert.equal(c.status,'resolved')
 assert.match(c.messages.at(-1).content,/Thank you/)
 assert.deepEqual(c.sources,[])
 assert.deepEqual(c.quick_replies,[])
 assert.equal((await call('get',c.id)).status,'resolved')
 await assert.rejects(call('send',c.id,{message:'another step'}),/resolved/)
})
test('assignment completion asks for the outcome, then thanks or continues',async()=>{
 for(const reply of ['no its solved','No, it’s solved!','yes','no','no its not solved','Still stuck']){
   let c=await call('new','',{message:'My assignment PDF won’t upload'})
   c=await call('send',c.id,{message:'okayy done'})
   assert.deepEqual(c.quick_replies,['Yes, solved','Still stuck'])
   assert.equal(c.status,'needs_user')
   assert.match(c.messages.at(-1).content,/Did that fix/)
   c=await call('send',c.id,{message:reply})
   assert.equal(c.escalation,undefined)
   if(['no','no its not solved','Still stuck'].includes(reply)){
     assert.match(c.messages.at(-1).content,/file size/)
     assert.notEqual(c.status,'resolved')
   }else{
     assert.equal(c.status,'resolved')
     assert.match(c.messages.at(-1).content,/Thank you/)
   }
 }
})
test('student can close a handed-off ticket without resuming AI',async()=>{
 let c=await call('new','',{message:'I need a human agent'})
 const id=c.escalation.ticket_id
 c=await call('send',c.id,{message:'done'})
 assert.equal(c.status,'escalated')
 c=await call('send',c.id,{message:'no its solved'})
 assert.equal(c.status,'resolved')
 assert.equal(c.escalation.ticket_id,id)
 assert.equal(c.escalation.status,'resolved')
 assert.equal(c.messages.at(-1).role,'system')
})
test('negative replies never close the chat and the resolve button thanks the user',async()=>{
 for(const text of ['not solved','solved?','solved but it broke again']){
   const c=await call('new','',{message:'My lecture keeps buffering.'})
   const pending=await call('send',c.id,{message:text})
   assert.notEqual(pending.status,'resolved')
   const done=await call('resolve',c.id)
   assert.equal(done.status,'resolved')
   assert.match(done.messages.at(-1).content,/Thank you/)
 }
})
