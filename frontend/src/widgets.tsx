import {useEffect,useRef,useState, type ReactNode} from 'react'
import {ArrowUp, ArrowUpRight, ArrowRight, BadgeCheck, BookOpen, Check, ChevronDown, CirclePlay, ClipboardList, CreditCard, FileUp, GraduationCap, Headphones, ListChecks, LockKeyhole, MessagesSquare, RotateCcw, Sparkles, TrendingUp, Wallet, X, BriefcaseBusiness, Plus, LoaderCircle} from 'lucide-react'
import {topics, attempts, label, status, live, type Chat} from './support'
const icons=[BookOpen,GraduationCap,CreditCard,CirclePlay,FileUp,LockKeyhole,TrendingUp,ClipboardList,BriefcaseBusiness,Wallet]
const descriptions=['Enrolment and missing courses','Completion and downloads','Charges and transactions','Buffering and loading issues','File uploads and submissions','Sign-in and account recovery','Lessons marked incomplete','Attempts and grading issues','Application updates','Request a refund review']
export const date=(x:string)=>new Date(x).toLocaleString([], {month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})
export function Badge({c}:{c:Chat}){
  return <span className={'badge '+c.status}><i/>{status(c)}</span>
}
export function Modal({title,close,children}:{title:string,close:()=>void,children:ReactNode}){
  const d=useRef<HTMLDialogElement>(null)
  useEffect(()=>{const ref=d.current!;ref.showModal();return ()=>ref.close()},[])
  return <dialog ref={d} aria-label={title} onCancel={close} onClick={e=>{if(e.target===d.current)close()}}>
    <div className="pad"><div className="row"><h2>{title}</h2><button aria-label="Close" className="icon" onClick={close}><X/></button></div>{children}</div>
  </dialog>
}
type Props={post:(text:string,steps:string[])=>Promise<boolean>,busy:boolean,agent?:boolean,human?:boolean,previous?:string[],home?:boolean,initial?:string,replies?:string[],resolve?:()=>void}
export function Composer({post,busy,agent,human,previous=[],home,initial='',replies=[],resolve}:Props){
  const [text,set]=useState(initial), [steps,update]=useState<string[]>([]),[editing,edit]=useState(false),[custom,change]=useState('')
  const ref=useRef<HTMLTextAreaElement>(null)
  useEffect(()=>{if(initial){set(initial);ref.current?.focus()}},[initial])
  function choose(s:string){if(!s.trim())return;update(a=>a.includes(s)?a.filter(x=>x!==s):[...a,s].slice(0,25))}
  const [sending,sendingNow]=useState(false)
  async function submit(value=text){
    if(!value.trim()||busy||sending)return
    sendingNow(true)
    try{if(await post(value.trim(),steps)){set('');update([])}}
    finally{sendingNow(false)}
  }
  return <>
  {!home&&!agent&&!human&&!text.trim()&&!busy&&<div className="followups" aria-label="Quick replies">
    {replies.length?replies.map(x=><button key={x} onClick={()=>void submit(x)}>{x}</button>):<>
      <span>Did this help?</span>
      <button onClick={resolve}><Check size={14}/>Yes, resolved</button>
      <button onClick={()=>void submit("I tried that. I'm still stuck.")}>Still stuck</button>
    </>}
  </div>}
  <div className={'composer '+(home?'large':'')}>
    {sending&&!agent&&!human&&<div className="thinking" role="status"><i/><i/><i/>Checking your support request…</div>}
    <textarea ref={ref} aria-label="Message" value={text} disabled={busy} onChange={e=>set(e.target.value)} maxLength={agent?3000:2000}
      placeholder={agent?'Reply to the student…':human?'Add a message for your agent…':home?'Describe your issue here…':'Write a follow-up…'}
      onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();void submit()}}}/>
    <div className="row">{agent||human?<span className="muted"><Headphones/> Human support</span>:
    <button className="steps" disabled={busy} onClick={()=>edit(true)}><ListChecks/>{steps.length?steps.length+' steps added':'Already tried something?'}<Plus size={15}/></button>}
    <button className="primary" onClick={()=>text.trim()?void submit():ref.current?.focus()} disabled={busy} aria-label={home?'Ask Snappie':'Send message'}>
      {busy?<LoaderCircle className="spin"/>:<>{home?'Ask Snappie':'Send'} <ArrowUp size={19} strokeWidth={2.5}/></>}</button></div>
  </div>
  {editing&&<Modal title="What have you tried?" close={()=>edit(false)}>
    <p>Select any steps you've already taken. They'll go with your next message.</p>
    <div className="choices">{[...new Set([...previous,...attempts.map(a=>a[0]),...steps])].map(s=>
      <button key={s} disabled={previous.includes(s)} aria-pressed={previous.includes(s)||steps.includes(s)} onClick={()=>choose(s)}>{steps.includes(s)||previous.includes(s)?<Check/>:<Plus/>}{s}</button>)}</div>
    <form className="custom" onSubmit={e=>{e.preventDefault();if(!steps.includes(custom.trim()))choose(custom);change('')}}>
      <input maxLength={150} aria-label="Custom step" value={custom} onChange={e=>change(e.target.value)} placeholder="Add another step"/><button className="soft">Add</button></form>
    <button className="primary wide" onClick={()=>edit(false)}>Done <Check/></button>
  </Modal>}</>
}
export function Home({post,busy}:Pick<Props,'post'|'busy'>){
  const [more,toggle]=useState(false),[draft,pick]=useState({key:0,text:''})
  const [topic,select]=useState<number|null>(null)
  function insert(s:string){select(null);pick({key:draft.key+1,text:s});window.scrollTo({top:0,behavior:'smooth'})}
  return <>
    <section className="hero">
      <div className="aurora"/><div className="stars"/><div className="orbit"/><div className="orbit two"/>
      <div className="intro">
        <div className="eyebrow"><Sparkles size={15} fill="currentColor"/> Snappie AI</div>
        <h1>How can we <em>help?</em></h1>
        <p>Tell us what’s going on. We’ll pick up where you left off.</p>
        <div className="stage">
          <div className="bubble" aria-hidden="true"><span>•••</span></div>
          <img className="mascot" src="/snappie.svg" alt=""/>
          <span className="spark" aria-hidden="true">✦</span><span className="spark left" aria-hidden="true">✦</span>
          <Composer home post={post} busy={busy} initial={draft.text}/>
        </div>
      </div>
    </section>
    <section className="topics wrap">
      <div className="row"><h2>Popular topics</h2><button className="link" onClick={()=>toggle(!more)}>{more?'Show less':'View all topics'} <ChevronDown size={17} className={more?'flip':''}/></button></div>
      <div className="tiles">{topics.slice(0,more?10:6).map(([key,name],i)=>{
        const Icon=icons[i];return <button key={key} disabled={busy} onClick={()=>select(i)} className={'tile t'+i}>
         <span className="tileIcon"><Icon size={25}/></span><span><b>{name}</b><small>{descriptions[i]}</small></span><ArrowUpRight className="arr" size={19}/>
        </button>
      })}</div>
      <div className="moreHelp"><div><Headphones/><b>Need a person?</b></div>
      <button className="link" disabled={busy} onClick={()=>insert('I’d like to talk to a human agent. ')}>Talk to support <ArrowRight size={17}/></button></div>
    </section>
    {topic!==null&&<Modal title={topics[topic][1]} close={()=>select(null)}>
      <p className="muted"><BookOpen/> Sample support guide</p>
      <ol className="guide">{topics[topic].slice(3).map(s=><li key={s}>{s}</li>)}</ol>
      <button className="primary wide" onClick={()=>insert(topics[topic][2])}>Ask about this <ArrowRight/></button>
    </Modal>}
  </>
}
export function Transcript({c,staff=false}:{c:Chat,staff?:boolean}){
  const ref=useRef<HTMLDivElement>(null)
  const [selected,setSource]=useState<{file:string,excerpt?:string}|null>(null)
  const source=selected?.file||''
  useEffect(()=>{const box=ref.current!;box.scrollTop=box.scrollHeight},[c.id,c.messages.length])
  const topic=topics.find(t=>source==='demo_'+t[0]+'.txt')
  return <div role="log" aria-label="Conversation" className="transcript" ref={ref}>
    {c.messages.map((m,i)=>{
      const mine=m.role===(staff?'agent':'user')
      const origin=c.origins?.[i]
      const name=origin==='gemini'?'Snappie · Gemini':origin==='guide'?'Snappie · Support guide':origin==='resolution'?'Resolved':origin==='handoff'?'Human handoff':live?'Snappie AI':'Snappie · Demo'
      const sources=c.refs?.[i]||[]
      const cited=sources.filter(s=>!live||new RegExp('\\[Source\\s+'+s.source_number+'\\]','i').test(m.content))
      const copy=m.role!=='assistant'?m.content:m.content.replace(/[ \t]*\[Source\s+(\d+)\]/gi,
        (raw,n)=>cited.some(s=>s.source_number===Number(n))?'':raw)
      return <div key={i} className={'msg '+(mine?'mine ':'')+m.role}>
        <div className="by">{m.role==='assistant'?<><img src="/snappie.svg" alt=""/>{name}</>:m.role==='agent'?<><BadgeCheck/>Support agent</>:m.role==='system'?'Update':staff?'Student':'You'} <time>{date(m.timestamp)}</time></div>
        <div className="copy">{copy.split(/(\*\*[^*]+\*\*)/g).map((v,k)=>v.startsWith('**')?<strong key={k}>{v.slice(2,-2)}</strong>:v)}</div>
        {cited.map(s=><button key={s.source_number} className="source" onClick={()=>setSource(s)}><BookOpen/>{label(s.file.replace(/^demo_|\.txt$/g,''))} guide <ArrowUpRight size={14}/></button>)}
      </div>
    })}
    {!staff&&c.escalation&&c.status!=='resolved'&&c.messages.at(-1)?.role==='user'&&
      <div role="status" className="sentToAgent" key={c.messages.length}><Check size={15}/>Message added to {c.escalation.ticket_id}. Your agent can reply here.</div>}
    {selected&&<Modal title={topic?.[1]||'Source'} close={()=>setSource(null)}><p>{source}</p>
      {selected.excerpt?<p>{selected.excerpt}</p>:live?<p>This reference was returned by the support service.</p>:topic?.slice(3).map(s=><p key={s}>{s}</p>)}</Modal>}
  </div>
}
export function Context({c,staff=false}:{c:Chat,staff?:boolean}){
  return <div className="context">
    <h3><MessagesSquare/> Issue</h3><p>{label(c.issue_category)}</p>
    <h3><RotateCcw/> Already tried</h3>
    {c.tried_steps.length?c.tried_steps.map(x=><div className="checked" key={x}><Check/>{x}</div>):<p>No steps recorded yet.</p>}
    {c.escalation&&<><h3><Headphones/> Ticket {c.escalation.ticket_id}</h3><p>{c.status==='resolved'?'Closed':staff?(c.status==='needs_user'?'Waiting for the student to reply.':'Review the steps above before suggesting a fix.'):c.status==='needs_user'?'An agent has replied. You can respond in this chat.':'Your messages and attempted steps are available to the support team.'}</p></>}
  </div>
}
