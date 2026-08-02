#!/usr/bin/env python3
"""
Session Manager Helper - MCP API mit entities Tabelle

Diese Datei wird als Helper fuer die MCP API verwendet um Daten
in die entities Tabelle zu schreiben, die ShizoAI UI nutzt.
"""

import json
from sqlalchemy import text


def save_entity(entity_type: str, entity_id: str, data: dict, engine) -> bool:
    """
    Save entity data to entities table.
    
    Args:
        entity_type: Type of entity ('agent', 'task', 'crew', 'tool', 'knowledge')
        entity_id: Unique ID for the entity
        data: Dictionary with entity data
        engine: SQLAlchemy engine
    
    Returns:
        bool: True if successful
    """
    data_json = json.dumps(data)
    with engine.connect() as conn:
        conn.execute(
            text("""
                INSERT INTO entities (id, entity_type, data)
                VALUES (:id, :entity_type, :data)
                ON CONFLICT (id, entity_type)
                DO UPDATE SET data = :data
            """),
            {
                "id": entity_id,
                "entity_type": entity_type,
                "data": data_json
            }
        )
        conn.commit()
    return True


def load_entities(entity_type: str, engine) -> list:
    """
    Load entities of a specific type from entities table.
    
    Args:
        entity_type: Type of entities to load ('agent', 'task', 'crew', 'tool', 'knowledge')
        engine: SQLAlchemy engine
    
    Returns:
        list: List of entity data dictionaries
    """
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT id, data FROM entities WHERE entity_type = :etype"),
            {"etype": entity_type}
        )
        rows = result.fetchall()
        return [
            {"id": row[0], "data": json.loads(row[1])}
            for row in rows
        ]


def delete_entity(entity_type: str, entity_id: str, engine) -> bool:
    """
    Delete an entity from entities table.
    
    Args:
        entity_type: Type of entity to delete
        entity_id: ID of entity to delete
        engine: SQLAlchemy engine
    
    Returns:
        bool: True if successful
    """
    with engine.connect() as conn:
        conn.execute(
            text("DELETE FROM entities WHERE id = :id AND entity_type = :etype"),
            {"id": entity_id, "etype": entity_type}
        )
        conn.commit()
    return True
