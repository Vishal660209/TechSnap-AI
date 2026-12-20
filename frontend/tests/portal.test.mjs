import test from 'node:test'
import assert from 'node:assert/strict'
import portal from '../api/portal.js'
Object.assign(process.env, { TECHSNAP_API_URL:'https://support.example.test', DEMO_ACCESS_KEY:'demo-token', AGENT_API_KEY:'agent-token',STUDENT_PASSCODE:'guest',STAFF_PASSCODE:'staff' })
const id='1b90d4f6-6250-4dee-b291-13fe893f6c81'
let sent
globalThis.fetch=async (url,options)=>{
 sent={url,...options}
 return Response.json({id})
}
async function request(body, pass='guest'){
 sent=null
 let code,result
 const req={headers:{'content-type':'application/json','x-portal-pass':pass},method:'POST',body}
 await portal(req,{writeHead(status){code=status},end(data){result=JSON.parse(data)}})
 return {code,result}
}
test('student and staff use separate access codes',async()=>{
 assert.equal((await request({op:'tickets'})).code,401)
 assert.equal(sent,null)
 assert.equal((await request({op:'new'},'invalid')).code,401)
 assert.equal(sent,null)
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
test('agent actions are limited to ticket routes',async()=>{
 assert.equal((await request({op:'answer',id:'TS-AABB1122'},'staff')).code,200)
 assert.equal(sent.headers['X-Agent-Key'],'agent-token')
 assert.equal(sent.url,'https://support.example.test/agents/tickets/TS-AABB1122/reply')
 assert.equal((await request({op:'answer',id:'../../'},'staff')).code,400)
 assert.equal(sent,null)
})
