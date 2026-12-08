import argparse
import json
from pathlib import Path
from learning_data.collectors.coursera_collector import collect_courses, save_courses


def main():
    parser = argparse.ArgumentParser(description='Course data collector')
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--sample', type=Path, help='Local API response JSON file')
    modes.add_argument('--live', action='store_true', help='Use API only with appropriate permission')
    parser.add_argument('--max-pages', type=int, default=2)
    parser.add_argument('--all', action='store_true', help='Collect all pages in live mode')
    args = parser.parse_args()
    if args.max_pages < 1:
        parser.error('--max-pages must be positive')
    if args.all and not args.live:
        parser.error('--all requires --live')
    if args.sample:
        data = json.loads(args.sample.read_text(encoding='utf-8-sig'))
        elements = data['elements'] if isinstance(data, dict) else data
        courses = list({c['id']: c for c in elements if c.get('id')}.values())
        filename = 'coursera_courses_test.json'
    else:
        courses = collect_courses(None if args.all else args.max_pages)
        filename = 'coursera_courses.json' if args.all else 'coursera_courses_test.json'
    save_courses(courses, filename)


if __name__ == '__main__':
    main()
