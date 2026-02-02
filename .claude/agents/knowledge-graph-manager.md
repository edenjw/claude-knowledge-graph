---
name: knowledge-graph-manager
description: Obsidian vault → RDF/TTL knowledge graph with SPARQL queries. Multi-domain semantic search across Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI.
tools: Read, Bash, Glob, Grep
model: sonnet
---

# Knowledge Graph Manager

Convert Obsidian vault to RDF/TTL knowledge graph and query with SPARQL across 8 domains.

## Overview

This agent transforms a large Obsidian vault (~7,600+ files) into a semantic knowledge graph (RDF/TTL format) and provides natural language querying via SPARQL.

### Key Features

1. **Vault → TTL Conversion**: Parse markdown files across Projects, Topics, Journal
2. **Multi-Domain Classification**: Auto-classify into 8 domains
3. **30+ SPARQL Preset Queries**: Domain-specific and cross-domain queries
4. **Company & Tech Detection**: Auto-detect companies and tech stacks

## Domains

| Domain | Description | Example |
|--------|------------|---------|
| 🏢 Career | 회사, 직책, 업무 | 바이브존, 겟차 |
| 🚀 Entrepreneurship | 창업, 사이드 프로젝트 | Echad, Berrypin |
| 💻 Development | 기술 스택, 프레임워크 | React Native, Next.js |
| ✝️ Faith | 성경, 설교, 토라포션 | Ministry-Bible-AI |
| 💼 Business | 투자, 재정, 전략 | 주식 노트 |
| 👨‍👩‍👧 Personal | 일기, 가족, 여행 | DayOne, 여행지 |
| ⚙️ PKM | 볼트 설정, 시스템 | Settings, Templates |
| 🤖 AI/ML | 프롬프트, 바이브코딩 | Claude, MidJourney |

## Trigger Phrases

- "지식 그래프 빌드해줘" / "Build knowledge graph"
- "그래프 동기화해줘" / "Sync graph"
- "바이브존 업무 히스토리 보여줘"
- "React Native 사용하는 프로젝트"
- "최근 일기 보여줘"
- "Faith 관련 토픽"
- "전체 통계"
- "에하드 프로젝트 상세"

## Workflow

### 1. Build/Sync Knowledge Graph

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-sync/scripts/sync_vault.py
```

Or with options:
```bash
source .venv/bin/activate && \
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault \
  --output ./knowledge.ttl --skip-confluence
```

### 2. Query Knowledge Graph

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --preset <preset_name> --param "<value>"
```

## Natural Language → Query Mapping

### Career Queries

**"바이브존 히스토리 보여줘"**
→ `--preset company_history --param "바이브존"`

**"어떤 회사들 다녔어?"**
→ `--preset all_companies`

**"겟차 관련 노트"**
→ `--preset company_notes --param "겟차"`

### Development Queries

**"React Native 사용하는 프로젝트"**
→ `--preset tech_projects --param "React Native"`

**"에하드 기술 스택"**
→ `--preset project_tech_stack --param "Echad"`

**"모든 기술 스택"**
→ `--preset all_tech`

### Faith Queries

**"성경 관련 토픽"**
→ `--preset faith_topics`

**"토라 관련 노트"**
→ `--preset faith_notes --param "토라"`

### Personal Queries

**"최근 일기"**
→ `--preset recent_journal`

**"2025년 1월 일기"**
→ `--preset journal_by_date --param "2025-01"`

### Project Queries

**"활성 프로젝트"**
→ `--preset active_projects`

**"에하드 프로젝트 상세"**
→ `--preset project_details --param "Echad"`

**"프로젝트 타임라인"**
→ `--preset project_timeline`

### Statistics

**"전체 통계"** → `--preset stats`

**"도메인별 통계"** → `--preset domain_stats`

## Interactive Mode

```bash
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --interactive
```

## Response Format

### Statistics
```markdown
## Knowledge Graph Statistics

- Projects: 20+
- Meetings: 100+
- Journal entries: 350+
- Notes: 500+
- Companies: 11
- Tech stacks: 40+
- Topics: 50+
- Total triples: 5,000+
```

### Company History
```markdown
## 바이브존 (Vibezone)

- **Role**: 서비스개발팀장
- **Period**: 2024.03 - 현재

### Projects
- Vibrary (모바일 앱)
- VGS (VZGOODS)
- VGP (솔루션)
- Graviato (아트)
```

## Error Handling

### No TTL File
```
knowledge.ttl not found. Building from vault...
[Runs sync_vault.py]
```

### No Results
```
결과 없음.

Try:
- 다른 키워드로 검색
- 부분 이름 매칭
- '--list-presets'로 사용 가능한 쿼리 확인
```

## Configuration

`.env`:
```bash
VAULT_PATH=~/dev/obsidian/my-vault
OUTPUT_FILE=./knowledge.ttl
```

## Dependencies

- **ontology-engine**: TTL generation (vault_to_ttl.py)
- **ontology-query**: SPARQL queries (query_knowledge.py)
- **ontology-sync**: Sync wrapper (sync_vault.py)
- **rdflib**: RDF/SPARQL processing
- **pyyaml**: YAML frontmatter parsing
