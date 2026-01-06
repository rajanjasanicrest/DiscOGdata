#!/usr/bin/env python3
"""
Script to remove duplicate entries from lists/vinyl.json based on release_id.

Usage:
    python remove_duplicates_vinyl.py [--in-place] [--backup]
    
Options:
    --in-place    Overwrite the input file with deduplicated results
    --backup      Create a backup of the original file before processing
"""

import json
import argparse
import sys
from pathlib import Path
from collections import OrderedDict


def remove_duplicates_vinyl(input_file='lists/vinyl.json', output_file=None, in_place=False, backup=False):
    """
    Remove duplicate entries from vinyl.json based on release_id.
    
    Args:
        input_file: Path to input JSON file (default: lists/vinyl.json)
        output_file: Path to output JSON file (if None and not in_place, auto-generates name)
        in_place: If True, overwrite input file with results
        backup: If True, create a backup of the original file
    
    Returns:
        tuple: (total_items, unique_items, duplicates_removed)
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Create backup if requested
    if backup:
        backup_path = input_path.parent / f"{input_path.stem}_backup{input_path.suffix}"
        print(f"Creating backup: {backup_path}")
        try:
            import shutil
            shutil.copy2(input_path, backup_path)
            print(f"Backup created successfully: {backup_path}")
        except Exception as e:
            print(f"Warning: Failed to create backup: {e}", file=sys.stderr)
    
    if in_place:
        output_path = input_path
    elif output_file:
        output_path = Path(output_file)
    else:
        # Auto-generate output filename
        output_path = input_path.parent / f"{input_path.stem}_deduplicated{input_path.suffix}"
    
    seen_ids = set()
    unique_items = []
    total_items = 0
    duplicates_count = 0
    missing_id_count = 0
    
    print(f"Reading from: {input_path}")
    print("Deduplication key: 'release_id'")
    print("Processing... (this may take a while for large files)")
    
    # Read and deduplicate
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            print(f"Error: Expected JSON array, got {type(data).__name__}", file=sys.stderr)
            sys.exit(1)
        
        total_items = len(data)
        
        # Process items
        for idx, item in enumerate(data):
            if (idx + 1) % 100000 == 0:
                print(f"  Processed {idx + 1:,} / {total_items:,} items ({100 * (idx + 1) / total_items:.1f}%)...", end='\r')
            
            # Extract release_id
            release_id = item.get('release_id')
            
            if release_id is None:
                missing_id_count += 1
                if missing_id_count <= 10:  # Only show first 10 warnings
                    print(f"\nWarning: Missing 'release_id' field at index {idx}, skipping", file=sys.stderr)
                continue
            
            # Convert to string for consistent comparison
            release_id_str = str(release_id)
            
            if release_id_str in seen_ids:
                duplicates_count += 1
            else:
                seen_ids.add(release_id_str)
                unique_items.append(item)
        
        print(f"\n  Processed {total_items:,} items")
        
        # Write unique items to output file
        print(f"\nWriting {len(unique_items):,} unique items to: {output_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(unique_items, f, ensure_ascii=False, indent=2)
        
        # Print statistics
        print("\n" + "="*60)
        print("Deduplication Statistics:")
        print("="*60)
        print(f"Total items processed:      {total_items:,}")
        print(f"Unique entries:             {len(unique_items):,}")
        print(f"Duplicates removed:         {duplicates_count:,}")
        print(f"Missing release_id:         {missing_id_count:,}")
        print(f"Output file:                {output_path}")
        if backup:
            print(f"Backup file:                {backup_path}")
        print("="*60)
        
        return total_items, len(unique_items), duplicates_count
        
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error processing file: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Remove duplicate entries from lists/vinyl.json based on release_id',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--input', '--input-file', dest='input_file', default='lists/vinyl.json',
                       help='Path to input JSON file (default: lists/vinyl.json)')
    parser.add_argument('--output', '--output-file', dest='output_file', default=None,
                       help='Path to output JSON file (optional, defaults to input_file_deduplicated.json)')
    parser.add_argument('--in-place', action='store_true',
                       help='Overwrite the input file with deduplicated results')
    parser.add_argument('--backup', action='store_true',
                       help='Create a backup of the original file before processing')
    
    args = parser.parse_args()
    
    if args.in_place and args.output_file:
        print("Error: Cannot use both --in-place and specify an output file.", file=sys.stderr)
        sys.exit(1)
    
    remove_duplicates_vinyl(
        args.input_file,
        args.output_file,
        args.in_place,
        args.backup
    )


if __name__ == '__main__':
    main()

