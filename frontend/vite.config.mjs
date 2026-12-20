import { defineConfig, loadEnv } from 'vite'
import portal from './api/portal.js'
export default defineConfig(({mode}) => {
  const env = loadEnv(mode, process.cwd(), '')
  for (const key of ['DEMO_ACCESS_KEY','AGENT_API_KEY','STUDENT_PASSCODE','STAFF_PASSCODE','TECHSNAP_API_URL'])
    if(env[key]) process.env[key]=env[key]
  function proxy(server){server.middlewares.use('/api/portal',portal)}
  return {plugins:[{name:'portal',configureServer:proxy,configurePreviewServer:proxy}]}
})
