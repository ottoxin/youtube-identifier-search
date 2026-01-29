"""
YouTube Video ID Generator
Generates random 11-character video IDs following YouTube's format.
"""

import random
from typing import List, Tuple
from config import DialingConfig


class VideoIDGenerator:
    """
    Generates random YouTube video IDs.
    
    YouTube video IDs are 11 characters long and use base64-like encoding.
    Based on McGrady et al. (2023), position 11 (rightmost) has a restricted character set.
    """
    
    def __init__(self, config: DialingConfig, rng: random.Random):
        """
        Initialize the ID generator.
        
        Args:
            config: Configuration object
            rng: Random number generator instance
        """
        self.config = config
        self.rng = rng
        self.strategy = config.id_strategy
        
        # Character sets
        self.all_chars = config.ALL_CHARS
        self.letters_only = config.LETTERS_ONLY
        self.pos11_chars = config.POS11_CHARS
        
    def generate_batch(self, batch_size: int) -> Tuple[List[str], float]:
        """
        Generate a batch of random video IDs.
        
        Args:
            batch_size: Number of IDs to generate
            
        Returns:
            Tuple of (list of video IDs, average number of letters per ID)
        """
        if self.strategy == "uniform":
            return self._generate_uniform(batch_size)
        elif self.strategy == "alpha_only":
            return self._generate_alpha_only(batch_size)
        elif self.strategy == "until_target":
            # Same as uniform for generation
            return self._generate_uniform(batch_size)
        else:
            raise ValueError(f"Unknown strategy: {self.strategy}")
    
    def _generate_uniform(self, batch_size: int) -> Tuple[List[str], float]:
        """
        Generate IDs with uniform distribution across all valid characters.
        
        Returns:
            Tuple of (list of IDs, average letter count)
        """
        ids = []
        total_letters = 0
        
        for _ in range(batch_size):
            # Generate first 10 positions
            chars = [self.rng.choice(self.all_chars) for _ in range(10)]
            
            # Add position 11 (restricted charset)
            chars.append(self.rng.choice(self.pos11_chars))
            
            video_id = ''.join(chars)
            ids.append(video_id)
            
            # Count letters (both cases)
            total_letters += sum(1 for c in video_id if c.isalpha())
        
        avg_letters = total_letters / batch_size if batch_size > 0 else 0
        return ids, avg_letters
    
    def _generate_alpha_only(self, batch_size: int) -> Tuple[List[str], float]:
        """
        Generate IDs using only lowercase letters.
        
        This exploits YouTube's case-insensitivity in search:
        searching "abcdefghij" can match "AbCdEfGhIj", "ABCDEFGHIJ", etc.
        This effectively checks 2^10 = 1024 permutations per query.
        
        Returns:
            Tuple of (list of IDs, average letter count = 11.0)
        """
        ids = []
        
        for _ in range(batch_size):
            # Use only lowercase letters for all positions
            # Position 11: filter pos11_chars to only include letters
            letters_pos11 = [c for c in self.pos11_chars if c.isalpha()]
            
            if not letters_pos11:
                # Fallback if no letters in pos11
                chars = [self.rng.choice(self.letters_only) for _ in range(10)]
                chars.append(self.rng.choice(self.pos11_chars))
            else:
                chars = [self.rng.choice(self.letters_only) for _ in range(10)]
                chars.append(self.rng.choice(letters_pos11))
            
            video_id = ''.join(chars)
            ids.append(video_id)
        
        # All characters are letters in this strategy
        return ids, 11.0
    
    def generate_single(self) -> str:
        """Generate a single random video ID."""
        ids, _ = self.generate_batch(1)
        return ids[0]
    
    @staticmethod
    def count_letters(video_id: str) -> int:
        """Count the number of letter characters in a video ID."""
        return sum(1 for c in video_id if c.isalpha())
    
    @staticmethod
    def is_valid_id(video_id: str) -> bool:
        """
        Check if a string is a valid YouTube video ID format.
        
        Args:
            video_id: String to check
            
        Returns:
            True if valid format, False otherwise
        """
        if len(video_id) != 11:
            return False
        
        valid_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
        return all(c in valid_chars for c in video_id)
