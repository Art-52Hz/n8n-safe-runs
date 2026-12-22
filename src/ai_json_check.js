// ===== CONFIG =====
// Fields your AI must return, with their type: string, number, boolean, array, object.
const REQUIRED = { title: 'string', price: 'number', tags: 'array' };
// Where the AI text is. Empty = try the usual places (output, text, content, message.content, choices[0].message.content).
const FIELD = '';
// ===== end of CONFIG =====

function pick(j) {
  if (FIELD) return FIELD.split('.').reduce((o, k) => (o == null ? o : o[k]), j);
  const c = [j.output, j.text, j.content, j.message && j.message.content, j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content];
  return c.find(v => v !== undefined && v !== null);
}
function parse(raw) {
  if (raw && typeof raw === 'object') return { data: raw, fixes: [] };
  let s = String(raw ?? '').trim(); const fixes = [];
  if (!s) throw new Error('the AI reply is empty');
  const fence = s.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fence) { s = fence[1].trim(); fixes.push('removed ``` code fence'); }
  const a = s.search(/[{[]/), b = Math.max(s.lastIndexOf('}'), s.lastIndexOf(']'));
  if (a < 0) throw new Error('no JSON object found in the reply');
  if (b < a) throw new Error('the JSON is cut off (no closing bracket): the reply may have hit the token limit');
  if (a > 0 || b < s.length - 1) fixes.push('dropped text around the JSON');
  s = s.slice(a, b + 1);
  const t = s.replace(/[\u201C\u201D]/g, '"').replace(/[\u2018\u2019]/g, "'");
  if (t !== s) fixes.push('replaced curly quotes'); s = t;
  try { return { data: JSON.parse(s), fixes }; } catch (e) {}
  const u = s.replace(/,\s*([}\]])/g, '$1');
  if (u !== s) { try { const d = JSON.parse(u); fixes.push('removed trailing comma'); return { data: d, fixes }; } catch (e) {} }
  try { JSON.parse(u); } catch (e) { throw new Error('JSON does not parse: ' + e.message); }
}
function typeOf(v) { return Array.isArray(v) ? 'array' : v === null ? 'null' : typeof v; }

return $input.all().map(item => {
  const raw = pick(item.json);
  try {
    const { data, fixes } = parse(raw);
    const obj = Array.isArray(data) ? data[0] : data;
    const problems = [];
    for (const [k, t] of Object.entries(REQUIRED)) {
      if (!obj || !(k in obj)) problems.push(`missing "${k}" (${t})`);
      else if (typeOf(obj[k]) !== t) problems.push(`"${k}" should be ${t}, got ${typeOf(obj[k])}`);
    }
    return { json: { ok: problems.length === 0, data, problems, fixes, raw } };
  } catch (e) {
    return { json: { ok: false, data: null, problems: [e.message], fixes: [], raw } };
  }
});
