#!/usr/bin/env python3
"""
Split a large JSONL file into smaller parts.

This script reads a JSONL file line by line and splits it into multiple files,
each containing a maximum number of items (default: 200,000).

Usage:
    python split_jsonl.py data/Vinyl.jsonl
    python split_jsonl.py data/Vinyl.jsonl --max-items 200000
    python split_jsonl.py data/Vinyl.jsonl --backup
"""

import json
import sys
import os
import argparse
import shutil
from pathlib import Path


def split_jsonl_file(input_file, max_items_per_file=200000, backup=False):
    """
    Split a JSONL file into smaller parts.
    
    Args:
        input_file: Path to input JSONL file
        max_items_per_file: Maximum number of items per output file (default: 200,000)
        backup: If True, create a backup of the original file before splitting
    """
    input_path = Path(input_file)
    
    # Check if input file exists
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Check if it's a JSONL file
    if not input_file.endswith('.jsonl'):
        print(f"Warning: File '{input_file}' doesn't have .jsonl extension. Proceeding anyway...")
    
    # Get file info
    base_dir = input_path.parent
    base_name = input_path.name
    name_without_ext = os.path.splitext(base_name)[0]
    ext = os.path.splitext(base_name)[1]
    
    # Create backup (always recommended for safety)
    backup_path = base_dir / f"{name_without_ext}_backup{ext}"
    if backup or not backup_path.exists():
        print(f"Creating backup: {backup_path}")
        shutil.copy2(input_path, backup_path)
        print(f"Backup created successfully.")
    else:
        print(f"Backup already exists: {backup_path}")
        print(f"Using existing backup. Original file will be replaced.")
    
    # Count total lines first (for progress)
    print(f"Counting items in {input_path}...")
    total_items = 0
    with open(input_path, 'r', encoding='utf-8') as f:
        for _ in f:
            total_items += 1
    print(f"Found {total_items:,} items in the file.")
    
    if total_items == 0:
        print("File is empty. Nothing to split.")
        return
    
    # Calculate number of output files needed
    num_output_files = (total_items + max_items_per_file - 1) // max_items_per_file
    print(f"Will create {num_output_files} file(s) with max {max_items_per_file:,} items each.")
    
    # Determine output file paths
    # Part 1 will use the original filename (we'll handle this carefully)
    # Part 2+ will use _part2, _part3, etc.
    output_files = []
    temp_part1_path = base_dir / f"{name_without_ext}_part1_temp{ext}"  # Temporary file for part 1
    
    for part_num in range(1, num_output_files + 1):
        if part_num == 1:
            # Part 1: Use temp file first, then we'll move it to original
            output_path = temp_part1_path
        else:
            output_path = base_dir / f"{name_without_ext}_part{part_num}{ext}"
        output_files.append(output_path)
    
    # Read and split the file
    print(f"\nSplitting file...")
    current_file_index = 0
    current_file = None
    items_in_current_file = 0
    total_written = 0
    
    try:
        with open(input_path, 'r', encoding='utf-8') as infile:
            for line_num, line in enumerate(infile, 1):
                line = line.strip()
                if not line:  # Skip empty lines
                    continue
                
                # Check if we need to open a new file
                if current_file is None or items_in_current_file >= max_items_per_file:
                    # Close previous file if open
                    if current_file is not None:
                        current_file.close()
                    
                    # Open next file
                    current_file_index += 1
                    if current_file_index > len(output_files):
                        print(f"Error: More items than expected. Stopping at {total_written:,} items.")
                        break
                    
                    output_path = output_files[current_file_index - 1]
                    current_file = open(output_path, 'w', encoding='utf-8')
                    items_in_current_file = 0
                    print(f"Writing to: {output_path.name} (part {current_file_index})")
                
                # Write line to current file
                try:
                    # Validate JSON before writing
                    json.loads(line)  # Validate it's valid JSON
                    current_file.write(line + '\n')
                    items_in_current_file += 1
                    total_written += 1
                    
                    # Progress indicator
                    if total_written % 10000 == 0:
                        print(f"  Processed {total_written:,} / {total_items:,} items ({100 * total_written / total_items:.1f}%)...", end='\r')
                except json.JSONDecodeError as e:
                    print(f"\nWarning: Skipping invalid JSON at line {line_num}: {e}")
                    continue
        
        # Close last file
        if current_file is not None:
            current_file.close()
        
        print(f"\n\nCompleted! Split {total_written:,} items into {current_file_index} file(s).")
        
        # Move part 1 from temp file to original filename
        if temp_part1_path.exists() and current_file_index > 0:
            print(f"\nMoving part 1 to original filename: {input_path.name}")
            # Remove original file (it's already backed up if backup=True)
            if input_path.exists():
                input_path.unlink()
            # Move temp file to original filename
            temp_part1_path.rename(input_path)
            print(f"Part 1 moved successfully.")
        
        # Show summary
        print(f"\nSplit files created:")
        # Show original file (part 1)
        if input_path.exists():
            with open(input_path, 'r', encoding='utf-8') as f:
                item_count = sum(1 for _ in f)
            file_size = os.path.getsize(input_path) / (1024 * 1024)  # Size in MB
            print(f"  - {input_path.name}: {item_count:,} items ({file_size:.2f} MB)")
        
        # Show other parts
        for i in range(2, current_file_index + 1):
            output_path = base_dir / f"{name_without_ext}_part{i}{ext}"
            if output_path.exists():
                with open(output_path, 'r', encoding='utf-8') as f:
                    item_count = sum(1 for _ in f)
                file_size = os.path.getsize(output_path) / (1024 * 1024)  # Size in MB
                print(f"  - {output_path.name}: {item_count:,} items ({file_size:.2f} MB)")
        
        print(f"\nSplit completed successfully!")
        if backup:
            print(f"Original file backed up as: {name_without_ext}_backup{ext}")
        
    except Exception as e:
        print(f"\nError during splitting: {e}", file=sys.stderr)
        if current_file is not None:
            current_file.close()
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Split a large JSONL file into smaller parts',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python split_jsonl.py data/Vinyl.jsonl
  python split_jsonl.py data/Vinyl.jsonl --max-items 200000
  python split_jsonl.py data/Vinyl.jsonl --backup
        """
    )
    parser.add_argument('input_file', help='Path to input JSONL file')
    parser.add_argument('--max-items', type=int, default=200000,
                        help='Maximum number of items per output file (default: 200000)')
    parser.add_argument('--backup', action='store_true',
                        help='Create a backup of the original file before splitting')
    
    args = parser.parse_args()
    
    split_jsonl_file(args.input_file, args.max_items, args.backup)


if __name__ == '__main__':
    main()

