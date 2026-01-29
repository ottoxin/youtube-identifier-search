"""
Data Management for YouTube Video ID Dialing
Handles logging, saving, and loading of experimental data.
"""

import csv
import json
import os
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, asdict
import random


@dataclass
class RunResult:
    """Result from a single run (one API query)."""
    run_idx: int
    ts: float
    n_candidates: int
    query: str
    n_returned_videoids: int
    n_hits_raw: int
    n_hits_new_unique: int
    total_unique_so_far: int
    k_letters_avg: float
    note: str
    candidates: List[str]
    returned_ids: List[str]


class DataManager:
    """
    Manages data persistence for the dialing experiment.
    
    Saves multiple files:
    - runs_log.csv: One row per run with summary statistics
    - queries_log.csv: One row per run with the actual query string
    - hits_unique.csv: One row per unique video hit
    - returned_ids.jsonl: JSONL file with all returned video IDs per run
    - rng_state.json: RNG state for reproducibility
    """
    
    def __init__(self, output_dir: str, save_queries: bool = True, 
                 save_returned_ids: bool = True, save_rng_state: bool = True):
        """
        Initialize the data manager.
        
        Args:
            output_dir: Directory to save all output files
            save_queries: Whether to save query log
            save_returned_ids: Whether to save returned IDs
            save_rng_state: Whether to save RNG state
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.save_queries = save_queries
        self.save_returned_ids = save_returned_ids
        self.save_rng_state = save_rng_state
        
        # File paths
        self.runs_log_path = self.output_dir / "runs_log.csv"
        self.queries_log_path = self.output_dir / "queries_log.csv"
        self.hits_unique_path = self.output_dir / "hits_unique.csv"
        self.returned_ids_path = self.output_dir / "returned_ids.jsonl"
        self.rng_state_path = self.output_dir / "rng_state.json"
        self.metadata_path = self.output_dir / "metadata.json"
        
        # Track unique hits
        self.unique_hits: Set[str] = set()
        
        # Initialize CSV files with headers
        self._initialize_files()
    
    def _initialize_files(self):
        """Initialize CSV files with headers if they don't exist."""
        # Runs log
        if not self.runs_log_path.exists():
            with open(self.runs_log_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'run_idx', 'ts', 'n_candidates', 'n_returned_videoids',
                    'n_hits_raw', 'n_hits_new_unique', 'total_unique_so_far',
                    'k_letters_avg', 'note'
                ])
        
        # Queries log
        if self.save_queries and not self.queries_log_path.exists():
            with open(self.queries_log_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['run_idx', 'ts', 'n_candidates', 'query', 'note'])
        
        # Hits unique
        if not self.hits_unique_path.exists():
            with open(self.hits_unique_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['ts', 'run_idx', 'video_id'])
    
    def log_run(self, result: RunResult):
        """
        Log a single run result.
        
        Args:
            result: RunResult object with data from the run
        """
        # Update unique hits
        for video_id in result.returned_ids:
            if video_id not in self.unique_hits:
                self.unique_hits.add(video_id)
                # Log to hits_unique
                with open(self.hits_unique_path, 'a', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([result.ts, result.run_idx, video_id])
        
        # Log to runs_log
        with open(self.runs_log_path, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                result.run_idx,
                result.ts,
                result.n_candidates,
                result.n_returned_videoids,
                result.n_hits_raw,
                result.n_hits_new_unique,
                result.total_unique_so_far,
                result.k_letters_avg,
                result.note
            ])
        
        # Log to queries_log
        if self.save_queries:
            with open(self.queries_log_path, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    result.run_idx,
                    result.ts,
                    result.n_candidates,
                    result.query,
                    result.note
                ])
        
        # Log to returned_ids.jsonl
        if self.save_returned_ids:
            with open(self.returned_ids_path, 'a') as f:
                json.dump({
                    'ts': result.ts,
                    'run_idx': result.run_idx,
                    'note': result.note,
                    'query': result.query,
                    'candidates': result.candidates,
                    'returned_ids': result.returned_ids
                }, f)
                f.write('\n')
    
    def save_rng_state_to_file(self, rng: random.Random, run_idx: int):
        """
        Save RNG state for reproducibility.
        
        Args:
            rng: Random number generator
            run_idx: Current run index
        """
        if not self.save_rng_state:
            return
        
        state = rng.getstate()
        with open(self.rng_state_path, 'w') as f:
            json.dump({
                'run_idx': run_idx,
                'state': state
            }, f)
    
    def load_rng_state(self) -> Optional[Dict[str, Any]]:
        """
        Load RNG state from file.
        
        Returns:
            Dictionary with 'run_idx' and 'state', or None if file doesn't exist
        """
        if not self.rng_state_path.exists():
            return None
        
        with open(self.rng_state_path, 'r') as f:
            return json.load(f)
    
    def save_metadata(self, metadata: Dict[str, Any]):
        """
        Save experiment metadata.
        
        Args:
            metadata: Dictionary with metadata to save
        """
        with open(self.metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def load_previous_results(self) -> Dict[str, Any]:
        """
        Load results from a previous run for resumption.
        
        Returns:
            Dictionary with 'unique_hits', 'last_run_idx', and 'rng_state'
        """
        # Load unique hits
        unique_hits = set()
        last_run_idx = 0
        
        if self.hits_unique_path.exists():
            with open(self.hits_unique_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    unique_hits.add(row['video_id'])
        
        # Find last run index
        if self.runs_log_path.exists():
            with open(self.runs_log_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    last_run_idx = max(last_run_idx, int(row['run_idx']))
        
        # Load RNG state
        rng_state = self.load_rng_state()
        
        return {
            'unique_hits': unique_hits,
            'last_run_idx': last_run_idx,
            'rng_state': rng_state
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Calculate summary statistics from logged data.
        
        Returns:
            Dictionary with statistics
        """
        total_runs = 0
        total_candidates = 0
        total_returned = 0
        
        if self.runs_log_path.exists():
            with open(self.runs_log_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    total_runs += 1
                    total_candidates += int(row['n_candidates'])
                    total_returned += int(row['n_returned_videoids'])
        
        unique_hits = len(self.unique_hits)
        
        return {
            'total_runs': total_runs,
            'total_candidates': total_candidates,
            'total_returned': total_returned,
            'unique_hits': unique_hits,
            'hit_rate': unique_hits / total_candidates if total_candidates > 0 else 0,
            'return_rate': total_returned / total_candidates if total_candidates > 0 else 0,
        }
    
    def print_summary(self):
        """Print a summary of current statistics."""
        stats = self.get_statistics()
        print("\n" + "="*60)
        print("EXPERIMENT SUMMARY")
        print("="*60)
        print(f"Total runs:           {stats['total_runs']:,}")
        print(f"Total candidates:     {stats['total_candidates']:,}")
        print(f"Total returned:       {stats['total_returned']:,}")
        print(f"Unique hits:          {stats['unique_hits']:,}")
        print(f"Hit rate:             {stats['hit_rate']:.6f} ({stats['hit_rate']*100:.4f}%)")
        print(f"Return rate:          {stats['return_rate']:.4f}")
        print("="*60)
        print(f"\nResults saved to: {self.output_dir}")
