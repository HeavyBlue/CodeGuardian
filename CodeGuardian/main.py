#!/usr/bin/env python3
"""
CodeGuardian - Local RAG-Based Code Security Audit Assistant
CLI Main Application
"""

import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from config import settings, ensure_directories
from core.ingestor import CodeIngestor
from core.vector_store import VectorStore
from core.auditor import SecurityAuditor
from utils.cache_manager import CacheManager


# Create Typer app
app = typer.Typer(
    name="codeguardian",
    help="CodeGuardian - Local RAG-Based Code Security Audit Assistant",
    add_completion=False
)

# Rich console
console = Console()


def initialize_components():
    """Initializes system components."""
    ensure_directories()
    
    cache_manager = CacheManager()
    ingestor = CodeIngestor()
    vector_store = VectorStore()
    auditor = SecurityAuditor(vector_store)
    
    return cache_manager, ingestor, vector_store, auditor


@app.command()
def scan(
    path: str = typer.Argument(..., help="File or directory path to scan"),
    force: bool = typer.Option(False, "--force", "-f", help="Ignore cache and rescan all files"),
    verbose: bool = typer.Option(True, "--verbose", "-v", help="Verbose output")
):
    """
    Scans source code in the specified directory or file and adds to vector database.
    
    Example usage:
    
        codeguardian scan ./my-project
        
        codeguardian scan ./app.py --force
    """
    console.print(Panel.fit(
        "[bold cyan]CodeGuardian - Starting Code Scan[/bold cyan]",
        border_style="cyan"
    ))
    
    try:
        # Initialize components
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        # Resolve path
        target_path = Path(path).resolve()
        
        if not target_path.exists():
            console.print(f"[bold red]ERROR: Path not found: {target_path}[/bold red]")
            raise typer.Exit(code=1)
        
        # Discover files
        console.print(f"\nScanning files: [cyan]{target_path}[/cyan]")
        files = ingestor.discover_files(target_path)
        
        if not files:
            console.print("[yellow]WARNING: No supported source code files found.[/yellow]")
            console.print(f"Supported extensions: {', '.join(settings.supported_extensions)}")
            raise typer.Exit(code=0)
        
        console.print(f"{len(files)} files found.\n")
        
        # Cache check
        if not force:
            files_to_process = cache_manager.get_files_to_process(files)
            skipped = len(files) - len(files_to_process)
            
            if skipped > 0:
                console.print(f"{skipped} files skipped (unchanged, from cache)")
            
            files = files_to_process
        
        if not files:
            console.print("[green]All files are up to date, no processing needed.[/green]")
            raise typer.Exit(code=0)
        
        console.print(f"{len(files)} files to be processed...\n")
        
        # Process files
        total_chunks = 0
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Processing...", total=len(files))
            
            for file_path in files:
                if verbose:
                    console.print(f"  {file_path.name}")
                
                # Parse
                chunks = ingestor.parse_file(file_path)
                
                if chunks:
                    # Add to vector DB
                    vector_store.add_chunks(chunks)
                    total_chunks += len(chunks)
                    
                    # Add to cache
                    cache_manager.mark_file_processed(
                        file_path,
                        metadata={'chunks': len(chunks)}
                    )
                
                progress.update(task, advance=1)
        
        # Summary
        console.print(f"\n[bold green]Scan completed![/bold green]")
        console.print(f"   Processed files: {len(files)}")
        console.print(f"   Total chunks: {total_chunks}")
        console.print(f"   Vector DB: {settings.chroma_persist_directory}")
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        if verbose:
            raise
        raise typer.Exit(code=1)


@app.command()
def audit(
    query: str = typer.Argument(..., help="Security audit query"),
    file: Optional[str] = typer.Option(None, "--file", "-f", help="Audit a specific file"),
):
    """
    Performs security audit on the codebase.
    
    Example usage:
    
        codeguardian audit "Are there any SQL Injection vulnerabilities in this project?"
        
        codeguardian audit "Find security vulnerabilities" --file ./app.py
    """
    console.print(Panel.fit(
        "[bold yellow]Starting Security Audit[/bold yellow]",
        border_style="yellow"
    ))
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        # Perform audit
        result = auditor.audit_code(query=query, file_path=file)
        
        console.print(f"\n[bold green]Audit Report:[/bold green]")
        console.print(result)
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def quick_scan(
    file: str = typer.Argument(..., help="File path to quick scan")
):
    """
    Quickly scans a specific file for security vulnerabilities.
    
    Example usage:
    
        codeguardian quick-scan ./app.py
    """
    console.print(Panel.fit(
        "[bold magenta]Quick Security Scan[/bold magenta]",
        border_style="magenta"
    ))
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        file_path = str(Path(file).resolve())
        result = auditor.quick_scan_file(file_path)
        
        console.print(f"\n[bold green]Scan Result:[/bold green]")
        console.print(result)
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def explain(
    query: str = typer.Argument(..., help="Code/function to explain"),
    file: Optional[str] = typer.Option(None, "--file", "-f", help="Specific file"),
):
    """
    Explains code snippets.
    
    Example usage:
    
        codeguardian explain "What does the authenticate function do?"
        
        codeguardian explain "Explain all functions in this file" --file ./auth.py
    """
    console.print(Panel.fit(
        "[bold blue]Code Explanation[/bold blue]",
        border_style="blue"
    ))
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        result = auditor.explain_code(query=query, file_path=file)
        
        console.print(f"\n[bold green]Explanation:[/bold green]")
        console.print(result)
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def report():
    """
    Generates comprehensive security report for the entire codebase.
    
    Example usage:
    
        codeguardian report
    """
    console.print(Panel.fit(
        "[bold cyan]Generating Comprehensive Security Report[/bold cyan]",
        border_style="cyan"
    ))
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        report_data = auditor.generate_security_report()
        
        console.print("\n[bold green]Report generated![/bold green]")
        
        for category, result in report_data['categories'].items():
            console.print(f"\n[bold yellow]{category}[/bold yellow]")
            console.print(result)
            console.print("\n" + "="*80 + "\n")
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def stats():
    """
    Shows system and database statistics.
    
    Example usage:
    
        codeguardian stats
    """
    console.print(Panel.fit(
        "[bold cyan]System Statistics[/bold cyan]",
        border_style="cyan"
    ))
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        # Cache stats
        cache_stats = cache_manager.get_cache_stats()
        
        # Vector DB stats
        db_stats = vector_store.get_collection_stats()
        
        # Create table
        table = Table(title="CodeGuardian Statistics")
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")
        
        table.add_row("Cached Files", str(cache_stats.get('total_files', 0)))
        table.add_row("Total File Size", f"{cache_stats.get('total_size_bytes', 0) / 1024 / 1024:.2f} MB")
        table.add_row("Vector DB Chunks", str(db_stats.get('total_chunks', 0)))
        table.add_row("Collection Name", db_stats.get('collection_name', 'N/A'))
        table.add_row("Persist Directory", db_stats.get('persist_directory', 'N/A'))
        table.add_row("Ollama Model", settings.ollama_model)
        table.add_row("Embedding Model", settings.ollama_embedding_model)
        
        console.print(table)
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def clear_db(
    confirm: bool = typer.Option(False, "--yes", "-y", help="Clear without confirmation")
):
    """
    Clears vector database and cache.
    
    Example usage:
    
        codeguardian clear-db
        
        codeguardian clear-db --yes
    """
    if not confirm:
        confirm = typer.confirm("WARNING: All vector database and cache will be deleted. Continue?")
        
        if not confirm:
            console.print("[yellow]Operation cancelled.[/yellow]")
            raise typer.Exit(code=0)
    
    try:
        cache_manager, ingestor, vector_store, auditor = initialize_components()
        
        # Clear
        vector_store.clear_all()
        cache_manager.clear_cache()
        
        console.print("[bold green]Database and cache cleared![/bold green]")
        
    except Exception as e:
        console.print(f"[bold red]ERROR: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def version():
    """
    Shows version information.
    """
    console.print(Panel.fit(
        "[bold cyan]CodeGuardian v1.0.0[/bold cyan]\n"
        "Local RAG-Based Code Security Audit Assistant\n\n"
        "[dim]Python 3.10+ | LangChain | ChromaDB | Ollama[/dim]",
        border_style="cyan"
    ))


def main():
    """Main entry point."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]WARNING: Operation cancelled by user.[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
