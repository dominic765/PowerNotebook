# 📚 NotebookLM Clone

AI-powered document summarization and Q&A application with authentication system.

![Vue](https://img.shields.io/badge/Vue-3.4-green?logo=vue.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-blue?logo=fastapi)
![Python](https://img.shields.io/badge/Python-3.11+-yellow?logo=python)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0-green?logo=mongodb)
![Milvus](https://img.shields.io/badge/Zilliz-Cloud-purple)

## 📸 Screenshots

### Notebook View - Chat & AI Studio
![Notebook View](docs/images/notebook-view.png)

### Quiz View - Practice Mode
![Quiz View](docs/images/quiz-view.png)

## ✨ Features

- 🔐 **User Authentication**: Login/Signup with JWT tokens
- 📄 **Document Upload**: Support PDF, DOCX, TXT files
- 💬 **AI Chat**: Q&A with your documents using RAG (Retrieval-Augmented Generation)
- 📝 **Summarization**: Automatic document summarization
- 🎯 **Quiz Generation**: Create quizzes from content with `/quiz` command
- 🔍 **Semantic Search**: Intelligent search powered by Zilliz Cloud (Milvus)
- 🔄 **Agentic RAG**: LangGraph workflow with query rewriting and web search fallback

## 🛠️ Tech Stack

### Backend
| Component | Technology |
|-----------|------------|
| Framework | FastAPI + Python 3.11+ |
| LLM | Groq (Llama 3.3 70B) - FREE tier |
| Embedding | Google Gemini text-embedding-004 |
| Vector DB | Zilliz Cloud (Milvus managed) |
| Database | MongoDB (local) |
| Orchestration | LangGraph |
| Auth | JWT + bcrypt |

### Frontend
| Component | Technology |
|-----------|------------|
| Framework | Vue 3 + TypeScript |
| Build Tool | Vite |
| Styling | TailwindCSS |
| State | Pinia |
| HTTP Client | Axios |

## 📁 Project Structure

```
NoteBookLm/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   ├── core/            # Document processing
│   │   ├── database/        # MongoDB & Milvus clients
│   │   ├── graph/           # LangGraph workflow
│   │   ├── models/          # Pydantic schemas
│   │   ├── services/        # LLM, Embedding, Quiz services
│   │   └── utils/           # Logger, exceptions
│   ├── uploads/             # Uploaded files
│   ├── .env                 # Environment variables
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Vue components
│   │   ├── views/           # Page views
│   │   ├── stores/          # Pinia stores
│   │   ├── services/        # API client
│   │   └── router/          # Vue Router
│   └── package.json
├── scripts/                  # Utility scripts
│   ├── start_app.bat        # Start app (Windows)
│   ├── start_app.sh         # Start app (Linux/Mac)
│   ├── reset_databases.bat  # Reset DBs (Windows)
│   └── reset_databases.py   # Reset DBs script
└── docker-compose.yml
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **MongoDB** (running locally)
- **Groq API Key** (free at https://console.groq.com)
- **Google Gemini API Key** (for embeddings)
- **Zilliz Cloud account** (free tier at https://cloud.zilliz.com)

### 1️⃣ Clone & Setup

```bash
git clone <repo-url>
cd NoteBookLm
```

### 2️⃣ Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys (see Configuration section)
```

### 3️⃣ Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

### 4️⃣ Start MongoDB

```bash
# Windows (if MongoDB is installed as service)
net start MongoDB

# Or run directly
mongod

# Linux/Mac
sudo systemctl start mongod
```

### 5️⃣ Run Application

**Option A: Using scripts (Recommended)**
```bash
# Windows
scripts\start_app.bat

# Linux/Mac
chmod +x scripts/start_app.sh
./scripts/start_app.sh
```

**Option B: Manual**
```bash
# Terminal 1 - Backend
cd backend
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### 6️⃣ Access Application

| Service | URL |
|---------|-----|
| 🌐 Frontend | http://localhost:5173 |
| 🔧 Backend API | http://localhost:8000 |
| 📖 API Docs | http://localhost:8000/docs |

## ⚙️ Configuration

Create `backend/.env` file:

```env
# ===========================================
# LLM PROVIDER (choose one: groq, xai, gemini, openai)
# ===========================================
LLM_PROVIDER=groq

# Groq API (FREE - 30 req/min)
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Google Gemini (for embeddings)
GEMINI_API_KEY=your_gemini_api_key_here

# ===========================================
# VECTOR DATABASE - Zilliz Cloud
# ===========================================
ZILLIZ_CLOUD_URI=https://your-instance.cloud.zilliz.com
ZILLIZ_CLOUD_TOKEN=your_zilliz_token_here
ZILLIZ_COLLECTION_NAME=documents

# ===========================================
# MONGODB (local)
# ===========================================
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=notebooklm

# ===========================================
# JWT AUTHENTICATION
# ===========================================
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=10080

# ===========================================
# APP SETTINGS
# ===========================================
DEBUG=true
EMBEDDING_DIMENSION=768
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K_RESULTS=5
```

## 🔄 Database Management

### Reset All Databases

```bash
# Windows
scripts\reset_databases.bat

# Linux/Mac
python scripts/reset_databases.py --all
```

### Reset MongoDB Only

```bash
# Windows
scripts\reset_databases.bat mongodb

# Linux/Mac
python scripts/reset_databases.py --mongodb
```

### Reset Milvus/Zilliz Only

```bash
# Windows
scripts\reset_databases.bat milvus

# Linux/Mac
python scripts/reset_databases.py --milvus
```

### Using API Endpoints

```bash
# Reset Vector Database
curl -X POST http://localhost:8000/api/v1/admin/reset-vectors

# Reset MongoDB
curl -X POST http://localhost:8000/api/v1/admin/reset-mongodb
```

Or use Swagger UI: http://localhost:8000/docs

## 📝 Usage

### 1. Create Account
- Go to http://localhost:5173
- Click "Đăng ký" to create a new account
- Login with your credentials

### 2. Create Notebook
- Click "Tạo Notebook Mới"
- Enter notebook name

### 3. Upload Documents
- Open a notebook
- Click "Tải lên tài liệu" 
- Select PDF, DOCX, or TXT files

### 4. Chat with Documents
Ask questions about your uploaded documents:
- "Tóm tắt tài liệu này"
- "Nội dung chính của tài liệu là gì?"
- "Giải thích khái niệm X trong tài liệu"

### 5. Special Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/quiz [count]` | Generate quiz | `/quiz 10` |
| `/summary` | Summarize documents | `/summary` |
| `/faq [count]` | Generate FAQ | `/faq 5` |
| `/help` | Show commands | `/help` |

## 🐳 Docker Deployment

```bash
# Build and run
docker-compose up --build

# Run in background
docker-compose up -d

# Stop
docker-compose down
```

## 🔧 Troubleshooting

### MongoDB Connection Error
```
MongoServerError: connect ECONNREFUSED
```
**Solution**: Start MongoDB service
```bash
# Windows
net start MongoDB

# Linux
sudo systemctl start mongod
```

### Groq API Rate Limit
```
Error: Rate limit exceeded
```
**Solution**: Free tier allows 30 requests/minute. Wait and retry.

### Zilliz Connection Error
```
Error: Failed to connect to Zilliz
```
**Solution**: Check `ZILLIZ_CLOUD_URI` and `ZILLIZ_CLOUD_TOKEN` in `.env`

### Frontend Proxy Error
```
[vite] http proxy error: ECONNREFUSED
```
**Solution**: Backend is not running. Start backend first.

## 📄 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `GET /api/v1/auth/me` - Get current user

### Notebooks
- `GET /api/v1/notebooks/` - List user's notebooks
- `POST /api/v1/notebooks/` - Create notebook
- `GET /api/v1/notebooks/{id}` - Get notebook
- `DELETE /api/v1/notebooks/{id}` - Delete notebook

### Documents
- `POST /api/v1/documents/upload` - Upload document
- `GET /api/v1/documents/notebook/{notebook_id}` - List documents
- `DELETE /api/v1/documents/{id}` - Delete document

### Chat
- `POST /api/v1/chat/` - Send message (RAG)
- `POST /api/v1/chat/quiz` - Generate quiz

### Admin
- `POST /api/v1/admin/reset-vectors` - Reset vector DB
- `POST /api/v1/admin/reset-mongodb` - Reset MongoDB

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Vue Frontend  │────▶│  FastAPI Backend │────▶│  Zilliz Cloud   │
│   (Port 5173)   │     │    (Port 8000)   │     │  (Vector DB)    │
└─────────────────┘     └────────┬─────────┘     └─────────────────┘
                                 │
                        ┌────────▼─────────┐
                        │     MongoDB      │
                        │ (Users, Notebooks│
                        │   Documents)     │
                        └────────┬─────────┘
                                 │
                        ┌────────▼─────────┐
                        │    LangGraph     │
                        │  (Agentic RAG)   │
                        └────────┬─────────┘
                                 │
                        ┌────────▼─────────┐
                        │   Groq / LLM     │
                        │ (Llama 3.3 70B)  │
                        └──────────────────┘
```

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for detailed architecture and LangGraph workflow diagrams.

## 📜 License

MIT

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request
