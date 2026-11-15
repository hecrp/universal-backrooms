#!/usr/bin/env python3
"""
Log cleaner utility for backrooms logs.

Processes JSON logs to fix or remove broken ANSI escape sequences
that were generated as literal text by AI models.
"""

import json
import re
import sys
import argparse
from pathlib import Path
from typing import Optional


# Pattern to match literal \x1b or \\x1b sequences (escaped ANSI codes)
LITERAL_ANSI_PATTERN = re.compile(r'\\x1b\[(\d+(?:;\d+)*)m')

# Pattern to match actual ANSI codes
REAL_ANSI_PATTERN = re.compile(r'\x1b\[(\d+(?:;\d+)*)m')


def fix_ansi_codes(text: str) -> str:
    """
    Convert literal \\x1b[...m sequences to actual ANSI escape codes.
    
    Args:
        text: Text with literal escape sequences
    
    Returns:
        Text with proper ANSI codes
    """
    return LITERAL_ANSI_PATTERN.sub(lambda m: f'\x1b[{m.group(1)}m', text)


def strip_ansi_codes(text: str) -> str:
    """
    Remove all ANSI codes (both literal and real) from text.
    
    Args:
        text: Text with ANSI codes
    
    Returns:
        Clean text without any ANSI codes
    """
    # Remove literal \x1b sequences
    text = LITERAL_ANSI_PATTERN.sub('', text)
    # Remove actual ANSI sequences
    text = REAL_ANSI_PATTERN.sub('', text)
    return text


def process_conversation(conversation: list, mode: str = 'strip') -> list:
    """
    Process conversation entries to clean ANSI codes.
    
    Args:
        conversation: List of conversation turns
        mode: 'strip' to remove, 'fix' to convert to real ANSI
    
    Returns:
        Processed conversation list
    """
    processor = strip_ansi_codes if mode == 'strip' else fix_ansi_codes
    
    for turn in conversation:
        if 'content' in turn:
            turn['content'] = processor(turn['content'])
    
    return conversation


def process_log_file(
    input_path: Path,
    output_path: Optional[Path] = None,
    mode: str = 'strip',
    in_place: bool = False
) -> dict:
    """
    Process a single log file.
    
    Args:
        input_path: Path to input JSON log
        output_path: Path for output (None for stdout)
        mode: 'strip' or 'fix'
        in_place: Modify file in place
    
    Returns:
        Processed log data
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if 'conversation' in data:
        data['conversation'] = process_conversation(data['conversation'], mode)
    
    # Determine output
    if in_place:
        output_path = input_path
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[OK] Processed: {input_path} -> {output_path}")
    
    return data


def find_logs_with_issues(directory: Path) -> list:
    """
    Find all logs containing literal ANSI sequences.
    
    Args:
        directory: Directory to search
    
    Returns:
        List of paths with issues
    """
    issues = []
    
    for log_file in directory.rglob('*.json'):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if LITERAL_ANSI_PATTERN.search(content):
                # Count occurrences
                count = len(LITERAL_ANSI_PATTERN.findall(content))
                issues.append((log_file, count))
        except Exception as e:
            print(f"[WARN] Could not read {log_file}: {e}", file=sys.stderr)
    
    return issues


def main():
    parser = argparse.ArgumentParser(
        description='Clean ANSI escape sequences from backrooms logs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Find all logs with issues
  python log_cleaner.py --scan BackroomsLogs/
  
  # Strip ANSI codes from a log (output to stdout)
  python log_cleaner.py path/to/log.json
  
  # Strip ANSI codes and save to new file
  python log_cleaner.py path/to/log.json -o cleaned_log.json
  
  # Fix in place (convert literal to real ANSI)
  python log_cleaner.py path/to/log.json --fix --in-place
  
  # Process all logs in directory
  python log_cleaner.py --batch BackroomsLogs/ --strip --in-place
"""
    )
    
    parser.add_argument(
        'path',
        nargs='?',
        help='Log file or directory to process'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output file path'
    )
    
    parser.add_argument(
        '--scan',
        metavar='DIR',
        help='Scan directory for logs with ANSI issues'
    )
    
    parser.add_argument(
        '--batch',
        metavar='DIR',
        help='Process all logs in directory'
    )
    
    parser.add_argument(
        '--strip',
        action='store_true',
        default=True,
        help='Remove ANSI codes (default)'
    )
    
    parser.add_argument(
        '--fix',
        action='store_true',
        help='Convert literal \\x1b to real ANSI codes'
    )
    
    parser.add_argument(
        '--in-place', '-i',
        action='store_true',
        help='Modify files in place'
    )
    
    args = parser.parse_args()
    
    mode = 'fix' if args.fix else 'strip'
    
    # Scan mode
    if args.scan:
        scan_dir = Path(args.scan)
        if not scan_dir.exists():
            print(f"[ERROR] Directory not found: {args.scan}")
            sys.exit(1)
        
        print(f"Scanning {scan_dir} for logs with literal ANSI codes...\n")
        issues = find_logs_with_issues(scan_dir)
        
        if not issues:
            print("[OK] No logs with literal ANSI codes found.")
        else:
            print(f"Found {len(issues)} logs with issues:\n")
            for path, count in sorted(issues, key=lambda x: -x[1]):
                print(f"  {count:4d} occurrences: {path}")
            print(f"\nTotal: {sum(c for _, c in issues)} occurrences in {len(issues)} files")
        return
    
    # Batch mode
    if args.batch:
        batch_dir = Path(args.batch)
        if not batch_dir.exists():
            print(f"[ERROR] Directory not found: {args.batch}")
            sys.exit(1)
        
        issues = find_logs_with_issues(batch_dir)
        
        if not issues:
            print("[OK] No logs need processing.")
            return
        
        print(f"Processing {len(issues)} logs ({mode} mode)...\n")
        
        for path, count in issues:
            output = path if args.in_place else None
            process_log_file(path, output, mode, args.in_place)
        
        print(f"\n[OK] Processed {len(issues)} files.")
        return
    
    # Single file mode
    if args.path:
        input_path = Path(args.path)
        if not input_path.exists():
            print(f"[ERROR] File not found: {args.path}")
            sys.exit(1)
        
        output_path = Path(args.output) if args.output else None
        
        data = process_log_file(input_path, output_path, mode, args.in_place)
        
        # Print to stdout if no output specified
        if not output_path and not args.in_place:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    
    parser.print_help()


if __name__ == '__main__':
    main()
