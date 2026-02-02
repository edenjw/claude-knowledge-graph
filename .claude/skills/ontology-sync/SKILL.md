---
name: ontology-sync
description: Sync Obsidian vault to TTL knowledge graph. Wrapper around ontology-engine for easy synchronization.
---

# Ontology Sync

Sync vault to TTL knowledge graph.

## Usage

### Basic Sync

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-sync/scripts/sync_vault.py
```

### Fast Sync (skip Confluence exports)

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-sync/scripts/sync_vault.py --skip-confluence
```

### Custom Vault Path

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-sync/scripts/sync_vault.py \
  --vault ~/dev/obsidian/my-vault \
  --output ./knowledge.ttl
```

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--vault` | `~/dev/obsidian/my-vault` | Vault directory |
| `--output` | `./knowledge.ttl` | Output TTL file |
| `--max-files-per-project` | `50` | Max files per project |
| `--max-files-per-topic` | `30` | Max files per topic |
| `--skip-confluence` | `false` | Skip Confluence exports |

## Output

- `knowledge.ttl` - RDF triples in Turtle format

## Statistics

After sync, displays:
- Project count
- Topic count
- Journal entry count
- Meeting count
- Company count
- Tech stack count
- Domain count
- Files processed
- Wikilinks resolved
- Total triples

## When to Use

- After adding/updating vault files
- Before querying the knowledge graph
- As part of vault maintenance workflow

## Dependencies

- ontology-engine skill (vault_to_ttl.py)
- rdflib, pyyaml
