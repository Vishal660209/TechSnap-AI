import { createHmac, timingSafeEqual } from 'node:crypto'

// The browser never receives either FastAPI key. All upstream paths are allowlisted.
function same(a, b) {
  if (!a || !b || typeof a !== 'string') return false
  const x = Buffer.from(a), y = Buffer.from(b)
  return x.length === y.length && timingSafeEqual(x, y)
}

export default async function portal(req, res) {
  const send = (code, body) => {
    res.writeHead(code, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
    res.end(JSON.stringify(body))
  }
  const env = process.env
  const base = env.TECHSNAP_API_URL?.replace(/\/$/, '')
  if (!base || !env.DEMO_ACCESS_KEY || !env.STUDENT_PASSCODE)
    return send(503, {error:'Set the portal server variables before using live mode.'})
  if (!/^https:\/\/[a-z0-9.-]+(:\d+)?$/i.test(base) && !/^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(base))
    return send(503, {error:'Check the configured backend origin.'})
  if(req.method !== 'POST' || !req.headers['content-type']?.startsWith('application/json'))
    return send(405,{error:'JSON POST required'})
  try {
    let body = req.body
    if (body == null) {
      let raw = ''
      for await (const chunk of req) {
        raw += chunk
        if (raw.length > 16000) return send(413, {error:'Message too long'})
      }
      body = JSON.parse(raw)
    }
    if (typeof body === 'string') body = JSON.parse(body)
    const {op, id, data, permit} = body
    const staff = ['tickets','detail','claim','answer','close','insights','staffLogin'].includes(op)
    const pass = staff ? env.STAFF_PASSCODE : env.STUDENT_PASSCODE
    if (!same(req.headers['x-portal-pass'], pass)) return send(401,{error:'Check the portal passcode.'})
    if (staff && (!env.AGENT_API_KEY || pass === env.STUDENT_PASSCODE)) return send(503,{error:'Configure separate staff credentials.'})
    if (op === 'login' || op === 'staffLogin') return send(200,{ok:true})
    const sign = value => createHmac('sha256',env.DEMO_ACCESS_KEY).update('portal:v1:'+value).digest('hex')
    const conversations = '/support/conversations'
    const tickets = '/agents/tickets'
    let path, method = 'GET'
    if (op === 'new') {path=conversations; method='POST'}
    else if (op === 'insights') path='/support/insights'
    else if (op === 'tickets') path=tickets
    else if (staff && /^TS-[0-9A-Z]{8}$/.test(id)) {
      path = tickets+'/'+id+({detail:'',claim:'/assign',answer:'/reply',close:'/resolve'})[op]
      if(op !== 'detail') method='POST'
    } else if (['get','send','resolve','escalate'].includes(op) && /^[0-9a-f-]{36}$/.test(id)) {
      if(!same(permit,sign(id))) return send(403,{error:'This chat belongs to a different session.'})
      path = conversations+'/'+id+({get:'',send:'/messages',resolve:'/resolve',escalate:'/escalate'})[op]
      if(op !== 'get') method='POST'
    } else return send(400,{error:'Invalid operation'})
    const headers = {'Content-Type':'application/json','X-Demo-Key':env.DEMO_ACCESS_KEY}
    if (staff) headers['X-Agent-Key'] = env.AGENT_API_KEY
    const upstream = await fetch(base+path, {headers, method, redirect:'error',
      body:method==='POST'?JSON.stringify(data||{}):undefined,signal:AbortSignal.timeout(85000)})
    if(!upstream.ok) return send(upstream.status,{error:upstream.status===409?'This case has changed. Refresh and try again.':upstream.status===422?'Check your message length.':'Support is unavailable. Check the backend settings.'})
    const result = await upstream.json()
    if(op==='new') result.permit=sign(result.id)
    return send(200,result)
  } catch {return send(502,{error:'Could not reach support. Refresh before resending.'})}
}
