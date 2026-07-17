# CT-200 Medical Device QA Test Case Generator

This project turns medical-device requirement documents into structured QA test-case ideas using a small FastAPI service, a markdown parser, and an LLM-backed generation pipeline.

## What the system does

- Ingests requirement content and stores it as versioned document snapshots
- Parses markdown into a hierarchical tree of sections and subsections
- Preserves structural edge cases such as duplicate headings, skipped heading levels, and empty sections
- Lets users create selections of relevant nodes for generation
- Generates QA test-case suggestions from selected content using Groq-compatible LLM APIs
- Validates and normalizes the LLM response before saving it
- Stores generation history with node snapshots for later staleness checks

## Current architecture

- [app/parser.py](app/parser.py): converts markdown into a tree of nodes and assigns logical keys
- [app/versioning.py](app/versioning.py): handles document versioning and cross-version node matching
- [app/llm.py](app/llm.py): builds prompts, calls the LLM, validates and normalizes the response
- [app/store.py](app/store.py): stores generations in a local JSON file
- [app/routers](app/routers): exposes the API for ingest, browse, selection, and generation workflows
- [app/models.py](app/models.py): SQLAlchemy models for documents, versions, nodes, and selections
- [tests](tests): regression tests for parsing and LLM normalization

## Project structure

```text
ct200-system/
├── app/
│   ├── db.py
│   ├── llm.py
│   ├── main.py
│   ├── models.py
│   ├── parser.py
│   ├── routers/
│   ├── schemas.py
│   ├── store.py
│   └── versioning.py
├── data/
├── tests/
├── requirements.txt
├── run.py
└── README.md
```

## Setup

### Prerequisites

- Python 3.10+
- pip

### Install dependencies

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Environment variables

Create a .env file in the project root:

```env
LLM_API_KEY=your_groq_api_key_here
GENERATION_STORE_PATH=./generations.json
```

### Initialize the database

```bash
python -c "from app.db import init_db; init_db()"
```

## Run the app

### Start the API server

```bash
uvicorn app.main:app --reload
```

### Run the sample workflow

```bash
python run.py
```

## API overview

- POST /api/ingest: ingest a document and create a new version
- GET /api/documents/{document_name}/sections: list top-level sections
- GET /api/nodes/{node_id}: fetch a node
- GET /api/nodes/{node_id}/children: fetch child nodes
- GET /api/documents/{document_name}/search: search document content
- POST /api/selections: create a selection of nodes
- GET /api/selections/{selection_id}: get selection details
- POST /api/selections/{selection_id}/generate: generate QA cases for a selection
- GET /api/selections/{selection_id}/retrieval: retrieve generated cases and check staleness

## Example workflow

1. Ingest a document.
2. Browse its sections.
3. Create a selection from the relevant nodes.
4. Generate QA cases for that selection.
5. Review the stored generation output.

## Testing

Run the test suite with:

```bash
python -m pytest -q
```

## Recent improvements

- Added regression tests for parser and LLM response normalization
- Fixed schema mismatch between prompt expectations and validation rules
- Corrected the run script so it uses the selection-based generation flow


## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_API_KEY` | API key for LLM provider (Groq) | Required |
| `GENERATION_STORE_PATH` | Path to JSON store for generations | `./generations.json` |

### Database

- **Type**: SQLite (no server setup required)
- **File**: `ct200.db` (created automatically in project root)
- **Connection String**: `sqlite:///./ct200.db`

## API Endpoints (Planned)

The routers directory contains two planned endpoint groups:

### Browse Endpoints (`routers/browse.py`)
- GET `/documents` - List all documents
- GET `/documents/{id}/versions` - List versions of a document
- GET `/versions/{id}/nodes` - Browse nodes in a version
- GET `/nodes/{id}` - Get node details

### Selection Endpoints (`routers/selection.py`)
- POST `/selections` - Create a new selection
- GET `/selections/{id}` - Get selection details
- POST `/selections/{id}/generate` - Generate test cases
- GET `/generations/{id}` - Get generation results

## Development

### Running Tests
```bash
# From the project root
python -m pytest tests/ -v
```

### Common Tasks

**Create tables from scratch**:
```bash
python -c "from app.db import init_db; init_db()"
```

**View database**:
```bash
# Using sqlite3 command line
sqlite3 ct200.db

# Inside SQLite:
.tables
SELECT name FROM sqlite_master WHERE type='table';
```

**Clear database** (WARNING: deletes all data):
```bash
rm ct200.db
python -c "from app.db import init_db; init_db()"
```

## Design Decisions

### Why SQLite?
A 2-3 day assignment doesn't require a separate database server. SQLite demonstrates the storage design is sound while eliminating deployment complexity.

### Why JSON for Generations?
Generations are immutable snapshots with their exact source nodes. A flat JSON store avoids foreign key complexity while preserving the design that could swap to MongoDB later (only `store.py` would change).

### Why Path-Based Node Matching?
- **Not hash-based**: Fails when body text changes (the change we most want to detect)
- **Not fuzzy-matching**: Can silently merge genuinely different sections
- **Path-based**: Simple, deterministic, with clear failure modes (breaks only on heading rename)

### Why Single Retry for LLM?
One malformed response is often transient (extra prose, trailing comma). A second consecutive failure after explicit correction is likely a real capability problem. More retries waste tokens.

## Troubleshooting

### "LLM_API_KEY not set"
Set the environment variable:
```bash
# On Windows (PowerShell)
$env:LLM_API_KEY="your_key"

# On Windows (cmd)
set LLM_API_KEY=your_key

# On macOS/Linux
export LLM_API_KEY="your_key"
```

### Database locked error
Close all other connections to `ct200.db` (check other Python processes, sqlite3 shells, etc.)

### LLMGenerationError - failed validation twice
The LLM is unable to produce valid JSON after a retry. Check:
- API key validity
- Rate limiting (add delays between requests)
- Model availability (confirm Groq endpoint is up)
- The raw output is stored for debugging

### Duplicate logical keys
This should not happen. If it does, check:
- Node creation order in parser
- Document parsing for duplicate heading detection

## Future Enhancements

1. **FastAPI Server**: Full REST API implementation for routers
2. **Fuzzy Matching Secondary Pass**: For renamed nodes with similar body text
3. **MongoDB Backend**: Swap `store.py` to use MongoDB for scalability
4. **Web UI**: Dashboard for document browsing and selection management
5. **Batch Processing**: Queue system for large document ingestions
6. **Metrics**: Track generation success rates and LLM performance

## License

[Add your license here]

## Support

For issues or questions:
1. Check `ct200.db` for data consistency
2. Review `generations.json` for generation history
3. Check `.env` file for missing configuration
4. Run tests: `python -m pytest tests/ -v`
