"""
Configuration for YouTube Video ID Dialing Sampler
Based on McGrady et al. (2023) - Dialing for Videos: A Random Sample of YouTube
"""

from dataclasses import dataclass, field
from typing import Optional, Literal
import os


@dataclass
class DialingConfig:
    """Configuration for the dialing sampler."""
    
    # Sampling parameters
    batch_size: int = 32  # Number of candidate IDs per query (paper uses 32)
    seed: Optional[int] = 42  # Random seed for reproducibility
    
    # ID generation strategy
    id_strategy: Literal["uniform", "alpha_only"] = "alpha_only"
    # - alpha_only (default): only lowercase letters (exploits case-insensitivity, 2^10 permutations)
    # - uniform: all valid chars with equal probability (unbiased but lower hit rate)
    
    # API parameters
    use_web_check: bool = False  # Use web-based checking instead of InnerTube API
    sleep_sec: float = 0.25  # Seconds to sleep between API calls (paper used 0.25s)
    max_retries: int = 3  # Maximum number of retries for failed API calls
    retry_delay: float = 2.0  # Delay between retries (in seconds)
    
    # Stopping criteria
    max_runs: Optional[int] = None  # Maximum number of runs (None = unlimited)
    target_hits: Optional[int] = None  # Stop after collecting this many unique videos
    
    # Output configuration
    output_dir: str = "./dialing_results"  # Directory to save results
    save_interval: int = 10  # Save data every N runs
    progress_interval: int = 25  # Print progress every N runs
    
    # Data management
    resume_from: Optional[str] = None  # Path to resume from previous run
    save_rng_state: bool = True  # Save RNG state for exact reproducibility
    save_queries: bool = True  # Save all queries made
    save_returned_ids: bool = True  # Save all returned video IDs
    
    # YouTube ID character sets
    # Based on McGrady et al. - position 11 has restricted charset
    POS11_CHARS: list = field(default_factory=lambda: list("AEIMQUYcgkosw048"))
    ALL_CHARS: str = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
    LETTERS_ONLY: str = "abcdefghijklmnopqrstuvwxyz"
    
    def __post_init__(self):
        """Validate configuration."""
        if self.batch_size < 1 or self.batch_size > 50:
            raise ValueError("batch_size should be between 1 and 50")
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_dir, exist_ok=True)


