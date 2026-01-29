"""
YouTube Web-Based Hit Detection
Alternative to API search - directly checks if video IDs exist via HTTP requests.
"""

import time
import requests
from typing import List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed


class YouTubeWebChecker:
    """
    Check video existence by fetching YouTube page and parsing response.
    
    Alternative to InnerTube API - fetches full HTML and checks for video status.
    Detects availability by checking for '"status":"OK"' in HTML response.
    Videos showing '"status":"ERROR"' or "Video unavailable" are not available.
    """
    
    def __init__(self, max_retries: int = 2, retry_delay: float = 1.0, timeout: float = 10.0):
        """
        Initialize the web checker.
        
        Args:
            max_retries: Maximum number of retry attempts for failed requests
            retry_delay: Seconds to wait between retries
            timeout: Request timeout in seconds
        """
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout
        self.session = requests.Session()
        # Set user agent to avoid being blocked
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def check_single(self, video_id: str) -> bool:
        """
        Check if a single video ID exists by fetching and parsing HTML.
        
        Args:
            video_id: YouTube video ID to check
            
        Returns:
            True if video exists, False otherwise
        """
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                
                # YouTube always returns 200, need to parse HTML content
                html = response.text
                
                # Check for valid video indicators
                if '"status":"OK"' in html:
                    return True
                
                # Check for error indicators
                if '"status":"ERROR"' in html or '"reason":"Video unavailable"' in html:
                    return False
                
                # If neither found, assume unavailable (safer default)
                return False
                    
            except requests.exceptions.Timeout:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                return False
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                print(f"WARNING: Error checking {video_id}: {str(e)[:100]}")
                return False
        
        return False
    
    def check_batch_sequential(self, video_ids: List[str]) -> Tuple[List[str], str]:
        """
        Check a batch of video IDs sequentially (one at a time).
        
        Args:
            video_ids: List of video IDs to check
            
        Returns:
            Tuple of (list of existing video IDs, note about the query)
        """
        found_ids = []
        
        for video_id in video_ids:
            if self.check_single(video_id):
                found_ids.append(video_id)
            # Small delay to avoid rate limiting
            time.sleep(0.05)
        
        return found_ids, "ok"
    
    def check_batch_parallel(self, video_ids: List[str], max_workers: int = 10) -> Tuple[List[str], str]:
        """
        Check a batch of video IDs in parallel (faster but more aggressive).
        
        Args:
            video_ids: List of video IDs to check
            max_workers: Maximum number of parallel requests
            
        Returns:
            Tuple of (list of existing video IDs, note about the query)
        """
        found_ids = []
        
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Submit all checks
                future_to_id = {
                    executor.submit(self.check_single, vid): vid 
                    for vid in video_ids
                }
                
                # Collect results as they complete
                for future in as_completed(future_to_id):
                    video_id = future_to_id[future]
                    try:
                        if future.result():
                            found_ids.append(video_id)
                    except Exception as e:
                        print(f"WARNING: Error checking {video_id}: {str(e)[:100]}")
            
            return found_ids, "ok"
            
        except Exception as e:
            print(f"WARNING: Batch check failed: {str(e)[:100]}")
            return [], f"error: {str(e)[:100]}"
    
    def search_batch(self, video_ids: List[str]) -> Tuple[List[str], str]:
        """
        Main interface matching YouTubeSearcher API.
        Uses parallel checking by default for speed.
        
        Args:
            video_ids: List of video IDs to check
            
        Returns:
            Tuple of (list of existing video IDs, note about the query)
        """
        # Use parallel for batches, but limit workers to avoid overwhelming
        return self.check_batch_parallel(video_ids, max_workers=8)
    
    def test_connection(self) -> bool:
        """
        Test if we can reach YouTube.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            response = self.session.head("https://www.youtube.com", timeout=5.0)
            return response.status_code == 200
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False
