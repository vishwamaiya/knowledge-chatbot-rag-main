-- knm-generated: db-design dialect=sqlite; from docs/project/db_design.md
CREATE TABLE "accepted_messages" (
  "id" TEXT PRIMARY KEY,
  "session_id" TEXT NOT NULL REFERENCES "chat_sessions"("id"),
  "created_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX "idx_accepted_messages_session_id" ON "accepted_messages" ("session_id");
