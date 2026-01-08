# CLAUDE.md

Claude Code 가이드 - 지식 그래프 자동화

---

## 개요

마크다운 노트를 RDF/TTL 지식 그래프로 변환하고 SPARQL로 질의하는 시스템.

---

## 에이전트

### knowledge-graph-manager

메인 에이전트. 지식 그래프 생성 및 질의 워크플로우를 관리합니다.

**트리거:**
- "지식 그래프 빌드해줘"
- "그래프 동기화해줘"
- "[이름]에 대해 알려줘"
- "활성 프로젝트 보여줘"

**워크플로우:**
1. TTL 파일 존재 확인
2. 없으면 vault → TTL 변환
3. SPARQL 질의 실행
4. 결과 정리하여 응답

---

## 스킬

### ontology-engine

마크다운 → TTL 변환.

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ./vault --output ./knowledge.ttl
```

**옵션:**
```bash
--persons-dir contacts     # 인물 폴더 (기본: persons)
--projects-dir work        # 프로젝트 폴더 (기본: projects)
--archives-dir old         # 아카이브 폴더 (기본: archives)
```

### ontology-query

SPARQL 질의 실행.

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --preset <preset_name> --param "<value>"
```

**대화형 모드:**
```bash
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl --interactive
```

### ontology-sync

간편 동기화 래퍼.

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-sync/scripts/sync_vault.py
```

---

## Python 환경

**항상 venv 활성화 후 실행:**

```bash
source .venv/bin/activate
```

**의존성:**
- rdflib
- pyyaml
- python-dotenv

---

## 마크다운 형식

### 인물 파일

**위치:** `vault/persons/`

**파일명:** `Name_Organization.md`

```markdown
---
title: John Doe
date: 2024-01-15
tags:
  - developer
  - AI
summary: Senior developer at Acme
contact:
  email: john@acme.com
  linkedin: https://linkedin.com/in/john
last_contact: 2024-03-10
---

# John Doe

## Basic Info

소개 내용...

## Meeting Records

### 2024.03.10 Lunch

미팅 내용...
```

### 프로젝트 폴더

**위치:** `vault/projects/YYMM ProjectName/`

```
vault/projects/
├── 2401 AI Platform/
│   └── README.md
└── 2403 Mobile App/
    └── specs.md
```

---

## 프리셋 쿼리

### 인물

```bash
# 모든 인물
--preset all_persons

# 특정 인물 미팅
--preset person_meetings --param "John"

# 논의 주제
--preset person_topics --param "John"

# 참여 프로젝트
--preset person_projects --param "John"

# 아는 사람들
--preset person_network --param "John"

# 조직 소속
--preset org_members --param "Acme"
```

### 프로젝트

```bash
# 모든 프로젝트
--preset all_projects

# 활성 프로젝트
--preset active_projects

# 아카이브
--preset archived_projects

# 상세 정보
--preset project_details --param "AI"

# 프로젝트 미팅
--preset project_meetings --param "AI"

# 참여자
--preset project_participants --param "AI"

# 키워드 검색
--preset search_projects --param "automation"
```

### 미팅/기타

```bash
# 최근 미팅
--preset recent_meetings

# 특정 월
--preset meetings_by_date --param "2024-03"

# 키워드 검색
--preset search_keyword --param "investment"

# 통계
--preset stats
```

---

## 커스텀 SPARQL

```bash
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --query "SELECT ?name ?org WHERE {
    ?p a :Person ; :name ?name .
    OPTIONAL { ?p :affiliatedWith ?o . ?o :name ?org }
  } ORDER BY ?name"
```

---

## 출력 스키마

### 클래스

| 클래스 | 설명 |
|--------|------|
| `:Person` | 인물 |
| `:Project` | 프로젝트 |
| `:Meeting` | 미팅 |
| `:Organization` | 조직 |
| `:Topic` | 주제 |

### 관계

| 관계 | 의미 |
|------|------|
| `:participant` | Meeting → Person |
| `:affiliatedWith` | Person → Organization |
| `:involvedIn` | Person → Project |
| `:relatedTo` | Meeting → Project |
| `:hasTopic` | Meeting → Topic |
| `:knows` | Person → Person |

---

## 환경 변수

| 변수 | 기본값 | 설명 |
|------|--------|------|
| VAULT_PATH | ./vault | 마크다운 폴더 |
| OUTPUT_FILE | ./knowledge.ttl | 출력 파일 |
| PERSONS_DIR | persons | 인물 폴더 |
| PROJECTS_DIR | projects | 프로젝트 폴더 |
| ARCHIVES_DIR | archives | 아카이브 폴더 |

---

## 커스터마이징

### 날짜 패턴 추가

`vault_to_ttl.py`의 `extract_meetings()` 함수에서 패턴 추가:

```python
heading_patterns = [
    # 기존 패턴들...
    (r'#{2,3}\s*(\d{4})/(\d{2})/(\d{2})\s*(.*)', 'full'),  # 2024/01/15
]
```

### 토픽 키워드 추가

`vault_to_ttl.py`의 `extract_topics_from_content()` 함수:

```python
keyword_patterns = [
    # 기존 패턴들...
    r'(?:marketing|sales|finance)',  # 새 키워드 추가
]
```
