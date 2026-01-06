import json
import os
import glob
from pathlib import Path

def count_jsonl(path):
    """Count lines in a JSONL file."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            return sum(1 for line in file if line.strip())
    except Exception as e:
        print(f"Error reading {path}: {e}")
        return 0


def count_json(path):
    """Count items in a JSON array file."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            data = json.load(file)
            if isinstance(data, list):
                return len(data)
            elif isinstance(data, dict):
                return 1
            else:
                return 0
    except Exception as e:
        print(f"Error reading {path}: {e}")
        return 0


def find_vinyl_files(base_dir='data', pattern='Vinyl'):
    """Find all vinyl-related files (original + parts) in the specified directory."""
    base_path = Path(base_dir)
    if not base_path.exists():
        return []
    
    files = []
    
    # Find original file (Vinyl.jsonl or vinyl.json)
    for ext in ['.jsonl', '.json']:
        original_file = base_path / f'{pattern}{ext}'
        if original_file.exists():
            files.append(original_file)
            break
    
    # Find all part files (Vinyl_part1.jsonl, Vinyl_part2.jsonl, etc.)
    for ext in ['.jsonl', '.json']:
        pattern_path = base_path / f'{pattern}_part*{ext}'
        part_files = sorted(glob.glob(str(pattern_path)))
        # Sort by part number
        part_files.sort(key=lambda x: int(Path(x).stem.split('_part')[-1]) if '_part' in Path(x).stem else 0)
        files.extend([Path(f) for f in part_files])
    
    return files


def count_all_vinyl_files(base_dir='data', pattern='Vinyl'):
    """Count items across all vinyl files (original + all parts)."""
    files = find_vinyl_files(base_dir, pattern)
    
    if not files:
        print(f'No vinyl files found in {base_dir}/ with pattern {pattern}')
        return
    
    print(f'Found {len(files)} vinyl file(s):\n')
    
    total_count = 0
    file_counts = []
    
    for file_path in files:
        if file_path.suffix == '.jsonl':
            count = count_jsonl(file_path)
        else:
            count = count_json(file_path)
        
        file_counts.append((file_path.name, count))
        total_count += count
        print(f'  {file_path.name}: {count:,} items')
    
    print('\n' + '='*60)
    print(f'Total across all vinyl files: {total_count:,} items')
    print('='*60)
    
    return total_count, file_counts


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Count items across all vinyl files (original + parts)',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--dir', '--directory', dest='directory', default='data',
                       help='Directory to search for vinyl files (default: data)')
    parser.add_argument('--pattern', default='Vinyl',
                       help='File pattern to match (default: Vinyl)')
    parser.add_argument('--lists', action='store_true',
                       help='Also count vinyl.json in lists/ directory')
    
    args = parser.parse_args()
    
    # Count in main directory
    count_all_vinyl_files(args.directory, args.pattern)
    
    # Optionally count in lists directory
    if args.lists:
        print('\n')
        lists_files = find_vinyl_files('lists', 'vinyl')
        if lists_files:
            print('Also checking lists/ directory:')
            for file_path in lists_files:
                if file_path.suffix == '.jsonl':
                    count = count_jsonl(file_path)
                else:
                    count = count_json(file_path)
                print(f'  {file_path.name}: {count:,} items')