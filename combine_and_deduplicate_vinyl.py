#!/usr/bin/env python3
"""
Script to combine lists/vinyl.json and lists/vinyl2.json, remove duplicates 
based on release_id, and save as compact JSON to lists/vinyl.json.
"""

import json
import os
import sys
from pathlib import Path


def combine_and_deduplicate(input_file1='lists/vinyl.json', input_file2='lists/vinyl2.json', 
                            output_file='lists/vinyl.json'):
    """Combine two JSON files, remove duplicates based on release_id, and save as compact JSON"""
    
    print("="*60)
    print("Combining and Deduplicating Vinyl Files")
    print("="*60)
    
    all_items = []
    seen_ids = set()
    duplicates_count = 0
    missing_id_count = 0
    
    # Read first file
    print(f"\n1. Reading {input_file1}...")
    if os.path.exists(input_file1):
        try:
            with open(input_file1, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both list and single dict formats
            items1 = []
            if isinstance(data, list):
                items1 = data
            elif isinstance(data, dict):
                items1 = [data]
            else:
                print(f"Warning: Unexpected format in {input_file1}, skipping", file=sys.stderr)
                items1 = []
            
            print(f"   Loaded {len(items1):,} items from {input_file1}")
            
            # Process items and track seen IDs
            for idx, item in enumerate(items1):
                if (idx + 1) % 100000 == 0:
                    print(f"   Processing {idx + 1:,} / {len(items1):,} items ({100 * (idx + 1) / len(items1):.1f}%)...", end='\r')
                
                release_id = item.get('release_id')
                if release_id is None:
                    missing_id_count += 1
                    continue
                
                release_id_str = str(release_id)
                if release_id_str not in seen_ids:
                    seen_ids.add(release_id_str)
                    all_items.append(item)
                else:
                    duplicates_count += 1
            
            print(f"   Processed {len(items1):,} items from {input_file1}")
            
        except json.JSONDecodeError as e:
            print(f"   Warning: Failed to parse {input_file1}: {e}", file=sys.stderr)
        except Exception as e:
            print(f"   Warning: Failed to read {input_file1}: {e}", file=sys.stderr)
    else:
        print(f"   File {input_file1} does not exist, skipping")
    
    # Read second file
    print(f"\n2. Reading {input_file2}...")
    if os.path.exists(input_file2):
        try:
            with open(input_file2, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both list and single dict formats
            items2 = []
            if isinstance(data, list):
                items2 = data
            elif isinstance(data, dict):
                items2 = [data]
            else:
                print(f"Warning: Unexpected format in {input_file2}, skipping", file=sys.stderr)
                items2 = []
            
            print(f"   Loaded {len(items2):,} items from {input_file2}")
            
            # Process items and track seen IDs
            for idx, item in enumerate(items2):
                if (idx + 1) % 100000 == 0:
                    print(f"   Processing {idx + 1:,} / {len(items2):,} items ({100 * (idx + 1) / len(items2):.1f}%)...", end='\r')
                
                release_id = item.get('release_id')
                if release_id is None:
                    missing_id_count += 1
                    continue
                
                release_id_str = str(release_id)
                if release_id_str not in seen_ids:
                    seen_ids.add(release_id_str)
                    all_items.append(item)
                else:
                    duplicates_count += 1
            
            print(f"   Processed {len(items2):,} items from {input_file2}")
            
        except json.JSONDecodeError as e:
            print(f"   Error: Failed to parse {input_file2}: {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"   Error: Failed to read {input_file2}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"   Error: File {input_file2} does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Print statistics
    print("\n" + "="*60)
    print("Statistics:")
    print("="*60)
    total_processed = len(all_items) + duplicates_count
    print(f"Total items processed:     {total_processed:,}")
    print(f"Duplicates removed:        {duplicates_count:,}")
    print(f"Items without release_id:  {missing_id_count:,}")
    print(f"Unique items:              {len(all_items):,}")
    print("="*60)
    
    # Save as compact JSON (no indentation)
    print(f"\n3. Saving to {output_file} (compact JSON format)...")
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_items, f, ensure_ascii=False, separators=(',', ':'))
        
        # Get file size
        file_size = os.path.getsize(output_file)
        file_size_mb = file_size / (1024 * 1024)
        
        print(f"Successfully saved {len(all_items):,} unique items to {output_file}")
        print(f"File size: {file_size_mb:.2f} MB")
        print("\nDone!")
        
    except Exception as e:
        print(f"Error: Failed to save output file: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    combine_and_deduplicate()

