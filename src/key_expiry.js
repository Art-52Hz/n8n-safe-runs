// ===== CONFIG: edit this block =====
const CONFIG = {
  fromEmail: 'n8n@example.com',
  to: 'you@example.com',
  warnDays: [14, 7, 1],   // remind this many days before a key expires
  keys: [
    // name: what expires. expires: YYYY-MM-DD. how: one line on how to renew it.
    { name: 'Google OAuth (app in Testing mode)', expires: '2027-01-05', how: 'Reconnect the Google credential in n8n. In Testing mode, Google refresh tokens stop working after 7 days.' },
    { name: 'Client A - Meta page token', expires: '2027-02-20', how: 'Create a new long-lived token and paste it into the credential.' },
  ],
};
// ===== end of CONFIG =====

const memory = $getWorkflowStaticData('global');
memory.sent = memory.sent || {};
const today = DateTime.now().startOf('day');
const lines = [];

for (const k of CONFIG.keys) {
  const exp = DateTime.fromISO(k.expires);
  if (!exp.isValid) {
    const bad = `${k.name}|${k.expires}|baddate`;
    if (!memory.sent[bad]) { memory.sent[bad] = today.toISODate(); lines.push(`- CHECK CONFIG: "${k.name}" has an unreadable date "${k.expires}" (use YYYY-MM-DD).`); }
    continue;
  }
  const days = Math.round(exp.startOf('day').diff(today, 'days').days);
  let stage = null;
  if (days < 0) stage = 'expired';
  else {
    const hit = [...CONFIG.warnDays].sort((a, b) => a - b).find(d => days <= d);
    if (hit !== undefined) stage = 'd' + hit;
  }
  if (!stage) continue;
  const id = `${k.name}|${k.expires}|${stage}`;
  if (memory.sent[id]) continue;          // each stage is reported once
  memory.sent[id] = today.toISODate();
  const when = days < 0 ? `EXPIRED ${-days} day(s) ago` : days === 0 ? 'expires TODAY' : `expires in ${days} day(s), on ${k.expires}`;
  lines.push(`- ${k.name}: ${when}\n  How to renew: ${k.how || 'not noted'}`);
}

// forget reminders for keys removed from CONFIG or renewed (new date)
const live = new Set(CONFIG.keys.map(k => `${k.name}|${k.expires}|`));
for (const id of Object.keys(memory.sent)) if (![...live].some(p => id.startsWith(p))) delete memory.sent[id];

if (!lines.length) return [];
return [{ json: {
  fromEmail: CONFIG.fromEmail, to: CONFIG.to,
  subject: `[n8n] ${lines.length} key(s) to renew`,
  text: `These credentials need attention:\n\n${lines.join('\n\n')}\n\nAfter renewing, put the new expiry date in CONFIG (workflow "Safe Runs 1").`,
} }];
