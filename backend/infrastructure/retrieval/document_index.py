import json
from pathlib import Path

from backend.domain.models.document import Document


def load_documents_from_jsonl(index_path: str | Path) -> list[Document]:
    path = Path(index_path)
    if not path.exists():
        return []

    documents: list[Document] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            documents.append(Document.model_validate(json.loads(line)))
    return documents


def save_documents_to_jsonl(documents: list[Document], index_path: str | Path) -> None:
    path = Path(index_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for document in documents:
            handle.write(document.model_dump_json() + "\n")
