# Claude Knowledge Graph

옵시디언 볼트를 RDF/TTL 지식 그래프로 변환하고 SPARQL로 질의하는 시스템.
Claude Code 에이전트를 활용하여 8개 도메인에 걸친 시맨틱 검색을 자동화합니다.

> **Fork**: [kubony/claude-knowledge-graph](https://github.com/kubony/claude-knowledge-graph)에서 포크하여 개인 볼트 구조에 맞게 커스터마이징.

## 주요 기능

- **마크다운 → TTL 변환**: Projects, Topics, Journal에서 엔티티와 관계를 RDF 트리플로 추출
- **8개 도메인 자동 분류**: Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI
- **30+ SPARQL 프리셋 쿼리**: 도메인별 + 크로스 도메인 쿼리 지원
- **회사/기술 스택 자동 감지**: 10개 회사 + 40+ 기술 스택 자동 매핑
- **관계 추출**: `[[위키링크]]`에서 엔티티 간 관계 자동 생성
- **한국어 콘텐츠 지원**: UTF-8, NFD→NFC 정규화, 긴 파일명 처리
- **로컬 전용**: 클라우드 의존성 없이 완전 로컬 실행

## 볼트 구조

```
my-vault/
├── Projects/          # 회사/개인 프로젝트 (바이브존, Echad, Berrypin 등)
├── Topics/            # 주제별 참조 자료 (Faith, Frameworks, Business 등)
│   └── References-Clippings/
│       └── Notion/    # Notion 임포트 (3,200+ 파일)
├── Journal/
│   ├── DayOne/        # 일기 (336개)
│   ├── Meetings/      # 미팅 노트 (16개)
│   └── Cursor History/# 개발 로그 (6개)
├── _Archive_/         # 과거 연구/자료
├── _Settings_/        # 시스템 설정, 프롬프트, 템플릿
├── _Inbox_/           # 처리 대기 문서
├── AI/                # AI 생성 콘텐츠
└── scripts/           # 자동화 스크립트
```

## 빠른 시작

### 1. 설치

```bash
git clone https://github.com/edenjw/claude-knowledge-graph.git
cd claude-knowledge-graph
chmod +x setup.sh
./setup.sh
```

### 2. 볼트 경로 설정

`.env` 파일을 편집:
```bash
VAULT_PATH=~/dev/obsidian/my-vault
```

### 3. 지식 그래프 생성

```bash
source .venv/bin/activate

# 빠른 빌드 (Confluence 제외)
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault \
  --skip-confluence

# 전체 빌드
python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault
```

### 4. 쿼리 실행

```bash
# 전체 통계
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset stats

# 대화형 모드
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --interactive
```

### 5. Claude Code 사용

```
"지식 그래프 빌드해줘"
"바이브존 업무 히스토리 보여줘"
"React Native 프로젝트 알려줘"
"성경 관련 토픽"
"최근 일기 보여줘"
"전체 통계"
```

## 도메인

| 도메인 | 설명 | 주요 소스 |
|--------|------|----------|
| 🏢 Career | 회사, 직책, 업무 | Projects/바이브존, Notion/회사 |
| 🚀 Entrepreneurship | 창업, 사이드 프로젝트 | Projects/Echad, warmgrass |
| 💻 Development | 기술 스택, 프레임워크 | Topics/Frameworks, Archive/Research |
| ✝️ Faith | 성경, 설교, 토라포션 | Topics/Faith, Notion/설교 |
| 💼 Business | 투자, 재정, 전략 | Topics/Business, Notion/주식 |
| 👨‍👩‍👧 Personal | 일기, 가족, 여행 | Journal/DayOne, Notion/재정 |
| ⚙️ PKM | 볼트 설정, 시스템 | _Settings_, scripts |
| 🤖 AI/ML | 프롬프트, 바이브코딩 | Topics/Videos, AI/ |

## 파일 구조

```
claude-knowledge-graph/
├── .claude/
│   ├── agents/
│   │   └── knowledge-graph-manager.md   # 메인 에이전트
│   └── skills/
│       ├── ontology-engine/             # 변환 스킬
│       │   ├── SKILL.md
│       │   └── scripts/
│       │       └── vault_to_ttl.py      # 핵심 변환기
│       ├── ontology-query/              # 질의 스킬
│       │   ├── SKILL.md
│       │   └── scripts/
│       │       └── query_knowledge.py   # SPARQL 쿼리
│       └── ontology-sync/               # 동기화 스킬
│           ├── SKILL.md
│           └── scripts/
│               └── sync_vault.py        # 간편 동기화
├── examples/                            # 예시 파일
├── .env.example
├── requirements.txt
├── setup.sh
└── README.md
```

## 추출 규칙

### 프로젝트 (Projects/)

| 추출 항목 | 소스 |
|----------|------|
| Name | 폴더명 |
| Domain | 자동 분류 (폴더 경로 기반) |
| Company | 자동 감지 (알려진 회사 매칭) |
| Tech Stack | 콘텐츠에서 기술 키워드 매칭 |
| Meetings | `## YYYY.MM.DD` 헤딩 섹션 |
| Summary | YAML frontmatter `summary` |
| Tags | YAML frontmatter `tags` |

### 토픽 (Topics/)

각 하위 폴더 = 하나의 Topic 엔티티. 내부 파일 = Note 엔티티.

### 일기 (Journal/DayOne/)

각 파일 = JournalEntry (diary). 날짜 자동 추출.

### 미팅 (Journal/Meetings/)

각 파일 = Meeting 엔티티.

### 관계 추출

| 패턴 | 관계 |
|------|------|
| `[[위키링크]]` | `:linksTo` |
| 폴더 구조 | `:partOf` (Topic) |
| 경로 매칭 | `:belongsTo` (Company) |
| 콘텐츠 매칭 | `:usesTech` (TechStack) |

## 프리셋 쿼리

### 🏢 Career
| Preset | 설명 | 파라미터 |
|--------|------|----------|
| `all_companies` | 모든 회사 | - |
| `company_history` | 회사별 히스토리 | 회사명 |
| `company_notes` | 회사 관련 노트 | 회사명 |
| `career_domain` | Career 프로젝트 | - |

### 💻 Development
| Preset | 설명 | 파라미터 |
|--------|------|----------|
| `all_tech` | 모든 기술 스택 | - |
| `tech_projects` | 기술별 프로젝트 | 기술명 |
| `project_tech_stack` | 프로젝트 기술 스택 | 프로젝트명 |
| `dev_topics` | 개발 토픽 | - |

### ✝️ Faith
| Preset | 설명 | 파라미터 |
|--------|------|----------|
| `faith_topics` | Faith 토픽 | - |
| `faith_notes` | Faith 노트 검색 | 키워드 |
| `faith_all` | Faith 전체 | - |

### 프로젝트
| Preset | 설명 | 파라미터 |
|--------|------|----------|
| `all_projects` | 모든 프로젝트 | - |
| `active_projects` | 활성 프로젝트 | - |
| `project_details` | 프로젝트 상세 | 프로젝트명 |
| `project_timeline` | 타임라인 | - |
| `search_projects` | 검색 | 키워드 |

### 기타
| Preset | 설명 | 파라미터 |
|--------|------|----------|
| `stats` | 전체 통계 | - |
| `domain_stats` | 도메인별 통계 | - |
| `recent_journal` | 최근 일기 | - |
| `recent_meetings` | 최근 미팅 | - |
| `linked_entities` | 연결 엔티티 | 이름 |
| `cross_domain` | 도메인 간 연결 | - |
| `search_keyword` | 전체 검색 | 키워드 |

## 사용 예시

```bash
source .venv/bin/activate

# 전체 통계
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --preset stats

# 바이브존 히스토리
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset company_history --param "바이브존"

# React Native 프로젝트
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset tech_projects --param "React Native"

# Faith 토픽
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --preset faith_topics

# 최근 일기
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --preset recent_journal

# 에하드 프로젝트 상세
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl \
  --preset project_details --param "Echad"

# 도메인 간 연결
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --preset cross_domain

# 대화형 모드
python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --interactive
```

## 환경 변수

`.env` 파일:

```bash
VAULT_PATH=~/dev/obsidian/my-vault
OUTPUT_FILE=./knowledge.ttl
```

## 요구사항

- Python 3.10+
- Claude Code CLI (optional, for agent interface)

## 라이선스

MIT License

## 원본 프로젝트

- [kubony/claude-knowledge-graph](https://github.com/kubony/claude-knowledge-graph) — 원본 레포
