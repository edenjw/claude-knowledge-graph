# CLAUDE.md

Claude Code 가이드 - 옵시디언 지식 그래프

---

## 개요

옵시디언 볼트(~7,600+ 마크다운 파일)를 RDF/TTL 지식 그래프로 변환하고 SPARQL로 질의하는 시스템.
8개 도메인(Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI)으로 자동 분류.

---

## 볼트 구조

```
my-vault/
├── Projects/          # 회사/개인 프로젝트 (바이브존 3001, Echad 61, 등)
├── Topics/            # 주제별 참조 자료 (3865개)
├── Journal/           # 일기, 미팅, 커서 히스토리 (359개)
│   ├── DayOne/        # 일기 (336개)
│   ├── Meetings/      # 미팅 노트 (16개)
│   └── Cursor History/# 개발 로그 (6개)
├── _Archive_/         # 과거 연구/자료 (96개)
├── _Settings_/        # 시스템 설정, 프롬프트, 템플릿 (68개)
├── _Inbox_/           # 처리 대기 문서 (27개)
├── AI/                # AI 생성 콘텐츠 (2개)
├── scripts/           # 자동화 스크립트 (5개)
└── *.md               # 루트 파일 (6개)
```

---

## 에이전트

### knowledge-graph-manager

메인 에이전트. 지식 그래프 생성 및 질의 워크플로우 관리.

**트리거:**
- "지식 그래프 빌드해줘"
- "그래프 동기화해줘"
- "바이브존 업무 히스토리"
- "React Native 프로젝트"
- "최근 일기"
- "활성 프로젝트 보여줘"

---

## 스킬

### ontology-engine

마크다운 → TTL 변환.

```bash
source .venv/bin/activate && \
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault \
  --output ./knowledge.ttl
```

**옵션:**
```bash
--skip-confluence           # Confluence Export 건너뛰기 (빠른 빌드)
--max-files-per-project 50  # 프로젝트당 최대 파일 수
--max-files-per-topic 30    # 토픽당 최대 파일 수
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

## 프리셋 쿼리

### 일반

```bash
--preset stats              # 전체 통계
--preset domain_stats       # 도메인별 통계
--preset search_keyword --param "키워드"  # 전체 검색
```

### 🏢 Career (경력)

```bash
--preset all_companies      # 모든 회사
--preset company_history --param "바이브존"  # 회사별 히스토리
--preset company_notes --param "겟차"      # 회사 관련 노트
--preset career_domain      # Career 도메인 프로젝트
```

### 💻 Development (개발)

```bash
--preset all_tech           # 모든 기술 스택
--preset tech_projects --param "React Native"  # 기술별 프로젝트
--preset project_tech_stack --param "Echad"    # 프로젝트 기술 스택
--preset dev_topics         # 개발 토픽
```

### ✝️ Faith (신앙)

```bash
--preset faith_topics       # Faith 토픽
--preset faith_notes --param "토라"  # Faith 노트 검색
--preset faith_all          # Faith 전체 엔티티
```

### 👨‍👩‍👧 Personal (개인)

```bash
--preset recent_journal     # 최근 일기
--preset journal_by_date --param "2025-01"  # 기간별 일기
--preset personal_topics    # 개인 토픽
```

### 프로젝트

```bash
--preset all_projects       # 모든 프로젝트
--preset active_projects    # 활성 프로젝트
--preset project_details --param "Echad"  # 프로젝트 상세
--preset project_timeline   # 타임라인
--preset search_projects --param "키워드"  # 프로젝트 검색
```

### 미팅

```bash
--preset recent_meetings    # 최근 미팅
--preset meetings_by_date --param "2025-01"  # 기간별 미팅
```

### 관계

```bash
--preset linked_entities --param "에하드"  # 연결된 엔티티
--preset cross_domain       # 도메인 간 연결
```

---

## 커스텀 SPARQL

```bash
python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl \
  --query "SELECT ?name ?domain WHERE {
    ?p a :Project ; :name ?name ; :domainName ?domain
  } ORDER BY ?domain ?name"
```

---

## 출력 스키마

### 클래스

| 클래스 | 설명 |
|--------|------|
| `:Project` | 프로젝트 |
| `:Company` | 회사 |
| `:Organization` | 조직 |
| `:Meeting` | 미팅 |
| `:JournalEntry` | 일기/개발로그 |
| `:Note` | 일반 노트 |
| `:Topic` | 주제 |
| `:TechStack` | 기술 스택 |
| `:Domain` | 도메인 |

### 도메인 (8개)

| 도메인 | 설명 |
|--------|------|
| Career | 회사, 직책, 업무 |
| Personal | 일기, 가족, 여행 |
| Development | 기술, 프레임워크 |
| Entrepreneurship | 창업, 사이드 프로젝트 |
| Business | 투자, 재정, 전략 |
| Faith | 성경, 설교, 토라 |
| PKM | 볼트 설정, 시스템 |
| AI | 프롬프트, 바이브코딩 |

### 주요 관계

| 관계 | 의미 |
|------|------|
| `:linksTo` | [[위키링크]] 연결 |
| `:belongsTo` | 프로젝트 → 회사 |
| `:usesTech` | 프로젝트 → 기술 스택 |
| `:relatedTo` | 미팅 → 프로젝트 |
| `:partOf` | 노트 → 토픽 |
| `:hasTopic` | 미팅 → 주제 |
| `:relatedCompany` | 노트 → 회사 |

---

## 환경 변수

| 변수 | 기본값 | 설명 |
|------|--------|------|
| VAULT_PATH | ~/dev/obsidian/my-vault | 볼트 경로 |
| OUTPUT_FILE | ./knowledge.ttl | 출력 파일 |
