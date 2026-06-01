from datetime import date
from typing import Any

from elasticsearch import Elasticsearch, helpers

from backend.domain.interfaces.embedding import BaseEmbedder
from backend.domain.models.document import Document, DocumentMetadata


class ElasticsearchReportStore:
    def __init__(self, url: str, index_name: str, embedder: BaseEmbedder) -> None:
        self.client = Elasticsearch(url, request_timeout=30)
        self.index_name = index_name
        self.embedder = embedder

    def ping(self) -> bool:
        return bool(self.client.ping())

    def recreate_index(self) -> None:
        if self.client.indices.exists(index=self.index_name):
            self.client.indices.delete(index=self.index_name)
        self.client.indices.create(index=self.index_name, mappings=self._mappings(), settings=self._settings())

    def bulk_index(self, documents: list[Document], batch_size: int = 128) -> None:
        actions = []
        embeddings = self.embedder.embed_documents([doc.content for doc in documents])
        for document, embedding in zip(documents, embeddings):
            actions.append(
                {
                    "_op_type": "index",
                    "_index": self.index_name,
                    "_id": document.doc_id,
                    "_source": self._document_to_source(document, embedding),
                }
            )
            if len(actions) >= batch_size:
                helpers.bulk(self.client, actions)
                actions = []
        if actions:
            helpers.bulk(self.client, actions)
        self.client.indices.refresh(index=self.index_name)

    def _mappings(self) -> dict[str, Any]:
        return {
            "properties": {
                "doc_id": {"type": "keyword"},
                "content": {"type": "text", "analyzer": "ik_or_standard"},
                "title": {"type": "text", "analyzer": "ik_or_standard", "fields": {"keyword": {"type": "keyword"}}},
                "report_id": {"type": "keyword"},
                "company": {"type": "keyword"},
                "industry": {"type": "keyword"},
                "report_date": {"type": "date"},
                "analyst": {"type": "keyword"},
                "page_number": {"type": "integer"},
                "doc_type": {"type": "keyword"},
                "source_url": {"type": "keyword"},
                "layout_summary": {"type": "text"},
                "table_count": {"type": "integer"},
                "embedding": {
                    "type": "dense_vector",
                    "dims": self.embedder.dimension,
                    "index": True,
                    "similarity": "cosine",
                },
            }
        }

    def _settings(self) -> dict[str, Any]:
        return {
            "analysis": {
                "analyzer": {
                    "ik_or_standard": {
                        "type": "custom",
                        "tokenizer": "standard",
                        "filter": ["lowercase"],
                    }
                }
            }
        }

    def _document_to_source(self, document: Document, embedding: list[float]) -> dict[str, Any]:
        metadata = document.metadata
        return {
            "doc_id": document.doc_id,
            "content": document.content,
            "report_id": metadata.report_id,
            "title": metadata.title,
            "company": metadata.company,
            "industry": metadata.industry,
            "report_date": metadata.report_date.isoformat() if metadata.report_date else None,
            "analyst": metadata.analyst,
            "page_number": metadata.page_number,
            "doc_type": metadata.doc_type,
            "source_url": metadata.source_url,
            "layout_summary": metadata.layout_summary,
            "table_count": metadata.table_count,
            "embedding": embedding,
        }


def source_to_document(source: dict[str, Any], score: float = 0.0) -> Document:
    report_date = source.get("report_date")
    return Document(
        doc_id=source["doc_id"],
        content=source["content"],
        metadata=DocumentMetadata(
            report_id=source["report_id"],
            title=source["title"],
            company=source.get("company"),
            industry=source.get("industry"),
            report_date=date.fromisoformat(report_date) if report_date else None,
            analyst=source.get("analyst"),
            page_number=source.get("page_number"),
            doc_type=source.get("doc_type"),
            source_url=source.get("source_url"),
            layout_summary=source.get("layout_summary"),
            table_count=source.get("table_count"),
        ),
        score=score,
    )
