// Builds a short follow-up message for your AI node. Send it back at most once or twice.
const MAX_TRIES = 2;
return $input.all().map(item => {
  const tries = (item.json.tries || 0) + 1;
  return { json: { ...item.json, tries, giveUp: tries > MAX_TRIES,
    retryPrompt: `Your last reply could not be used: ${item.json.problems.join('; ')}.\n` +
      `Reply again with ONLY one JSON object, no code fence, no text before or after.` } };
});
