// Replace this node with your AI node (OpenAI, Anthropic, Gemini, AI Agent...).
// These are typical replies that break a workflow, so you can see the check work.
return [
  { output: '{"title":"Desk lamp","price":24.5,"tags":["home"]}' },
  { output: 'Sure! Here is the JSON:\n```json\n{"title":"Desk lamp","price":24.5,"tags":["home"],}\n```' },
  { output: '{"title":"Desk lamp","price":"24.50","tags":"home"}' },
  { output: '{"title": "Desk lamp", "price": 24.5' },
].map(j => ({ json: j }));
