#!/usr/bin/env python3
"""
Script to find non-scraped URLs from lists/vinyl.json and store them in lists/vinyl2.json.

This script:
1. Loads already scraped URLs from data/Vinyl.jsonl (and all split files)
2. Loads 404 URLs from lists/vinyl_404.json
3. Filters out scraped and 404 URLs from lists/vinyl.json
4. Saves the remaining non-scraped URLs to lists/vinyl2.json
"""

import json
import os
import glob
import re
import sys
from pathlib import Path


def extract_release_id(url):
    """Extract release ID from URL"""
    # URL format: https://api.discogs.com/releases/249504
    match = re.search(r'/releases/(\d+)', url)
    if match:
        return match.group(1)
    else:
        match = re.search(r'/masters/(\d+)', url)
        if match:
            return match.group(1)
    return None


def get_all_output_files(output_file='data/Vinyl.jsonl'):
    """Get all output files including split files (original + all _partN files)"""
    files = []
    base_dir = os.path.dirname(output_file)
    base_name = os.path.basename(output_file)
    name_without_ext = os.path.splitext(base_name)[0]
    ext = os.path.splitext(base_name)[1]
    
    # Check original file
    if os.path.exists(output_file):
        files.append(output_file)
    
    # Check all split files (_part1, _part2, etc.)
    if base_dir:
        pattern = os.path.join(base_dir, f"{name_without_ext}_part*{ext}")
    else:
        pattern = f"{name_without_ext}_part*{ext}"
    
    split_files = glob.glob(pattern)
    # Sort by part number to process in order
    split_files.sort(key=lambda x: int(re.search(r'_part(\d+)', x).group(1)) if re.search(r'_part(\d+)', x) else 0)
    files.extend(split_files)
    
    return files


def load_scraped_urls(output_file='data/Vinyl.jsonl'):
    """Load already scraped release URLs from all output files"""
    scraped_urls = set()
    
    try:
        all_files = get_all_output_files(output_file)
        
        if not all_files:
            print(f'No output files found, starting fresh')
            return scraped_urls
        
        total_loaded = 0
        for file_path in all_files:
            if not os.path.exists(file_path):
                continue
            
            # Check if file is JSONL format
            is_jsonl = file_path.endswith('.jsonl')
            
            if is_jsonl:
                # Read JSONL format (one JSON object per line)
                file_count = 0
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:  # Skip empty lines
                            continue
                        try:
                            item = json.loads(line)
                            release_code = item.get('release_code', '')
                            if release_code:
                                scraped_urls.add(str(release_code))
                                file_count += 1
                        except json.JSONDecodeError:
                            continue
                total_loaded += file_count
                print(f'Loaded {file_count:,} URLs from {os.path.basename(file_path)}')
            else:
                # Read traditional JSON format
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Handle both list and single dict formats
                file_count = 0
                if isinstance(data, list):
                    for item in data:
                        release_code = item.get('release_code', '')
                        if release_code:
                            scraped_urls.add(str(release_code))
                            file_count += 1
                elif isinstance(data, dict):
                    release_code = data.get('release_code', '')
                    if release_code:
                        scraped_urls.add(str(release_code))
                        file_count += 1
                total_loaded += file_count
                print(f'Loaded {file_count:,} URLs from {os.path.basename(file_path)}')
        
        print(f'Loaded {len(scraped_urls):,} unique already scraped URLs from {len(all_files)} file(s)')
    except json.JSONDecodeError as e:
        print(f'Warning: Failed to parse output file (may be empty or corrupted): {e}', file=sys.stderr)
    except Exception as e:
        print(f'Warning: Error reading output files: {e}', file=sys.stderr)
    
    return scraped_urls


def load_404_urls(_404_file='lists/vinyl_404.json'):
    """Load 404 URLs from file"""
    _404_urls = set()
    
    try:
        if os.path.exists(_404_file):
            with open(_404_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both list and single dict formats
            if isinstance(data, list):
                for item in data:
                    release_id = item.get('release_id') or item.get('release_code')
                    if release_id:
                        _404_urls.add(str(release_id))
            elif isinstance(data, dict):
                release_id = data.get('release_id') or data.get('release_code')
                if release_id:
                    _404_urls.add(str(release_id))
            
            print(f'Loaded {len(_404_urls):,} 404 URLs from {_404_file}')
        else:
            print(f'404 file {_404_file} does not exist, starting fresh')
    except json.JSONDecodeError as e:
        print(f'Warning: Failed to parse 404 file (may be empty or corrupted): {e}', file=sys.stderr)
    except Exception as e:
        print(f'Warning: Error reading 404 file: {e}', file=sys.stderr)
    
    return _404_urls


def find_non_scraped_urls(input_file='lists/vinyl.json', output_file='lists/vinyl2.json',
                          scraped_output_file='data/Vinyl.jsonl', _404_file='lists/vinyl_404.json'):
    """Find non-scraped URLs from input file and save to output file"""
    
    print("="*60)
    print("Finding non-scraped URLs")
    print("="*60)
    
    # Load scraped URLs
    print("\n1. Loading scraped URLs...")
    scraped_urls = load_scraped_urls(scraped_output_file)
    
    # Load 404 URLs
    print("\n2. Loading 404 URLs...")
    _404_urls = load_404_urls(_404_file)
    
    # Load input file
    print(f"\n3. Loading input file: {input_file}")
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse JSON file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Error loading input file: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Handle both list and single dict formats
    input_items = []
    if isinstance(data, list):
        input_items = data
    elif isinstance(data, dict):
        input_items = [data]
    else:
        print(f"Error: Expected JSON array or object, got {type(data).__name__}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Loaded {len(input_items):,} items from input file")
    
    # Filter out already scraped URLs and 404 URLs
    print("\n4. Filtering non-scraped URLs...")
    non_scraped_items = []
    skipped_scraped = 0
    skipped_404 = 0
    
    for idx, item in enumerate(input_items):
        if (idx + 1) % 100000 == 0:
            print(f"  Processed {idx + 1:,} / {len(input_items):,} items ({100 * (idx + 1) / len(input_items):.1f}%)...", end='\r')
        
        # Get release_id and release_url from item
        release_code = item.get('release_id')
        release_url = item.get('release_url') or item.get('resource_url', '')
        
        # Extract release_id from URL as well
        extracted_release_id = extract_release_id(release_url) if release_url else None
        
        # Check if this URL should be skipped
        release_code_str = str(release_code) if release_code is not None else None
        extracted_id_str = str(extracted_release_id) if extracted_release_id is not None else None
        
        # Skip if release_code is in scraped or 404 sets
        if release_code_str and (release_code_str in scraped_urls or release_code_str in _404_urls):
            if release_code_str in scraped_urls:
                skipped_scraped += 1
            if release_code_str in _404_urls:
                skipped_404 += 1
            continue
        
        # Skip if extracted_release_id is in scraped or 404 sets
        if extracted_id_str and (extracted_id_str in scraped_urls or extracted_id_str in _404_urls):
            if extracted_id_str in scraped_urls:
                skipped_scraped += 1
            if extracted_id_str in _404_urls:
                skipped_404 += 1
            continue
        
        # URL is not in scraped or 404 sets, add it
        non_scraped_items.append(item)
    
    print(f"\n  Processed {len(input_items):,} items")
    
    # Print statistics
    print("\n" + "="*60)
    print("Statistics:")
    print("="*60)
    print(f"Total items in input file:     {len(input_items):,}")
    print(f"Skipped (already scraped):     {skipped_scraped:,}")
    print(f"Skipped (404 URLs):            {skipped_404:,}")
    print(f"Non-scraped items:             {len(non_scraped_items):,}")
    print("="*60)
    
    # Save non-scraped items to output file
    print(f"\n5. Saving non-scraped items to: {output_file}")
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(non_scraped_items, f, indent=2, ensure_ascii=False)
    
    print(f"Successfully saved {len(non_scraped_items):,} non-scraped items to {output_file}")
    print("\nDone!")


if __name__ == '__main__':
    find_non_scraped_urls()

