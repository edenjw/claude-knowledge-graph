---
name: ontology-query
description: Execute SPARQL queries on TTL knowledge graph. 30+ preset queries across 8 domains (Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI).
---

# Ontology Query

Execute SPARQL queries on the knowledge graph.

## Usage

### Preset Query

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --preset <preset_name> --param "<value>"
```

### Custom SPARQL

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --query "SELECT ?name WHERE { ?p a :Project ; :name ?name }"
```

### Interactive Mode

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl --interactive
```

## Preset Queries

### General

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `stats` | 전체 통계 | - |
| `domain_stats` | 도메인별 통계 | - |
| `search_keyword` | 키워드 검색 | keyword |

### 🏢 Career

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `all_companies` | 모든 회사 목록 | - |
| `company_history` | 회사별 업무 히스토리 | company name |
| `company_notes` | 회사 관련 노트 | company name |
| `career_domain` | Career 프로젝트 전체 | - |

### 🚀 Entrepreneurship

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `entrepreneurship_projects` | 창업/사이드 프로젝트 | - |

### 💻 Development

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `all_tech` | 모든 기술 스택 | - |
| `tech_projects` | 기술별 프로젝트 | tech name |
| `project_tech_stack` | 프로젝트 기술 스택 | project name |
| `dev_topics` | Development 토픽 | - |

### ✝️ Faith

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `faith_topics` | Faith 토픽 | - |
| `faith_notes` | Faith 노트 검색 | keyword |
| `faith_all` | Faith 전체 엔티티 | - |

### 💼 Business

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `business_topics` | Business 토픽 | - |

### 👨‍👩‍👧 Personal

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `recent_journal` | 최근 일기 | - |
| `journal_by_date` | 기간별 일기 | YYYY-MM |
| `personal_topics` | Personal 토픽 | - |

### ⚙️ PKM

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `pkm_notes` | PKM 노트 | - |

### 🤖 AI/ML

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `ai_topics` | AI/ML 토픽 | - |

### Projects

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `all_projects` | 모든 프로젝트 | - |
| `active_projects` | 활성 프로젝트 | - |
| `project_details` | 프로젝트 상세 | project name |
| `project_timeline` | 타임라인 | - |
| `search_projects` | 프로젝트 검색 | keyword |

### Meetings

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `recent_meetings` | 최근 미팅 | - |
| `meetings_by_date` | 기간별 미팅 | YYYY-MM |

### Relationships

| Preset | Description | Parameter |
|--------|-------------|-----------|
| `linked_entities` | 연결된 엔티티 | entity name |
| `cross_domain` | 도메인 간 연결 | - |

## Examples

```bash
# 회사 히스토리
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset company_history --param "바이브존"

# React Native 프로젝트
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset tech_projects --param "React Native"

# Faith 토픽
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset faith_topics

# 전체 통계
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset stats
```

## Dependencies

```bash
pip install rdflib
```
