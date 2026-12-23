# SEAQ

**An Independent Search Engine â€” Built from the Ground Up**

SEAQ is a local-first search engine developed to explore how modern search systems crawl, index, retrieve, and rank web content. It combines traditional information retrieval techniques with semantic search to deliver keyword-based, meaning-based, and hybrid search experiences without depending on external search APIs.

**Created and developed by Asad Yar.**

## Screenshots

### Application Overview

| Homepage | Keyword Search |
|---|---|
| ![SEAQ Homepage](screenshots/01-homepage.png) | ![Keyword Search](screenshots/02-keyword-search.png) |

### Search Capabilities

| Semantic Search | Hybrid Search |
|---|---|
| ![Semantic Search](screenshots/03-semantic-search.png) | ![Hybrid Search](screenshots/04-hybrid-search.png) |

### Administration and API

| Admin Dashboard | API Documentation |
|---|---|
| ![Admin Dashboard](screenshots/05-admin-dashboard.png) | ![API Documentation](screenshots/06-api-documentation.png) |


## Features

- **Web Crawling:** Discovers and collects web pages with configurable crawl depth, page limits, and domain restrictions.
- **Content Extraction:** Processes HTML content into clean, searchable documents.
- **Custom Inverted Index:** Implements term postings, document frequencies, and document length tracking.
- **Multiple Ranking Algorithms:** Supports BM25, TF-IDF, and PageRank.
- **Semantic Search:** Uses locally generated embeddings and cosine similarity to retrieve documents based on meaning.
- **Hybrid Retrieval:** Combines lexical and semantic relevance with optional PageRank scoring.
- **Search Interface:** Provides a responsive interface with ranked results, snippets, and multiple search modes.
- **Admin Dashboard:** Provides administrative controls for managing the search engine.
- **Evaluation Framework:** Supports reproducible experiments and comparisons between retrieval approaches.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| Web Crawling | HTTPX, BeautifulSoup |
| Information Retrieval | Custom Inverted Index, TF-IDF, BM25 |
| Ranking | PageRank, Hybrid Ranking |
| Semantic Search | Sentence Transformers, Vector Search, Cosine Similarity |
| Testing | Pytest |
| API Documentation | FastAPI, OpenAPI |

## Search Modes

| Mode | Description |
|---|---|
| `keyword` | BM25-based lexical retrieval |
| `tfidf` | TF-IDF-based document ranking |
| `semantic` | Embedding-based similarity search |
| `hybrid` | Combined lexical and semantic retrieval |
| `hybrid_pagerank` | Hybrid retrieval with PageRank scoring |

## Getting Started

### Requirements

- Python 3.10+
- Node.js and npm
- Windows PowerShell

### Installation

Clone the repository:

```powershell
git clone https://github.com/ASAD1960/SEAQ.git
cd SEAQ
```

Install dependencies and initialize the sample environment:

```powershell
.\setup.ps1
```

Start the backend and frontend:

```powershell
.\run-dev.ps1
```

### Application Access

| Service | URL |
|---|---|
| Search Interface | http://localhost:3000 |
| Admin Dashboard | http://localhost:3000/admin |
| API Documentation | http://localhost:8000/docs |

The included sample corpus contains 12 documents, allowing you to explore search functionality immediately after setup.

## Admin Configuration

The admin dashboard uses a configurable authentication token.

```env
SEAQ_ADMIN_TOKEN=your-secure-token
```

The development launcher automatically configures a development token.

## Optional Semantic Search

SEAQ supports local semantic search through sentence-transformer embeddings.

Install the optional dependencies:

```powershell
backend\.venv\Scripts\pip install -r backend\requirements-semantic.txt
```

Generate document embeddings and rebuild the index:

```powershell
cd backend
.\.venv\Scripts\python -m scripts.build_index --embeddings
```

The embedding model is downloaded once and can subsequently be used locally.

## Development and Testing

Run the automated backend test suite:

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q
```

### Common Commands

| Task | Command |
|---|---|
| Crawl a permitted website | `python -m scripts.crawl https://example.org --max-pages 50` |
| Rebuild search index | `python -m scripts.build_index` |
| Run evaluation sweep | `python -m scripts.evaluate --sweep` |
| Run backend tests | `python -m pytest -q` |

Run these commands from the `backend` directory.

## Project Structure

```text
SEAQ/
|-- backend/
|   |-- app/
|   |   |-- api/             # Search and administration endpoints
|   |   |-- crawler/         # Crawling, URL management and extraction
|   |   |-- indexing/        # Custom inverted index
|   |   |-- processing/      # Tokenization and text processing
|   |   |-- ranking/         # BM25, TF-IDF, PageRank and fusion
|   |   |-- search/          # Retrieval engine and result generation
|   |   |-- semantic/        # Embeddings and vector search
|   |   |-- config.py
|   |   |-- db.py
|   |   -- main.py
|   |-- scripts/             # Crawling, indexing and evaluation
|   |-- tests/               # Automated test suite
|   -- data/                # Local database and sample corpus
|-- frontend/
|   |-- app/                 # Next.js application routes
|   |-- components/          # Reusable interface components
|   -- public/              # Static assets
|-- screenshots/          # Project screenshots
|-- docs/
|   |-- ARCHITECTURE.md
|   -- EVALUATION.md
|-- setup.ps1
|-- run-dev.ps1
-- README.md

```

## Search Architecture

SEAQ follows a modular search pipeline:

1. **Crawling:** Collects permitted web pages.
2. **Extraction:** Converts HTML into clean document content.
3. **Processing:** Tokenizes and normalizes text.
4. **Indexing:** Builds and maintains the inverted index.
5. **Retrieval:** Finds candidate documents using the selected search mode.
6. **Ranking:** Scores and orders results using relevance algorithms.
7. **Presentation:** Delivers ranked results through the FastAPI backend to the Next.js interface.

## Responsible Crawling

SEAQ incorporates safeguards for responsible web crawling:

- Respects `robots.txt` directives.
- Uses configurable request delays.
- Restricts crawling to permitted seed domains.
- Blocks private and loopback network addresses.
- Enforces page-size and crawl limits.
- Protects administrative endpoints with token authentication.

Only crawl websites that permit automated access.

## Evaluation and Research

SEAQ includes an evaluation framework for comparing retrieval configurations and ranking approaches.

The included relevance judgments are a small experimental dataset designed around the sample corpus. Meaningful comparative conclusions require a larger representative corpus and independently prepared relevance judgments.

For evaluation methodology and instructions, see [docs/EVALUATION.md](docs/EVALUATION.md).

## Author

**Asad Yar**

Creator and Developer of SEAQ.

GitHub: [ASAD1960](https://github.com/ASAD1960)

## License

See [LICENSE](LICENSE) for licensing information.
