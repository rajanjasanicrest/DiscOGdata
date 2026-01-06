#!/usr/bin/env python3
"""
Convert JSONL file to Excel format with proper handling of nested objects.

Handles:
- Nested objects (format, companies, identifiers, credits, label, band_members)
- Arrays (genre, style, images, artist_images)
- Special tracklist formatting: key1:value1, key2:value2 | key1:value1, key2:value2
"""

import json
import pandas as pd
from pathlib import Path
import sys
from typing import Any, Dict, List


def format_tracklist(tracklist: List[Dict[str, Any]]) -> str:
    """
    Format tracklist as: key1:value1, key2:value2 | key1:value1, key2:value2
    
    Args:
        tracklist: List of track dictionaries
        
    Returns:
        Formatted string with tracks separated by |
    """
    if not tracklist:
        return ""
    
    formatted_tracks = []
    for track in tracklist:
        # Handle nested structures in track (like extraartists, sub_tracks)
        # Exclude 'position' and 'type_' fields
        track_parts = []
        for key, value in track.items():
            # Skip position and type_ fields
            if key in ['position', 'type_']:
                continue
            if value is None or value == "":
                continue
            elif isinstance(value, (list, dict)):
                # For nested structures, convert to JSON string
                if isinstance(value, list) and len(value) > 0:
                    if isinstance(value[0], dict):
                        # Nested list of dicts (like extraartists)
                        nested_str = json.dumps(value, ensure_ascii=False)
                        track_parts.append(f"{key}:{nested_str}")
                    else:
                        # Simple list
                        track_parts.append(f"{key}:{','.join(str(v) for v in value)}")
                else:
                    nested_str = json.dumps(value, ensure_ascii=False)
                    track_parts.append(f"{key}:{nested_str}")
            else:
                track_parts.append(f"{key}:{value}")
        
        formatted_tracks.append(", ".join(track_parts))
    
    return " | ".join(formatted_tracks)


def format_credits(credits: List[Dict[str, Any]]) -> str:
    """
    Format credits as: name: role | name2: role2
    
    Args:
        credits: List of credit dictionaries
        
    Returns:
        Formatted string with credits separated by |
    """
    if not credits:
        return ""
    
    formatted_credits = []
    for credit in credits:
        name = credit.get('name', '')
        role = credit.get('role', '')
        if name and role:
            formatted_credits.append(f"{role}: {name}")
        elif name:
            formatted_credits.append(name)
    
    return " | ".join(formatted_credits)


def format_companies(companies: List[Dict[str, Any]]) -> str:
    """
    Format companies as: entity_type_name: name | entity_type_name: name
    
    Args:
        companies: List of company dictionaries
        
    Returns:
        Formatted string with companies separated by |
    """
    if not companies:
        return ""
    
    formatted_companies = []
    for company in companies:
        entity_type_name = company.get('entity_type_name', '')
        name = company.get('name', '')
        if entity_type_name and name:
            formatted_companies.append(f"{entity_type_name}: {name}")
        elif name:
            formatted_companies.append(name)
    
    return " | ".join(formatted_companies)


def format_label(label: List[Dict[str, Any]]) -> str:
    """
    Format label - only include name.
    
    Args:
        label: List of label dictionaries (usually one)
        
    Returns:
        Comma-separated names
    """
    if not label:
        return ""
    
    names = [item.get('name', '') for item in label if item.get('name')]
    return ", ".join(names)


def format_band_members(band_members: List[Dict[str, Any]]) -> str:
    """
    Format band_members - only include name.
    
    Args:
        band_members: List of band member dictionaries
        
    Returns:
        Comma-separated names
    """
    if not band_members:
        return ""
    
    names = [item.get('name', '') for item in band_members if item.get('name')]
    return ", ".join(names)


def format_identifiers(identifiers: List[Dict[str, Any]]) -> str:
    """
    Format identifiers as: type:value | type2:value2 | type3:value3
    
    Args:
        identifiers: List of identifier dictionaries
        
    Returns:
        Formatted string with identifiers separated by |
    """
    if not identifiers:
        return ""
    
    formatted_identifiers = []
    for identifier in identifiers:
        id_type = identifier.get('type', '')
        value = identifier.get('value', '')
        if id_type and value:
            formatted_identifiers.append(f"{id_type}:{value}")
        elif value:
            formatted_identifiers.append(value)
    
    return " | ".join(formatted_identifiers)


def format_format(format_list: List[Dict[str, Any]]) -> str:
    """
    Format format as: name, description1, description2
    
    Args:
        format_list: List of format dictionaries
        
    Returns:
        Formatted string with name and descriptions
    """
    if not format_list:
        return ""
    
    formatted_items = []
    for item in format_list:
        name = item.get('name', '')
        descriptions = item.get('descriptions', [])
        text = item.get('text', '')
        if name:
            if descriptions:
                # Format as: name, description1, description2
                desc_str = ', '.join(str(d) for d in descriptions if d)
                if text:
                    formatted_items.append(f"{name}, {desc_str}, {text}")
                else:
                    formatted_items.append(f"{name}, {desc_str}")
            else:
                formatted_items.append(name)
    
    return " | ".join(formatted_items)


def format_nested_object(obj: Any, separator: str = "; ") -> str:
    """
    Format nested objects/arrays into a string representation.
    Used for format field.
    
    Args:
        obj: Object to format (dict, list, or primitive)
        separator: Separator for list items
        
    Returns:
        Formatted string
    """
    if obj is None:
        return ""
    elif isinstance(obj, dict):
        # Format dict as key:value pairs
        parts = []
        for key, value in obj.items():
            if value is None:
                continue
            elif isinstance(value, (dict, list)):
                value_str = json.dumps(value, ensure_ascii=False)
                parts.append(f"{key}:{value_str}")
            else:
                parts.append(f"{key}:{value}")
        return separator.join(parts)
    elif isinstance(obj, list):
        if not obj:
            return ""
        # Check if list contains dicts
        if isinstance(obj[0], dict):
            # Format each dict in the list
            formatted_items = []
            for item in obj:
                formatted_items.append(format_nested_object(item, separator))
            return separator.join(formatted_items)
        else:
            # Simple list of primitives
            return separator.join(str(item) for item in obj if item is not None)
    else:
        return str(obj)


def flatten_json_object(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Flatten a JSON object for Excel export.
    
    Args:
        data: JSON object to flatten
        
    Returns:
        Flattened dictionary suitable for DataFrame
    """
    flattened = {}
    
    # Simple fields (direct copy)
    simple_fields = [
        'release_url', 'release', 'release_code', 'release_date', 
        'country', 'available_copies', 'available_low_price',
        'have', 'want', 'average_rating', 'artist', 'artist_code',
        'low', 'high', 'median', 'artist_profile', 'notes'
    ]
    
    for field in simple_fields:
        if field in data:
            value = data[field]
            if value is None:
                flattened[field] = ""
            elif isinstance(value, (int, float, bool)):
                flattened[field] = value
            else:
                flattened[field] = str(value)
        else:
            flattened[field] = ""
    
    # Arrays that should be comma-separated
    array_fields = ['genre', 'style', 'images', 'artist_images']
    for field in array_fields:
        if field in data and data[field]:
            flattened[field] = ", ".join(str(item) for item in data[field])
        else:
            flattened[field] = ""
    
    # Special handling for tracklist
    if 'tracklist' in data and data['tracklist']:
        flattened['tracklist'] = format_tracklist(data['tracklist'])
    else:
        flattened['tracklist'] = ""
    
    # Special formatting for specific fields
    if 'credits' in data and data['credits']:
        flattened['credits'] = format_credits(data['credits'])
    else:
        flattened['credits'] = ""
    
    if 'companies' in data and data['companies']:
        flattened['companies'] = format_companies(data['companies'])
    else:
        flattened['companies'] = ""
    
    if 'label' in data and data['label']:
        flattened['label'] = format_label(data['label'])
    else:
        flattened['label'] = ""
    
    if 'band_members' in data and data['band_members']:
        flattened['band_members'] = format_band_members(data['band_members'])
    else:
        flattened['band_members'] = ""
    
    if 'identifiers' in data and data['identifiers']:
        flattened['identifiers'] = format_identifiers(data['identifiers'])
    else:
        flattened['identifiers'] = ""
    
    # Format field - only include name
    if 'format' in data and data['format']:
        flattened['format'] = format_format(data['format'])
    else:
        flattened['format'] = ""
    
    return flattened


def jsonl_to_excel(input_file: str, output_file: str = None):
    """
    Convert JSONL file to Excel format.
    
    Args:
        input_file: Path to input JSONL file
        output_file: Path to output Excel file (optional, defaults to input_file with .xlsx extension)
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    if output_file is None:
        output_path = input_path.with_suffix('.xlsx')
    else:
        output_path = Path(output_file)
    
    print(f"Reading JSONL from: {input_path}")
    print(f"Writing Excel to: {output_path}")
    
    records = []
    line_count = 0
    error_count = 0
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    data = json.loads(line)
                    flattened = flatten_json_object(data)
                    records.append(flattened)
                    line_count += 1
                    
                    # Progress indicator
                    if line_count % 100 == 0:
                        print(f"  Processed {line_count:,} records...", end='\r')
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"\nWarning: Skipping invalid JSON at line {line_num}: {e}")
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"\nWarning: Error processing line {line_num}: {e}")
                    continue
        
        print(f"\nProcessed {line_count:,} records successfully")
        if error_count > 0:
            print(f"Encountered {error_count} errors")
        
        if not records:
            print("Error: No valid records found in file.", file=sys.stderr)
            sys.exit(1)
        
        # Create DataFrame
        print("Creating DataFrame...")
        df = pd.DataFrame(records)
        
        # Reorder columns for better readability
        preferred_order = [
            'release_url', 'release', 'release_code', 'release_date',
            'artist', 'artist_code', 'artist_profile',
            'genre', 'style', 'format', 'country',
            'tracklist',
            'label', 'companies', 'identifiers',
            'credits', 'band_members',
            'available_copies', 'available_low_price',
            'have', 'want', 'average_rating',
            'low', 'high', 'median',
            'images', 'artist_images',
            'notes'
        ]
        
        # Get columns that exist in the DataFrame
        existing_columns = [col for col in preferred_order if col in df.columns]
        # Add any remaining columns
        remaining_columns = [col for col in df.columns if col not in existing_columns]
        final_columns = existing_columns + remaining_columns
        
        df = df[final_columns]
        
        # Write to Excel
        print(f"Writing to Excel...")
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Releases')
            
            # Auto-adjust column widths
            worksheet = writer.sheets['Releases']
            from openpyxl.utils import get_column_letter
            
            for idx, col in enumerate(df.columns, start=1):
                # Get max length in column
                max_length = max(
                    df[col].astype(str).map(len).max(),
                    len(str(col))
                )
                # Set column width (with some padding, max 100)
                adjusted_width = min(max_length + 2, 100)
                column_letter = get_column_letter(idx)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        print(f"Successfully created Excel file: {output_path}")
        print(f"Total rows: {len(df):,}")
        print(f"Total columns: {len(df.columns)}")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Convert JSONL file to Excel format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python jsonl_to_excel.py data/SACD.jsonl
  python jsonl_to_excel.py data/SACD.jsonl -o output.xlsx
        """
    )
    
    parser.add_argument('input_file', help='Input JSONL file path')
    parser.add_argument('-o', '--output', dest='output_file', 
                       help='Output Excel file path (default: input_file with .xlsx extension)')
    
    args = parser.parse_args()
    
    jsonl_to_excel(args.input_file, args.output_file)


if __name__ == '__main__':
    main()

