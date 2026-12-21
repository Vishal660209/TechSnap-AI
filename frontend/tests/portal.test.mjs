import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {transformWithEsbuild} from 'vite'
import portal from '../api/portal.js'
Object.assign(process.env, { TECHSNAP_API_URL:'https://support.example.test', DEMO_ACCESS_KEY:'demo-token', AGENT_API_KEY:'agent-token' })
const id='1b90d4f6-6250-4dee-b291-13fe893f6c81'
const ticket={ticket_id:'TS-AABB1122',conversation_id:id,reason:'Student requested human support',status:'open'}
const chat={id,status:'escalated',issue_category:'assignment',messages:[],tried_steps:[],escalation:ticket}
let sent
const upstream=async (url,options)=>{
 sent={url,...options}
 if(url.endsWith('/assign'))return Response.json({ticket:{...ticket,status:'in_progress',assigned_agent:'agent_001'}})
 if(url.endsWith('/reply'))return Response.json({conversation:{...chat,status:'needs_user',messages:[{role:'agent',content:'Try again'}]}})
 if(url.endsWith('/resolve'))return Response.json({ticket:{...ticket,status:'resolved'},conversation:{...chat,status:'resolved'}})
 if(url.endsWith(ticket.ticket_id))return Response.json({ticket,conversation:chat})
 return Response.json(chat)
}
globalThis.fetch=upstream
async function request(body){
 sent=null
 let code,result
 const req={headers:{'content-type':'application/json'},method:'POST',body}
 await portal(req,{writeHead(status){code=status},end(data){result=JSON.parse(data)}})
 return {code,result}
}
test('the public portal never exposes the global inbox or analytics',async()=>{
 for(const op of ['tickets','insights','login','staffLogin']){
   assert.equal((await request({op})).code,400)
   assert.equal(sent,null)
 }
})
test('only an authorized conversation can be continued',async()=>{
 const {result}=await request({op:'new',data:{message:'My lecture buffers'}})
 assert.ok(result.permit)
 assert.equal(sent.headers['X-Agent-Key'],undefined)
 assert.equal(sent.headers['X-Demo-Key'],'demo-token')
 assert.equal((await request({op:'send',id,permit:result.permit})).code,200)
 assert.equal(sent.url,'https://support.example.test/support/conversations/'+id+'/messages')
 assert.equal((await request({op:'get',id:id.replace('1','2'),permit:result.permit})).code,403)
 assert.equal(sent,null)
})
test('agent actions only accept a signed permit for the exact ticket',async()=>{
 const {result}=await request({op:'new'})
 const permit=result.ticketPermit
 assert.ok(permit)
 for(const op of ['detail','claim','answer','close']){
   for(const bad of [undefined,result.permit,'invalid']){
     assert.equal((await request({op,id:ticket.ticket_id,permit:bad})).code,403)
     assert.equal(sent,null)
   }
   assert.equal((await request({op,id:'TS-12345678',permit})).code,403)
   assert.equal(sent,null)
 }
 assert.equal((await request({op:'answer',id:ticket.ticket_id,permit})).code,200)
 assert.equal(sent.headers['X-Agent-Key'],'agent-token')
 assert.equal(sent.url,'https://support.example.test/agents/tickets/TS-AABB1122/reply')
 assert.equal((await request({op:'answer',id:'../../',permit})).code,400)
 assert.equal(sent,null)
})
test('live demo switches roles without passwords and isolates browser history',async t=>{
 const source=readFileSync(new URL('../src/support.ts',import.meta.url),'utf8')
 const {code}=await transformWithEsbuild(source,'support.ts',{define:{'import.meta.env.VITE_SUPPORT_MODE':'"live"'}})
 const {call,keep,read,forgetLocal}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))
 let storage
 Object.defineProperty(globalThis,'localStorage',{configurable:true,value:{
   getItem:()=>storage,setItem:(_,value)=>{storage=value},removeItem:()=>{storage=undefined}
 }})
 t.after(()=>{globalThis.fetch=upstream;delete globalThis.localStorage})
 globalThis.fetch=async(url,options)=>{
   if(url!=='/api/portal')return upstream(url,options)
   assert.deepEqual(options.headers,{'Content-Type':'application/json'})
   const {code,result}=await request(JSON.parse(options.body))
   return Response.json(result,{status:code})
 }
 const start=keep(await call('new','',{message:'I need a human agent'}))
 assert.ok(start.permit&&start.ticketPermit)
 const tid=ticket.ticket_id
 assert.equal((await call('tickets')).tickets[0].ticket_id,tid)
 assert.equal((await call('insights')).active_tickets,1)
 // Older saved chats can recover their ticket access using the original chat permit.
 storage=JSON.stringify([{...start,ticketPermit:undefined}])
 assert.equal((await call('detail',tid)).conversation.id,id)
 await call('claim',tid)
 assert.equal(read()[0].escalation.assigned_agent,'agent_001')
 await call('answer',tid,{message:'Try again'})
 assert.equal(read()[0].messages.at(-1).content,'Try again')
 await call('close',tid,{resolution_note:'Done'})
 assert.equal((await call('insights')).active_tickets,0)
 assert.equal(read()[0].status,'resolved')
 assert.equal(read()[0].permit,start.permit)
 forgetLocal()
 assert.deepEqual((await call('tickets')).tickets,[])
 await assert.rejects(call('detail',tid),/not available/)
})
