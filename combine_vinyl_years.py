#!/usr/bin/env python3
"""
Script to combine all vinyl year files (vinyl_1952.json to vinyl_2024.json) 
from the lists folder into a single vinyl2.json file.
"""

import json
import os
import sys
from pathlib import Path


def combine_vinyl_year_files(lists_dir='lists', output_file='lists/vinyl2.json', start_year=1952, end_year=2024):
    """Combine all vinyl year files into a single output file"""
    
    print("="*60)
    print("Combining Vinyl Year Files")
    print("="*60)
    
    lists_path = Path(lists_dir)
    if not lists_path.exists():
        print(f"Error: Lists directory '{lists_dir}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Collect all year files
    all_items = []
    files_processed = []
    files_not_found = []
    
    print(f"\nScanning for files from {start_year} to {end_year}...")
    
    for year in range(start_year, end_year + 1):
        year_file = lists_path / f"vinyl_{year}.json"
        
        if not year_file.exists():
            files_not_found.append(str(year_file))
            continue
        
        try:
            print(f"Reading {year_file.name}...", end=' ')
            with open(year_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both list and single dict formats
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = [data]
            else:
                print(f"Warning: Unexpected format in {year_file.name}, skipping", file=sys.stderr)
                continue
            
            all_items.extend(items)
            files_processed.append((year_file.name, len(items)))
            print(f"✓ {len(items):,} items")
            
        except json.JSONDecodeError as e:
            print(f"Error: Failed to parse {year_file.name}: {e}", file=sys.stderr)
            continue
        except Exception as e:
            print(f"Error: Failed to read {year_file.name}: {e}", file=sys.stderr)
            continue
    
    # Print summary
    print("\n" + "="*60)
    print("Summary:")
    print("="*60)
    print(f"Files processed:        {len(files_processed)}")
    print(f"Files not found:        {len(files_not_found)}")
    print(f"Total items combined:   {len(all_items):,}")
    
    if files_not_found:
        print(f"\nFiles not found (first 10):")
        for f in files_not_found[:10]:
            print(f"  - {f}")
        if len(files_not_found) > 10:
            print(f"  ... and {len(files_not_found) - 10} more")
    
    # Save combined data
    print(f"\nSaving combined data to: {output_file}")
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_items, f, indent=2, ensure_ascii=False)
        
        print(f"Successfully saved {len(all_items):,} items to {output_file}")
        print("\nDone!")
        
    except Exception as e:
        print(f"Error: Failed to save output file: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    combine_vinyl_year_files()

