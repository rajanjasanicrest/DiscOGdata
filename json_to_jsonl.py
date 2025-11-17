#!/usr/bin/env python3
"""
Convert JSON file to JSONL (JSON Lines) format.

JSONL format has one JSON object per line, making it easier to process
large files line-by-line without loading everything into memory.

Usage:
    python json_to_jsonl.py input.json output.jsonl
    python json_to_jsonl.py input.json output.jsonl --pretty
"""

import json
import sys
import argparse
from pathlib import Path


def convert_json_to_jsonl(input_file='data/HDCD.json', output_file='data/HDCD2.jsonl', pretty=False):
    """
    Convert a JSON file to JSONL format.
    
    Args:
        input_file: Path to input JSON file
        output_file: Path to output JSONL file
        pretty: If True, pretty-print each JSON object (not recommended for large files)
    """
    input_path = Path(input_file)
    output_path = Path(output_file)
    
    # Check if input file exists
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    print(f"Reading JSON from: {input_path}")
    print(f"Writing JSONL to: {output_path}")
    
    try:
        # Read and parse JSON
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Write to JSONL
        with open(output_path, 'w', encoding='utf-8') as f:
            if isinstance(data, list):
                # If it's an array, write each element as a line
                print(f"Converting array with {len(data)} items...")
                for i, item in enumerate(data):
                    if pretty:
                        json_line = json.dumps(item, ensure_ascii=False, indent=2)
                        # Replace newlines with spaces for JSONL format
                        json_line = ' '.join(json_line.splitlines())
                    else:
                        json_line = json.dumps(item, ensure_ascii=False)
                    f.write(json_line + '\n')
                    
                    # Progress indicator for large files
                    if (i + 1) % 1000 == 0:
                        print(f"  Processed {i + 1:,} items...", end='\r')
                
                print(f"\nCompleted! Converted {len(data):,} items to JSONL format.")
                
            elif isinstance(data, dict):
                # If it's a single object, write it as one line
                print("Converting single object...")
                if pretty:
                    json_line = json.dumps(data, ensure_ascii=False, indent=2)
                    json_line = ' '.join(json_line.splitlines())
                else:
                    json_line = json.dumps(data, ensure_ascii=False)
                f.write(json_line + '\n')
                print("Completed! Converted object to JSONL format.")
                
            else:
                # Primitive types (string, number, etc.)
                print("Converting primitive value...")
                json_line = json.dumps(data, ensure_ascii=False)
                f.write(json_line + '\n')
                print("Completed! Converted value to JSONL format.")
        
        print(f"Output written to: {output_path}")
        
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in input file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    
    convert_json_to_jsonl()


if __name__ == '__main__':
    main()

