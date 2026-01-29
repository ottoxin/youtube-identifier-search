"""
Main YouTube Video ID Dialing Sampler
Implements the "Dialing for Videos" method from McGrady et al. (2023)
"""

import time
import random
from typing import Optional, Dict, Any
from datetime import datetime

from config import DialingConfig
from id_generator import VideoIDGenerator
from youtube_api import YouTubeSearcher
from youtube_web import YouTubeWebChecker
from data_manager import DataManager, RunResult


class DialingSampler:
    """
    Main sampler for YouTube video ID dialing.
    
    Implements the random sampling method from:
    McGrady, R., Zheng, K., Curran, R., Baumgartner, J., & Zuckerman, E. (2023).
    Dialing for Videos: A Random Sample of YouTube.
    Journal of Quantitative Description: Digital Media, 3.
    https://doi.org/10.51685/jqd.2023.022
    """
    
    def __init__(self, config: DialingConfig, resume: bool = False):
        """
        Initialize the dialing sampler.
        
        Args:
            config: Configuration object
            resume: If True, attempt to resume from previous run
        """
        self.config = config
        
        # Initialize random number generator
        self.rng = random.Random(config.seed)
        
        # Initialize components
        self.id_generator = VideoIDGenerator(config, self.rng)
        
        # Choose between API search or web-based checking
        if config.use_web_check:
            self.searcher = YouTubeWebChecker(
                max_retries=config.max_retries,
                retry_delay=config.retry_delay
            )
        else:
            self.searcher = YouTubeSearcher(
                max_retries=config.max_retries,
                retry_delay=config.retry_delay
            )
        self.data_manager = DataManager(
            output_dir=config.output_dir,
            save_queries=config.save_queries,
            save_returned_ids=config.save_returned_ids,
            save_rng_state=config.save_rng_state
        )
        
        # State tracking
        self.current_run = 0
        self.start_time = time.time()
        
        # Resume from previous run if requested
        if resume:
            self._resume_from_previous()
        
        # Save initial metadata
        self._save_metadata()
    
    def _resume_from_previous(self):
        """Resume from a previous run."""
        print("Attempting to resume from previous run...")
        
        previous = self.data_manager.load_previous_results()
        
        if previous['last_run_idx'] > 0:
            self.current_run = previous['last_run_idx']
            self.data_manager.unique_hits = previous['unique_hits']
            
            print(f"Resuming from run {self.current_run}")
            print(f"Loaded {len(self.data_manager.unique_hits)} unique hits")
            
            # Restore RNG state
            if previous['rng_state'] is not None:
                state_data = previous['rng_state']['state']
                # Convert list back to tuple for setstate
                state_tuple = tuple([state_data[0], tuple(state_data[1]), state_data[2]])
                self.rng.setstate(state_tuple)
                print("Restored RNG state")
            else:
                print("WARNING: Could not restore RNG state - results may not be reproducible")
        else:
            print("No previous run found, starting fresh")
    
    def _save_metadata(self):
        """Save experiment metadata."""
        metadata = {
            'experiment_start': datetime.now().isoformat(),
            'config': {
                'batch_size': self.config.batch_size,
                'seed': self.config.seed,
                'id_strategy': self.config.id_strategy,
                'sleep_sec': self.config.sleep_sec,
                'max_runs': self.config.max_runs,
                'target_hits': self.config.target_hits,
            },
            'version': '1.0',
            'paper_citation': 'McGrady et al. (2023) - Dialing for Videos: A Random Sample of YouTube'
        }
        self.data_manager.save_metadata(metadata)
    
    def run_single(self) -> RunResult:
        """
        Execute a single run (one API query with a batch of candidate IDs).
        
        Returns:
            RunResult object with data from this run
        """
        self.current_run += 1
        run_idx = self.current_run
        ts = time.time()
        
        # Generate batch of candidate IDs
        candidates, k_letters_avg = self.id_generator.generate_batch(self.config.batch_size)
        
        # Search for candidates
        returned_ids, note = self.searcher.search_batch(candidates)
        
        # Count hits
        n_hits_raw = len(returned_ids)
        n_hits_new_unique = sum(1 for vid in returned_ids if vid not in self.data_manager.unique_hits)
        
        # Update unique hits
        for vid in returned_ids:
            self.data_manager.unique_hits.add(vid)
        
        total_unique_so_far = len(self.data_manager.unique_hits)
        
        # Create result
        result = RunResult(
            run_idx=run_idx,
            ts=ts,
            n_candidates=len(candidates),
            query=" OR ".join(candidates),
            n_returned_videoids=len(returned_ids),
            n_hits_raw=n_hits_raw,
            n_hits_new_unique=n_hits_new_unique,
            total_unique_so_far=total_unique_so_far,
            k_letters_avg=k_letters_avg,
            note=note,
            candidates=candidates,
            returned_ids=returned_ids
        )
        
        # Log result
        self.data_manager.log_run(result)
        
        return result
    
    def should_stop(self) -> bool:
        """
        Check if stopping criteria are met.
        
        Returns:
            True if should stop, False otherwise
        """
        # Check max runs
        if self.config.max_runs is not None and self.current_run >= self.config.max_runs:
            return True
        
        # Check target hits
        if self.config.target_hits is not None:
            if len(self.data_manager.unique_hits) >= self.config.target_hits:
                return True
        
        return False
    
    def run(self, verbose: bool = True):
        """
        Run the dialing sampler until stopping criteria are met.
        
        Args:
            verbose: If True, print progress updates
        """
        if verbose:
            print("="*60)
            print("YouTube Video ID Dialing Sampler")
            print("="*60)
            print(f"Method:         {'Web-based checking' if self.config.use_web_check else 'InnerTube API search'}")
            print(f"Strategy:       {self.config.id_strategy}")
            print(f"Batch size:     {self.config.batch_size}")
            print(f"Max runs:       {self.config.max_runs or 'unlimited'}")
            print(f"Target hits:    {self.config.target_hits or 'N/A'}")
            print(f"Sleep:          {self.config.sleep_sec}s")
            print(f"Output dir:     {self.config.output_dir}")
            print("="*60)
            print()
        
        try:
            while not self.should_stop():
                # Run single query
                result = self.run_single()
                
                # Print progress
                if verbose and (
                    self.current_run % self.config.progress_interval == 0
                    or result.n_hits_new_unique > 0
                ):
                    elapsed = time.time() - self.start_time
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(
                        f"[{timestamp}] [Run {result.run_idx:,}] "
                        f"new_unique={result.n_hits_new_unique} "
                        f"total_unique={result.total_unique_so_far:,} "
                        f"returned={result.n_returned_videoids} "
                        f"elapsed={elapsed:.1f}s"
                    )
                
                # Save RNG state periodically
                if self.current_run % self.config.save_interval == 0:
                    self.data_manager.save_rng_state_to_file(self.rng, self.current_run)
                
                # Sleep between requests
                time.sleep(self.config.sleep_sec)
        
        except KeyboardInterrupt:
            if verbose:
                print("\n\nInterrupted by user. Saving state...")
        
        finally:
            # Final save
            self.data_manager.save_rng_state_to_file(self.rng, self.current_run)
            
            if verbose:
                self.data_manager.print_summary()
                
                # Estimate completion
                if self.config.target_hits and len(self.data_manager.unique_hits) > 0:
                    stats = self.data_manager.get_statistics()
                    if stats['hit_rate'] > 0:
                        remaining = self.config.target_hits - len(self.data_manager.unique_hits)
                        estimated_runs = remaining / stats['hit_rate'] / self.config.batch_size
                        estimated_time = estimated_runs * self.config.sleep_sec
                        
                        print(f"\nEstimated runs to target: {estimated_runs:,.0f}")
                        print(f"Estimated time remaining: {estimated_time/3600:.1f} hours")


def main():
    """Example usage."""
    # Create configuration
    config = DialingConfig(
        batch_size=32,
        max_runs=100,
        sleep_sec=0.5,
        output_dir="./dialing_results/test_run"
    )
    
    # Create and run sampler
    sampler = DialingSampler(config)
    sampler.run()


if __name__ == "__main__":
    main()
