"""
YouTube Video ID Dialing Sampler
Based on McGrady et al. (2023) - Dialing for Videos: A Random Sample of YouTube
"""

__version__ = "1.0.0"
__author__ = "Based on McGrady et al. (2023)"

from .config import DialingConfig
from .dialing_sampler import DialingSampler
from .id_generator import VideoIDGenerator
from .youtube_api import YouTubeSearcher
from .data_manager import DataManager, RunResult

__all__ = [
    'DialingConfig',
    'DialingSampler',
    'VideoIDGenerator',
    'YouTubeSearcher',
    'DataManager',
    'RunResult',
]
