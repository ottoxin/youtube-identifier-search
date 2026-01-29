# YouTube Video ID Dialing

Random sampling of YouTube videos using the "Dialing for Videos" method from McGrady et al. (2023).

## Method Overview

The paper implements random sampling by:
1. **Generating random 11-character video IDs** (the `watch?v=` part)
2. **Batching 32 IDs per query** using OR operator: `"id1 OR id2 OR id3..."`
3. **Searching via InnerTube API** (YouTube's internal API, no rate limits)
4. **Exploiting case-insensitivity**: searching `"abcd"` checks 2^4 = 16 case permutations

**Key insight**: Position 11 (rightmost character) uses restricted charset: `AEIMQUYcgkosw048`

**Default strategy**: **alpha_only** - uses only lowercase letters to exploit case-insensitivity (checks 2^10 ≈ 1024 permutations per query)

## Installation

```bash
pip install innertube requests pandas
```

Or use requirements file:
```bash
pip install -r requirements.txt
```

## Usage

### Start New Run

```bash
python3 run_dialing.py --output ./results --max-runs 1000
```

Default strategy is **alpha_only** (lowercase letters only). Default method is **InnerTube API** (paper's approach).

### Web-Based Mode (Alternative)

Instead of using InnerTube API search, you can directly check if video IDs exist via HTTP requests:

```bash
python3 run_dialing.py --output ./results --max-runs 1000 --use-web
```

**How it works**:
```python
# Direct HTTP HEAD request to video URL
url = f"https://www.youtube.com/watch?v={video_id}"
response = requests.head(url, timeout=5.0)

# 200 = exists, 404 = not found
return response.status_code == 200
```

**Comparison**:

| Feature | API Mode (Default) | Web Mode (`--use-web`) |
|---------|-------------------|------------------------|
| **Method** | InnerTube search API | HTTP HEAD requests |
| **Speed** | Fast (batched OR query) | Moderate (8 parallel) |
| **Simplicity** | Complex parsing | Simple status check |
| **Case-insensitive** | Yes (alpha_only trick) | No (exact match only) |
| **Dependencies** | `innertube` library | `requests` library |

**When to use web mode**:
- ✅ You want simplicity (no API parsing)
- ✅ You want direct existence checks
- ✅ InnerTube API has issues
- ✅ You want to verify API results

**Note**: API mode is recommended (paper's method) but web mode is useful for validation or if API fails.

### Common Options

```bash
# Collect until you have 500 unique videos
python3 run_dialing.py --output ./results --target-hits 500

# Use web-based checking (simpler, direct)
python3 run_dialing.py --output ./results --use-web --max-runs 1000

# Use uniform strategy (unbiased but lower hit rate)
python3 run_dialing.py --output ./results --strategy uniform --max-runs 1000

# Faster collection (reduce sleep time, test carefully)
python3 run_dialing.py --output ./results --max-runs 1000 --sleep 0.1
```

### Resume Interrupted Run

```bash
python3 run_dialing.py --resume --output ./results
```

This restores:
- RNG state (exact reproducibility)
- Unique hits collected so far
- Run counter

**For web mode**, add `--use-web` when resuming:
```bash
python3 run_dialing.py --resume --output ./results --use-web
```

### Python API

```python
from config import DialingConfig
from dialing_sampler import DialingSampler

# Start new run
config = DialingConfig(
    batch_size=32,
    max_runs=1000,
    output_dir="./results"
)
sampler = DialingSampler(config)
sampler.run()

# Resume run
config = DialingConfig(output_dir="./results")
sampler = DialingSampler(config, resume=True)
sampler.run()
```

### All Command-Line Options

```
--output DIR             Output directory (required)
--resume                 Resume from previous run
--use-web                Use web-based checking instead of API
--max-runs N             Stop after N queries
--target-hits N          Stop after N unique videos found
--strategy STRATEGY      "alpha_only" (default) or "uniform"
--batch-size N           IDs per query (default: 32)
--sleep SECONDS          Sleep between calls (default: 0.25)
--seed N                 Random seed (default: 42)
--quiet                  No progress output
```

## Configuration Parameters

```python
DialingConfig(
    # Core parameters
    batch_size=32,              # IDs per query (paper uses 32)
    seed=42,                    # Random seed
    use_web_check=False,        # Use web mode instead of API
    
    # Sampling strategy
    id_strategy="alpha_only",   # "alpha_only" (default) or "uniform"
    
    # Stopping criteria
    max_runs=None,              # Max queries (None = unlimited)
    target_hits=None,           # Stop after N unique videos
    
    # API settings
    sleep_sec=0.25,             # Sleep between calls (paper: 0.25s)
    max_retries=3,              # Retry failed calls
    
    # Output
    output_dir="./dialing_results",
    save_interval=10,           # Save RNG state every N runs
    progress_interval=25,       # Print progress every N runs
)
```

### Sampling Strategies

**Alpha-only** (default):
- Only lowercase letters in candidates
- YouTube search is case-insensitive
- Each query checks 2^10 ≈ 1024 case permutations
- **Higher hit rate**, but biased toward letter-only IDs

**Uniform**:
- All characters (a-z, A-Z, 0-9, -, _) equally likely
- **Unbiased sample** of all YouTube videos
- Lower hit rate (~0.001%)

```bash
# Switch to uniform for unbiased sampling
python3 run_dialing.py --output ./results --strategy uniform --max-runs 1000
```

## Data Management

### Output Files

All data saved incrementally to `output_dir/`:

```
output_dir/
├── runs_log.csv           # Summary statistics per query
├── queries_log.csv        # Full query strings
├── hits_unique.csv        # Unique video IDs found
├── returned_ids.jsonl     # Detailed results (JSONL format)
├── rng_state.json         # RNG state for reproducibility
└── metadata.json          # Experiment configuration
```

### File Formats

#### `runs_log.csv`
```csv
run_idx,ts,n_candidates,n_returned_videoids,n_hits_raw,n_hits_new_unique,total_unique_so_far,k_letters_avg,note
1,1768948069.04,32,1,1,1,1,8.4375,ok
2,1768948069.75,32,0,0,0,1,7.7188,ok
```

Columns:
- `run_idx` - Sequential run number
- `ts` - Unix timestamp
- `n_candidates` - IDs queried (usually 32)
- `n_returned_videoids` - Results from API
- `n_hits_raw` - Valid video IDs found
- `n_hits_new_unique` - New unique videos (not seen before)
- `total_unique_so_far` - Cumulative unique count
- `k_letters_avg` - Average letters per candidate ID
- `note` - Status ("ok" or error)

#### `hits_unique.csv`
```csv
ts,run_idx,video_id
1768948069.50,1,Z6L_vCdzv6s
1768948071.66,4,0yPX73tM0sw
```

Each unique video found, with timestamp and discovery run.

#### `returned_ids.jsonl`
JSON Lines format (one JSON object per line):
```json
{"ts": 1768948069.50, "run_idx": 1, "note": "ok", "query": "VTAIjvFu7Wg OR ...", "candidates": ["VTAIjvFu7Wg", ...], "returned_ids": ["Z6L_vCdzv6s"]}
```

Full query details for each run.

#### `rng_state.json`
```json
{"run_idx": 577, "state": [3, [69808505, ...], null]}
```

Random state for exact reproducibility.

### Data Analysis

```python
import pandas as pd

# Load data
runs = pd.read_csv("results/runs_log.csv")
hits = pd.read_csv("results/hits_unique.csv")

# Calculate statistics
total_candidates = runs['n_candidates'].sum()
unique_hits = len(hits)
hit_rate = unique_hits / total_candidates

print(f"Hit rate: {hit_rate:.6f} ({hit_rate*100:.4f}%)")
print(f"Total runs: {len(runs):,}")
print(f"Unique videos: {unique_hits:,}")

# Estimate runs needed for target
target = 1000
estimated_runs = target / (hit_rate * 32)  # 32 = batch_size
print(f"Runs needed for {target} videos: {estimated_runs:,.0f}")
```

## Implementation Details

### Video ID Format

YouTube video IDs are 11 characters:
- **Positions 1-10**: `a-z, A-Z, 0-9, -, _` (64 characters)
- **Position 11**: `AEIMQUYcgkosw048` (16 characters)
- **Total space**: 64^10 × 16 ≈ 1.2 × 10^19

### Critical Bug Fix

**Issue**: YouTube search returns related videos, not exact ID matches.

**Solution**: Filter returned IDs to only keep matches with our candidates:

```python
# In youtube_api.py
candidate_set = set(video_ids)
all_found_ids = self._extract_video_ids(response)
matching_ids = [vid for vid in all_found_ids if vid in candidate_set]
```

Also supports case-insensitive matching for alpha-only strategy.

### Acceleration Options

Current optimizations:
- ✅ Sleep time reduced to 0.25s (from 0.5s)
- ✅ Batch size 32 (paper's recommendation)
- ✅ Efficient set-based ID matching

Potential further optimizations:
1. **Parallel requests**: Run multiple API calls concurrently
2. **Larger batches**: Test if >32 IDs per query works
3. **Reduce sleep**: Carefully test lower sleep times

To test faster collection:
```python
config = DialingConfig(
    sleep_sec=0.1,  # Reduce if no errors
    batch_size=32,
)
```

## Resumability

The system automatically saves state every 10 runs:
- RNG state (exact random sequence)
- All unique hits
- Run counter

Resume with `--resume` flag or `DialingSampler(config, resume=True)`.

**Note**: Resume uses the same `output_dir` to continue appending data.

## Progress Logging

All console output includes readable timestamps:

```
[2024-01-28 15:30:45] [Run 100] new_unique=2 total_unique=45 returned=15 elapsed=52.3s
[2024-01-28 15:31:10] [Run 125] new_unique=1 total_unique=46 returned=18 elapsed=77.8s
```

Format: `[YYYY-MM-DD HH:MM:SS]` for easy monitoring and debugging.

## Troubleshooting

### API Errors
```
WARNING: Query failed after 3 attempts: ...
```
**Solutions**:
- Increase `sleep_sec`: `--sleep 0.5`
- Try web mode: `--use-web`
- Check internet connection

### Low Hit Rate (Uniform Strategy)
Expected behavior! Hit rate is ~0.001% for uniform sampling. Default is now `alpha_only` for higher hit rate.

### Web Mode vs API Mode
If InnerTube API has issues, switch to web mode:
```bash
python3 run_dialing.py --output ./results --use-web --max-runs 100
```

Web mode fetches full pages and parses HTML for video availability (~8x slower than API but more robust).

### Memory Issues
Data is saved incrementally. If memory is still an issue:
- Set `save_queries=False` and `save_returned_ids=False`
- Only essential data kept in memory

## Citation

```bibtex
@article{mcgrady2023dialing,
  title={Dialing for Videos: A Random Sample of YouTube},
  author={McGrady, Richard and Zheng, Kevin and Curran, Ryan and 
          Baumgartner, Jason and Zuckerman, Ethan},
  journal={Journal of Quantitative Description: Digital Media},
  volume={3},
  year={2023},
  doi={10.51685/jqd.2023.022}
}
```

## Project Structure

```
dialing/
├── config.py              # Configuration (alpha_only default, web mode option)
├── id_generator.py        # Random ID generation
├── youtube_api.py         # InnerTube API interface (with bug fixes)
├── youtube_web.py         # Web-based checker (HTTP requests)
├── data_manager.py        # Data persistence
├── dialing_sampler.py     # Main orchestration
├── run_dialing.py         # CLI
└── README.md              # This file
```

**Key features**:
- ✅ Bug fix: Only returns matched video IDs (not related videos)
- ✅ Case-insensitive matching for alpha_only strategy
- ✅ Two collection modes (API search + web-based)
- ✅ Resumability with RNG state preservation
- ✅ Incremental data saving (no data loss)
- ✅ Timestamp logging for monitoring
- ✅ Clean command-line interface
