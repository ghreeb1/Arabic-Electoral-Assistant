# Arabic Electoral Assistant

A full-stack application combining Python backend services with a React frontend to provide intelligent retrieval-augmented generation (RAG) capabilities using Gemini AI and vector search.

## Tech Stack

### Backend
- **Python 3.x** - Core backend language
- **Gemini API** - Large language model for text generation
- **Qdrant** - Vector database for semantic search
- **HuggingFace Transformers** - Embedding model (BAAI/bge-m3)
- **Groq API** - Text restoration and processing

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool and development server
- **ESLint** - Code linting

## Project Structure

```
├── main.py                          # Application entry point
├── config.py                        # Configuration management
├── schemas.py                       # Data models and schemas
├── requirements.txt                 # Python dependencies
│
├── services/                        # Backend services
│   ├── gemini_service.py           # Gemini API integration
│   ├── qdrant_service.py           # Vector database operations
│   ├── text_cleaner.py             # Text preprocessing
│   └── text_restoration_service.py # Text restoration using Groq
│
└── frontend/                        # React application
    ├── src/
    │   ├── App.jsx                 # Main React component
    │   ├── api.js                  # API client
    │   ├── components/
    │   │   ├── ChatAssistant.jsx   # Chat interface
    │   │   └── Library.jsx         # Document library
    │   └── main.jsx                # React entry point
    ├── package.json                # Frontend dependencies
    ├── vite.config.js              # Vite configuration
    └── index.html                  # HTML template
```

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Backend Setup

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**
   Copy the required API keys and configuration to a `.env` file:
   ```
   # Qdrant
   QDRANT_MODE=remote
   QDRANT_REMOTE_URL=<your-qdrant-url>
   QDRANT_API_KEY=<your-api-key>
   QDRANT_COLLECTION_NAME=<collection-name>
   
   # Embedding Model
   EMBEDDING_MODEL_NAME=BAAI/bge-m3
   EMBEDDING_MAX_LENGTH=8192
   HF_TOKEN=<your-huggingface-token>
   
   # Gemini
   GEMINI_API_KEY=<your-gemini-key>
   GEMINI_MODEL=gemini-2.5-flash
   GEMINI_MAX_OUTPUT_TOKENS=4096
   GEMINI_TEMPERATURE=0.2
   
   # Groq (Text Restoration)
   GROQ_API_KEY=<your-groq-key>
   
   # Retrieval Defaults
   DEFAULT_TOP_K=5
   DEFAULT_ALPHA=0.7
   
   # CORS
   CORS_ORIGINS=["*"]
   
   # Debug
   DEBUG=false
   ```

3. **Run the backend:**
   ```bash
   python main.py
   ```

### Frontend Setup

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Run development server:**
   ```bash
   npm run dev
   ```

3. **Build for production:**
   ```bash
   npm run build
   ```

## Features

- **Semantic Search**: Vector-based retrieval using Qdrant and HuggingFace embeddings
- **AI-Powered Chat**: Integration with Google's Gemini API for intelligent responses
- **Text Processing**: Text cleaning and restoration using Groq API
- **Vector Embeddings**: Multi-lingual embeddings with BAAI/bge-m3 model
- **Interactive UI**: React-based chat interface and document library
- **Configurable Parameters**: Customizable retrieval settings (top-k, alpha weighting)

## Development

### Backend Development
- Main entry point: `main.py`
- Service modules are in `services/` directory
- Configuration via `config.py`

### Frontend Development
- Run `npm run dev` in the `frontend/` directory
- Changes automatically reload with Vite's HMR
- Lint code with `npm run lint`

## Security

 **Important**: Never commit `.env` files containing API keys and secrets to version control. Use `.env.example` to share configuration templates with placeholder values.

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Support

For issues and questions, please open an issue on GitHub.
