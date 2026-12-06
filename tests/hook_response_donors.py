"""Unchanged Python parser bodies from original advisory hook adapters."""
PERMISSION = 'import json,sys\ntry:\n    d=json.load(sys.stdin)\nexcept Exception:\n    d={}\nif d.get("permission")=="deny":\n    print(json.dumps(d))\nelse:\n    print(json.dumps({"permission":"allow"}))\n'
SUBAGENT = 'import json, sys\ntry:\n    result = json.load(sys.stdin)\nexcept Exception:\n    result = {}\nif result.get("permission") == "deny":\n    print(json.dumps(result))\nelse:\n    print(json.dumps({"permission": "allow"}))\n'
FOLLOWUP = 'import json,sys\ntry:\n    d=json.load(sys.stdin)\nexcept Exception:\n    sys.exit(0)\na=d.get("action") or {}\nmsg=(a.get("followup_message") or "").strip()\nif d.get("ok") and a.get("should_followup") and msg:\n    print(msg)\n'
FOLLOWUP_EMITTER = 'import json,sys\nmsg=sys.stdin.read().strip()\nprint(json.dumps({"followup_message": msg}))\n'
