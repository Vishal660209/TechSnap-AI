export type Entry = {role:'user'|'assistant'|'agent'|'system',content:string,timestamp:string}
export type Source = {file:string, source_number:number, excerpt?:string}
export type Ticket = {ticket_id:string,conversation_id:string,reason:string,handoff_summary:string,status:string,created_at:string,assigned_agent?:string,issue_category?:string}
export type Chat = {id:string,permit?:string,ticketPermit?:string,user_id?:string,issue_category:string,status:string,messages:Entry[],tried_steps:string[],escalation?:Ticket|null,updated_at:string,summary:string,sources?:Source[],refs?:Record<number,Source[]>,answer_origin?:string,origins?:Record<number,string>,quick_replies?:string[]}
export type Metrics = {total_conversations:number,active_tickets:number,ai_resolution_rate:number,escalation_rate:number,category_distribution:Record<string,number>,knowledge_gap_count:number}
export const live = import.meta.env.VITE_SUPPORT_MODE === 'live'
const storeKey = 'techsnap:v1:' + (live?'live':'sample')
export const read = ():Chat[] => {
  try {return JSON.parse(localStorage.getItem(storeKey)||'[]')} catch {return []}
}
export function keep(chat:Chat) {
  const all = read(), existing = all.find(x=>x.id===chat.id)
  const refs = {...existing?.refs}
  if(chat.sources?.length && !chat.escalation) refs[chat.messages.length-1]=chat.sources
  const origins = {...existing?.origins}
  const last=chat.messages.length-1
  if(chat.answer_origin && chat.messages[last]?.role==='assistant') origins[last]=chat.answer_origin
  const previous = existing?.escalation?.ticket_id===chat.escalation?.ticket_id ? existing : undefined
  const escalation = chat.escalation && {...previous?.escalation,...chat.escalation,
    conversation_id:chat.id,issue_category:chat.issue_category,
    status:chat.status==='resolved'?'resolved':chat.escalation.status||previous?.escalation?.status||'open'}
  const merged = {...chat,escalation,permit:chat.permit||existing?.permit,
    ticketPermit:chat.ticketPermit||previous?.ticketPermit,refs,origins}
  localStorage.setItem(storeKey,JSON.stringify([merged,...all.filter(x=>x.id!==chat.id)]
    .sort((a,b)=>Date.parse(b.updated_at)-Date.parse(a.updated_at))))
  return merged
}
export function forgetLocal(){localStorage.removeItem(storeKey)}
export const label=(v:string)=>v.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase())
export const title=(c:Chat)=>c.messages.find(m=>m.role==='user')?.content||'Support request'
export const status=(c:Chat)=>c.status==='resolved'?'Resolved':c.escalation?(c.status==='needs_user'?'Agent replied':'Waiting for agent'):'In progress'
export const topics = [
  ['course_access','Course access','I can’t find a course I enrolled in.','Check that you’re signed in with the account you used to enrol.','Open your enrolled courses and check for the course title.'],
  ['certificate','Certificates','Where is my completion certificate?','Check your course progress for any incomplete lessons.','Check that the required assessments show as complete.'],
  ['payment','Payments & refunds','I need help with a payment or refund.','An agent can verify your transaction. Please don’t share any card numbers, PINs or OTPs.'],
  ['video_playback','Video playback','My lecture keeps buffering.','Try lowering the video quality in the player.','Try another browser.','Check whether other videos play on the same connection.','Temporarily disable browser extensions that affect playback.'],
  ['assignment','Assignments','I can’t upload my assignment.','Check the file format listed on the assignment page.','Compare your file size with the limit shown on that page.'],
  ['login','Account & login','I can’t sign in to my account.','Try the same sign-in method you used to register.','Check that you are using your registered email address.'],
  ['progress','Learning progress','My completed lessons show as incomplete.','Refresh the course page to reload your progress.','Check that you are using the same account as before.'],
  ['quiz','Quizzes','My quiz submission failed.','Check the assessment instructions before retrying. Save a copy of the error message.'],
  ['internship','Internships','Where can I check my internship application?','Check the application dashboard for the submission status.','Look for a confirmation in your registered email.'],
  ['refund','Refund status','Can a person review my refund request?','A support agent can check your request.']
]
const patterns = [/course|enrol/i,/certificate|certification/i,/payment|charged|deducted|paid/i,/lecture|buffer|playback|video|freez/i,/assignment|upload/i,/sign.in|log.?in|account/i,/progress|incomplete|completed lesson/i,/quiz|assessment/i,/internship/i,/refund/i]
export const attempts = [
  ['Cleared browser cache', /clear(?:ed|ing).*cache/i],
  ['Switched browsers', /(?:tried|switched|another|different|changed).*browser|tried (chrome|safari|firefox)/i],
  ['Lowered video quality', /(?:lower|chang|reduc|turn.*down).*quality/i],
  ['Checked internet connection', /check.*(connection|internet|network)/i],
  ['Disabled browser extensions', /disabl.*extension/i],
  ['Signed out and back in', /signed out|logged out/i],
  ['Refreshed the page', /refreshed|reloaded/i],
  ['Checked lesson progress', /checked.*progress/i],
  ['Checked assessment status', /checked.*assessment/i]
] as const
const clock = ()=>new Date().toISOString()
const ids = ()=>crypto.randomUUID()
const closingReply = "Thank you for letting me know! I’m glad it’s working now. I’ve marked this issue as resolved."
const ackReply = "Take your time. Let me know how it goes."
// Only used by the offline sample. Live sessions use the server's saved status.
const outcome = 'Did that fix the issue?'
const resolvedText = /^(?:(?:no+|nope)[, !.]+(?:bro[, !.]+)?(?=(?:it|its|that|this|the|my|issue|problem)\b))?(?:(?:yes+|yeah|thanks?|thank you|great|ok+(?:ay+|y+)?|done|bro)[, !.]+){0,3}(?:(?:it|that|this|it's|its|(?:(?:the|my) )?(?:issue|problem)) )?(?:(?:(?:is|has been) )?(?:solved|resolved|fixed)|worked|works now|it works|(?:(?:is|started) )?working now|i can see (?:it|the course) now|i found it)(?:[, !.]+now)?(?:[, !.]+(?:thanks|thank you|thx))?[!. ]*(?:✅|👍)?$/iu
const ack = /(?:o+k+(?:a+y+|y+)?|oak+y+|alright|got it|thanks+|thank you|thx|sure|i'll try (?:it|that))/.source
const ackText = new RegExp('^(?:'+ack+'(?:[, !.]+'+ack+')?[!,. ]*(?:✅|👍)?|👍)$','iu')
const completedText = new RegExp('^(?:'+ack+'[, !.]+(?:and )?)?'+
  /(?:(?:i(?: have|'ve)? )?(?:already )?(?:done+|did|tried|checked|finished|completed)(?: (?:it|that|this|the step))?|all done)(?:[, !.]+(?:thanks|thank you))?[!,. ]*(?:✅|👍)?$/.source,'iu')
const yesText = /^(?:yes+|yeah+|yep+|yup+|it did)(?:[, !.]+(?:thanks|thank you))?[!,. ]*$/i
function workspace(op:'tickets'|'insights'){
  const chats=read(), tickets=chats.flatMap(c=>c.escalation?[c.escalation]:[])
  if(op==='tickets') return {tickets}
  if(op==='insights'){
    const category_distribution:Record<string,number>={}
    for(const c of chats) category_distribution[c.issue_category]=(category_distribution[c.issue_category]||0)+1
    const rate=(n:number)=>Math.round(n*100/(chats.length||1))
    return {category_distribution,total_conversations:chats.length,active_tickets:tickets.filter(t=>t.status!=='resolved').length,
      ai_resolution_rate:rate(chats.filter(c=>!c.escalation&&c.status==='resolved').length),escalation_rate:rate(tickets.length),
      knowledge_gap_count:tickets.filter(t=>/No matching guide|knowledge base did not provide/i.test(t.reason)).length}
  }
}
function sample(op:string,id:string,data:any){
  const chats=read()
  const c:Chat|undefined = op==='new'?{id:ids(),messages:[],status:'in_progress',tried_steps:[],updated_at:clock(),issue_category:'general',summary:''}:
    chats.find(x=>x.id===id||x.escalation?.ticket_id===id)
  if(!c) throw Error('This chat is no longer available.')
  const t=c.escalation
  if(op==='get')return c
  if(op==='detail') return {ticket:t,conversation:c}
  if(c.status==='resolved')throw Error('This conversation has been resolved.')
  const add=(role:Entry['role'],content:string)=>c.messages.push({role,content,timestamp:clock()})
  c.updated_at=clock()
  c.sources=[]
  delete c.answer_origin
  const reply=String(data.message||'').trim().replaceAll('’',"'").replace(/\s+/g,' ')
  const prev=c.messages.filter(m=>m.role==='assistant'&&m.content!==ackReply).at(-1)
  const solved=op==='send'&&(resolvedText.test(reply)||(!t&&prev?.content===outcome&&yesText.test(reply)))
  if(op==='close'||op==='resolve'||solved){
    if(solved)add('user',data.message)
    c.status='resolved'
    c.quick_replies=[]
    if(t)t.status='resolved'
    if(op==='close')add('system',data.resolution_note||'Marked as resolved.')
    else{
      c.answer_origin='resolution'
      add(t?'system':'assistant',closingReply)
    }
    c.summary+=' · Resolved'
  }else if(op==='send'&&!t&&(ackText.test(reply)||completedText.test(reply))){
    add('user',data.message)
    const done=completedText.test(reply)
    add('assistant',done?outcome:ackReply)
    if(done)c.quick_replies=['Yes, solved','Still stuck']
    c.answer_origin='acknowledgement'
    c.status='needs_user'
  }else if(op==='claim'&&t){
    t.status='in_progress'; t.assigned_agent='agent_001'
  }else if(op==='answer'&&t){
    add('agent',data.message); c.status='needs_user'
  }else{
    const text:string=data.message||''
    const wasCourse=c.issue_category==='course_access'
    if(text)add('user',text)
    const detected=attempts.filter(([,r])=>r.test(text)&&!/haven't|have not|never/i.test(text)).map(a=>a[0])
    const steps=[...c.tried_steps,...(data.tried_steps||[]),...detected]
    if(prev?.role==='assistant'&&/didn.t work|tried that|still (not|doesn|fail)|already did/i.test(text))
      steps.push(prev.content.split('\n').at(-1)!)
    c.tried_steps=[...new Set<string>(steps)]
    const match=[9,2,1,8,4,7,3,6,5,0].find(i=>patterns[i].test(text))
    if(match!==undefined&&!t)c.issue_category=topics[match][0]
    const topic=topics.find(x=>x[0]===c.issue_category)
    const skip:Record<string,string[]>={video_playback:['Lowered video quality','Switched browsers','Checked internet connection','Disabled browser extensions'],certificate:['Checked lesson progress','Checked assessment status'],progress:['Refreshed the page']}
    let next=topic?.slice(3).find((s,i)=>!c.tried_steps.includes(s)&&!c.tried_steps.includes(skip[c.issue_category]?.[i])&&!c.messages.some(m=>m.role==='assistant'&&m.content.includes(s)))
    c.summary=title(c)+' · Already tried: '+(c.tried_steps.join(', ')||'None recorded')
    c.quick_replies=[]
    let reason=op==='escalate'||/human|agent|representative/i.test(text)?'Student requested human support':
      /card number|fraud|hacked|password|charged twice/i.test(text)?'Sensitive account issue':
      !topic?'No matching guide':''
    if(!reason&&!t&&(c.issue_category==='course_access'||wasCourse&&/same account|different account|payment succeeded|no confirmation|yes\b|^no\b/i.test(text))){
      c.issue_category='course_access'
      const account='Are you signed in with the same account you used to enroll?'
      const payment='Did you receive a successful payment confirmation for this course?'
      const list='Open your enrolled courses. Is the course still missing there?'
      const asked=(q:string)=>c.messages.some(m=>m.role==='assistant'&&m.content.includes(q))
      const paid=/payment (?:was )?(?:successful|succeeded|confirmed)|paid successfully|free course|no confirmation/i.test(text)
      if(/different account|not sure|^no\b/i.test(text)&&prev?.content.includes(account)){
        next='Sign in with the account you used to enroll, then open your enrolled courses. Does the course appear there?'
        c.quick_replies=["It's still missing"]
      }else if((paid&&(/same account/i.test(text)||asked(account)))||asked(payment)){
        reason='Enrollment verification needed'
      }else if(!wasCourse&&!c.tried_steps.length&&!paid&&!/enrolled (courses|classes)/i.test(text)){
        next=list;c.quick_replies=['Yes, still missing']
      }else if(!asked(account)&&!/same account/i.test(text)){
        next=account;c.quick_replies=['Yes, same account','Different account',"I'm not sure"]
      }else{
        next=payment;c.quick_replies=['Payment succeeded','No confirmation','Free course']
      }
    }else if(!reason){
      if(['payment','refund'].includes(c.issue_category))reason='Account verification needed'
      else if(!next)reason='Guide exhausted'
    }
    if(t){c.status='escalated';t.handoff_summary=c.summary}
    else if(reason){
      c.status='escalated'
      c.escalation={ticket_id:'TS-'+ids().slice(0,8).toUpperCase(),status:'open',issue_category:c.issue_category,conversation_id:c.id,created_at:clock(),handoff_summary:c.summary,reason}
      add('assistant',(c.tried_steps.length?'I’m sorry this is still happening. I’ve included your earlier steps in the handoff. ':!topic?'I couldn’t verify an answer in the available guides. ':'')+'I’ve opened a ticket. An agent can reply here.')
    }else{
      add('assistant',(c.tried_steps.length?'Thanks for trying that. Here’s another step.\n':'')+next)
      c.sources=[{file:'demo_'+c.issue_category+'.txt',source_number:1}]
    }
  }
  keep(c)
  return t&&['claim','answer','close'].includes(op)?{ticket:t,conversation:c}:c
}
async function request(op:string,id:string,data:Record<string,unknown>,permit?:string){
  const response=await fetch('/api/portal',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({op,id,data,permit})})
  const value=await response.json().catch(()=>null)
  if(!response.ok||!value)throw Error(value?.error||'Support is temporarily unavailable. Please try again.')
  return value
}
export async function call(op:string,id='',data:Record<string,unknown>={}):Promise<any>{
  if(op==='tickets'||op==='insights')return workspace(op)
  if(!live)return sample(op,id,data)
  if(!['detail','claim','answer','close'].includes(op))
    return request(op,id,data,read().find(c=>c.id===id)?.permit)

  let chat=read().find(c=>c.escalation?.ticket_id===id)
  if(!chat)throw Error('This ticket is not available in this browser.')
  // Upgrade saved chats from before the passwordless demo on first use.
  if(!chat.ticketPermit)chat=keep(await request('get',chat.id,{},chat.permit))
  if(!chat.ticketPermit||chat.escalation?.ticket_id!==id)throw Error('Reopen your student conversation to refresh this ticket.')
  const result=await request(op,id,data,chat.ticketPermit)
  const current=result.conversation||chat
  const updated=keep({...current,escalation:{...current.escalation,...result.ticket}})
  if(result.conversation)result.conversation=updated
  return result
}
