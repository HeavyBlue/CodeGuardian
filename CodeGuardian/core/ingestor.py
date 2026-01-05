"""
CodeGuardian - Code Ingestion and AST Parsing Module
Performs AST-based function/class parsing using tree-sitter.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import tree_sitter_python as tspython
import tree_sitter_javascript as tsjavascript
import tree_sitter_java as tsjava
import tree_sitter_cpp as tscpp
try:
    import tree_sitter_php as tsphp
    HAS_PHP = True
except ImportError:
    HAS_PHP = False
    tsphp = None
from tree_sitter import Language, Parser, Node
from config import settings


@dataclass
class CodeChunk:
    """Code chunk data model."""
    content: str
    chunk_type: str  # 'function', 'class', 'method', 'file'
    name: str
    file_path: str
    start_line: int
    end_line: int
    language: str
    metadata: Dict = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class CodeIngestor:
    """Reads source code files and performs AST-based chunking."""
    
    # tree-sitter language settings
    LANGUAGE_PARSERS = {
        '.py': ('python', tspython),
        '.js': ('javascript', tsjavascript),
        '.ts': ('typescript', tsjavascript),  # TypeScript also uses JavaScript parser
        '.java': ('java', tsjava),
        '.cpp': ('cpp', tscpp),
        '.c': ('cpp', tscpp),
        '.hpp': ('cpp', tscpp),
        '.h': ('cpp', tscpp),
    }
    
    # Add PHP if available
    if HAS_PHP and tsphp:
        LANGUAGE_PARSERS['.php'] = ('php', tsphp)
    
    def __init__(self):
        """Initializes language parsers."""
        self.parsers: Dict[str, Parser] = {}
        self._initialize_parsers()
    
    def _initialize_parsers(self):
        """Creates tree-sitter parser for each supported language."""
        for ext, (lang_name, lang_module) in self.LANGUAGE_PARSERS.items():
            if lang_name not in self.parsers:
                try:
                    # New API: language() function
                    if hasattr(lang_module, 'language'):
                        language = Language(lang_module.language())
                    # Alternative: LANGUAGE constant
                    elif hasattr(lang_module, 'LANGUAGE'):
                        language = lang_module.LANGUAGE
                    # Special case for PHP
                    elif lang_name == 'php' and hasattr(lang_module, 'Language'):
                        language = lang_module.Language()
                    else:
                        print(f"WARNING: Language object not found for {lang_name}, skipping")
                        continue
                    
                    parser = Parser(language)
                    self.parsers[lang_name] = parser
                except Exception as e:
                    print(f"WARNING: Failed to initialize {lang_name} parser: {e}")
    
    def get_parser(self, file_path: Path) -> Optional[Parser]:
        """
        Returns appropriate parser based on file extension.
        
        Args:
            file_path: Source code file path
            
        Returns:
            Parser or None
        """
        ext = file_path.suffix.lower()
        lang_name = self.LANGUAGE_PARSERS.get(ext, (None, None))[0]
        return self.parsers.get(lang_name) if lang_name else None
    
    def _extract_chunks_from_node(
        self, 
        node: Node, 
        source_code: bytes, 
        file_path: str,
        language: str,
        chunks: List[CodeChunk]
    ):
        """
        Recursively extracts chunks from AST node.
        
        Args:
            node: tree-sitter Node
            source_code: Source code (bytes)
            file_path: File path
            language: Programming language
            chunks: Chunk list (mutable)
        """
        # Python function and class definitions
        if language == 'python':
            if node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='function',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
            
            elif node.type == 'class_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='class',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
        
        # JavaScript/TypeScript function and class definitions
        elif language in ['javascript', 'typescript']:
            if node.type in ['function_declaration', 'arrow_function', 'function']:
                name_node = node.child_by_field_name('name')
                name = 'anonymous'
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                
                content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                chunks.append(CodeChunk(
                    content=content,
                    chunk_type='function',
                    name=name,
                    file_path=file_path,
                    start_line=node.start_point[0] + 1,
                    end_line=node.end_point[0] + 1,
                    language=language,
                    metadata={'node_type': node.type}
                ))
            
            elif node.type == 'class_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='class',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
        
        # Java method and class definitions
        elif language == 'java':
            if node.type == 'method_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='method',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
            
            elif node.type == 'class_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='class',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
        
        # C/C++ function definitions
        elif language == 'cpp':
            if node.type == 'function_definition':
                # Find function name
                declarator = node.child_by_field_name('declarator')
                name = 'unknown'
                if declarator:
                    if declarator.type == 'function_declarator':
                        identifier = declarator.child_by_field_name('declarator')
                        if identifier:
                            name = source_code[identifier.start_byte:identifier.end_byte].decode('utf-8')
                
                content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                chunks.append(CodeChunk(
                    content=content,
                    chunk_type='function',
                    name=name,
                    file_path=file_path,
                    start_line=node.start_point[0] + 1,
                    end_line=node.end_point[0] + 1,
                    language=language,
                    metadata={'node_type': node.type}
                ))
        
        # PHP function and class definitions
        elif language == 'php':
            if node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='function',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
            
            elif node.type == 'method_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='method',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
            
            elif node.type == 'class_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = source_code[name_node.start_byte:name_node.end_byte].decode('utf-8')
                    content = source_code[node.start_byte:node.end_byte].decode('utf-8')
                    
                    chunks.append(CodeChunk(
                        content=content,
                        chunk_type='class',
                        name=name,
                        file_path=file_path,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        language=language,
                        metadata={'node_type': node.type}
                    ))
        
        # Tüm child node'ları recursive olarak tara
        for child in node.children:
            self._extract_chunks_from_node(child, source_code, file_path, language, chunks)
    
    def _parse_php_simple(self, file_path: Path) -> List[CodeChunk]:
        """
        Parses PHP files simply using regex (without tree-sitter).
        
        Args:
            file_path: PHP file path
            
        Returns:
            CodeChunk list
        """
        import re
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except IOError as e:
            print(f"WARNING: Failed to read file: {file_path} - {e}")
            return []
        
        chunks: List[CodeChunk] = []
        lines = content.split('\n')
        
        # Function pattern: function functionName(
        function_pattern = re.compile(r'^\s*function\s+(\w+)\s*\(', re.MULTILINE)
        
        # Class pattern: class ClassName
        class_pattern = re.compile(r'^\s*class\s+(\w+)', re.MULTILINE)
        
        # Find functions
        for match in function_pattern.finditer(content):
            func_name = match.group(1)
            start_pos = match.start()
            
            # Find line number
            start_line = content[:start_pos].count('\n') + 1
            
            # Find function block (simple brace matching)
            brace_count = 0
            in_function = False
            end_line = start_line
            
            for i, line in enumerate(lines[start_line-1:], start=start_line):
                if '{' in line:
                    in_function = True
                    brace_count += line.count('{')
                if '}' in line:
                    brace_count -= line.count('}')
                
                if in_function and brace_count == 0:
                    end_line = i
                    break
            
            # Get function content
            func_content = '\n'.join(lines[start_line-1:end_line])
            
            chunks.append(CodeChunk(
                content=func_content,
                chunk_type='function',
                name=func_name,
                file_path=str(file_path),
                start_line=start_line,
                end_line=end_line,
                language='php',
                metadata={'parser': 'regex-based'}
            ))
        
        # Find classes
        for match in class_pattern.finditer(content):
            class_name = match.group(1)
            start_pos = match.start()
            start_line = content[:start_pos].count('\n') + 1
            
            # Find class block
            brace_count = 0
            in_class = False
            end_line = start_line
            
            for i, line in enumerate(lines[start_line-1:], start=start_line):
                if '{' in line:
                    in_class = True
                    brace_count += line.count('{')
                if '}' in line:
                    brace_count -= line.count('}')
                
                if in_class and brace_count == 0:
                    end_line = i
                    break
            
            class_content = '\n'.join(lines[start_line-1:end_line])
            
            chunks.append(CodeChunk(
                content=class_content,
                chunk_type='class',
                name=class_name,
                file_path=str(file_path),
                start_line=start_line,
                end_line=end_line,
                language='php',
                metadata={'parser': 'regex-based'}
            ))
        
        # If no chunks found, add entire file
        if not chunks:
            chunks.append(CodeChunk(
                content=content,
                chunk_type='file',
                name=file_path.name,
                file_path=str(file_path),
                start_line=1,
                end_line=len(lines),
                language='php',
                metadata={'note': 'Full file, no functions/classes found', 'parser': 'fallback'}
            ))
        
        return chunks
    
    def parse_file(self, file_path: Path) -> List[CodeChunk]:
        """
        Parses file and returns chunk list.
        
        Args:
            file_path: File path to parse
            
        Returns:
            CodeChunk list
        """
        # File size check
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > settings.max_file_size_mb:
            print(f"WARNING: File too large ({file_size_mb:.2f} MB), skipping: {file_path}")
            return []
        
        # Special handling for PHP (simple chunking if no tree-sitter parser)
        ext = file_path.suffix.lower()
        if ext == '.php':
            return self._parse_php_simple(file_path)
        
        parser = self.get_parser(file_path)
        if not parser:
            print(f"WARNING: Unsupported file type: {file_path}")
            return []
        
        try:
            with open(file_path, 'rb') as f:
                source_code = f.read()
        except IOError as e:
            print(f"WARNING: Failed to read file: {file_path} - {e}")
            return []
        
        # AST oluştur
        tree = parser.parse(source_code)
        root_node = tree.root_node
        
        # Dil bilgisi
        ext = file_path.suffix.lower()
        language = self.LANGUAGE_PARSERS[ext][0]
        
        # Extract chunks
        chunks: List[CodeChunk] = []
        self._extract_chunks_from_node(
            root_node, 
            source_code, 
            str(file_path), 
            language, 
            chunks
        )
        
        # If no chunks found, add entire file as one chunk
        if not chunks:
            content = source_code.decode('utf-8', errors='ignore')
            chunks.append(CodeChunk(
                content=content,
                chunk_type='file',
                name=file_path.name,
                file_path=str(file_path),
                start_line=1,
                end_line=len(content.split('\n')),
                language=language,
                metadata={'note': 'Full file as no chunks found'}
            ))
        
        return chunks
    
    def discover_files(self, root_path: Path) -> List[Path]:
        """
        Finds all supported source code files in directory.
        
        Args:
            root_path: Root directory to scan
            
        Returns:
            List of file paths
        """
        if not root_path.exists():
            print(f"WARNING: Directory not found: {root_path}")
            return []
        
        files = []
        
        if root_path.is_file():
            if root_path.suffix in settings.supported_extensions:
                files.append(root_path)
        else:
            for ext in settings.supported_extensions:
                files.extend(root_path.rglob(f'*{ext}'))
        
        # Filter out virtual environment and build directories
        exclude_dirs = {'venv', 'env', '.venv', 'node_modules', '__pycache__', 
                       'build', 'dist', '.git', '.idea', '.vscode', '.codeguardian'}
        
        filtered_files = []
        for file_path in files:
            if not any(excluded in file_path.parts for excluded in exclude_dirs):
                filtered_files.append(file_path)
        
        return filtered_files
