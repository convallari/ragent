from itertools import islice

from openai import OpenAI

from backend.domain.interfaces.embedding import BaseEmbedder


class OpenAIEmbedder(BaseEmbedder):
    def __init__(
        self,
        model: str,
        dimension: int,
        api_key: str | None = None,
        base_url: str | None = None,
        batch_size: int = 64,
        send_dimensions: bool = True,
    ) -> None:
        self.model = model
        self._dimension = dimension
        self.batch_size = batch_size
        self.send_dimensions = send_dimensions
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        iterator = iter(texts)
        while batch := list(islice(iterator, self.batch_size)):
            payload = {
                "model": self.model,
                "input": batch,
            }
            if self.send_dimensions:
                payload["dimensions"] = self._dimension
            response = self.client.embeddings.create(**payload)
            embeddings.extend(item.embedding for item in response.data)
        return embeddings
