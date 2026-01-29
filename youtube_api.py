"""
YouTube InnerTube API Interface
Handles communication with YouTube's InnerTube API for video search.
"""

import time
from typing import List, Optional, Tuple
import innertube


class YouTubeSearcher:
    """
    Interface to YouTube's InnerTube API for searching video IDs.
    
    Uses the tombulled/innertube library to access YouTube's internal API.
    """
    
    def __init__(self, max_retries: int = 3, retry_delay: float = 2.0):
        """
        Initialize the YouTube searcher.
        
        Args:
            max_retries: Maximum number of retry attempts for failed requests
            retry_delay: Seconds to wait between retries
        """
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.client = innertube.InnerTube("WEB")
    
    def search_batch(self, video_ids: List[str]) -> Tuple[List[str], str]:
        """
        Search for a batch of video IDs using OR operator.
        
        Args:
            video_ids: List of video IDs to search for
            
        Returns:
            Tuple of (list of MATCHING video IDs from candidates, note about the query)
            
        Note:
            YouTube search may return related videos, not exact ID matches.
            We filter to only return IDs that match our candidate list.
            For alpha-only strategy, we also check case-insensitive matches.
        """
        # Build query: "id1 OR id2 OR id3 ..."
        query = " OR ".join(video_ids)
        candidate_set = set(video_ids)  # For fast exact lookup
        
        # Also create lowercase mapping for case-insensitive matching
        candidate_lower_map = {vid.lower(): vid for vid in video_ids}
        
        for attempt in range(self.max_retries):
            try:
                # Execute search
                response = self.client.search(query=query)
                
                # Extract video IDs from response
                all_found_ids = self._extract_video_ids(response)
                
                # Match returned IDs to our candidates
                matching_ids = []
                for vid in all_found_ids:
                    # First try exact match
                    if vid in candidate_set:
                        matching_ids.append(vid)
                    # Then try case-insensitive match (for alpha-only strategy)
                    elif vid.lower() in candidate_lower_map:
                        # Return the actual found ID, not our candidate
                        matching_ids.append(vid)
                
                return matching_ids, "ok"
                
            except Exception as e:
                note = f"error_attempt_{attempt+1}: {str(e)[:100]}"
                
                if attempt < self.max_retries - 1:
                    # Wait before retry
                    time.sleep(self.retry_delay)
                    continue
                else:
                    # Final attempt failed
                    print(f"WARNING: Query failed after {self.max_retries} attempts: {str(e)}")
                    return [], note
        
        return [], "unknown_error"
    
    def _extract_video_ids(self, response) -> List[str]:
        """
        Extract video IDs from InnerTube search response.
        
        Args:
            response: InnerTube API response object
            
        Returns:
            List of video IDs found
        """
        video_ids = []
        
        try:
            # Navigate the response structure
            # InnerTube responses can be complex; we look for videoRenderer items
            if hasattr(response, 'contents'):
                contents = response.contents
                
                # Try to find video renderers
                if 'twoColumnSearchResultsRenderer' in contents:
                    primary_contents = contents['twoColumnSearchResultsRenderer']['primaryContents']
                    section_contents = primary_contents.get('sectionListRenderer', {}).get('contents', [])
                    
                    for section in section_contents:
                        if 'itemSectionRenderer' in section:
                            items = section['itemSectionRenderer'].get('contents', [])
                            
                            for item in items:
                                if 'videoRenderer' in item:
                                    video_id = item['videoRenderer'].get('videoId')
                                    if video_id:
                                        video_ids.append(video_id)
            
            # Alternative: try to access via data attribute
            elif hasattr(response, 'data'):
                video_ids = self._extract_from_data(response.data)
            
            # Deduplicate while preserving order
            seen = set()
            unique_ids = []
            for vid in video_ids:
                if vid not in seen:
                    seen.add(vid)
                    unique_ids.append(vid)
            
            return unique_ids
            
        except Exception as e:
            print(f"WARNING: Error extracting video IDs: {e}")
            return []
    
    def _extract_from_data(self, data: dict) -> List[str]:
        """
        Recursively extract video IDs from nested data structure.
        
        Args:
            data: Dictionary or list to search
            
        Returns:
            List of video IDs found
        """
        video_ids = []
        
        if isinstance(data, dict):
            # Check if this dict has a videoId
            if 'videoId' in data:
                video_ids.append(data['videoId'])
            
            # Recursively search all values
            for value in data.values():
                if isinstance(value, (dict, list)):
                    video_ids.extend(self._extract_from_data(value))
        
        elif isinstance(data, list):
            # Recursively search all items
            for item in data:
                if isinstance(item, (dict, list)):
                    video_ids.extend(self._extract_from_data(item))
        
        return video_ids
    
    def test_connection(self) -> bool:
        """
        Test if the API connection is working.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try a simple search
            response = self.client.search(query="test")
            return True
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False
