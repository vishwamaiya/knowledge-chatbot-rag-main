Knowledge Chatbot MVP - Technology Stack

## Frontend

### Framework
- React 18
- TypeScript
- Vite

### UI Components
- Tailwind CSS
- shadcn/ui
- Lucide React Icons

### Features
- Chat Widget
- Admin Portal
- Responsive Design
- Source Citations Display
- Feedback Collection

---

## Backend

### Runtime
- Node.js 22+

### Framework
- Express.js

### Responsibilities
- REST APIs
- Authentication
- RAG Orchestration
- Session Management
- Rate Limiting
- Cost Tracking
- Feedback Logging

---

## Database

### Primary Database
- Turso (SQLite)

### Stores
- Deployments
- Documents
- Chunks
- Sessions
- Messages
- Feedback
- Usage Metrics

---

## ORM

### Drizzle ORM

Provides:
- Type-safe Queries
- Database Migrations
- Schema Management

---

## Authentication

### Firebase Authentication

Used For:
- Admin Login
- Deployment Management
- Secure API Access

Not Used For:
- Public Chat Visitors

---

## AI Layer

### LLM
- OpenAI GPT-4o / Azure OpenAI

### Embeddings
- text-embedding-3-small

Responsibilities:
- Question Understanding
- Response Generation
- Context Processing

---

## RAG Layer

### Components

Document Upload
→ Chunking
→ Embedding Generation
→ Vector Storage
→ Semantic Search
→ Prompt Assembly
→ LLM Response

---

## Storage

### Document Storage
- Local Storage (MVP)
- Azure Blob Storage (Future)

Supported Formats:
- .txt
- .md

Future:
- PDF
- DOCX
- PPTX

---

## Monitoring

### Logging
- Question Logs
- Conversation Logs
- Cost Tracking
- Error Logs
- Feedback Logs

---

## Security

### Features
- Multi-Tenant Isolation
- Bearer Token Authentication
- Data Access Control
- Rate Limiting
- Secure APIs

---

## Deployment

### Frontend Hosting
- Vercel

### Backend Hosting
- Azure App Service / Render

### Database
- Turso Cloud

---

## Development Tools

- GitHub
- VS Code
- Postman
- Swagger/OpenAPI
- GitHub Actions (CI/CD)