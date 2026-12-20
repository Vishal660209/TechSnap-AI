import {useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowLeft,ArrowUpRight, ChartNoAxesCombined, CheckCheck, ChevronRight, CircleHelp, ExternalLink, Headset, Inbox, LoaderCircle, LockKeyhole, LogOut, MessagesSquare, Plus, RefreshCw, TicketCheck, Trash2, X} from 'lucide-react'
import {read,keep,forgetLocal,call,live,label,title,type Chat,type Metrics,type Ticket} from './support'
import {Home,Modal,Composer,Transcript,Badge,Context,date} from './widgets'
import '@fontsource-variable/mona-sans'
import './style.css'
import './workspace.css'

type Page='home'|'chats'|'tickets'|'thread'|'desk'|'case'|'stats'
const studentTabs=[['home','Help center',CircleHelp],['chats','My chats',MessagesSquare],['tickets','My tickets',TicketCheck]] as const
const agentTabs=[['desk','Inbox',Inbox],['stats','Insights',ChartNoAxesCombined]] as const
function App(){
 const [page,setPage]=useState<Page>('home')
 const [c,chat]=useState<Chat>(),[ticket,setTicket]=useState<Ticket>()
 const [queue,setQueue]=useState<Ticket[]>([]),[metrics,stats]=useState<Metrics>()
 const [busy,wait]=useState(false),[error,warn]=useState(''),[modal,open]=useState(''),[note,write]=useState('')
 const [student,setStudent]=useState(''),[agent,setAgent]=useState('')
 const staff=['desk','case','stats'].includes(page), pass=staff?agent:student
 const locked=live&&!pass
 const list=read().filter(a=>page!=='tickets'||a.escalation)
 const thread=page==='case'||page==='thread'
 async function run(task:()=>Promise<void>){
   if(busy)return false
   wait(true);warn('')
   try{await task();return true}
   catch(e){warn(e instanceof Error?e.message:'Please try again.');return false}
   finally{wait(false)}
 }
 function go(p:Page){
   warn('');open('');write('');setPage(p);window.scrollTo(0,0)
   if(p==='home'||p==='desk'){chat(undefined);setTicket(undefined)}
   if(live&&['desk','stats'].includes(p)&&!agent)return
   if(p==='desk'||p==='stats')void run(()=>load(p,agent))
 }
 async function load(p:Page,key:string){
   if(p==='desk')setQueue((await call('tickets','',{},key)).tickets)
   if(p==='stats')stats(await call('insights','',{},key))
 }
 function show(value:Chat){chat(keep(value));if(page!=='thread')go('thread')}
 function detail(id:string){return run(async()=>{
   const result=await call('detail',id,{},agent)
   setTicket(result.ticket);chat(result.conversation);if(page!=='case')go('case')
 })}
 function get(id:string){return run(async()=>show(await call('get',id,{},student)))}
 function studentAction(op:string,data:Record<string,unknown>){return run(async()=>{
   const value=await call(op,op==='new'?'':c!.id,data,student)
   show(value);open('')
 })}
 function staffAction(op:string,data:Record<string,unknown>={}){return run(async()=>{
   const value=await call(op,ticket!.ticket_id,data,agent)
   if(value.ticket)setTicket(value.ticket)
   if(value.conversation)chat(value.conversation)
   open('');write('')
 })}
 useEffect(()=>{
   if(!thread||!c?.escalation||c.status==='resolved'||busy||locked)return
   const id=c.id, tid=c.escalation.ticket_id
   let active=true,fetching=false
   const timer=setInterval(async()=>{
     if(document.hidden||fetching)return
     fetching=true
     try{
       const data=await call(staff?'detail':'get',staff?tid:id,{},pass)
       if(active){
         if(staff){chat(data.conversation);setTicket(data.ticket)}
         else chat(keep(data))
       }
     }catch{if(active)warn('Couldn’t sync messages. Use Refresh to try again.')}
     finally{fetching=false}
   },12000)
   return ()=>{active=false;clearInterval(timer)}
 },[page,busy,pass,c?.id,c?.status,c?.escalation?.ticket_id])
 const feedback=error&&<div role="alert" className="error">{error}<button aria-label="Dismiss" onClick={()=>warn('')}><X/></button></div>
 return <>
 <header className={page==='home'&&!locked?'over':''}>
  <nav>
   <button disabled={busy} className="brand" onClick={()=>go('home')}><img src="/mark.svg" alt=""/><span>Techsnap<small>Snap the tech</small></span></button>
   <div className="tabs">{(staff?agentTabs:studentTabs).map(([key,name,Icon])=>
    <button key={key} disabled={busy} className={page===key||page==='case'&&key==='desk'||page==='thread'&&key==='chats'?'active':''} onClick={()=>go(key)}><Icon size={17}/>{name}</button>)}</div>
   <div className="right">
    <a className="visit" target="_blank" rel="noreferrer" href="https://techsnap.in/">Techsnap <ArrowUpRight size={16}/></a>
    <button className="dark" disabled={busy} onClick={()=>{if(staff)setAgent('');go(staff?'home':'desk')}}>{staff?<ArrowLeft/>:<Headset/>}{staff?'Student view':'Agent desk'}</button>
   </div>
  </nav>
 </header>
 <main>
 {locked?<div className="wrap gate">
   <form className="panel" onSubmit={e=>{e.preventDefault();const key=String(new FormData(e.currentTarget).get('key'))
     void run(async()=>{await call(staff?'staffLogin':'login','',{},key);await load(page,key);if(staff)setAgent(key);else setStudent(key)})}}>
     <LockKeyhole/><h2>{staff?'Agent desk':'Student support'}</h2><p>Enter your {staff?'staff':'student'} portal passcode.</p>
     <input key={String(staff)} name="key" aria-label="Portal passcode" type="password" required autoComplete="current-password"/>
     <button disabled={busy} className="primary wide">Continue <ChevronRight/></button>
   </form></div>:
 page==='home'?<Home busy={busy} post={(message,tried_steps)=>studentAction('new',{user_id:'web_'+crypto.randomUUID(),message,tried_steps})}/>:
 <div className="wrap content">
 {thread&&c?<><div className="row heading">
  <button className="link" disabled={busy} onClick={()=>go(staff?'desk':c.escalation?'tickets':'chats')}><ArrowLeft/>{staff?'Inbox':c.escalation?'My tickets':'My chats'}</button>
  <button className="link" disabled={busy} onClick={()=>staff?detail(ticket!.ticket_id):get(c.id)}><RefreshCw className={busy?'spin':''}/>Refresh</button></div>
  <div className="thread">
   <section className="panel chat">
    <div className="row chatTitle"><h2>{label(c.issue_category)}</h2><Badge c={c}/></div>
    <Transcript c={c} staff={staff}/>
    {!staff&&c.escalation&&c.status!=='resolved'&&<div className="handoffBar">
      <Headset size={18}/><span>Snappie is paused while a person handles this ticket.</span>
      <button disabled={busy} onClick={()=>go('home')}>New AI chat <ArrowUpRight size={15}/></button>
    </div>}
    {c.status==='resolved'?<p className="notice">This conversation is resolved.</p>:staff&&!ticket?.assigned_agent?
      <button className="primary wide" disabled={busy} onClick={()=>staffAction('claim')}>Assign to me</button>:
      <Composer key={c.id} agent={staff} human={!!c.escalation} previous={c.tried_steps} busy={busy}
        replies={c.quick_replies} resolve={()=>open('resolve')}
        post={(message,tried_steps)=>staff?staffAction('answer',{message}):studentAction('send',{message,tried_steps})}/>}
   </section>
   <aside className="panel">
    <h2>{staff?'Agent handoff':'Chat details'}</h2>
    <Context c={c} staff={staff}/>
    {staff&&ticket&&<><h3>Reason</h3><p>{ticket.reason}</p></>}
    {c.summary&&<details><summary>Conversation summary</summary><p>{c.summary}</p></details>}
    {c.status!=='resolved'&&(!staff||ticket?.assigned_agent)&&<button disabled={busy} className="soft wide" onClick={()=>open('resolve')}><CheckCheck/>Mark resolved</button>}
    {!staff&&!c.escalation&&c.status!=='resolved'&&<button disabled={busy} className="soft wide" onClick={()=>open('handoff')}><Headset/>Talk to an agent</button>}
    {!staff&&<button className="dark wide" disabled={busy} onClick={()=>go('home')}><Plus/>New chat</button>}
   </aside>
  </div></>:<>
  <div className="row heading"><h2>{page==='desk'?'Agent inbox':page==='stats'?'Support insights':page==='tickets'?'My tickets':'My chats'}</h2>
  {staff?<button className="soft" disabled={busy} onClick={()=>go(page)}><RefreshCw className={busy?'spin':''}/>Refresh</button>:<button className="primary" onClick={()=>go('home')} disabled={busy}><Plus/>New chat</button>}</div>
  {page==='stats'?metrics&&<Analytics m={metrics}/>:<>
   <div className="panel history">
   {!staff&&list.map(x=><button key={x.id} disabled={busy} onClick={()=>get(x.id)}>
   <span><b>{title(x)}</b><small>{x.escalation?.ticket_id||label(x.issue_category)} · {date(x.updated_at)}</small></span><Badge c={x}/><ChevronRight/></button>)}
   {staff&&queue.map(x=><button key={x.ticket_id} disabled={busy} onClick={()=>detail(x.ticket_id)}>
   <span><b>{x.ticket_id} · {label(x.issue_category||'general')}</b><small>{x.reason} · {date(x.created_at)}</small></span><span className={'badge '+x.status}>{label(x.status)}</span><ChevronRight/></button>)}
   {!(staff?queue:list).length&&<div className="empty">{busy?<LoaderCircle className="spin"/>:<><Inbox size={36}/><h3>{page==='chats'?'No chats on this device yet':'No support tickets yet'}</h3><p>{staff?'Requests for a human agent will appear here.':page==='tickets'?'Chats sent to a support agent will appear here.':'Start a conversation to save it here.'}</p></>}</div>}
   </div>
   {!staff&&read().length>0&&<button className="link clear" onClick={()=>open('clear')} disabled={busy}><Trash2/>Clear device history</button>}
  </>}
 </>}
 </div>}
 </main>
 <footer className="wrap"><span>{live?'TechSnap Support':'Local demo · Sample guides and simulated tickets'}</span>{live&&!locked?<button disabled={busy} onClick={()=>{setAgent('');setStudent('');go('home')}}><LogOut/>Lock portal</button>:<a target="_blank" rel="noreferrer" href="https://techsnap.in/support">Techsnap support <ExternalLink/></a>}</footer>
 {modal?<Modal close={()=>{if(!busy){open('');warn('')}}} title={modal==='resolve'?'Mark as resolved?':modal==='clear'?'Clear device history?':'Request human support?'}>
 <p>{modal==='clear'?'This removes every saved chat and ticket from this browser. You’ll lose access to them here.':modal==='resolve'?'This will close the conversation and prevent further replies.':'The support team will receive this chat and the steps you already tried.'}</p>
 {modal==='resolve'&&staff&&<textarea placeholder="Resolution note" aria-label="Resolution note" value={note} maxLength={1000} onChange={e=>write(e.target.value)}/>}
 {feedback}
 <button disabled={busy||modal==='resolve'&&staff&&!note.trim()} className="primary wide" onClick={()=>{
   if(modal==='clear'){forgetLocal();go('home')}
   else if(modal==='handoff')void studentAction('escalate',{reason:'Student requested human support'})
   else if(staff)void staffAction('close',{resolution_note:note.trim()})
   else void studentAction('resolve',{resolution_note:'Student confirmed resolution.'})
 }}>{modal==='clear'?'Clear history':modal==='handoff'?'Create ticket':'Mark resolved'}</button></Modal>:feedback}
 </>
}
function Analytics({m}:{m:Metrics}){
 return <><div className="metrics">{Object.entries({'Conversations':m.total_conversations,'Active tickets':m.active_tickets,'AI resolution':m.ai_resolution_rate+'%','Escalations':m.escalation_rate+'%','Knowledge gaps':m.knowledge_gap_count}).map(([k,v])=><div key={k} className="panel">{k}<strong>{v}</strong></div>)}</div>
 <div className="panel chart"><h3>Recurring issues</h3>{!m.total_conversations&&<p>Start a chat to see issue trends.</p>}
 {Object.entries(m.category_distribution).sort((a,b)=>b[1]-a[1]).map(([k,v])=><div key={k}>{label(k)}<progress aria-label={k} value={v} max={m.total_conversations}/><b>{v}</b></div>)}</div></>
}
createRoot(document.getElementById('root')!).render(<App/>)
