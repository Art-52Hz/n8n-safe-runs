const CONFIG = { fromEmail: 'n8n@example.com', to: 'you@example.com' };

const memory = $getWorkflowStaticData('global');
memory.probe = memory.probe || {};
const asked = $('List APIs to test').all();
const changes = [];

$input.all().forEach((item, i) => {
  const p = asked[i] ? asked[i].json : { name: 'API #' + (i + 1), url: '?' };
  const r = item.json;
  const code = r.statusCode;
  let state, why;
  if (code === 401 || code === 403) { state = 'rejected'; why = `HTTP ${code}: the key or token was refused (expired, revoked or missing scope)`; }
  else if (!code || code >= 500) { state = 'down'; why = code ? `HTTP ${code}: the service had an error` : `no answer: ${(r.error && (r.error.message || r.error)) || 'network error or timeout'}`; }
  else if (code >= 400) { state = 'error'; why = `HTTP ${code}: check the URL`; }
  else { state = 'ok'; why = `HTTP ${code}`; }
  const before = memory.probe[p.name] || 'ok';
  memory.probe[p.name] = state;
  if (state !== before) changes.push(state === 'ok' ? `- ${p.name}: works again (${why})` : `- ${p.name}: ${state.toUpperCase()} - ${why}\n  ${p.url}`);
});

if (!changes.length) return [];
return [{ json: { fromEmail: CONFIG.fromEmail, to: CONFIG.to,
  subject: `[n8n] API check: ${changes.length} change(s)`,
  text: `${changes.join('\n')}\n\nYou get one email per change, not one per day.` } }];
