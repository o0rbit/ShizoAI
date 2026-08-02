#!/usr/bin/env python3
import json
from sqlalchemy import text

def save_entities_from_agents(engine):
    with engine.connect() as conn:
        result = conn.execute(text('SELECT id, role, goal, backstory, "verbose", tool_ids, knowledge_source_ids, is_active, created_at FROM agents'))
        agents = result.fetchall()
        for row in agents:
            agent_id, role, goal, backstory, verbose, tool_ids, knowledge_source_ids, is_active, created_at = row
            data = {'role': role,'goal': goal,'backstory': backstory,'verbose': verbose,'tool_ids': tool_ids,'knowledge_source_ids': knowledge_source_ids,'is_active': is_active}
            conn.execute(text('INSERT INTO entities (id, entity_type, data) VALUES (:id, :entity_type, :data) ON CONFLICT (id) DO UPDATE SET data = :data'), {'id': f'a_{agent_id}', 'entity_type': 'agent', 'data': json.dumps(data)})
        conn.commit()

def save_entities_from_crews(engine):
    with engine.connect() as conn:
        result = conn.execute(text('SELECT id, name, goal, agent_ids, task_ids, process, created_at FROM crews'))
        for row in result.fetchall():
            crew_id, name, goal, agent_ids, task_ids, process, created_at = row
            data = {'name': name,'goal': goal,'agent_ids': agent_ids,'task_ids': task_ids,'process': process}
            conn.execute(text('INSERT INTO entities (id, entity_type, data) VALUES (:id, :entity_type, :data) ON CONFLICT (id) DO UPDATE SET data = :data'), {'id': f'c_{crew_id}', 'entity_type': 'crew', 'data': json.dumps(data)})
        conn.commit()

def save_entities_from_tasks(engine):
    with engine.connect() as conn:
        result = conn.execute(text('SELECT id, name, description, agent_id, expected_output FROM tasks'))
        for row in result.fetchall():
            task_id, name, description, agent_id, expected_output = row
            data = {'name': name,'description': description,'agent_id': agent_id,'expected_output': expected_output}
            conn.execute(text('INSERT INTO entities (id, entity_type, data) VALUES (:id, :entity_type, :data) ON CONFLICT (id) DO UPDATE SET data = :data'), {'id': f't_{task_id}', 'entity_type': 'task', 'data': json.dumps(data)})
        conn.commit()


def save_entities_from_tools(engine):
    with engine.connect() as conn:
        result = conn.execute(text('SELECT id, name, description, code, is_active, created_at FROM tools'))
        for row in result.fetchall():
            tool_id, name, description, code, is_active, created_at = row
            data = {'name': name, 'description': description, 'code': code, 'is_active': is_active, 'created_at': str(created_at) if created_at else None}
            conn.execute(text('INSERT INTO entities (id, entity_type, data) VALUES (:id, :entity_type, :data) ON CONFLICT (id) DO UPDATE SET data = :data'), {'id': f'tool_{tool_id}', 'entity_type': 'tool', 'data': json.dumps(data)})
        conn.commit()
