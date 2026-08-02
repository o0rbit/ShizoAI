"""
Custom Validators — Helper Functions
======================================
Zusätzliche Validierungsfunktionen die nicht in Pydantic Models passen.
"""
import re
from typing import Optional

def validate_task_input(task: str) -> tuple[bool, Optional[str]]:
    """
    Validiert einen Task-String.
    Returns: (is_valid, error_message)
    """
    if not task:
        return False, "Task cannot be empty"
    if len(task) > 10000:
        return False, "Task too long (max 10000 characters)"
    if task.strip() != task:
        return False, "Task has leading/trailing whitespace"
    return True, None

def validate_crew_name(name: str) -> tuple[bool, Optional[str]]:
    """
    Validiert einen Crew-Namen.
    Returns: (is_valid, error_message)
    """
    if not name:
        return False, "Crew name cannot be empty"
    if len(name) > 200:
        return False, "Crew name too long (max 200 characters)"
    
    # Erlaubt: alphanumerisch, Leerzeichen, Bindestriche, Unterstriche
    if not re.match(r"^[a-zA-Z0-9\s\-_]+$", name):
        return False, "Crew name contains invalid characters"
    
    return True, None

def sanitize_input(text: str) -> str:
    """
    Bereinigt Eingabetext von potenziell gefährlichen Zeichen.
    """
    if not text:
        return ""
    # Entferne Control Characters (außer Newline/Tab)
    text = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", "", text)
    # Trim whitespace
    return text.strip()
