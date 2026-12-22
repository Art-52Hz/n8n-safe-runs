"""Build workflows/*.json from src/*.js. Files ship without credentials.   python src/build.py"""
import json, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def nid(k): return str(uuid.uuid5(uuid.NAMESPACE_URL, "aipf-saferuns/" + k))
def node(wf, name, t, ver, pos, params, **extra):
    return {"parameters": params, "id": nid(wf + name), "name": name, "type": "n8n-nodes-base." + t, "typeVersion": ver, "position": pos, **extra}
def code(wf, name, pos, f): return node(wf, name, "code", 2, pos, {"jsCode": (ROOT / "src" / f).read_text(encoding="utf-8")})
def email(wf, name, pos):
    return node(wf, name, "emailSend", 2.1, pos, {"resource": "email", "operation": "send", "fromEmail": "={{ $json.fromEmail }}",
        "toEmail": "={{ $json.to }}", "subject": "={{ $json.subject }}", "emailFormat": "text", "text": "={{ $json.text }}",
        "options": {"appendAttribution": False}}, webhookId=nid(wf + name + "wh"))
def note(wf, name, text, pos, w=560, h=300): return node(wf, name, "stickyNote", 1, pos, {"content": text, "width": w, "height": h})
def noop(wf, name, pos): return node(wf, name, "noOp", 1, pos, {})
def make(name, nodes, links):
    conns = {}
    for l in links:
        a, b, o = (l + (0,))[:3]
        outs = conns.setdefault(a, {"main": []})["main"]
        while len(outs) <= o: outs.append([])
        outs[o].append({"node": b, "type": "main", "index": 0})
    return {"name": name, "nodes": nodes, "connections": conns, "settings": {"executionOrder": "v1"}}

def keys():
    w = "keys"
    return make("Safe Runs 1 - Key expiry and API check", [
        node(w, "Every morning", "scheduleTrigger", 1.2, [0, 100], {"rule": {"interval": [{"triggerAtHour": 8}]}}),
        code(w, "Keys about to expire", [260, 0], "key_expiry.js"), email(w, "Email expiry reminder", [520, 0]),
        code(w, "List APIs to test", [260, 220], "probe_list.js"),
        node(w, "Call API", "httpRequest", 4.2, [520, 220], {"url": "={{ $json.url }}", "options": {
            "response": {"response": {"fullResponse": True, "neverError": True}}, "timeout": 15000}}, onError="continueRegularOutput"),
        code(w, "Judge the answers", [780, 220], "probe_judge.js"), email(w, "Email API change", [1040, 220]),
        note(w, "Read me", "## Key expiry and API check\n**Top branch:** list your keys and their expiry dates in CONFIG of **Keys about to expire**. "
            "You get one email 14, 7 and 1 day before, and one when it has expired.\n\n**Bottom branch:** put cheap read-only URLs in **List APIs to test** "
            "and pick the API's credential in **Call API**. A 401/403 means the key was refused. You get one email when a state changes, and one when it works again.\n\n"
            "Set the email addresses in both Code nodes, pick your SMTP credential in both email nodes, then publish. Reminders are remembered only in published runs.",
            [-40, -400], 640, 360)],
        [("Every morning", "Keys about to expire"), ("Every morning", "List APIs to test"), ("Keys about to expire", "Email expiry reminder"),
         ("List APIs to test", "Call API"), ("Call API", "Judge the answers"), ("Judge the answers", "Email API change")])

def runkey():
    w = "runkey"
    return make("Safe Runs 2 - No duplicates on retry", [
        node(w, "New order or lead", "webhook", 2, [0, 0], {"path": "safe-runs-new-order", "httpMethod": "POST", "responseMode": "onReceived", "options": {}},
             webhookId=nid(w + "hook")),
        code(w, "Check run key", [260, 0], "run_key_check.js"),
        noop(w, "Create the record (replace me)", [520, 0]),
        code(w, "Mark as done", [780, 0], "run_key_done.js"),
        note(w, "Read me", "## No duplicates on retry\nA webhook that fires twice, or a run you retry after an error, should not create the same order, invoice or CRM contact twice.\n\n"
            "1. In **Check run key**, list the fields that identify one real request (KEY_FIELDS).\n2. Replace **Create the record** with your own steps.\n"
            "3. Keep **Mark as done** last. A key is remembered only after the create steps succeed, so a failed run can still be retried.\n4. Publish. Keys are remembered only in published runs.",
            [-40, -380], 620, 320)],
        [("New order or lead", "Check run key"), ("Check run key", "Create the record (replace me)"), ("Create the record (replace me)", "Mark as done")])

IFP = {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
    "conditions": [{"id": nid("ifok"), "leftValue": "={{ $json.ok }}", "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
    "combinator": "and"}, "options": {}}

def aijson():
    w = "aijson"
    return make("Safe Runs 3 - AI JSON check", [
        node(w, "Test with sample replies", "manualTrigger", 1, [0, 0], {}),
        code(w, "Sample AI replies (replace me)", [240, 0], "samples.js"),
        code(w, "Check AI JSON", [480, 0], "ai_json_check.js"),
        node(w, "Usable?", "if", 2.2, [720, 0], IFP),
        noop(w, "Use the data", [960, -100]),
        code(w, "Build retry message", [960, 120], "ai_retry_prompt.js"),
        noop(w, "Send back to your AI node", [1200, 120]),
        note(w, "Read me", "## AI JSON check\nAI nodes sometimes wrap JSON in ``` fences, add a sentence, leave a trailing comma, or return \"24.50\" instead of 24.5. "
            "The next node then fails, often on a client's data.\n\n1. Put **Check AI JSON** right after your AI node and set REQUIRED (field names and types).\n"
            "2. Small format slips are repaired; real problems go to the false branch with a list.\n3. **Build retry message** writes a short follow-up you can send back to the model, at most twice (`giveUp` turns true after that).\n\n"
            "Click Execute workflow to see the four sample replies.", [-40, -420], 660, 340)],
        [("Test with sample replies", "Sample AI replies (replace me)"), ("Sample AI replies (replace me)", "Check AI JSON"), ("Check AI JSON", "Usable?"),
         ("Usable?", "Use the data", 0), ("Usable?", "Build retry message", 1), ("Build retry message", "Send back to your AI node")])

for f, wf in [("01-key-expiry-and-api-check.json", keys()), ("02-no-duplicates-on-retry.json", runkey()), ("03-ai-json-check.json", aijson())]:
    (ROOT / "workflows" / f).write_text(json.dumps(wf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("built", f)
