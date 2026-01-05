"""
CodeGuardian - Security Audit Module
Performs RAG chain and security analysis using LangChain.
"""

from typing import List, Dict, Optional

try:
    from langchain_ollama import Ollama, OllamaEmbeddings
except ImportError:
    from langchain_community.llms import Ollama
    from langchain_community.embeddings import OllamaEmbeddings

from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.callbacks.manager import CallbackManager
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
from langchain.schema import Document
from core.vector_store import VectorStore
from config import settings


class SecurityAuditor:
    """RAG-based security audit assistant."""
    
    def __init__(self, vector_store: VectorStore):
        """
        Args:
            vector_store: VectorStore instance
        """
        self.vector_store = vector_store
        self.llm = None
        self.embeddings = None
        self._initialize_llm()
    
    def _initialize_llm(self):
        """Initializes Ollama LLM."""
        try:
            # Callback manager - for streaming output to terminal
            callback_manager = CallbackManager([StreamingStdOutCallbackHandler()])
            
            self.llm = Ollama(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
                temperature=settings.temperature,
                callback_manager=callback_manager,
                verbose=False
            )
            
            self.embeddings = OllamaEmbeddings(
                base_url=settings.ollama_base_url,
                model=settings.ollama_embedding_model
            )
            
            print(f"OK: LLM initialized: {settings.ollama_model}")
        
        except Exception as e:
            print(f"ERROR: LLM initialization error: {e}")
            print("NOTE: Make sure Ollama is running: ollama serve")
            raise
    
    def _create_security_audit_prompt(self) -> PromptTemplate:
        """Creates prompt template for security audit."""
        template = f"""{settings.security_audit_system_prompt}

**CONTEXT (Related Code Snippets):**
{{context}}

**USER QUERY:**
{{question}}

**DETAILED SECURITY ANALYSIS:**
"""
        
        return PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
    
    def _create_code_explanation_prompt(self) -> PromptTemplate:
        """Creates prompt template for code explanation."""
        template = f"""{settings.code_explanation_prompt}

**CODE SNIPPET:**
{{context}}

**QUESTION:**
{{question}}

**EXPLANATION:**
"""
        
        return PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
    
    def audit_code(
        self, 
        query: str, 
        file_path: Optional[str] = None,
        verbose: bool = True
    ) -> str:
        """
        Performs code security audit.
        
        Args:
            query: Audit query (e.g., "Find security vulnerabilities in this file")
            file_path: Audit for a specific file (None for entire codebase)
            verbose: Detailed output
            
        Returns:
            Audit report
        """
        if verbose:
            print(f"\n[SCAN] Starting security audit...")
            print(f"Query: {query}\n")
        
        # Get relevant chunks
        if file_path:
            relevant_chunks = self.vector_store.get_by_file(file_path)
        else:
            relevant_chunks = self.vector_store.search(query, n_results=settings.retrieval_k)
        
        if not relevant_chunks:
            return "WARNING: No relevant code snippets found. Please scan the codebase first using the 'scan' command."
        
        if verbose:
            print(f"[FOUND] {len(relevant_chunks)} relevant code snippets found.\n")
        
        # Create context
        context_parts = []
        for idx, chunk in enumerate(relevant_chunks, 1):
            metadata = chunk.get('metadata', {})
            content = chunk.get('content', '')
            
            context_parts.append(
                f"--- Code Snippet {idx} ---\n"
                f"File: {metadata.get('file_path', 'N/A')}\n"
                f"Function/Class: {metadata.get('name', 'N/A')}\n"
                f"Lines: {metadata.get('start_line', 'N/A')}-{metadata.get('end_line', 'N/A')}\n"
                f"Language: {metadata.get('language', 'N/A')}\n\n"
                f"```{metadata.get('language', '')}\n{content}\n```\n"
            )
        
        context = "\n".join(context_parts)
        
        # Prompt template
        prompt_template = self._create_security_audit_prompt()
        prompt = prompt_template.format(context=context, question=query)
        
        # LLM call
        try:
            if verbose:
                print("[LLM] Analyzing...\n")
                print("=" * 80)
            
            response = self.llm.invoke(prompt)
            
            if verbose:
                print("\n" + "=" * 80)
            
            return response
        
        except Exception as e:
            error_msg = f"ERROR: LLM call error: {e}"
            print(error_msg)
            return error_msg
    
    def explain_code(
        self, 
        query: str, 
        file_path: Optional[str] = None
    ) -> str:
        """
        Explains code.
        
        Args:
            query: Explanation query
            file_path: Specific file
            
        Returns:
            Code explanation
        """
        print(f"\n[EXPLANATION] Explaining code...")
        print(f"Query: {query}\n")
        
        # Relevant chunks
        if file_path:
            relevant_chunks = self.vector_store.get_by_file(file_path)
        else:
            relevant_chunks = self.vector_store.search(query, n_results=3)
        
        if not relevant_chunks:
            return "WARNING: No relevant code snippets found."
        
        # Context
        context_parts = []
        for chunk in relevant_chunks:
            metadata = chunk.get('metadata', {})
            content = chunk.get('content', '')
            
            context_parts.append(
                f"File: {metadata.get('file_path', 'N/A')}\n"
                f"```{metadata.get('language', '')}\n{content}\n```\n"
            )
        
        context = "\n".join(context_parts)
        
        # Prompt
        prompt_template = self._create_code_explanation_prompt()
        prompt = prompt_template.format(context=context, question=query)
        
        # LLM
        try:
            print("[LLM] Explaining...\n")
            print("=" * 80)
            
            response = self.llm.invoke(prompt)
            
            print("\n" + "=" * 80)
            return response
        
        except Exception as e:
            error_msg = f"ERROR: LLM error: {e}"
            print(error_msg)
            return error_msg
    
    def quick_scan_file(self, file_path: str) -> str:
        """
        Quick security scan of a specific file.
        
        Args:
            file_path: File path to scan
            
        Returns:
            Quick scan report
        """
        query = (
            f"Perform a detailed analysis of all potential security vulnerabilities, weaknesses, and "
            f"insecure code practices in this file according to OWASP Top 10 and CWE standards. "
            f"Report each finding with Severity, CWE-ID, Location, Description, Impact, and Recommendation."
        )
        
        return self.audit_code(query=query, file_path=file_path, verbose=True)
    
    def analyze_vulnerability(self, vulnerability_type: str) -> str:
        """
        Searches for a specific vulnerability type in the codebase.
        
        Args:
            vulnerability_type: Vulnerability type (e.g., "SQL Injection", "XSS")
            
        Returns:
            Vulnerability analysis report
        """
        query = (
            f"Search the codebase in detail for security vulnerabilities and weaknesses of type {vulnerability_type}. "
            f"Report each finding with location and remediation recommendations."
        )
        
        return self.audit_code(query=query, file_path=None, verbose=True)
    
    def generate_security_report(self) -> Dict:
        """
        Generates comprehensive security report for entire codebase.
        
        Returns:
            Report dictionary
        """
        print("\n[REPORT] Generating comprehensive security report...\n")
        
        # Basic security categories
        categories = [
            "Injection attacks (SQL, Command, XSS)",
            "Authentication and authorization vulnerabilities",
            "Sensitive data exposure and cryptography errors",
            "Insecure deserialization and code execution",
            "Hardcoded credentials and secrets"
        ]
        
        report = {
            'timestamp': str(settings.cache_file.parent / 'report_timestamp.txt'),
            'categories': {}
        }
        
        for category in categories:
            print(f"\n[ANALYSIS] Analyzing: {category}")
            result = self.analyze_vulnerability(category)
            report['categories'][category] = result
        
        return report
