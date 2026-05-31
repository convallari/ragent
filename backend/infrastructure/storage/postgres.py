import asyncio
import json

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.domain.interfaces.repository import BaseFeedbackRepository, BaseRepository
from backend.domain.models.chat import FeedbackRequest, Session


class PostgresSessionRepository(BaseRepository):
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self._ensure_schema()

    async def save_session(self, session: Session) -> None:
        await asyncio.to_thread(self._save_session_sync, session)

    async def get_session(self, session_id: str) -> Session | None:
        return await asyncio.to_thread(self._get_session_sync, session_id)

    async def delete_session(self, session_id: str) -> None:
        await asyncio.to_thread(self._delete_session_sync, session_id)

    def _save_session_sync(self, session: Session) -> None:
        payload = json.loads(session.model_dump_json())
        with psycopg.connect(self.dsn) as conn:
            conn.execute(
                """
                insert into chat_sessions (session_id, payload, created_at, updated_at)
                values (%s, %s, %s, %s)
                on conflict (session_id) do update set
                  payload = excluded.payload,
                  updated_at = excluded.updated_at
                """,
                (session.session_id, Jsonb(payload), session.created_at, session.updated_at),
            )

    def _get_session_sync(self, session_id: str) -> Session | None:
        with psycopg.connect(self.dsn, row_factory=dict_row) as conn:
            row = conn.execute("select payload from chat_sessions where session_id = %s", (session_id,)).fetchone()
        if not row:
            return None
        return Session.model_validate(row["payload"])

    def _delete_session_sync(self, session_id: str) -> None:
        with psycopg.connect(self.dsn) as conn:
            conn.execute("delete from chat_sessions where session_id = %s", (session_id,))

    def _ensure_schema(self) -> None:
        with psycopg.connect(self.dsn) as conn:
            conn.execute(
                """
                create table if not exists chat_sessions (
                  session_id text primary key,
                  payload jsonb not null,
                  created_at timestamptz not null,
                  updated_at timestamptz not null
                )
                """
            )
            conn.execute("create index if not exists idx_chat_sessions_updated_at on chat_sessions(updated_at desc)")


class PostgresFeedbackRepository(BaseFeedbackRepository):
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self._ensure_schema()

    async def save_feedback(self, feedback: FeedbackRequest) -> None:
        await asyncio.to_thread(self._save_feedback_sync, feedback)

    async def list_feedback(self, limit: int = 50) -> list[FeedbackRequest]:
        return await asyncio.to_thread(self._list_feedback_sync, limit)

    def _save_feedback_sync(self, feedback: FeedbackRequest) -> None:
        payload = json.loads(feedback.model_dump_json())
        with psycopg.connect(self.dsn) as conn:
            conn.execute(
                """
                insert into answer_feedback (session_id, message_id, rating, comment, payload)
                values (%s, %s, %s, %s, %s)
                """,
                (
                    feedback.session_id,
                    feedback.message_id,
                    feedback.rating,
                    feedback.comment,
                    Jsonb(payload),
                ),
            )

    def _list_feedback_sync(self, limit: int) -> list[FeedbackRequest]:
        limit = max(1, min(int(limit), 500))
        with psycopg.connect(self.dsn, row_factory=dict_row) as conn:
            rows = conn.execute(
                "select payload from answer_feedback order by created_at desc limit %s",
                (limit,),
            ).fetchall()
        return [FeedbackRequest.model_validate(row["payload"]) for row in rows]

    def _ensure_schema(self) -> None:
        with psycopg.connect(self.dsn) as conn:
            conn.execute(
                """
                create table if not exists answer_feedback (
                  id bigserial primary key,
                  session_id text not null,
                  message_id text,
                  rating text not null,
                  comment text,
                  payload jsonb not null,
                  created_at timestamptz not null default now()
                )
                """
            )
            conn.execute("create index if not exists idx_answer_feedback_session on answer_feedback(session_id)")
