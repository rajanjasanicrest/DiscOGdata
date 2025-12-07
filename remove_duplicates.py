#!/usr/bin/env python3
"""
Script to remove duplicate entries from a JSONL file.

Usage:
    python remove_duplicates.py input.jsonl [output.jsonl] [--key KEY_FIELD] [--in-place]

Options:
    input.jsonl      Path to input JSONL file
    output.jsonl     Path to output JSONL file (optional, defaults to input_file_deduplicated.jsonl)
    --key KEY_FIELD  Field name to use for deduplication (default: 'release_code')
    --in-place       Overwrite the input file with deduplicated results
"""

import json
import argparse
import sys
from pathlib import Path
from collections import OrderedDict


def remove_duplicates(input_file, output_file=None, key_field='release_code', in_place=False):
    """
    Remove duplicate entries from a JSONL file based on a specified key field.
    
    Args:
        input_file: Path to input JSONL file
        output_file: Path to output JSONL file (if None and not in_place, auto-generates name)
        key_field: Field name to use for deduplication
        in_place: If True, overwrite input file with results
    
    Returns:
        tuple: (total_lines, unique_lines, duplicates_removed)
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    if in_place:
        output_path = input_path
    elif output_file:
        output_path = Path(output_file)
    else:
        # Auto-generate output filename
        output_path = input_path.parent / f"{input_path.stem}_deduplicated{input_path.suffix}"
    
    seen_keys = set()
    unique_items = OrderedDict()
    total_lines = 0
    duplicates_count = 0
    missing_key_count = 0
    
    print(f"Reading from: {input_path}")
    print(f"Deduplication key: '{key_field}'")
    
    # Read and deduplicate
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                total_lines += 1
                line = line.strip()
                
                if not line:
                    continue
                
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping invalid JSON on line {line_num}: {e}", file=sys.stderr)
                    continue
                
                # Extract key value
                key_value = item.get(key_field)
                
                if key_value is None:
                    missing_key_count += 1
                    print(f"Warning: Missing '{key_field}' field on line {line_num}, skipping", file=sys.stderr)
                    continue
                
                # Convert key to string for consistent comparison
                key_str = str(key_value)
                
                if key_str in seen_keys:
                    duplicates_count += 1
                else:
                    seen_keys.add(key_str)
                    unique_items[key_str] = item
        
        # Write unique items to output file
        print(f"\nWriting to: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            for item in unique_items.values():
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
        
        # Print statistics
        print("\n" + "="*60)
        print("Deduplication Statistics:")
        print("="*60)
        print(f"Total lines processed:     {total_lines:,}")
        print(f"Unique entries:            {len(unique_items):,}")
        print(f"Duplicates removed:        {duplicates_count:,}")
        print(f"Missing key field:         {missing_key_count:,}")
        print(f"Output file:               {output_path}")
        print("="*60)
        
        return total_lines, len(unique_items), duplicates_count
        
    except Exception as e:
        print(f"Error processing file: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Remove duplicate entries from a JSONL file',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('input_file', help='Path to input JSONL file')
    parser.add_argument('output_file', nargs='?', default=None,
                       help='Path to output JSONL file (optional)')
    parser.add_argument('--key', '--key-field', dest='key_field', default='release_code',
                       help='Field name to use for deduplication (default: release_code)')
    parser.add_argument('--in-place', action='store_true',
                       help='Overwrite the input file with deduplicated results')
    
    args = parser.parse_args()
    
    if args.in_place and args.output_file:
        print("Error: Cannot use both --in-place and specify an output file.", file=sys.stderr)
        sys.exit(1)
    
    remove_duplicates(
        args.input_file,
        args.output_file,
        args.key_field,
        args.in_place
    )


if __name__ == '__main__':
    main()

