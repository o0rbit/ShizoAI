"""Knowledge source model — runtime port.

Originally: build/shared/my_knowledge_source.py
Stripped:
  - ``import streamlit as st`` and ``from streamlit import session_state as ss``
  - ``self.edit`` property/setter backed by ``ss[self.edit_key]`` → plain attribute
  - ``st.warning(...)`` calls in ``is_valid`` and ``draw``
  - the entire ``draw()`` UI method
  - the Streamlit-coupled ``set_editable`` callback

The runtime surface kept:
  * ``__init__`` (with sensible defaults; no session-state init)
  * ``get_shizoai_knowledge_source()`` — the actual CrewAI source construction
  * ``is_valid()`` (raises ValueError instead of streamlit warning)
  * ``find_file()`` — pure filesystem lookup
  * a simple ``delete()`` that removes the row from the DB
"""
from datetime import datetime
import os
from pathlib import Path
from app.runtime.utils import rnd_id, delete_knowledge_source
from app.runtime.i18n import t


class MyKnowledgeSource:
    def __init__(self, id=None, name=None, source_type=None, source_path=None,
                 content=None, metadata=None, chunk_size=None, chunk_overlap=None,
                 created_at=None):
        self.id = id or "KS_" + rnd_id()
        self.name = name or "Knowledge Source 1"
        self.source_type = source_type or "string"  # string, text_file, markdown, pdf, csv, excel, json, docling
        self.source_path = source_path or ""
        self.content = content or ""
        self.metadata = metadata or {}
        self.chunk_size = chunk_size or 4000
        self.chunk_overlap = chunk_overlap or 200
        self.created_at = created_at or datetime.now().isoformat()
        # Plain attribute now; UI edit-state used to live in st.session_state.
        self._edit = False

    def find_file(self, file_path):
        """Tries to find the file at various possible locations."""
        if not file_path:
            return None
        if Path("knowledge", file_path).exists():
            return file_path
        return None

    def get_shizoai_knowledge_source(self):
        # Import knowledge source classes based on type
        if self.source_type == "string":
            from crewai.knowledge.source.string_knowledge_source import StringKnowledgeSource
            return StringKnowledgeSource(
                content=self.content,
                metadata=self.metadata,
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap
            )
        elif self.source_type == "docling":
            from crewai.knowledge.source.crew_docling_source import CrewDoclingSource
            return CrewDoclingSource(
                file_paths=[self.source_path],
                metadata=self.metadata,
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap
            )
        else:
            actual_path = self.find_file(self.source_path)
            if not actual_path:
                raise FileNotFoundError(f"File not found: {self.source_path}")

            if self.source_type == "text_file":
                from crewai.knowledge.source.text_file_knowledge_source import TextFileKnowledgeSource
                return TextFileKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            elif self.source_type == "markdown":
                from crewai.knowledge.source.text_file_knowledge_source import TextFileKnowledgeSource
                return TextFileKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            elif self.source_type == "pdf":
                from crewai.knowledge.source.pdf_knowledge_source import PDFKnowledgeSource
                return PDFKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            elif self.source_type == "csv":
                from crewai.knowledge.source.csv_knowledge_source import CSVKnowledgeSource
                return CSVKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            elif self.source_type == "excel":
                from crewai.knowledge.source.excel_knowledge_source import ExcelKnowledgeSource
                return ExcelKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            elif self.source_type == "json":
                from crewai.knowledge.source.json_knowledge_source import JSONKnowledgeSource
                return JSONKnowledgeSource(
                    file_paths=[actual_path],
                    metadata=self.metadata,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap
                )
            else:
                raise ValueError(f"Unsupported knowledge source type: {self.source_type}")

    def is_valid(self, show_warning: bool = False):
        """Validate the knowledge source.

        When ``show_warning`` is True we raise ``ValueError`` instead of
        writing a Streamlit warning. The UI layer (or the API caller)
        is responsible for surfacing validation failures.
        """
        if self.source_type == "string" and not self.content:
            if show_warning:
                raise ValueError(f"Knowledge source {self.name} has no content")
            return False

        if self.source_type != "string" and self.source_type != "docling" and not self.source_path:
            if show_warning:
                raise ValueError(f"Knowledge source {self.name} has no source path")
            return False

        if self.source_type != "string" and self.source_type != "docling":
            actual_path = self.find_file(self.source_path)
            if not actual_path:
                if show_warning:
                    raise ValueError(f"File not found: {self.source_path}")
                return False

            if self.source_type == "markdown" and not actual_path.lower().endswith(".md"):
                if show_warning:
                    raise ValueError(
                        f"Markdown knowledge source must be a .md file: {self.source_path}"
                    )
                return False

        return True

    def delete(self):
        """Remove this knowledge source from the DB store."""
        delete_knowledge_source(self.id)

    # Streamlit-only UI methods removed. If a UI layer needs the old
    # behaviour, it can re-implement ``draw()`` on top of the API surface
    # provided here (id, name, source_type, source_path, content, …).
