#!/usr/bin/env python3
"""
Obsidian Vault → RDF/TTL Converter (Customized for edenjw's vault)

Parse a large Obsidian vault with Korean content, Notion/Confluence imports,
and multi-domain knowledge into an RDF knowledge graph.

Vault Structure:
    my-vault/
    ├── Projects/          # Company/personal projects
    ├── Topics/            # Reference materials by topic
    ├── Journal/           # Diary, meetings, cursor history
    ├── _Archive_/         # Past research/materials
    ├── _Settings_/        # System settings, prompts, templates
    ├── _Inbox_/           # Unprocessed documents
    ├── AI/                # AI-generated content
    ├── scripts/           # Automation scripts
    └── *.md               # Root files

Usage:
    python vault_to_ttl.py <vault_path> [--output <output.ttl>]
    python vault_to_ttl.py /Users/warmherz/dev/obsidian/my-vault

Example:
    python vault_to_ttl.py ~/dev/obsidian/my-vault --output knowledge.ttl
    python vault_to_ttl.py ~/dev/obsidian/my-vault --max-files 1000 --skip-confluence
"""

import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
from collections import defaultdict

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


# ===========================================================================
# Namespaces
# ===========================================================================
ONT = Namespace("http://obsidian.local/ontology#")
DATA = Namespace("http://obsidian.local/data#")


# ===========================================================================
# Domain Configuration
# ===========================================================================
DOMAINS = [
    "Career", "Personal", "Development", "Entrepreneurship",
    "Business", "Faith", "PKM", "AI", "Uncategorized"
]

# Folder → Domain mapping (longest prefix match)
FOLDER_DOMAIN_MAP = {
    # Projects
    "Projects/바이브존": "Career",
    "Projects/Echad": "Entrepreneurship",
    "Projects/30 fwdesign": "Career",
    "Projects/34 Berrypin": "Entrepreneurship",
    "Projects/문해력 테스트": "Entrepreneurship",
    "Projects/youtube-filter": "Entrepreneurship",
    "Projects/31 작탄": "Career",
    "Projects/Fitsel": "Entrepreneurship",
    "Projects/Muturn": "Entrepreneurship",
    "Projects/35 이스라엘 관광": "Faith",
    "Projects/warmgrass": "Entrepreneurship",
    "Projects/OpenClaw": "PKM",
    "Projects/crypto-gift": "Entrepreneurship",
    "Projects/Vibrary TV": "Career",
    "Projects/PocketLens": "Entrepreneurship",
    "Projects/PLAN de G": "Entrepreneurship",

    # Topics
    "Topics/Faith": "Faith",
    "Topics/Frameworks-Makerkit": "Development",
    "Topics/Frameworks-Tamagui": "Development",
    "Topics/Cloud-AWS": "Development",
    "Topics/Business/Career": "Career",
    "Topics/Business": "Business",
    "Topics/Videos": "AI",
    "Topics/Articles-Blog": "Business",
    "Topics/가족": "Personal",
    "Topics/개발": "Development",
    "Topics/Best-Practices": "Development",
    "Topics/Tools-Claude": "AI",
    "Topics/Tools-n8n": "AI",

    # Topics/References-Clippings/Notion subfolders
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트": "Career",
    "Topics/References-Clippings/Notion/주식 노트": "Business",
    "Topics/References-Clippings/Notion/warmgrass": "Entrepreneurship",
    "Topics/References-Clippings/Notion/warmherz": "Entrepreneurship",
    "Topics/References-Clippings/Notion/unfiled": "Uncategorized",
    "Topics/References-Clippings/Notion/𝓦𝓱𝓮𝓻𝓮 𝓣𝓸 𝓖𝓸": "Personal",
    "Topics/References-Clippings/Notion/채용": "Career",
    "Topics/References-Clippings/Notion/Figma": "Development",
    "Topics/References-Clippings/Notion/Software Engineering": "Development",
    "Topics/References-Clippings/Notion/설교와 말씀 묵상": "Faith",
    "Topics/References-Clippings/Notion/재정": "Personal",
    "Topics/References-Clippings/Notion/엔지니어링 위키": "Development",
    "Topics/References-Clippings/Notion/@집": "Personal",
    "Topics/References-Clippings/Notion/놀러갈 곳": "Personal",
    "Topics/References-Clippings/Notion/책": "Personal",
    "Topics/References-Clippings/Notion/Mid Journey": "AI",
    "Topics/References-Clippings/Notion/Language Dictionary": "Personal",
    "Topics/References-Clippings/Notion/DayOne": "Personal",
    "Topics/References-Clippings/Notion/기도": "Faith",
    "Topics/References-Clippings/Notion/성경": "Faith",
    "Topics/References-Clippings/Notion/가정": "Personal",
    "Topics/References-Clippings/Notion/음식점": "Personal",
    "Topics/References-Clippings/Notion/React Native": "Development",
    "Topics/References-Clippings/Notion/아이디어": "Entrepreneurship",
    "Topics/References-Clippings/Notion/정부 지원": "Entrepreneurship",
    "Topics/References-Clippings/Notion/Template Business": "Business",
    "Topics/References-Clippings/Notion/제자반": "Faith",
    "Topics/References-Clippings/Notion/찬양팀": "Faith",
    "Topics/References-Clippings/Notion/아버지학교": "Faith",
    "Topics/References-Clippings/Notion/영화": "Personal",
    "Topics/References-Clippings/Notion/음악": "Personal",
    "Topics/References-Clippings/Notion/Recipes": "Personal",
    "Topics/References-Clippings/Notion/다이어리": "Personal",
    "Topics/References-Clippings/Notion/나의 글": "Personal",
    "Topics/References-Clippings/Notion/독서 노트": "Personal",
    "Topics/References-Clippings/Notion/만난 사람": "Personal",
    "Topics/References-Clippings/Notion/영어": "Personal",
    "Topics/References-Clippings/Notion/일감보드": "Career",
    "Topics/References-Clippings/Notion/건강": "Personal",

    # Notion company subfolders
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/Mosaic Square": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/겟차": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/어니언스": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/MetaAnalytics": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/메디플로우": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/Echad Labs": "Entrepreneurship",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/warmgrass": "Entrepreneurship",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/Muturn": "Entrepreneurship",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/NMM": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/ESC": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/fwdesign": "Career",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/배워서 남주자": "Entrepreneurship",
    "Topics/References-Clippings/Notion/회사 - 팀 - 프로젝트/여러 회사": "Career",

    # Journal
    "Journal/DayOne": "Personal",
    "Journal/Meetings": "Career",
    "Journal/Cursor History": "Development",

    # Others
    "_Archive_": "Development",
    "_Settings_": "PKM",
    "_Inbox_": "Uncategorized",
    "AI": "AI",
    "scripts": "PKM",
}

# Known companies with aliases
KNOWN_COMPANIES = {
    "이노피아테크": {
        "aliases": ["Innopiatech", "fwdesign"],
        "role": "Software Engineer, 상품기획",
        "period": "2009.12-2019.03",
    },
    "어니언스": {
        "aliases": ["파프리카케어", "Onions", "마시모"],
        "role": "Senior Frontend Developer",
        "period": "2019.04-2021.03",
    },
    "겟차": {
        "aliases": ["GETCHA"],
        "role": "Frontend Developer",
        "period": "2021.03-2022.02",
    },
    "빗썸라이브": {
        "aliases": ["Bithumb Live"],
        "role": "Frontend Developer",
        "period": "2022.02-2022.12",
    },
    "Mosaic Square": {
        "aliases": ["모자이크스퀘어"],
        "role": "Developer (Freelance)",
        "period": "2023",
    },
    "메디플로우": {
        "aliases": ["메디헌터"],
        "role": "Developer (Freelance)",
        "period": "2023",
    },
    "NMM": {
        "aliases": [],
        "role": "Developer (Freelance)",
        "period": "2023",
    },
    "ESC": {
        "aliases": [],
        "role": "Developer (Freelance)",
        "period": "2023",
    },
    "MetaAnalytics": {
        "aliases": [],
        "role": "Developer (Freelance)",
        "period": "2023",
    },
    "바이브존": {
        "aliases": ["Vibezone", "Vibrary", "VGS", "VZGOODS", "VGP"],
        "role": "서비스개발팀장",
        "period": "2024.03-현재",
    },
}

# Known tech stack
KNOWN_TECH = {
    # Frontend
    "React Native": "Frontend",
    "Next.js": "Frontend",
    "Expo": "Frontend",
    "Tamagui": "Frontend",
    "TypeScript": "Language",
    "JavaScript": "Language",
    "Tizen": "Frontend",
    # Backend
    "Node.js": "Backend",
    "Express.js": "Backend",
    "tRPC": "Backend",
    "GraphQL": "Backend",
    # Database
    "Supabase": "Database",
    "MongoDB": "Database",
    "PostgreSQL": "Database",
    "Redis": "Database",
    # State
    "Zustand": "State Management",
    "react-native-mmkv": "Storage",
    # Cloud
    "AWS": "Cloud",
    "ECS Fargate": "Cloud",
    "Digital Ocean": "Cloud",
    "Cloudflare": "Cloud",
    # CI/CD
    "GitHub Actions": "CI/CD",
    "CodePush": "CI/CD",
    "EAS": "CI/CD",
    # AI
    "Claude": "AI",
    "Gemini": "AI",
    "OpenAI": "AI",
    "n8n": "AI",
    "Cursor": "AI",
    "MidJourney": "AI",
    "PostHog": "Analytics",
    # Blockchain
    "web3.js": "Blockchain",
    "Ethereum": "Blockchain",
    "Algorand": "Blockchain",
    # Tools
    "Obsidian": "Tool",
    "Jira": "Tool",
    "Confluence": "Tool",
    "Sentry": "Tool",
    "Figma": "Tool",
    "Python": "Language",
    "C": "Language",
    "C++": "Language",
    "Stripe": "Payment",
    "Mapbox": "Maps",
}

# Project → Company mapping
PROJECT_COMPANY_MAP = {
    "바이브존": "바이브존",
    "Vibrary": "바이브존",
    "VGS": "바이브존",
    "VGP": "바이브존",
    "Graviato": "바이브존",
    "Echad": "Echad Labs",
    "에하드": "Echad Labs",
    "30 fwdesign": "이노피아테크",
    "fwdesign": "이노피아테크",
    "34 Berrypin": None,
    "Berrypin": None,
    "문해력 테스트": None,
    "youtube-filter": None,
    "31 작탄": "이노피아테크",
    "Fitsel": None,
    "Muturn": None,
    "35 이스라엘 관광": None,
    "warmgrass": None,
    "OpenClaw": None,
    "crypto-gift": None,
}


# ===========================================================================
# Utility Functions
# ===========================================================================

def normalize_str(s: str) -> str:
    """Normalize unicode (macOS NFD → NFC for Korean)"""
    return unicodedata.normalize('NFC', s)


def sanitize_uri(name: str) -> str:
    """Convert name to URI-safe string"""
    name = normalize_str(name)
    safe = re.sub(r'[^\w\u4e00-\u9fff\uac00-\ud7af]', '_', name)
    safe = re.sub(r'_+', '_', safe).strip('_')
    if not safe:
        safe = "unnamed"
    return quote(safe, safe='_')


def clean_filename(name: str) -> str:
    """Clean Notion/Confluence exported filenames
    
    Examples:
    - "My Document abc123def456.md" → "My Document"
    - "Some Title 7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c.md" → "Some Title"
    """
    name = normalize_str(name)
    # Remove file extension
    if name.endswith('.md'):
        name = name[:-3]
    # Remove Notion-style hex IDs (32 char hex at end)
    name = re.sub(r'\s+[0-9a-f]{32}$', '', name)
    # Remove Confluence-style IDs
    name = re.sub(r'\s+\d{8,}$', '', name)
    return name.strip()


def parse_yaml_frontmatter(content: str) -> tuple:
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


def extract_wiki_links(content: str) -> list:
    """Extract [[wikilinks]] from content"""
    return list(set(re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', content)))


def extract_date_from_filename(name: str):
    """Try to extract date from filename patterns"""
    patterns = [
        (r'(\d{4})-(\d{2})-(\d{2})', '%Y-%m-%d'),
        (r'(\d{4})\.(\d{2})\.(\d{2})', '%Y.%m.%d'),
        (r'(\d{4})(\d{2})(\d{2})', '%Y%m%d'),
    ]
    for pattern, fmt in patterns:
        match = re.search(pattern, name)
        if match:
            try:
                date_str = '-'.join(match.groups())
                return datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                continue
    return None


def extract_meetings_from_body(body: str) -> list:
    """Extract meeting sections from body (various date heading patterns)"""
    meetings = []
    seen_dates = set()

    heading_patterns = [
        (r'#{2,3}\s*(\d{4})\.(\d{2})\.(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'full'),
        (r'#{2,3}\s*(\d{4})-(\d{2})-(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'full'),
        (r'#{2,3}\s*(\d{2})(\d{2})(\d{2})\s*(.*?)(?=\n#{1,3}\s|\n---|\Z)', 'short'),
    ]

    for pattern, fmt in heading_patterns:
        for match in re.finditer(pattern, body, re.DOTALL):
            groups = match.groups()
            try:
                if fmt == 'short':
                    year = f"20{groups[0]}"
                    month, day = groups[1], groups[2]
                    content = groups[3].strip() if len(groups) > 3 else ""
                else:
                    year, month, day = groups[0], groups[1], groups[2]
                    content = groups[3].strip() if len(groups) > 3 else ""

                date = datetime.strptime(f"{year}-{month}-{day}", "%Y-%m-%d").date()
                if str(date) not in seen_dates:
                    seen_dates.add(str(date))
                    meetings.append({'date': date, 'content': content[:500]})
            except ValueError:
                continue

    return meetings


def extract_topics_from_content(content: str) -> list:
    """Extract topic keywords from content"""
    topics = set()

    # Hashtags
    for tag in re.findall(r'#([a-zA-Z가-힣]\w+)', content):
        topics.add(tag)

    return list(topics)


def classify_domain(rel_path: str) -> str:
    """Classify a file's domain based on its relative path (longest prefix match)"""
    rel_path = normalize_str(rel_path)

    # Sort by length descending for longest prefix match
    sorted_prefixes = sorted(FOLDER_DOMAIN_MAP.keys(), key=len, reverse=True)
    for prefix in sorted_prefixes:
        if rel_path.startswith(prefix):
            return FOLDER_DOMAIN_MAP[prefix]

    # Default fallback
    if rel_path.startswith("Projects/"):
        return "Entrepreneurship"
    if rel_path.startswith("Topics/"):
        return "Uncategorized"
    return "Uncategorized"


def detect_company(rel_path: str, content: str = "") -> str:
    """Detect company association from path or content"""
    path_normalized = normalize_str(rel_path)

    # Check path-based detection
    for company, info in KNOWN_COMPANIES.items():
        if company in path_normalized:
            return company
        for alias in info.get("aliases", []):
            if alias in path_normalized:
                return company

    # Check project-company mapping
    for project_key, company in PROJECT_COMPANY_MAP.items():
        if project_key in path_normalized and company:
            return company

    return None


def read_file_safe(file_path: Path, max_chars: int = 10000) -> str:
    """Safely read file with encoding fallback and size limit"""
    try:
        content = file_path.read_text(encoding='utf-8')
        return normalize_str(content[:max_chars])
    except UnicodeDecodeError:
        try:
            content = file_path.read_text(encoding='cp949')
            return normalize_str(content[:max_chars])
        except Exception:
            return ""
    except Exception:
        return ""


# ===========================================================================
# Graph Builder
# ===========================================================================

class VaultGraphBuilder:
    """Build RDF graph from Obsidian vault"""

    def __init__(self, vault_path: Path, options: dict = None):
        self.vault_path = vault_path
        self.options = options or {}
        self.graph = Graph()
        self.graph.bind('', ONT)
        self.graph.bind('data', DATA)
        self.graph.bind('rdf', RDF)
        self.graph.bind('rdfs', RDFS)
        self.graph.bind('xsd', XSD)

        # Entity tracking
        self.companies = {}       # name → URI
        self.projects = {}        # name → URI
        self.tech_stacks = {}     # name → URI
        self.domains = {}         # name → URI
        self.notes = {}           # cleaned_name → URI
        self.all_wikilinks = []   # (source_uri, target_name) pairs

        # Statistics
        self.stats = defaultdict(int)

    def build(self) -> Graph:
        """Main build pipeline"""
        print(f"Building knowledge graph from: {self.vault_path}")
        print()

        # Phase 1: Create domain entities
        self._create_domains()

        # Phase 2: Create company entities
        self._create_companies()

        # Phase 3: Create tech stack entities
        self._create_tech_stacks()

        # Phase 4: Process vault folders
        self._process_projects()
        self._process_topics()
        self._process_journal()
        self._process_archive()
        self._process_inbox()
        self._process_root_files()

        # Phase 5: Resolve wikilink relationships
        self._resolve_wikilinks()

        print()
        print(f"Graph built: {len(self.graph)} triples")
        return self.graph

    # --- Phase 1: Domains ---

    def _create_domains(self):
        for domain in DOMAINS:
            uri = DATA[f"domain_{sanitize_uri(domain)}"]
            self.graph.add((uri, RDF.type, ONT.Domain))
            self.graph.add((uri, ONT.name, Literal(domain)))
            self.domains[domain] = uri

    # --- Phase 2: Companies ---

    def _create_companies(self):
        for name, info in KNOWN_COMPANIES.items():
            uri = DATA[f"company_{sanitize_uri(name)}"]
            self.graph.add((uri, RDF.type, ONT.Company))
            self.graph.add((uri, RDF.type, ONT.Organization))
            self.graph.add((uri, ONT.name, Literal(name)))

            if info.get("role"):
                self.graph.add((uri, ONT.role, Literal(info["role"])))
            if info.get("period"):
                self.graph.add((uri, ONT.period, Literal(info["period"])))
            for alias in info.get("aliases", []):
                self.graph.add((uri, ONT.alias, Literal(alias)))

            self.companies[name] = uri
            for alias in info.get("aliases", []):
                self.companies[alias] = uri

        # Add Echad Labs separately (personal business)
        echad_uri = DATA[f"company_{sanitize_uri('Echad Labs')}"]
        self.graph.add((echad_uri, RDF.type, ONT.Company))
        self.graph.add((echad_uri, RDF.type, ONT.Organization))
        self.graph.add((echad_uri, ONT.name, Literal("Echad Labs")))
        self.graph.add((echad_uri, ONT.alias, Literal("에하드")))
        self.graph.add((echad_uri, ONT.alias, Literal("에하드성경")))
        self.graph.add((echad_uri, ONT.tag, Literal("personal-business")))
        self.companies["Echad Labs"] = echad_uri
        self.companies["에하드"] = echad_uri

    # --- Phase 3: Tech Stacks ---

    def _create_tech_stacks(self):
        for tech, category in KNOWN_TECH.items():
            uri = DATA[f"tech_{sanitize_uri(tech)}"]
            self.graph.add((uri, RDF.type, ONT.TechStack))
            self.graph.add((uri, ONT.name, Literal(tech)))
            self.graph.add((uri, ONT.category, Literal(category)))
            self.tech_stacks[tech.lower()] = uri

    # --- Phase 4a: Projects ---

    def _process_projects(self):
        projects_dir = self.vault_path / "Projects"
        if not projects_dir.exists():
            print("Warning: Projects/ not found")
            return

        print("Processing Projects/...")
        for project_folder in sorted(projects_dir.iterdir()):
            if not project_folder.is_dir():
                continue
            if project_folder.name.startswith('.'):
                continue

            folder_name = normalize_str(project_folder.name)
            rel_path = f"Projects/{folder_name}"
            domain = classify_domain(rel_path)
            company = detect_company(rel_path)

            # Create project entity
            project_uri = DATA[f"project_{sanitize_uri(folder_name)}"]
            self.graph.add((project_uri, RDF.type, ONT.Project))
            self.graph.add((project_uri, ONT.name, Literal(folder_name)))
            self.graph.add((project_uri, ONT.filePath, Literal(rel_path)))
            self.graph.add((project_uri, ONT.status, Literal("active")))

            # Domain
            if domain in self.domains:
                self.graph.add((project_uri, ONT.domain, self.domains[domain]))
                self.graph.add((project_uri, ONT.domainName, Literal(domain)))

            # Company
            if company and company in self.companies:
                self.graph.add((project_uri, ONT.belongsTo, self.companies[company]))

            self.projects[folder_name] = project_uri

            # Count files
            md_files = list(project_folder.rglob('*.md'))
            file_count = len(md_files)
            self.graph.add((project_uri, ONT.fileCount, Literal(file_count, datatype=XSD.integer)))

            # Process up to N files per project for content extraction
            max_per_project = self.options.get('max_files_per_project', 50)
            skip_confluence = self.options.get('skip_confluence', False)

            processed = 0
            for md_file in md_files:
                if processed >= max_per_project:
                    break
                if skip_confluence and 'Confluence Export' in str(md_file):
                    continue

                try:
                    self._process_project_file(md_file, project_uri, domain)
                    processed += 1
                except Exception as e:
                    self.stats['errors'] += 1
                    continue

            self.stats['projects'] += 1
            print(f"  {folder_name}: {file_count} files ({processed} processed)")

    def _process_project_file(self, file_path: Path, project_uri, domain: str):
        """Process a single file within a project"""
        content = read_file_safe(file_path)
        if not content or len(content.strip()) < 50:
            self.stats['skipped_empty'] += 1
            return

        metadata, body = parse_yaml_frontmatter(content)

        # Extract tags
        tags = metadata.get('tags', [])
        if isinstance(tags, list):
            for tag in tags:
                if tag:
                    self.graph.add((project_uri, ONT.tag, Literal(str(tag))))

        # Extract summary
        summary = metadata.get('summary', '')
        if summary and not list(self.graph.objects(project_uri, ONT.summary)):
            self.graph.add((project_uri, ONT.summary, Literal(str(summary)[:500])))

        # Detect tech stack mentions
        content_lower = content.lower()
        for tech_name, tech_uri in self.tech_stacks.items():
            if tech_name in content_lower:
                self.graph.add((project_uri, ONT.usesTech, tech_uri))

        # Extract meetings
        meetings = extract_meetings_from_body(body)
        for meeting in meetings:
            self._add_meeting(meeting, project_uri, domain)

        # Collect wikilinks for later resolution
        links = extract_wiki_links(body)
        for link in links:
            self.all_wikilinks.append((project_uri, normalize_str(link)))

        self.stats['files_processed'] += 1

    # --- Phase 4b: Topics ---

    def _process_topics(self):
        topics_dir = self.vault_path / "Topics"
        if not topics_dir.exists():
            print("Warning: Topics/ not found")
            return

        print("Processing Topics/...")

        # Process top-level topic folders as Topic entities
        for topic_folder in sorted(topics_dir.iterdir()):
            if not topic_folder.is_dir():
                # Process root-level .md files in Topics/
                if topic_folder.suffix == '.md':
                    self._process_topic_file(topic_folder)
                continue
            if topic_folder.name.startswith('.'):
                continue

            folder_name = normalize_str(topic_folder.name)
            rel_path = f"Topics/{folder_name}"
            domain = classify_domain(rel_path)

            # Create Topic entity for the folder
            topic_uri = DATA[f"topic_{sanitize_uri(folder_name)}"]
            self.graph.add((topic_uri, RDF.type, ONT.Topic))
            self.graph.add((topic_uri, ONT.name, Literal(folder_name)))
            self.graph.add((topic_uri, ONT.filePath, Literal(rel_path)))

            if domain in self.domains:
                self.graph.add((topic_uri, ONT.domain, self.domains[domain]))
                self.graph.add((topic_uri, ONT.domainName, Literal(domain)))

            # Count files
            md_files = list(topic_folder.rglob('*.md'))
            file_count = len(md_files)
            self.graph.add((topic_uri, ONT.fileCount, Literal(file_count, datatype=XSD.integer)))

            # Process files (limited for large folders like References-Clippings)
            max_per_topic = self.options.get('max_files_per_topic', 30)
            processed = 0
            for md_file in md_files:
                if processed >= max_per_topic:
                    break
                try:
                    self._process_topic_file(md_file, topic_uri, domain)
                    processed += 1
                except Exception:
                    self.stats['errors'] += 1
                    continue

            self.stats['topics'] += 1
            print(f"  {folder_name}: {file_count} files ({processed} processed)")

    def _process_topic_file(self, file_path: Path, parent_uri=None, domain: str = "Uncategorized"):
        """Process a single topic file"""
        content = read_file_safe(file_path, max_chars=5000)
        if not content or len(content.strip()) < 30:
            self.stats['skipped_empty'] += 1
            return

        metadata, body = parse_yaml_frontmatter(content)
        clean_name = clean_filename(file_path.stem)

        # Create note entity
        note_uri = DATA[f"note_{sanitize_uri(clean_name)}"]
        self.graph.add((note_uri, RDF.type, ONT.Note))
        self.graph.add((note_uri, ONT.name, Literal(clean_name)))

        rel_path = str(file_path.relative_to(self.vault_path))
        self.graph.add((note_uri, ONT.filePath, Literal(rel_path)))

        if domain in self.domains:
            self.graph.add((note_uri, ONT.domainName, Literal(domain)))

        # Metadata
        title = metadata.get('title', clean_name)
        if title and title != clean_name:
            self.graph.add((note_uri, ONT.title, Literal(str(title))))

        summary = metadata.get('summary', '')
        if summary:
            self.graph.add((note_uri, ONT.summary, Literal(str(summary)[:500])))

        tags = metadata.get('tags', [])
        if isinstance(tags, list):
            for tag in tags:
                if tag:
                    self.graph.add((note_uri, ONT.tag, Literal(str(tag))))

        # Date from metadata or filename
        date = metadata.get('date')
        if date:
            try:
                if isinstance(date, str):
                    date = datetime.strptime(date[:10], '%Y-%m-%d').date()
                self.graph.add((note_uri, ONT.date, Literal(date, datatype=XSD.date)))
            except (ValueError, TypeError):
                pass
        else:
            file_date = extract_date_from_filename(file_path.name)
            if file_date:
                self.graph.add((note_uri, ONT.date, Literal(file_date, datatype=XSD.date)))

        # Relationship to parent topic
        if parent_uri:
            self.graph.add((note_uri, ONT.partOf, parent_uri))

        # Company detection
        company = detect_company(rel_path, content)
        if company and company in self.companies:
            self.graph.add((note_uri, ONT.relatedCompany, self.companies[company]))

        # Wikilinks
        links = extract_wiki_links(body)
        for link in links:
            self.all_wikilinks.append((note_uri, normalize_str(link)))

        self.notes[clean_name.lower()] = note_uri
        self.stats['files_processed'] += 1

    # --- Phase 4c: Journal ---

    def _process_journal(self):
        journal_dir = self.vault_path / "Journal"
        if not journal_dir.exists():
            print("Warning: Journal/ not found")
            return

        print("Processing Journal/...")

        # DayOne diary entries
        dayone_dir = journal_dir / "DayOne"
        if dayone_dir.exists():
            entries = sorted(dayone_dir.glob('*.md'))
            processed = 0
            for entry_file in entries:
                try:
                    self._process_journal_entry(entry_file, "diary")
                    processed += 1
                except Exception:
                    self.stats['errors'] += 1
            print(f"  DayOne: {len(entries)} entries ({processed} processed)")

        # Meeting notes
        meetings_dir = journal_dir / "Meetings"
        if meetings_dir.exists():
            meetings = sorted(meetings_dir.glob('*.md'))
            processed = 0
            for meeting_file in meetings:
                try:
                    self._process_journal_entry(meeting_file, "meeting")
                    processed += 1
                except Exception:
                    self.stats['errors'] += 1
            print(f"  Meetings: {len(meetings)} files ({processed} processed)")

        # Cursor History
        cursor_dir = journal_dir / "Cursor History"
        if cursor_dir.exists():
            cursor_files = sorted(cursor_dir.glob('*.md'))
            processed = 0
            for cursor_file in cursor_files:
                try:
                    self._process_journal_entry(cursor_file, "dev-log")
                    processed += 1
                except Exception:
                    self.stats['errors'] += 1
            print(f"  Cursor History: {len(cursor_files)} files ({processed} processed)")

    def _process_journal_entry(self, file_path: Path, entry_type: str):
        """Process a journal entry (diary, meeting, or dev-log)"""
        content = read_file_safe(file_path, max_chars=5000)
        if not content or len(content.strip()) < 20:
            self.stats['skipped_empty'] += 1
            return

        metadata, body = parse_yaml_frontmatter(content)
        clean_name = clean_filename(file_path.stem)

        # Create journal entry entity
        entry_uri = DATA[f"journal_{sanitize_uri(clean_name)}"]

        if entry_type == "meeting":
            self.graph.add((entry_uri, RDF.type, ONT.Meeting))
            domain = "Career"
        elif entry_type == "dev-log":
            self.graph.add((entry_uri, RDF.type, ONT.JournalEntry))
            self.graph.add((entry_uri, ONT.entryType, Literal("dev-log")))
            domain = "Development"
        else:
            self.graph.add((entry_uri, RDF.type, ONT.JournalEntry))
            self.graph.add((entry_uri, ONT.entryType, Literal("diary")))
            domain = "Personal"

        self.graph.add((entry_uri, ONT.name, Literal(clean_name)))
        rel_path = str(file_path.relative_to(self.vault_path))
        self.graph.add((entry_uri, ONT.filePath, Literal(rel_path)))

        if domain in self.domains:
            self.graph.add((entry_uri, ONT.domainName, Literal(domain)))

        # Date
        date = metadata.get('date')
        if date:
            try:
                if isinstance(date, str):
                    date = datetime.strptime(date[:10], '%Y-%m-%d').date()
                self.graph.add((entry_uri, ONT.date, Literal(date, datatype=XSD.date)))
            except (ValueError, TypeError):
                pass
        else:
            file_date = extract_date_from_filename(file_path.name)
            if file_date:
                self.graph.add((entry_uri, ONT.date, Literal(file_date, datatype=XSD.date)))

        # Summary from content
        summary = metadata.get('summary', '')
        if not summary:
            # Use first non-empty line as summary
            for line in body.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('---'):
                    summary = line[:200]
                    break
        if summary:
            self.graph.add((entry_uri, ONT.summary, Literal(str(summary)[:500])))

        # Tags
        tags = metadata.get('tags', [])
        if isinstance(tags, list):
            for tag in tags:
                if tag:
                    self.graph.add((entry_uri, ONT.tag, Literal(str(tag))))

        # Content topics
        topics = extract_topics_from_content(body)
        for topic in topics:
            topic_uri = DATA[f"tag_{sanitize_uri(topic)}"]
            self.graph.add((topic_uri, RDF.type, ONT.Topic))
            self.graph.add((topic_uri, ONT.name, Literal(topic)))
            self.graph.add((entry_uri, ONT.hasTopic, topic_uri))

        # Company detection
        company = detect_company(rel_path, content)
        if company and company in self.companies:
            self.graph.add((entry_uri, ONT.relatedCompany, self.companies[company]))

        # Wikilinks
        links = extract_wiki_links(body)
        for link in links:
            self.all_wikilinks.append((entry_uri, normalize_str(link)))

        self.notes[clean_name.lower()] = entry_uri
        self.stats['journal_entries'] += 1
        self.stats['files_processed'] += 1

    # --- Phase 4d: Archive ---

    def _process_archive(self):
        archive_dir = self.vault_path / "_Archive_"
        if not archive_dir.exists():
            return

        print("Processing _Archive_/...")
        md_files = list(archive_dir.rglob('*.md'))
        processed = 0

        for md_file in md_files:
            try:
                content = read_file_safe(md_file, max_chars=3000)
                if not content or len(content.strip()) < 30:
                    continue

                clean_name = clean_filename(md_file.stem)
                note_uri = DATA[f"archive_{sanitize_uri(clean_name)}"]
                self.graph.add((note_uri, RDF.type, ONT.Note))
                self.graph.add((note_uri, ONT.name, Literal(clean_name)))
                self.graph.add((note_uri, ONT.status, Literal("archived")))

                rel_path = str(md_file.relative_to(self.vault_path))
                self.graph.add((note_uri, ONT.filePath, Literal(rel_path)))
                self.graph.add((note_uri, ONT.domainName, Literal("Development")))

                metadata, body = parse_yaml_frontmatter(content)
                if metadata.get('summary'):
                    self.graph.add((note_uri, ONT.summary, Literal(str(metadata['summary'])[:500])))

                links = extract_wiki_links(body)
                for link in links:
                    self.all_wikilinks.append((note_uri, normalize_str(link)))

                self.notes[clean_name.lower()] = note_uri
                processed += 1
            except Exception:
                self.stats['errors'] += 1

        print(f"  Archive: {len(md_files)} files ({processed} processed)")
        self.stats['files_processed'] += processed

    # --- Phase 4e: Inbox ---

    def _process_inbox(self):
        inbox_dir = self.vault_path / "_Inbox_"
        if not inbox_dir.exists():
            return

        print("Processing _Inbox_/...")
        md_files = list(inbox_dir.glob('*.md'))
        processed = 0

        for md_file in md_files:
            try:
                content = read_file_safe(md_file, max_chars=3000)
                if not content or len(content.strip()) < 30:
                    continue

                clean_name = clean_filename(md_file.stem)
                note_uri = DATA[f"inbox_{sanitize_uri(clean_name)}"]
                self.graph.add((note_uri, RDF.type, ONT.Note))
                self.graph.add((note_uri, ONT.name, Literal(clean_name)))
                self.graph.add((note_uri, ONT.status, Literal("inbox")))

                rel_path = str(md_file.relative_to(self.vault_path))
                self.graph.add((note_uri, ONT.filePath, Literal(rel_path)))
                self.graph.add((note_uri, ONT.domainName, Literal("Uncategorized")))

                links = extract_wiki_links(content)
                for link in links:
                    self.all_wikilinks.append((note_uri, normalize_str(link)))

                self.notes[clean_name.lower()] = note_uri
                processed += 1
            except Exception:
                self.stats['errors'] += 1

        print(f"  Inbox: {len(md_files)} files ({processed} processed)")

    # --- Phase 4f: Root files ---

    def _process_root_files(self):
        root_files = list(self.vault_path.glob('*.md'))
        for md_file in root_files:
            try:
                clean_name = clean_filename(md_file.stem)
                note_uri = DATA[f"root_{sanitize_uri(clean_name)}"]
                self.graph.add((note_uri, RDF.type, ONT.Note))
                self.graph.add((note_uri, ONT.name, Literal(clean_name)))
                self.graph.add((note_uri, ONT.domainName, Literal("PKM")))
                self.graph.add((note_uri, ONT.filePath, Literal(md_file.name)))
                self.notes[clean_name.lower()] = note_uri
            except Exception:
                pass

    # --- Phase 5: Resolve wikilinks ---

    def _resolve_wikilinks(self):
        """Resolve [[wikilinks]] to actual entities"""
        print(f"\nResolving {len(self.all_wikilinks)} wikilinks...")

        resolved = 0
        unresolved_targets = set()

        # Build lookup indexes
        project_lookup = {k.lower(): v for k, v in self.projects.items()}
        company_lookup = {k.lower(): v for k, v in self.companies.items()}

        for source_uri, target_name in self.all_wikilinks:
            target_lower = target_name.lower()
            target_clean = clean_filename(target_name).lower()

            # Try to find target in known entities
            target_uri = None

            # Check notes
            if target_lower in self.notes:
                target_uri = self.notes[target_lower]
            elif target_clean in self.notes:
                target_uri = self.notes[target_clean]
            # Check projects
            elif target_lower in project_lookup:
                target_uri = project_lookup[target_lower]
            # Check companies
            elif target_lower in company_lookup:
                target_uri = company_lookup[target_lower]

            if target_uri:
                self.graph.add((source_uri, ONT.linksTo, target_uri))
                resolved += 1
            else:
                unresolved_targets.add(target_name)

        print(f"  Resolved: {resolved}, Unresolved: {len(unresolved_targets)}")
        self.stats['wikilinks_resolved'] = resolved
        self.stats['wikilinks_unresolved'] = len(unresolved_targets)

    # --- Meeting helper ---

    def _add_meeting(self, meeting: dict, related_uri, domain: str):
        """Add a meeting entity to the graph"""
        meeting_id = f"meeting_{meeting['date']}_{self.stats['meetings']}"
        meeting_uri = DATA[sanitize_uri(meeting_id)]

        self.graph.add((meeting_uri, RDF.type, ONT.Meeting))
        self.graph.add((meeting_uri, ONT.date, Literal(meeting['date'], datatype=XSD.date)))
        self.graph.add((meeting_uri, ONT.relatedTo, related_uri))

        if domain in self.domains:
            self.graph.add((meeting_uri, ONT.domainName, Literal(domain)))

        if meeting.get('content'):
            self.graph.add((meeting_uri, ONT.summary, Literal(meeting['content'][:500])))
            topics = extract_topics_from_content(meeting['content'])
            for topic in topics:
                topic_uri = DATA[f"tag_{sanitize_uri(topic)}"]
                self.graph.add((topic_uri, RDF.type, ONT.Topic))
                self.graph.add((topic_uri, ONT.name, Literal(topic)))
                self.graph.add((meeting_uri, ONT.hasTopic, topic_uri))

        self.stats['meetings'] += 1

    # --- Stats ---

    def print_stats(self):
        """Print build statistics"""
        print("\n" + "=" * 50)
        print("Build Statistics")
        print("=" * 50)
        print(f"  Total triples: {len(self.graph)}")
        print(f"  Projects: {self.stats['projects']}")
        print(f"  Topics: {self.stats['topics']}")
        print(f"  Journal entries: {self.stats['journal_entries']}")
        print(f"  Meetings: {self.stats['meetings']}")
        print(f"  Companies: {len(KNOWN_COMPANIES) + 1}")
        print(f"  Tech stacks: {len(KNOWN_TECH)}")
        print(f"  Domains: {len(DOMAINS)}")
        print(f"  Files processed: {self.stats['files_processed']}")
        print(f"  Files skipped (empty): {self.stats['skipped_empty']}")
        print(f"  Errors: {self.stats['errors']}")
        print(f"  Wikilinks resolved: {self.stats.get('wikilinks_resolved', 0)}")
        print(f"  Wikilinks unresolved: {self.stats.get('wikilinks_unresolved', 0)}")

        # Class counts
        print("\nRDF Class Counts:")
        for cls_name in ['Project', 'Company', 'Meeting', 'JournalEntry',
                         'Note', 'Topic', 'TechStack', 'Domain', 'Organization']:
            cls_uri = ONT[cls_name]
            count = len(list(self.graph.subjects(RDF.type, cls_uri)))
            if count > 0:
                print(f"  {cls_name}: {count}")


# ===========================================================================
# Main
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Convert Obsidian vault to RDF/TTL knowledge graph'
    )
    parser.add_argument('vault_path', help='Vault root directory')
    parser.add_argument('--output', '-o', default='knowledge.ttl',
                        help='Output TTL file (default: knowledge.ttl)')
    parser.add_argument('--max-files-per-project', type=int, default=50,
                        help='Max files to process per project (default: 50)')
    parser.add_argument('--max-files-per-topic', type=int, default=30,
                        help='Max files to process per topic folder (default: 30)')
    parser.add_argument('--skip-confluence', action='store_true',
                        help='Skip Confluence Export files')

    args = parser.parse_args()
    vault_path = Path(args.vault_path)

    if not vault_path.exists():
        print(f"Error: Vault path not found: {vault_path}")
        sys.exit(1)

    options = {
        'max_files_per_project': args.max_files_per_project,
        'max_files_per_topic': args.max_files_per_topic,
        'skip_confluence': args.skip_confluence,
    }

    builder = VaultGraphBuilder(vault_path, options)
    graph = builder.build()
    builder.print_stats()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(output_path), format='turtle')

    print(f"\nOutput: {output_path}")


if __name__ == '__main__':
    main()
