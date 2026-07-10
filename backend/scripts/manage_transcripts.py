#!/usr/bin/env python3
"""
Transcript Management Utility for Meeting AI
Manage, search, and process saved meeting transcripts
"""

import sys
import json
from pathlib import Path
from datetime import datetime
import argparse

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)

def list_sessions(transcripts_dir='../transcripts'):
    """List all recording sessions"""
    print_header("Meeting AI - Saved Sessions")

    session_dir = Path(transcripts_dir)
    if not session_dir.exists():
        print(f"No transcripts directory found at {transcripts_dir}")
        return

    sessions = sorted(session_dir.glob('*'), key=lambda x: x.stat().st_mtime, reverse=True)

    if not sessions:
        print("No sessions found")
        return

    print(f"\nTotal sessions: {len(sessions)}\n")

    for i, session in enumerate(sessions, 1):
        if session.is_dir():
            transcript_file = session / 'transcript.md'
            json_file = session / 'transcript.json'

            # Get file size
            size = 0
            if transcript_file.exists():
                size = transcript_file.stat().st_size

            # Get modification time
            mod_time = datetime.fromtimestamp(session.stat().st_mtime)

            # Count segments
            segments = 0
            if json_file.exists():
                try:
                    with open(json_file) as f:
                        data = json.load(f)
                        segments = len(data) if isinstance(data, list) else 0
                except:
                    pass

            print(f"{i}. {session.name}")
            print(f"   Modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Segments: {segments}")
            print(f"   Size: {size:,} bytes")
            print()

def show_session(session_name, transcripts_dir='../transcripts'):
    """Show detailed session information"""
    session_path = Path(transcripts_dir) / session_name

    if not session_path.exists():
        print(f"Session not found: {session_name}")
        return

    print_header(f"Session: {session_name}")

    # Read transcript
    transcript_file = session_path / 'transcript.md'
    json_file = session_path / 'transcript.json'

    if transcript_file.exists():
        print("\n--- TRANSCRIPT (First 50 lines) ---\n")
        with open(transcript_file) as f:
            lines = f.readlines()
            for line in lines[:50]:
                print(line.rstrip())

        if len(lines) > 50:
            print(f"\n... and {len(lines) - 50} more lines")

    # Statistics
    if json_file.exists():
        print("\n--- STATISTICS ---\n")
        try:
            with open(json_file) as f:
                segments = json.load(f)

            total_words = 0
            total_chars = 0

            for segment in segments:
                text = segment.get('text', '')
                total_words += len(text.split())
                total_chars += len(text)

            print(f"Segments: {len(segments)}")
            print(f"Total words: {total_words:,}")
            print(f"Total characters: {total_chars:,}")
            print(f"Avg words per segment: {total_words // len(segments) if segments else 0}")
        except Exception as e:
            print(f"Error reading JSON: {e}")

def search_sessions(query, transcripts_dir='../transcripts'):
    """Search transcripts for text"""
    print_header(f"Search Results for: '{query}'")

    session_dir = Path(transcripts_dir)
    if not session_dir.exists():
        print("No transcripts directory found")
        return

    query_lower = query.lower()
    results = []

    for session in session_dir.glob('*'):
        if not session.is_dir():
            continue

        transcript_file = session / 'transcript.md'
        if not transcript_file.exists():
            continue

        try:
            with open(transcript_file) as f:
                content = f.read()
                if query_lower in content.lower():
                    # Find matching lines
                    matching_lines = []
                    for line in content.split('\n'):
                        if query_lower in line.lower():
                            matching_lines.append(line.strip())

                    results.append({
                        'session': session.name,
                        'matches': len(matching_lines),
                        'lines': matching_lines[:5]  # First 5 matches
                    })
        except Exception as e:
            pass

    if not results:
        print(f"No matches found for '{query}'")
        return

    print(f"\nFound {len(results)} sessions with matches:\n")

    for result in results:
        print(f"Session: {result['session']}")
        print(f"Matches: {result['matches']}")
        print("Sample matches:")
        for line in result['lines']:
            print(f"  • {line[:70]}...")
        print()

def export_session(session_name, output_format='txt', transcripts_dir='../transcripts'):
    """Export session in different format"""
    session_path = Path(transcripts_dir) / session_name

    if not session_path.exists():
        print(f"Session not found: {session_name}")
        return

    transcript_file = session_path / 'transcript.md'
    json_file = session_path / 'transcript.json'

    if output_format == 'txt':
        # Export as plain text
        output_file = session_path / f'{session_name}_export.txt'

        with open(transcript_file) as f:
            content = f.read()

        # Remove markdown formatting
        content = content.replace('#', '').replace('---', '')

        with open(output_file, 'w') as f:
            f.write(content)

        print(f"✓ Exported to: {output_file}")

    elif output_format == 'json':
        # Export as JSON
        output_file = session_path / f'{session_name}_export.json'

        try:
            with open(json_file) as f:
                data = json.load(f)

            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2)

            print(f"✓ Exported to: {output_file}")
        except Exception as e:
            print(f"✗ Error: {e}")

def get_stats(transcripts_dir='../transcripts'):
    """Get overall statistics"""
    print_header("Overall Statistics")

    session_dir = Path(transcripts_dir)
    if not session_dir.exists():
        print("No transcripts directory found")
        return

    sessions = list(session_dir.glob('*'))
    total_segments = 0
    total_words = 0
    total_size = 0

    for session in sessions:
        if not session.is_dir():
            continue

        json_file = session / 'transcript.json'
        if json_file.exists():
            total_size += json_file.stat().st_size
            try:
                with open(json_file) as f:
                    segments = json.load(f)
                    total_segments += len(segments)
                    for segment in segments:
                        text = segment.get('text', '')
                        total_words += len(text.split())
            except:
                pass

    print(f"\nTotal sessions: {len(sessions)}")
    print(f"Total segments: {total_segments:,}")
    print(f"Total words: {total_words:,}")
    print(f"Total size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)")

def main():
    """Main interface"""
    parser = argparse.ArgumentParser(description='Meeting AI Transcript Management')
    parser.add_argument('action', nargs='?', default='list',
                       choices=['list', 'show', 'search', 'export', 'stats'],
                       help='Action to perform')
    parser.add_argument('--session', help='Session name')
    parser.add_argument('--query', help='Search query')
    parser.add_argument('--format', default='txt', choices=['txt', 'json'],
                       help='Export format')
    parser.add_argument('--dir', default='../transcripts',
                       help='Transcripts directory')

    args = parser.parse_args()

    if args.action == 'list':
        list_sessions(args.dir)

    elif args.action == 'show':
        if not args.session:
            print("Error: --session required")
            sys.exit(1)
        show_session(args.session, args.dir)

    elif args.action == 'search':
        if not args.query:
            print("Error: --query required")
            sys.exit(1)
        search_sessions(args.query, args.dir)

    elif args.action == 'export':
        if not args.session:
            print("Error: --session required")
            sys.exit(1)
        export_session(args.session, args.format, args.dir)

    elif args.action == 'stats':
        get_stats(args.dir)

if __name__ == '__main__':
    main()

