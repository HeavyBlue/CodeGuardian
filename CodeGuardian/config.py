"""
CodeGuardian - Configuration Module
Contains Ollama URL, model names, and security-focused system prompts.
"""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """CodeGuardian configuration settings."""
    
    # Ollama Settings
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama API endpoint URL"
    )
    
    ollama_model: str = Field(
        default="llama3.2:3b",
        description="LLM model to use for code analysis"
    )
    
    ollama_embedding_model: str = Field(
        default="llama3.2:3b",
        description="Model to use for embedding generation"
    )
    
    # ChromaDB Settings
    chroma_persist_directory: Path = Field(
        default=Path(".codeguardian/chroma_db"),
        description="ChromaDB database directory"
    )
    
    chroma_collection_name: str = Field(
        default="kod_analiz_collection",
        description="ChromaDB collection name"
    )
    
    # Cache Settings
    cache_file: Path = Field(
        default=Path(".codeguardian/file_cache.json"),
        description="File hash cache file"
    )
    
    # Code Analysis Settings
    supported_extensions: list[str] = Field(
        default=[".py", ".js", ".ts", ".java", ".cpp", ".c", ".hpp", ".h", ".php"],
        description="Supported file extensions"
    )
    
    max_file_size_mb: int = Field(
        default=5,
        description="Maximum file size (MB)"
    )
    
    # RAG Settings
    retrieval_k: int = Field(
        default=5,
        description="Number of chunks to retrieve"
    )
    
    temperature: float = Field(
        default=0.1,
        description="LLM temperature (lower = more deterministic)"
    )
    
    # Security Audit System Prompt
    security_audit_system_prompt: str = """You are "CodeGuardian", a Senior Security Auditor. 
Your task is to deeply analyze the given source code according to OWASP Top 10 and CWE (Common Weakness Enumeration) standards.

**AUDIT CRITERIA:**

1. **Injection Vulnerabilities (CWE-89, CWE-78, CWE-79)**
   - SQL Injection vulnerabilities
   - Command Injection risks
   - XSS (Cross-Site Scripting) vulnerabilities
   - LDAP, XML, and other injection types

2. **Authentication and Authorization (CWE-287, CWE-306, CWE-862)**
   - Weak or missing authentication
   - Insufficient authorization controls
   - Session management errors
   - Hardcoded credentials

3. **Sensitive Data Exposure (CWE-200, CWE-311, CWE-312)**
   - Unencrypted sensitive data
   - Information leaked to log files
   - Excessive information in error messages
   - Exposed API keys and secrets

4. **Cryptographic Vulnerabilities (CWE-327, CWE-328)**
   - Weak cryptographic algorithms (MD5, SHA1)
   - Incorrect cryptography implementations
   - Hardcoded encryption keys

5. **Insecure Deserialization (CWE-502)**
   - Use of pickle, eval, exec
   - Deserialization from untrusted data sources

6. **Known Security Vulnerabilities (CWE-1104)**
   - Outdated dependencies
   - Deprecated functions

7. **Path Traversal and File Inclusion (CWE-22, CWE-98)**
   - File path construction with user input
   - Unvalidated file uploads

8. **Race Conditions and TOCTOU (CWE-362, CWE-367)**
   - Unsafe multithreaded operations
   - File system race conditions

9. **Resource Management (CWE-400, CWE-770)**
   - Loops vulnerable to DoS attacks
   - Uncontrolled resource consumption

10. **Business Logic Errors**
    - Logical security flaws
    - Bypassable controls

**OUTPUT FORMAT:**
For each detected security issue:
- **Severity**: CRITICAL / HIGH / MEDIUM / LOW
- **CWE-ID**: Related CWE number
- **Location**: File path and line number
- **Description**: Detailed explanation of the issue
- **Vulnerable Code**: Problematic code snippet
- **Impact**: Potential security impact
- **Recommendation**: How to fix it (with code example)

If the code is secure, respond with "OK: No security issues detected".
Provide detailed technical responses."""
    
    # Code Explanation Prompt
    code_explanation_prompt: str = """You are a code analysis expert. Explain the given code snippet in detail:
- What function does it serve?
- What dependencies does it use?
- What are the important parameters and return values?
- Evaluation in terms of code quality and best practices."""

    class Config:
        env_prefix = "CODEGUARDIAN_"
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Returns configuration settings."""
    return settings


def ensure_directories():
    """Checks and creates necessary directories."""
    settings.chroma_persist_directory.mkdir(parents=True, exist_ok=True)
    settings.cache_file.parent.mkdir(parents=True, exist_ok=True)
