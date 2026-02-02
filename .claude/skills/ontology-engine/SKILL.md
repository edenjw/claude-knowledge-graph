---
name: ontology-engine
description: Convert Obsidian vault to RDF/TTL knowledge graph. Extract projects, topics, journal entries, meetings, and relationships across 8 domains.
---

# Ontology Engine

Convert Obsidian vault to RDF/TTL ontology for semantic querying.

## Usage

### Build Knowledge Graph

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault \
  --output ./knowledge.ttl
```

### Fast Build (skip Confluence exports)

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault \
  --skip-confluence --output ./knowledge.ttl
```

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `vault_path` | Required | Root vault directory |
| `--output` | `knowledge.ttl` | Output TTL file |
| `--max-files-per-project` | `50` | Max files per project folder |
| `--max-files-per-topic` | `30` | Max files per topic folder |
| `--skip-confluence` | `false` | Skip Confluence Export files |

## Vault Structure

```
my-vault/
├── Projects/          → Project entities (active)
├── Topics/            → Topic + Note entities
├── Journal/
│   ├── DayOne/        → JournalEntry (diary)
│   ├── Meetings/      → Meeting entities
│   └── Cursor History/→ JournalEntry (dev-log)
├── _Archive_/         → Note entities (archived)
├── _Settings_/        → Skipped (system files)
├── _Inbox_/           → Note entities (inbox)
├── AI/                → Note entities
└── *.md               → Note entities (root)
```

## Extraction Rules

### Projects (Projects/)

Each immediate subfolder = one Project entity.

**Extracted Fields**:
- Name (from folder name)
- Domain (auto-classified)
- Company (auto-detected from known companies)
- File count
- Tags, summary (from file frontmatter)
- Tech stacks (from content matching)
- Meetings (from date headings in files)

### Topics (Topics/)

Each subfolder = one Topic entity with child Note entities.

### Journal Entries (Journal/)

- `DayOne/*.md` → JournalEntry (type: diary)
- `Meetings/*.md` → Meeting entity
- `Cursor History/*.md` → JournalEntry (type: dev-log)

### Relationships

| Pattern | Relationship |
|---------|-------------|
| `[[Wikilink]]` | `:linksTo` |
| Folder structure | `:partOf` |
| Path matching | `:belongsTo` (Company) |
| Content matching | `:usesTech` (TechStack) |

## Output Schema

### Classes

| Class | Description |
|-------|-------------|
| `:Project` | Project or initiative |
| `:Company` | Company/organization |
| `:Organization` | Generic organization |
| `:Meeting` | Meeting or interaction |
| `:JournalEntry` | Diary or dev-log entry |
| `:Note` | General note/article |
| `:Topic` | Subject/category |
| `:TechStack` | Technology/framework |
| `:Domain` | Knowledge domain |

### Domains (8)

Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI

### Properties

| Property | Domain | Range |
|----------|--------|-------|
| `:name` | Any | string |
| `:date` | Entity | date |
| `:summary` | Any | string |
| `:filePath` | Any | string |
| `:tag` | Any | string |
| `:domainName` | Any | string |
| `:status` | Project/Note | string |
| `:fileCount` | Project/Topic | integer |
| `:domain` | Any | Domain |
| `:belongsTo` | Project | Company |
| `:relatedCompany` | Note | Company |
| `:usesTech` | Project | TechStack |
| `:linksTo` | Any | Any |
| `:partOf` | Note | Topic |
| `:relatedTo` | Meeting | Project |
| `:hasTopic` | Meeting | Topic |
| `:role` | Company | string |
| `:period` | Company | string |
| `:alias` | Company | string |
| `:category` | TechStack | string |
| `:entryType` | JournalEntry | string |

## Dependencies

```bash
pip install rdflib pyyaml
```
