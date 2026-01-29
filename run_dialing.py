#!/usr/bin/env python3
"""
Command-line interface for YouTube Video ID Dialing Sampler
"""

import argparse
import sys
from pathlib import Path

from config import DialingConfig
from dialing_sampler import DialingSampler


def main():
    parser = argparse.ArgumentParser(
        description="YouTube Video ID Dialing Sampler - Random sampling via search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start new run
  python3 run_dialing.py --output ./results --max-runs 1000
  
  # Resume from previous run
  python3 run_dialing.py --resume --output ./results
  
  # Target-based collection
  python3 run_dialing.py --output ./results --target-hits 500
  
  # Alpha-only strategy (higher hit rate, biased sample)
  python3 run_dialing.py --output ./results --strategy alpha_only --max-runs 1000
        """
    )
    
    # Core parameters
    params_group = parser.add_argument_group('parameters')
    params_group.add_argument('--use-web', action='store_true',
                             help='Use web-based checking instead of InnerTube API (faster, simpler)')
    params_group.add_argument('--batch-size', type=int, help='Number of IDs per query')
    params_group.add_argument('--seed', type=int, help='Random seed')
    params_group.add_argument('--strategy', 
                             choices=['uniform', 'alpha_only'],
                             help='ID generation strategy (default: alpha_only)')
    params_group.add_argument('--max-runs', type=int, help='Maximum number of runs')
    params_group.add_argument('--target-hits', type=int, 
                             help='Stop after collecting this many unique videos')
    params_group.add_argument('--sleep', type=float, 
                             help='Seconds to sleep between API calls')
    
    # Output
    output_group = parser.add_argument_group('output')
    output_group.add_argument('--output', type=str, 
                             help='Output directory for results')
    output_group.add_argument('--resume', action='store_true',
                             help='Resume from previous run in output directory')
    output_group.add_argument('--quiet', action='store_true',
                             help='Suppress progress output')
    
    args = parser.parse_args()
    
    # Build configuration
    config_kwargs = {}
    
    if args.use_web:
        config_kwargs['use_web_check'] = True
    if args.batch_size is not None:
        config_kwargs['batch_size'] = args.batch_size
    if args.seed is not None:
        config_kwargs['seed'] = args.seed
    if args.strategy is not None:
        config_kwargs['id_strategy'] = args.strategy
    if args.max_runs is not None:
        config_kwargs['max_runs'] = args.max_runs
    if args.target_hits is not None:
        config_kwargs['target_hits'] = args.target_hits
    if args.sleep is not None:
        config_kwargs['sleep_sec'] = args.sleep
    if args.output is not None:
        config_kwargs['output_dir'] = args.output
    
    # Create config
    try:
        config = DialingConfig(**config_kwargs)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Validate resume
    if args.resume and not Path(config.output_dir).exists():
        print(f"Error: Cannot resume - output directory does not exist: {config.output_dir}", 
              file=sys.stderr)
        sys.exit(1)
    
    # Create and run sampler
    try:
        sampler = DialingSampler(config, resume=args.resume)
        sampler.run(verbose=not args.quiet)
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
