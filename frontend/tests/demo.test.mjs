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
 assert.equal(c.status,'escalated')
 assert.equal(c.tried_steps.length,3)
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
