"""
CodeGuardian - Cache Management Module
SHA-256 based file hash checking and JSON-based cache mechanism.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Optional, Set
from datetime import datetime
from config import settings


class CacheManager:
    """Cache manager that tracks file hashes and filters unchanged files."""
    
    def __init__(self, cache_file: Optional[Path] = None):
        """
        Args:
            cache_file: Path to cache JSON file. Uses config if None.
        """
        self.cache_file = cache_file or settings.cache_file
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache: Dict[str, dict] = self._load_cache()
    
    def _load_cache(self) -> Dict[str, dict]:
        """
        Loads cache file.
        
        Returns:
            File path -> {hash, last_scanned, metadata} mapping
        """
        if not self.cache_file.exists():
            return {}
        
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"WARNING: Failed to read cache file, creating new cache: {e}")
            return {}
    
    def _save_cache(self):
        """Saves cache data to file."""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"ERROR: Failed to save cache: {e}")
    
    @staticmethod
    def compute_file_hash(file_path: Path) -> str:
        """
        Computes SHA-256 hash of file.
        
        Args:
            file_path: File path to compute hash for
            
        Returns:
            Hexadecimal SHA-256 hash string
        """
        sha256_hash = hashlib.sha256()
        
        try:
            with open(file_path, "rb") as f:
                # Read in chunks for large files
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except IOError as e:
            print(f"ERROR: Failed to read file ({file_path}): {e}")
            return ""
    
    def is_file_changed(self, file_path: Path) -> bool:
        """
        Checks if file has changed.
        
        Args:
            file_path: File path to check
            
        Returns:
            True if file has changed or is being scanned for first time, False if unchanged
        """
        file_path_str = str(file_path.resolve())
        current_hash = self.compute_file_hash(file_path)
        
        if not current_hash:
            return True  # Rescan if hash cannot be computed
        
        if file_path_str not in self.cache:
            return True  # Being scanned for first time
        
        cached_hash = self.cache[file_path_str].get('hash', '')
        return current_hash != cached_hash
    
    def mark_file_processed(
        self, 
        file_path: Path, 
        metadata: Optional[Dict] = None
    ):
        """
        Marks file as processed and adds to cache.
        
        Args:
            file_path: Processed file path
            metadata: Additional metadata about file (chunk count, etc.)
        """
        file_path_str = str(file_path.resolve())
        current_hash = self.compute_file_hash(file_path)
        
        self.cache[file_path_str] = {
            'hash': current_hash,
            'last_scanned': datetime.now().isoformat(),
            'file_size': file_path.stat().st_size,
            'metadata': metadata or {}
        }
        self._save_cache()
    
    def get_files_to_process(self, file_paths: list[Path]) -> list[Path]:
        """
        Filters changed or new files from given file list.
        
        Args:
            file_paths: List of file paths to check
            
        Returns:
            List of files that need to be processed
        """
        files_to_process = []
        
        for file_path in file_paths:
            if self.is_file_changed(file_path):
                files_to_process.append(file_path)
        
        return files_to_process
    
    def get_cached_files(self) -> Set[str]:
        """
        Returns all file paths in cache.
        
        Returns:
            Set of file paths in cache
        """
        return set(self.cache.keys())
    
    def remove_file(self, file_path: Path):
        """
        Removes file from cache (used when file is deleted).
        
        Args:
            file_path: File path to remove
        """
        file_path_str = str(file_path.resolve())
        if file_path_str in self.cache:
            del self.cache[file_path_str]
            self._save_cache()
    
    def clear_cache(self):
        """Clears entire cache."""
        self.cache = {}
        self._save_cache()
        print("OK: Cache cleared.")
    
    def get_cache_stats(self) -> Dict:
        """
        Returns cache statistics.
        
        Returns:
            Dict containing statistics
        """
        return {
            'total_files': len(self.cache),
            'total_size_bytes': sum(
                entry.get('file_size', 0) for entry in self.cache.values()
            ),
            'cache_file': str(self.cache_file),
            'last_files': list(self.cache.keys())[-5:] if self.cache else []
        }
