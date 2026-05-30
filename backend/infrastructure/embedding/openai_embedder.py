from itertools import islice

from openai import OpenAI

from backend.domain.interfaces.embedding import BaseEmbedder


class OpenAIEmbedder(BaseEmbedder):
    def __init__(self, model: str, dimension: int, api_key: str | None = None, batch_size: int = 64) -> None:
        self.model = model
        self._dimension = dimension
        self.batch_size = batch_size
        self.client = OpenAI(api_key=api_key)

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        iterator = iter(texts)
        while batch := list(islice(iterator, self.batch_size)):
            response = self.client.embeddings.create(
                model=self.model,
                input=batch,
                dimensions=self._dimension,
            )
            embeddings.extend(item.embedding for item in response.data)
        return embeddings
