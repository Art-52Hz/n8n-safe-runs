// ===== CONFIG: APIs to test every day =====
// Each URL is called with the credential picked in "Call API" (or none).
// Use a cheap read-only endpoint, e.g. "who am I" or "list 1 item".
// Different APIs need different credentials: duplicate this branch for each one.
const PROBES = [
  { name: 'Example API', url: 'https://httpbin.org/status/200' },
];
// ===== end of CONFIG =====
return PROBES.map(p => ({ json: p }));
