// Runs only after the create step succeeded, so a failed run can be retried safely.
const KEEP_DAYS = 30;
const memory = $getWorkflowStaticData('global');
memory.done = memory.done || {};
const now = Date.now();
for (const item of $('Check run key').all()) memory.done[item.json.runKey] = now;
for (const [k, t] of Object.entries(memory.done)) if (now - t > KEEP_DAYS * 864e5) delete memory.done[k];
return $input.all();
