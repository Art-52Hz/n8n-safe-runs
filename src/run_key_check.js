// ===== CONFIG =====
// Fields that together identify one real-world request (one order, one lead...).
// The same values arriving again = a retry or a double-fired webhook.
const KEY_FIELDS = ['email', 'orderId'];
// ===== end of CONFIG =====

const memory = $getWorkflowStaticData('global');
memory.done = memory.done || {};
const out = [];
for (const item of $input.all()) {
  const src = item.json.body || item.json;
  const missing = KEY_FIELDS.filter(f => src[f] === undefined || src[f] === null || String(src[f]).trim() === '');
  if (missing.length) throw new Error(`Run key: missing field(s) ${missing.join(', ')}. Nothing was created.`);
  const runKey = KEY_FIELDS.map(f => String(src[f]).trim().toLowerCase()).join('|');
  if (memory.done[runKey]) continue;     // already created once: skip quietly
  out.push({ json: { ...src, runKey } });
}
return out;
