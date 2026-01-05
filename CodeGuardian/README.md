# CodeGuardian

**Local RAG-Based Code Security Audit Assistant**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

CodeGuardian is a powerful CLI tool that analyzes your source code locally using AST-based chunking and performs security audits through a completely local LLM (Ollama). No data is sent to external APIs - everything runs on your local machine.

## Features

- **AST-Based Code Chunking**: Intelligent function/class-level chunking using tree-sitter
- **Local RAG System**: Vector-based semantic search with ChromaDB
- **100% Offline**: Runs completely locally using Ollama - no external API calls
- **Security-Focused**: Analysis based on OWASP Top 10 and CWE standards
- **Smart Caching**: SHA-256 hash-based change tracking to avoid re-processing unchanged files
- **Multi-Language Support**: Python, JavaScript, TypeScript, Java, C/C++, PHP
- **User-Friendly CLI**: Colorful and interactive terminal interface with Rich

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Basic Commands](#basic-commands)
  - [Advanced Usage](#advanced-usage)
- [Project Structure](#project-structure)
- [Technical Details](#technical-details)
- [Supported Languages](#supported-languages)
- [Privacy & Security](#privacy--security)
- [Contributing](#contributing)
- [License](#license)

## Requirements

## Requirements

### Software Requirements
- **Python 3.10 or higher**
- **[Ollama](https://ollama.ai/)** (for local LLM)
- **Git** (for cloning the repository)

### Ollama Model Setup

First, install and set up Ollama models:

```bash
# Download the LLM model (choose one)
ollama pull llama3.2:3b          # Lighter, faster
ollama pull deepseek-coder-v2    # Better for code analysis

# Download the embedding model
ollama pull nomic-embed-text

# Start Ollama server
ollama serve
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/codeguardian.git
cd codeguardian
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Verify Installation

```bash
python main.py --help
```

## Configuration

You can customize settings by creating a `.env` file in the project root:

```env
# Ollama Configuration
CODEGUARDIAN_OLLAMA_BASE_URL=http://localhost:11434
CODEGUARDIAN_OLLAMA_MODEL=llama3.2:3b
CODEGUARDIAN_OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Database Configuration
CODEGUARDIAN_CHROMA_PERSIST_DIRECTORY=.codeguardian/chroma_db
CODEGUARDIAN_CHROMA_COLLECTION_NAME=code_analysis_collection

# Analysis Configuration
CODEGUARDIAN_MAX_FILE_SIZE_MB=5
CODEGUARDIAN_RETRIEVAL_K=5
CODEGUARDIAN_TEMPERATURE=0.1
```

## Usage

### Basic Commands

#### 1. Scan a Codebase

Scan a directory or file and add it to the vector database:

```bash
# Scan a directory
python main.py scan ./my-project

# Scan a single file
python main.py scan ./app.py

# Force rescan (ignore cache)
python main.py scan ./my-project --force
```

#### 2. Security Audit

Perform security analysis on your codebase:

```bash
# General security audit
python main.py audit "Are there any SQL Injection vulnerabilities?"

# Audit a specific file
python main.py audit "Find security issues" --file ./auth.py

# Search for specific vulnerability types
python main.py audit "Find XSS vulnerabilities and provide recommendations"
```

#### 3. Quick Scan

Quickly scan a single file for security issues:

```bash
python main.py quick-scan ./app.py
```

#### 4. Code Explanation

Get detailed explanations of code:

```bash
# Explain a function
python main.py explain "What does the authenticate function do?"

# Explain a file
python main.py explain "Explain all functions in this file" --file ./utils.py
```

#### 5. Comprehensive Report

Generate a detailed security report for the entire codebase:

```bash
python main.py report
```

#### 6. Statistics

View system and database statistics:

```bash
python main.py stats
```

#### 7. Clear Database

Clear the vector database and cache:

```bash
python main.py clear-db --yes
```

### Advanced Usage

#### Analyzing Multiple Files

```bash
# Scan entire project
python main.py scan ./src

# Quick scan multiple files
for file in src/*.py; do python main.py quick-scan "$file"; done
```

#### Custom Queries

```bash
# Look for specific patterns
python main.py audit "Find hardcoded credentials and API keys"

# Check for specific CWE
python main.py audit "Analyze for CWE-89 SQL Injection vulnerabilities"

# Business logic security
python main.py audit "Check for authentication bypass vulnerabilities"
```

## Project Structure

```
codeguardian/
├── main.py                  # CLI main application
├── config.py                # Configuration module
├── requirements.txt         # Python dependencies
├── README.md                # Documentation
├── .gitignore              # Git ignore rules
├── core/
│   ├── __init__.py
│   ├── ingestor.py         # AST-based code chunking
│   ├── vector_store.py     # ChromaDB vector database
│   └── auditor.py          # RAG and security analysis
├── utils/
│   ├── __init__.py
│   └── cache_manager.py    # SHA-256 cache system
└── .codeguardian/           # Data directory (auto-created)
    ├── chroma_db/          # ChromaDB data
    └── file_cache.json     # File hash cache
```

## Technical Details

### AST-Based Chunking

CodeGuardian uses tree-sitter instead of traditional character-based chunking:
- Parses functions as separate chunks
- Preserves class definitions
- Adds line number and file path metadata
- Language-aware parsing (Python, JavaScript, Java, C/C++, PHP)

### RAG (Retrieval-Augmented Generation) Flow

1. User submits a security query
2. Query is converted to embeddings
3. Most relevant code chunks are retrieved from ChromaDB (semantic search)
4. Retrieved chunks are provided as context to the LLM
5. LLM performs security analysis and generates detailed report

### Security Audit Criteria

CodeGuardian analyzes code for:

- **Injection Flaws**: SQL, Command, XSS, LDAP (CWE-89, CWE-78, CWE-79)
- **Authentication**: Weak auth, hardcoded credentials (CWE-287, CWE-306)
- **Sensitive Data Exposure**: Unencrypted data, log leakage (CWE-200, CWE-311)
- **Cryptography**: Weak algorithms, improper implementations (CWE-327, CWE-328)
- **Deserialization**: Unsafe pickle, eval usage (CWE-502)
- **Path Traversal**: File path manipulation (CWE-22)
- **Race Conditions**: TOCTOU vulnerabilities (CWE-362, CWE-367)
- **Resource Management**: DoS risks (CWE-400)
- **Business Logic Errors**: Logical security flaws

## Supported Languages

| Language | Extensions | AST Support |
|----------|-----------|-------------|
| Python | `.py` | Full |
| JavaScript | `.js` | Full |
| TypeScript | `.ts` | Full |
| Java | `.java` | Full |
| C/C++ | `.c`, `.cpp`, `.h`, `.hpp` | Full |
| PHP | `.php` | Regex-based fallback |

## Privacy & Security

- **100% Local**: No code is sent to external services
- **Offline Operation**: No internet connection required
- **Data Control**: All data stays on your local machine
- **Open Source LLM**: Uses Ollama for secure, local inference

## Example Output

### Scanning a Project

```bash
$ python main.py scan ./my-app

╭──────────────────────────────────╮
│ CodeGuardian - Starting Code Scan │
╰──────────────────────────────────╯

Scanning files: ./my-app
15 files found.

8 files skipped (unchanged, from cache)
7 files to be processed...

  auth.py
  database.py
  api.py
  ...

Scan completed!
   Processed files: 7
   Total chunks: 42
   Vector DB: .codeguardian/chroma_db
```

### Security Audit

```bash
$ python main.py audit "Are there SQL Injection vulnerabilities?"

╭────────────────────────────────╮
│ Starting Security Audit        │
╰────────────────────────────────╯

[SEARCH] Starting security audit...
Query: Are there SQL Injection vulnerabilities?

[FOUND] 5 relevant code chunks found.

[LLM] Analyzing...

================================================================================
**Severity**: CRITICAL
**CWE-ID**: CWE-89 (SQL Injection)
**Location**: database.py:45-52
**Description**: User input is directly concatenated into SQL query...

**Vulnerable Code**:
```python
query = f"SELECT * FROM users WHERE id = {user_id}"
cursor.execute(query)
```

**Impact**: Attackers can execute arbitrary SQL commands, potentially accessing
or modifying sensitive data, bypassing authentication, or compromising the
entire database.

**Recommendation**: Use parameterized queries to prevent SQL injection:
```python
query = "SELECT * FROM users WHERE id = ?"
cursor.execute(query, (user_id,))
```
================================================================================
```

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama
# Windows: Restart from system tray
# Linux/Mac: killall ollama && ollama serve
```

### Tree-sitter Installation Issues

```bash
# Reinstall tree-sitter packages
pip uninstall tree-sitter tree-sitter-python tree-sitter-javascript
pip install tree-sitter tree-sitter-python tree-sitter-javascript
```

### ChromaDB Issues

```bash
# Clear and reinitialize database
python main.py clear-db --yes
python main.py scan ./your-project
```

## Performance Tips

1. **Use selective scanning**: Scan specific directories instead of entire projects
2. **Leverage caching**: Don't use `--force` unless necessary
3. **Adjust retrieval_k**: Lower values = faster queries (edit in config.py)
4. **Use appropriate models**: `llama3.2:3b` is faster, `deepseek-coder-v2` is more accurate
5. **Exclude unnecessary directories**: Add them to .gitignore-like patterns

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

### Development Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/codeguardian.git
cd codeguardian

# Create development environment
python -m venv venv
source venv/bin/activate  # or .\venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Run tests (if available)
pytest tests/
```

### Code Style

We use `black` for code formatting and `flake8` for linting:

```bash
black .
flake8 --max-line-length=100
```

### Pull Request Process

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Roadmap

- [ ] Support for more languages (Ruby, Go, Rust)
- [ ] Web interface for easier interaction
- [ ] Integration with CI/CD pipelines
- [ ] Custom security rules engine
- [ ] Report export (PDF, HTML, JSON)
- [ ] Multi-model support (switch between different LLMs)
- [ ] Interactive fix suggestions
- [ ] Incremental scanning (watch mode)
- [ ] GitHub Actions integration
- [ ] VS Code extension

## Known Limitations

- PHP support uses regex-based parsing (less accurate than AST)
- Large files (>5MB) are skipped by default
- Requires Ollama to be running locally
- Analysis quality depends on the LLM model used

## FAQ

**Q: Why use local LLM instead of cloud APIs?**
A: Privacy and security. Your code never leaves your machine, and you have full control over the analysis process.

**Q: How accurate is the security analysis?**
A: Accuracy depends on the LLM model used. Larger models like `deepseek-coder-v2` provide better results but require more resources.

**Q: Can I use this in production?**
A: Yes, but always review the findings manually. This tool is meant to assist, not replace, human security experts.

**Q: Does it work offline?**
A: Yes, once Ollama models are downloaded, no internet connection is required.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

Special thanks to these amazing open-source projects:

- [Ollama](https://ollama.ai/) - Local LLM inference engine
- [LangChain](https://langchain.com/) - RAG and LLM orchestration framework
- [ChromaDB](https://www.trychroma.com/) - Embedding database
- [tree-sitter](https://tree-sitter.github.io/) - Incremental parsing library
- [Typer](https://typer.tiangolo.com/) - Modern CLI framework
- [Rich](https://rich.readthedocs.io/) - Beautiful terminal output

## Support

For issues, questions, or suggestions:
- Open an [issue](https://github.com/yourusername/codeguardian/issues)
- Check the [documentation](https://github.com/yourusername/codeguardian/wiki)
- Star the repo if you find it useful!

## Citation

If you use CodeGuardian in your research or project, please cite:

```bibtex
@software{codeguardian2026,
  author = {HeavyBlue},
  title = {CodeGuardian: Local RAG-Based Code Security Audit Assistant},
  year = {2026},
  url = {https://github.com/HeavyBlue/codeguardian}
}
```

---

**CodeGuardian - Secure Your Code, Locally!**
