#!/usr/bin/env python3
"""
shizoapi vollständiger Endpoint-Test.
Erstellt temporäre Entities, testet CRUD, cleanup.
"""
import urllib.request, json, time, sys

BASE = 'http://localhost:8080'
unique = f'test_{int(time.time())}'

results = []
created = {'crew': None, 'agent': None, 'task': None, 'tool': None, 'knowledge': None, 'kickoff': None}

def call(method, path, data=None):
    url = f'{BASE}{path}'
    if method == 'GET':
        req = urllib.request.Request(url)
    else:
        body = json.dumps(data).encode() if data else b'{}'
        req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    req.get_method = lambda: method
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        body = resp.read()
        try:
            parsed = json.loads(body)
        except:
            parsed = body.decode()
        return {'status': resp.status, 'body': parsed, 'error': None}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            parsed = json.loads(body)
        except:
            parsed = body
        return {'status': e.code, 'body': parsed, 'error': f'HTTP {e.code}'}
    except Exception as e:
        return {'status': 0, 'body': str(e), 'error': type(e).__name__}

def log(name, result):
    ok = result['error'] is None and result['status'] in [200, 201]
    status = '✅' if ok else '❌'
    msg = result['body'].get('message','') if isinstance(result['body'], dict) else str(result['body'])[:80]
    print(f'  {status} {name:40s} HTTP {result["status"]:3d} | {msg}')
    results.append({'name': name, 'ok': ok, **result})

print(f'🚀 shizoapi Full Test — unique: {unique}')
print(f'   API: {BASE}')
print()

# ── 1. HEALTH ──
print('1️⃣  Health Check')
log('status', call('GET', '/mcp/status'))

# ── 2. CREW ──
print('\n2️⃣  Crew CRUD')
r = call('POST', '/mcp/crew/create', {
    'name': f'Crew_{unique}', 'description': 'Test crew', 'agents': [], 'tasks': [],
    'knowledge_sources': [], 'process': 'sequential', 'manager_llm': 'ollama/gemma4:latest'
})
log('crew/create', r)
if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
    created['crew'] = r['body']['data'].get('crew_id') or r['body']['data'].get('id')

log('crew/list', call('GET', '/mcp/crew/list'))
crew_id = created['crew']
if crew_id:
    log('crew/status', call('GET', f'/mcp/crew/status/{crew_id}'))
    log('crew/update', call('POST', '/mcp/crew/update', {'crew_id': crew_id, 'name': f'Crew_{unique}_upd'}))

# ── 3. AGENT ──
print('\n3️⃣  Agent CRUD')
r = call('POST', '/mcp/agent/create', {
    'crew_id': crew_id or 1,
    'name': f'Agent_{unique}',
    'role': 'Tester',
    'goal': 'Test everything',
    'backstory': 'Born to test',
    'tools': [],
    'verbose': True
})
log('agent/create', r)
if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
    created['agent'] = r['body']['data'].get('agent_id') or r['body']['data'].get('id')

log('agent/list', call('GET', '/mcp/agent/list'))
agent_id = created['agent']
if agent_id:
    log('agent/status', call('GET', f'/mcp/agent/status/{agent_id}'))
    log('agent/update', call('POST', '/mcp/agent/update', {'agent_id': agent_id, 'name': f'Agent_{unique}_upd'}))

# ── 4. TOOL ──
print('\n4️⃣  Tool CRUD')
r = call('POST', '/mcp/tool/create', {
    'name': f'Tool_{unique}',
    'description': 'Test tool',
    'code': 'def run(self, query): return {"query": query}',
    'is_active': True
})
log('tool/create', r)
if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
    created['tool'] = r['body']['data'].get('tool_id') or r['body']['data'].get('id')

log('tool/list', call('GET', '/mcp/tool/list'))
tool_id = created['tool']
if tool_id:
    log('tool/status', call('GET', f'/mcp/tool/status/{tool_id}'))
    log('tool/update', call('POST', '/mcp/tool/update', {'tool_id': tool_id, 'name': f'Tool_{unique}_upd'}))

# ── 5. KNOWLEDGE ──
print('\n5️⃣  Knowledge CRUD')
r = call('POST', '/mcp/knowledge/create', {
    'name': f'Know_{unique}',
    'content': 'Test knowledge content.',
    'source_type': 'text',
    'source_path': '/tmp/test.txt'
})
log('knowledge/create', r)
if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
    created['knowledge'] = r['body']['data'].get('knowledge_id') or r['body']['data'].get('id')

log('knowledge/list', call('GET', '/mcp/knowledge/list'))
know_id = created['knowledge']
if know_id:
    log('knowledge/status', call('GET', f'/mcp/knowledge/status/{know_id}'))
    log('knowledge/update', call('POST', '/mcp/knowledge/update', {
        'knowledge_id': know_id,
        'name': f'Know_{unique}_upd',
        'source_type': 'text'
    }))

# ── 6. TASK ──
print('\n6️⃣  Task CRUD')
r = call('POST', '/mcp/task/create', {
    'crew_id': crew_id or 1,
    'agent_id': agent_id or 1,
    'name': f'Task_{unique}',
    'description': 'Test the API thoroughly.',
    'expected_output': 'All endpoints tested.'
})
log('task/create', r)
if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
    created['task'] = r['body']['data'].get('task_id') or r['body']['data'].get('id')

log('task/list', call('GET', '/mcp/task/list'))
task_id = created['task']
if task_id:
    log('task/status', call('GET', f'/mcp/task/status/{task_id}'))
    log('task/update', call('POST', '/mcp/task/update', {'task_id': task_id, 'name': f'Task_{unique}_upd'}))

# ── 7. KICKOFF ──
print('\n7️⃣  Kickoff')
log('kickoff/list', call('GET', '/mcp/kickoff/list'))

if crew_id:
    r = call('POST', '/mcp/kickoff/run', {'crew_id': crew_id})
    log('kickoff/run', r)
    if not r['error'] and isinstance(r['body'], dict) and r['body'].get('data'):
        created['kickoff'] = r['body']['data'].get('kickoff_id') or r['body']['data'].get('id')

kick_id = created['kickoff']
if kick_id:
    time.sleep(2)
    log('kickoff/status', call('GET', f'/mcp/kickoff/status/{kick_id}'))
    log('kickoff/stop', call('POST', '/mcp/kickoff/stop', {'kickoff_id': kick_id}))
    log('kickoff/pause', call('POST', '/mcp/kickoff/update', {'kickoff_id': kick_id, 'action': 'pause'}))
    log('kickoff/resume', call('POST', '/mcp/kickoff/update', {'kickoff_id': kick_id, 'action': 'resume'}))

# ── 8. RESULTS ──
print('\n8️⃣  Results')
log('results/list', call('GET', '/mcp/results/list'))
log('results/filter', call('POST', '/mcp/results/filter', {'crew_id': crew_id or 1, 'limit': 10}))
if kick_id:
    log('results/status', call('GET', f'/mcp/results/status/{kick_id}'))

# ── 9. CLEANUP ──
print('\n9️⃣  Cleanup')
for entity, key in [('task', 'task'), ('knowledge', 'knowledge'), ('tool', 'tool'), ('agent', 'agent'), ('crew', 'crew')]:
    if created.get(key):
        log(f'{entity}/remove', call('POST', f'/mcp/{entity}/remove', {f'{entity}_id': created[key]}))

# ── SUMMARY ──
print('\n' + '='*60)
ok_count = sum(1 for r in results if r['ok'])
total = len(results)
print(f'📊 RESULTAT: {ok_count}/{total} OK ({100*ok_count//total}% Erfolgsrate)')
print('='*60)

for r in results:
    if not r['ok']:
        body = r['body']
        if isinstance(body, str):
            print(f"   ❌ {r['name']}: HTTP {r['status']} — {body[:150]}")
        else:
            print(f"   ❌ {r['name']}: HTTP {r['status']} — {json.dumps(body)[:150]}")

if ok_count == total:
    print('\n🎉 ALLE TESTS BESTANDEN!')
    sys.exit(0)
else:
    print(f'\n⚠️  {total - ok_count} Fehler — siehe Details oben')
    sys.exit(1)
