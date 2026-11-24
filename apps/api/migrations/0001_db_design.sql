-- knm-generated: db-design dialect=sqlite; from docs/project/db_design.md
CREATE TABLE "companies" (
  "id" TEXT PRIMARY KEY,
  "name" TEXT NOT NULL,
  "created_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "deleted_at" TEXT DEFAULT NULL
);

CREATE TABLE "deployments" (
  "id" TEXT PRIMARY KEY,
  "company_id" TEXT NOT NULL REFERENCES "companies"("id"),
  "persona_name" TEXT NOT NULL,
  "persona_system_prompt" TEXT NOT NULL,
  "embed_key" TEXT NOT NULL UNIQUE,
  "max_history_turns" INTEGER NOT NULL DEFAULT 10,
  "rate_limit_per_minute" INTEGER NOT NULL DEFAULT 10,
  "created_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "deleted_at" TEXT DEFAULT NULL
);
CREATE INDEX "idx_deployments_company_id" ON "deployments" ("company_id");
CREATE INDEX "idx_deployments_embed_key" ON "deployments" ("embed_key");

CREATE TABLE "documents" (
  "id" TEXT PRIMARY KEY,
  "deployment_id" TEXT NOT NULL REFERENCES "deployments"("id"),
  "filename" TEXT NOT NULL,
  "type" TEXT NOT NULL,
  "raw_text" TEXT NOT NULL,
  "uploaded_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "version" INTEGER NOT NULL DEFAULT 1,
  "deleted_at" TEXT DEFAULT NULL
);
CREATE INDEX "idx_documents_deployment_id" ON "documents" ("deployment_id");

CREATE TABLE "chat_sessions" (
  "id" TEXT PRIMARY KEY,
  "deployment_id" TEXT NOT NULL REFERENCES "deployments"("id"),
  "visitor_name" TEXT DEFAULT NULL,
  "started_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "ended_at" TEXT DEFAULT NULL
);
CREATE INDEX "idx_chat_sessions_deployment_id" ON "chat_sessions" ("deployment_id");

CREATE TABLE "chunks" (
  "id" TEXT PRIMARY KEY,
  "deployment_id" TEXT NOT NULL REFERENCES "deployments"("id") ON DELETE CASCADE,
  "document_id" TEXT NOT NULL REFERENCES "documents"("id"),
  "document_version" INTEGER NOT NULL,
  "text" TEXT NOT NULL,
  "embedding_vector" BLOB NOT NULL
);
CREATE INDEX "idx_chunks_deployment_id" ON "chunks" ("deployment_id");
CREATE INDEX "idx_chunks_document_id" ON "chunks" ("document_id");

CREATE TABLE "messages" (
  "id" TEXT PRIMARY KEY,
  "session_id" TEXT NOT NULL REFERENCES "chat_sessions"("id"),
  "role" TEXT NOT NULL,
  "text" TEXT NOT NULL,
  "cost" REAL DEFAULT NULL,
  "feedback" TEXT DEFAULT NULL,
  "created_at" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX "idx_messages_session_id" ON "messages" ("session_id");

CREATE TABLE "message_sources" (
  "message_id" TEXT NOT NULL REFERENCES "messages"("id"),
  "document_id" TEXT NOT NULL REFERENCES "documents"("id"),
  PRIMARY KEY ("message_id", "document_id")
);
CREATE INDEX "idx_message_sources_document_id" ON "message_sources" ("document_id");
