#!/usr/bin/env python3
"""
Markdown Vault → RDF/TTL Converter

Parse markdown files and convert to RDF triples for semantic querying.

Sources:
- {vault}/{persons_dir}/*.md → Person entities
- {vault}/{projects_dir}/*/ → Project entities (active)
- {vault}/{archives_dir}/*/ → Project entities (archived)

Usage:
    python vault_to_ttl.py <vault_path> [--output <output.ttl>]
    python vault_to_ttl.py ./vault --persons-dir contacts --output knowledge.ttl

Example:
    python vault_to_ttl.py /path/to/vault --output knowledge.ttl
"""

import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path
from datetime import datetime
from urllib.parse import quote

try:
    import yaml
except ImportError:
    print("Error: PyYAML required. Install with: pip install pyyaml")
    sys.exit(1)

try:
    from rdflib import Graph, Namespace, Literal, URIRef, RDF, RDFS, XSD
except ImportError:
    print("Error: rdflib required. Install with: pip install rdflib")
    sys.exit(1)


# Namespaces
ONT = Namespace("http://obsidian.local/ontology#")
DATA = Namespace("http://obsidian.local/data#")


def normalize_str(s: str) -> str:
    """Normalize unicode (macOS NFD → NFC)"""
    return unicodedata.normalize('NFC', s)


def sanitize_uri(name: str) -> str:
    """Convert name to URI-safe string"""
    safe = re.sub(r'[^\w\u4e00-\u9fff\uac00-\ud7af]', '_', name)
    return quote(safe, safe='')


def parse_yaml_frontmatter(content: str) -> tuple[dict, str]:
    """Separate YAML front matter from body"""
    if not content.startswith('---'):
        return {}, content

    parts = content.split('---', 2)
    if len(parts) < 3:
        return {}, content

    try:
        metadata = yaml.safe_load(parts[1]) or {}
        body = parts[2].strip()
        return metadata, body
    except yaml.YAMLError:
        return {}, content


def extract_meetings(body: str) -> list[dict]:
    """Extract meeting sections from body (various date patterns)"""
    meetings = []
    seen_dates = set()

    # Heading patterns (## or ### level)
    heading_patterns = [
        (r'#{2,3}\s*(\d{4})\.(\d{2})\.(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'full'),
        (r'#{2,3}\s*(\d{4})-(\d{2})-(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'full'),
        (r'#{2,3}\s*(\d{2})(\d{2})(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'short'),
        (r'#{2,3}\s*(\d{4})\.(\d{2})\s+(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'month'),
        (r'#{2,3}\s*(\d{4})-(\d{2})\s+(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'month'),
    ]

    # Bullet point patterns
    bullet_patterns = [
        (r'^-\s*(\d{4})\.(\d{2})\.(\d{2})\s+(.+?)$', 'full'),
        (r'^-\s*(\d{4})-(\d{2})-(\d{2})\s+(.+?)$', 'full'),
        (r'^-\s*(\d{4})\.(\d{2})\s+(.+?)$', 'month'),
        (r'^-\s*(\d{4})-(\d{2})\s+(.+?)$', 'month'),
    ]

    def parse_date_groups(groups, fmt):
        try:
            if fmt == 'short':
                year = f"20{groups[0]}"
                month, day = groups[1], groups[2]
                content = groups[3].strip() if len(groups) > 3 else ""
            elif fmt == 'month':
                year = groups[0]
                month = groups[1]
                day = "01"
                content = groups[2].strip() if len(groups) > 2 else ""
            else:
                year = groups[0]
                month, day = groups[1], groups[2]
                content = groups[3].strip() if len(groups) > 3 else ""

            date = datetime.strptime(f"{year}-{month}-{day}", "%Y-%m-%d").date()
            return date, content
        except ValueError:
            return None, None

    for pattern, fmt in heading_patterns:
        for match in re.finditer(pattern, body, re.DOTALL):
            date, content = parse_date_groups(match.groups(), fmt)
            if date and str(date) not in seen_dates:
                seen_dates.add(str(date))
                meetings.append({'date': date, 'content': content})

    for pattern, fmt in bullet_patterns:
        for match in re.finditer(pattern, body, re.MULTILINE):
            date, content = parse_date_groups(match.groups(), fmt)
            if date and str(date) not in seen_dates:
                seen_dates.add(str(date))
                meetings.append({'date': date, 'content': content})

    return meetings


def extract_topics_from_content(content: str) -> list[str]:
    """Extract topics from meeting content"""
    topics = []

    # Hashtags
    hashtags = re.findall(r'#(\w+)', content)
    topics.extend(hashtags)

    # Common keyword patterns (customizable)
    keyword_patterns = [
        r'(?:investment|funding|series)',
        r'(?:startup|business|venture)',
        r'(?:hiring|interview|career)',
        r'(?:technology|development|AI|ML)',
        r'(?:networking|meeting|call)',
    ]

    for pattern in keyword_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            topics.append(match.group())

    return list(set(topics))


def extract_wiki_links(content: str) -> list[str]:
    """Extract [[wikilinks]] from content"""
    return re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', content)


def parse_folder_name(folder_name: str) -> dict:
    """Parse project folder name for date and name

    Examples:
    - "2509 AI Project" → name: "AI Project", date: 2025-09-01
    - "251218 Holiday" → name: "Holiday", date: 2025-12-18
    - "My Project" → name: "My Project", date: None
    """
    # YYMMDD format
    match = re.match(r'^(\d{6})\s+(.+)$', folder_name)
    if match:
        date_str, name = match.groups()
        try:
            date = datetime.strptime(f"20{date_str}", "%Y%m%d").date()
            return {'name': name, 'date': date}
        except ValueError:
            pass

    # YYMM format
    match = re.match(r'^(\d{4})\s+(.+)$', folder_name)
    if match:
        date_str, name = match.groups()
        try:
            date = datetime.strptime(f"20{date_str}01", "%Y%m%d").date()
            return {'name': name, 'date': date}
        except ValueError:
            pass

    return {'name': folder_name, 'date': None}


def parse_project_file(file_path: Path, project_name: str) -> dict:
    """Parse project file"""
    content = file_path.read_text(encoding='utf-8')
    content = normalize_str(content)
    metadata, body = parse_yaml_frontmatter(content)

    title = metadata.get('title', file_path.stem)
    tags = metadata.get('tags', [])
    summary = metadata.get('summary', '')
    date = metadata.get('date')
    meetings = extract_meetings(body)
    links = extract_wiki_links(body)

    return {
        'title': title,
        'project': project_name,
        'tags': tags if isinstance(tags, list) else [tags],
        'summary': summary,
        'date': date,
        'meetings': meetings,
        'links': links,
        'file_path': str(file_path),
    }


def parse_person_file(file_path: Path) -> dict:
    """Parse person file"""
    content = file_path.read_text(encoding='utf-8')
    content = normalize_str(content)
    metadata, body = parse_yaml_frontmatter(content)

    # Extract name and affiliation from filename (Name_Org.md)
    stem = file_path.stem
    parts = stem.rsplit('_', 1)
    name = parts[0]
    affiliation = parts[1] if len(parts) > 1 else None

    title = metadata.get('title', name)
    tags = metadata.get('tags', [])
    summary = metadata.get('summary', '')
    date = metadata.get('date')
    contact = metadata.get('contact', {})
    last_contact = metadata.get('last_contact')
    meetings = extract_meetings(body)
    links = extract_wiki_links(body)

    return {
        'name': title or name,
        'affiliation': affiliation,
        'tags': tags if isinstance(tags, list) else [tags],
        'summary': summary,
        'date': date,
        'contact': contact if isinstance(contact, dict) else {},
        'last_contact': last_contact,
        'meetings': meetings,
        'links': links,
        'file_path': str(file_path),
    }


def build_graph(vault_path: Path, persons_dir: str, projects_dir: str, archives_dir: str) -> Graph:
    """Build RDF graph from vault"""
    g = Graph()
    g.bind('', ONT)
    g.bind('data', DATA)
    g.bind('rdf', RDF)
    g.bind('rdfs', RDFS)
    g.bind('xsd', XSD)

    organizations = set()
    all_persons = {}
    all_projects = {}
    meeting_count = 0

    # =========================================================================
    # 1. Process Person Files
    # =========================================================================
    person_dir = vault_path / persons_dir

    if person_dir.exists():
        person_files = list(person_dir.glob('*.md'))
        print(f"Person files: {len(person_files)}")

        for file_path in person_files:
            try:
                data = parse_person_file(file_path)
            except Exception as e:
                print(f"Warning: Failed to parse {file_path}: {e}")
                continue

            person_uri = DATA[sanitize_uri(data['name'])]
            all_persons[data['name']] = person_uri

            # Person triples
            g.add((person_uri, RDF.type, ONT.Person))
            g.add((person_uri, ONT.name, Literal(data['name'])))
            g.add((person_uri, ONT.filePath, Literal(data['file_path'])))

            if data['summary']:
                g.add((person_uri, ONT.summary, Literal(data['summary'])))

            # Contact info
            if data['contact']:
                contact = data['contact']
                if contact.get('phone'):
                    g.add((person_uri, ONT.hasPhone, Literal(contact['phone'])))
                if contact.get('email'):
                    g.add((person_uri, ONT.hasEmail, Literal(contact['email'])))
                if contact.get('linkedin'):
                    g.add((person_uri, ONT.hasLinkedIn, Literal(contact['linkedin'])))
                if contact.get('github'):
                    g.add((person_uri, ONT.hasGitHub, Literal(contact['github'])))
                if contact.get('twitter'):
                    g.add((person_uri, ONT.hasTwitter, Literal(contact['twitter'])))
                if contact.get('website'):
                    g.add((person_uri, ONT.hasWebsite, Literal(contact['website'])))

            # Last contact date
            if data.get('last_contact'):
                try:
                    datetime.strptime(str(data['last_contact']), '%Y-%m-%d')
                    g.add((person_uri, ONT.hasLastContact, Literal(data['last_contact'], datatype=XSD.date)))
                except (ValueError, TypeError):
                    g.add((person_uri, ONT.hasLastContact, Literal(str(data['last_contact']))))

            # Organization
            if data['affiliation']:
                org_uri = DATA[sanitize_uri(data['affiliation'])]
                if data['affiliation'] not in organizations:
                    g.add((org_uri, RDF.type, ONT.Organization))
                    g.add((org_uri, ONT.name, Literal(data['affiliation'])))
                    organizations.add(data['affiliation'])
                g.add((person_uri, ONT.affiliatedWith, org_uri))

            # Tags
            for tag in data['tags']:
                if tag:
                    g.add((person_uri, ONT.tag, Literal(str(tag))))

            # Meetings
            for i, meeting in enumerate(data['meetings']):
                meeting_id = f"{sanitize_uri(data['name'])}_meeting_{i}"
                meeting_uri = DATA[meeting_id]

                g.add((meeting_uri, RDF.type, ONT.Meeting))
                g.add((meeting_uri, ONT.participant, person_uri))
                g.add((meeting_uri, ONT.date, Literal(meeting['date'], datatype=XSD.date)))

                if meeting['content']:
                    g.add((meeting_uri, ONT.summary, Literal(meeting['content'][:500])))

                    topics = extract_topics_from_content(meeting['content'])
                    for topic in topics:
                        topic_uri = DATA[sanitize_uri(topic)]
                        g.add((topic_uri, RDF.type, ONT.Topic))
                        g.add((topic_uri, ONT.name, Literal(topic)))
                        g.add((meeting_uri, ONT.hasTopic, topic_uri))

                meeting_count += 1

        # Person links (knows relationship)
        for file_path in person_files:
            try:
                data = parse_person_file(file_path)
                person_uri = all_persons.get(data['name'])

                if person_uri:
                    for link in data['links']:
                        linked_person = all_persons.get(link)
                        if linked_person and linked_person != person_uri:
                            g.add((person_uri, ONT.knows, linked_person))
            except Exception:
                continue
    else:
        print(f"Warning: Persons directory not found: {person_dir}")

    # =========================================================================
    # 2. Process Project Folders
    # =========================================================================
    project_dirs = [
        (vault_path / projects_dir, False),
        (vault_path / archives_dir, True),
    ]

    for project_base, is_archived in project_dirs:
        if not project_base.exists():
            continue

        for project_folder in project_base.iterdir():
            if not project_folder.is_dir():
                continue
            if project_folder.name.startswith('.'):
                continue

            folder_name = normalize_str(project_folder.name)
            proj_info = parse_folder_name(folder_name)
            project_name = proj_info['name']
            project_date = proj_info['date']

            project_uri = DATA[f"project_{sanitize_uri(folder_name)}"]
            all_projects[folder_name] = project_uri

            g.add((project_uri, RDF.type, ONT.Project))
            g.add((project_uri, ONT.name, Literal(project_name)))
            g.add((project_uri, ONT.filePath, Literal(str(project_folder))))

            if project_date:
                g.add((project_uri, ONT.date, Literal(project_date, datatype=XSD.date)))

            if is_archived:
                g.add((project_uri, ONT.tag, Literal('archived')))

            project_files = list(project_folder.rglob('*.md'))

            for file_path in project_files:
                try:
                    file_data = parse_project_file(file_path, project_name)
                except Exception as e:
                    print(f"Warning: Failed to parse {file_path}: {e}")
                    continue

                for tag in file_data['tags']:
                    if tag:
                        g.add((project_uri, ONT.tag, Literal(str(tag))))

                if file_data['summary'] and not list(g.objects(project_uri, ONT.summary)):
                    g.add((project_uri, ONT.summary, Literal(file_data['summary'])))

                for i, meeting in enumerate(file_data['meetings']):
                    meeting_id = f"project_{sanitize_uri(folder_name)}_meeting_{meeting_count}"
                    meeting_uri = DATA[meeting_id]

                    g.add((meeting_uri, RDF.type, ONT.Meeting))
                    g.add((meeting_uri, ONT.date, Literal(meeting['date'], datatype=XSD.date)))
                    g.add((meeting_uri, ONT.relatedTo, project_uri))

                    if meeting['content']:
                        g.add((meeting_uri, ONT.summary, Literal(meeting['content'][:500])))

                        topics = extract_topics_from_content(meeting['content'])
                        for topic in topics:
                            topic_uri = DATA[sanitize_uri(topic)]
                            g.add((topic_uri, RDF.type, ONT.Topic))
                            g.add((topic_uri, ONT.name, Literal(topic)))
                            g.add((meeting_uri, ONT.hasTopic, topic_uri))

                    meeting_count += 1

                for link in file_data['links']:
                    if link in all_persons:
                        g.add((all_persons[link], ONT.involvedIn, project_uri))

    print(f"Projects: {len(all_projects)}")
    print(f"Total meetings: {meeting_count}")

    return g


def main():
    parser = argparse.ArgumentParser(
        description='Convert markdown vault to RDF/TTL'
    )
    parser.add_argument('vault_path', help='Vault root directory')
    parser.add_argument('--output', '-o', default='knowledge.ttl',
                        help='Output TTL file (default: knowledge.ttl)')
    parser.add_argument('--persons-dir', default='persons',
                        help='Person files directory (default: persons)')
    parser.add_argument('--projects-dir', default='projects',
                        help='Active projects directory (default: projects)')
    parser.add_argument('--archives-dir', default='archives',
                        help='Archived projects directory (default: archives)')

    args = parser.parse_args()
    vault_path = Path(args.vault_path)

    if not vault_path.exists():
        print(f"Error: Vault path not found: {vault_path}")
        sys.exit(1)

    print(f"Converting vault: {vault_path}")

    graph = build_graph(
        vault_path,
        args.persons_dir,
        args.projects_dir,
        args.archives_dir
    )

    output_path = Path(args.output)
    graph.serialize(destination=str(output_path), format='turtle')

    print(f"\nConversion complete!")
    print(f"  - Total triples: {len(graph)}")
    print(f"  - Output file: {output_path}")

    for cls_name in ['Person', 'Project', 'Meeting', 'Organization', 'Topic']:
        cls_uri = ONT[cls_name]
        count = len(list(graph.subjects(RDF.type, cls_uri)))
        print(f"  - {cls_name}: {count}")


if __name__ == '__main__':
    main()
