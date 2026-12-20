# TechSnap Student Support

This is a React and TypeScript prototype inspired by [Techsnap](https://techsnap.in/), [Support](https://techsnap.in/support) and [Snappie](https://techsnap.in/snappie). The SVG artwork and ten sample topic guides were made for this prototype. Have the support team review the guides before using them with real students.

## Start in VS Code

Use Node.js 22.12+ or 24 and open the folder containing package.json in the VS Code terminal.

```powershell
npm.cmd ci
npm.cmd run dev
```

Open the Local URL printed by Vite. The default demo works without a database or API keys. All activity stays in this browser. The example replies use rules and sample guides. No message reaches the real TechSnap team.

## Try the challenge in one browser

1. Send “My lecture keeps buffering. I already lowered video quality.” The assistant skips that step. Open the source to see the guide.
2. Send “I switched browsers and cleared the cache. I am frustrated.” Three attempts should appear alongside a single ticket. The student can also select failed steps before sending.
3. Open **Agent desk**, select the ticket, check the summary and choose **Assign to me**. Reply with a question.
4. Return to **Student view → My tickets**. Open that thread, respond and check the same ticket in the agent inbox. Mark it resolved with a note. **Insights** summarizes the activity.
5. For an independent resolution try a certificate question, then use **Mark resolved**. On a phone, scroll past the chat to find the details and action buttons.

## Use your own FastAPI deployment

Copy the environment template for local development and keep all values private.

```powershell
Copy-Item .env.example .env.local
```

| Variable | Value |
| --- | --- |
| VITE_SUPPORT_MODE | Set to live to enable the API bridge |
| TECHSNAP_API_URL | Public HTTPS origin of your Render service without /docs or /health. Local testing also accepts http://127.0.0.1:8000 |
| DEMO_ACCESS_KEY | Same value as the Render demo key |
| AGENT_API_KEY | Same value as the Render agent key |
| STUDENT_PASSCODE | New private passcode for student testers |
| STAFF_PASSCODE | Different private passcode for the agent desk |

Restart Vite after changes. In the browser, enter the appropriate portal passcode, never the Render keys. Use different random ASCII passcodes. The keys are passed to FastAPI by api/portal.js. Only the mode switch may have a VITE_ prefix.

For Vercel, import the source folder as a Vite project. If you place it inside your backend repository, set the Vercel Root Directory to frontend. Keep the api directory alongside package.json. The build command is `npm run build` and output directory is `dist`. Set the six environment variables in the Vercel project and redeploy. A static copy of dist alone only supports the browser demo.

In live mode verify one test conversation, a follow-up, a manual handoff, a staff reply and resolution. Use synthetic data. Active handoff threads check for updates every 12 seconds while visible. Reopen a saved conversation or use Refresh to fetch its latest state. My chats and My tickets use this browser's saved history. Clearing it removes the local record and access permit. It does not delete server data.

Shared passcodes are intended for a controlled hackathon demo. Chat history and signed conversation permits are stored in local storage. Lock portal clears in-memory passcodes only. Before a public rollout, add individual authentication, enforce account ownership on the backend, add rate limits and a retention policy, and replace sample guides with approved material.

## Checks and offline export

```powershell
npm.cmd test
npm.cmd run build
node.exe offline.mjs
```

Tests cover the demo handoff and the API bridge with mocked HTTP calls. Export in demo mode only. The last command generates a self-contained TechSnap-demo.html. Open it in a modern browser with local storage enabled. If local files are restricted, use the Vite server.
