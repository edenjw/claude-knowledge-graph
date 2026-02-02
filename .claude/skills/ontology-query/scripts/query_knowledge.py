#!/usr/bin/env python3
"""
SPARQL Query Script (Customized for edenjw's vault)

Load TTL file and execute SPARQL queries across 8 domains:
Career, Personal, Development, Entrepreneurship, Business, Faith, PKM, AI

Usage:
    python query_knowledge.py <ttl_file> --preset <preset_name> [--param <value>]
    python query_knowledge.py <ttl_file> --query "<SPARQL>"
    python query_knowledge.py <ttl_file> --interactive

Example:
    python query_knowledge.py knowledge.ttl --preset company_history --param "바이브존"
    python query_knowledge.py knowledge.ttl --preset tech_projects --param "React Native"
    python query_knowledge.py knowledge.ttl --preset faith_topics
"""

import argparse
import sys
from pathlib import Path

try:
    from rdflib import Graph, Namespace
except ImportError:
    print("Error: rdflib required. Install with: pip install rdflib")
    sys.exit(1)


ONT = Namespace("http://obsidian.local/ontology#")
DATA = Namespace("http://obsidian.local/data#")


# ===========================================================================
# Preset Queries — organized by domain
# ===========================================================================
PRESET_QUERIES = {
    # =====================================================================
    # General / Overview
    # =====================================================================
    "stats": {
        "description": "전체 통계 (Overall statistics)",
        "category": "General",
        "query": """
            SELECT
                (COUNT(DISTINCT ?project) AS ?projects)
                (COUNT(DISTINCT ?meeting) AS ?meetings)
                (COUNT(DISTINCT ?journal) AS ?journal_entries)
                (COUNT(DISTINCT ?note) AS ?notes)
                (COUNT(DISTINCT ?company) AS ?companies)
                (COUNT(DISTINCT ?tech) AS ?tech_stacks)
                (COUNT(DISTINCT ?topic) AS ?topics)
            WHERE {
                { ?project a :Project }
                UNION { ?meeting a :Meeting }
                UNION { ?journal a :JournalEntry }
                UNION { ?note a :Note }
                UNION { ?company a :Company }
                UNION { ?tech a :TechStack }
                UNION { ?topic a :Topic }
            }
        """
    },
    "domain_stats": {
        "description": "도메인별 통계 (Stats per domain)",
        "category": "General",
        "query": """
            SELECT ?domain (COUNT(DISTINCT ?entity) AS ?count)
            WHERE {
                ?entity :domainName ?domain .
            }
            GROUP BY ?domain
            ORDER BY DESC(?count)
        """
    },
    "search_keyword": {
        "description": "키워드 검색 (param: keyword)",
        "category": "General",
        "query": """
            SELECT ?type ?name ?domain ?summary
            WHERE {
                ?entity :name ?name .
                OPTIONAL { ?entity :domainName ?domain }
                OPTIONAL { ?entity :summary ?summary }
                OPTIONAL { ?entity a ?typeUri }
                BIND(REPLACE(STR(?typeUri), "http://obsidian.local/ontology#", "") AS ?type)
                FILTER(
                    CONTAINS(LCASE(STR(?name)), LCASE("{param}")) ||
                    CONTAINS(LCASE(STR(?summary)), LCASE("{param}"))
                )
            }
            ORDER BY ?type ?name
            LIMIT 50
        """
    },

    # =====================================================================
    # 🏢 Career — 회사, 직책, 업무 히스토리
    # =====================================================================
    "all_companies": {
        "description": "모든 회사 목록 (All companies)",
        "category": "Career",
        "query": """
            SELECT ?name ?role ?period
            WHERE {
                ?company a :Company ;
                         :name ?name .
                OPTIONAL { ?company :role ?role }
                OPTIONAL { ?company :period ?period }
            }
            ORDER BY ?period
        """
    },
    "company_history": {
        "description": "회사별 업무 히스토리 (param: company name)",
        "category": "Career",
        "query": """
            SELECT ?project_name ?file_count ?status
            WHERE {
                ?company a :Company ;
                         :name ?cname .
                FILTER(CONTAINS(LCASE(STR(?cname)), LCASE("{param}")))
                ?project :belongsTo ?company ;
                         :name ?project_name .
                OPTIONAL { ?project :fileCount ?file_count }
                OPTIONAL { ?project :status ?status }
            }
            ORDER BY ?project_name
        """
    },
    "company_notes": {
        "description": "회사 관련 노트 (param: company name)",
        "category": "Career",
        "query": """
            SELECT ?name ?filePath
            WHERE {
                ?company a :Company .
                {
                    ?company :name ?cname .
                    FILTER(CONTAINS(LCASE(STR(?cname)), LCASE("{param}")))
                }
                UNION
                {
                    ?company :alias ?calias .
                    FILTER(CONTAINS(LCASE(STR(?calias)), LCASE("{param}")))
                }
                ?note :relatedCompany ?company ;
                      :name ?name ;
                      :filePath ?filePath .
            }
            ORDER BY ?name
            LIMIT 50
        """
    },
    "career_domain": {
        "description": "Career 도메인 전체 프로젝트",
        "category": "Career",
        "query": """
            SELECT ?name ?company_name ?file_count
            WHERE {
                ?project a :Project ;
                         :domainName "Career" ;
                         :name ?name .
                OPTIONAL {
                    ?project :belongsTo ?company .
                    ?company :name ?company_name
                }
                OPTIONAL { ?project :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # 🚀 Entrepreneurship — 스타트업, 사이드 프로젝트
    # =====================================================================
    "entrepreneurship_projects": {
        "description": "창업/사이드 프로젝트 목록",
        "category": "Entrepreneurship",
        "query": """
            SELECT ?name ?summary ?file_count ?status
            WHERE {
                ?project a :Project ;
                         :domainName "Entrepreneurship" ;
                         :name ?name .
                OPTIONAL { ?project :summary ?summary }
                OPTIONAL { ?project :fileCount ?file_count }
                OPTIONAL { ?project :status ?status }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # 💻 Development — 기술 스택, 프레임워크
    # =====================================================================
    "all_tech": {
        "description": "모든 기술 스택 (All tech stacks)",
        "category": "Development",
        "query": """
            SELECT ?name ?category
            WHERE {
                ?tech a :TechStack ;
                      :name ?name ;
                      :category ?category .
            }
            ORDER BY ?category ?name
        """
    },
    "tech_projects": {
        "description": "기술 스택별 프로젝트 (param: tech name)",
        "category": "Development",
        "query": """
            SELECT ?project_name ?domain ?file_count
            WHERE {
                ?tech a :TechStack ;
                      :name ?tname .
                FILTER(CONTAINS(LCASE(STR(?tname)), LCASE("{param}")))
                ?project :usesTech ?tech ;
                         :name ?project_name .
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL { ?project :fileCount ?file_count }
            }
            ORDER BY ?project_name
        """
    },
    "project_tech_stack": {
        "description": "프로젝트의 기술 스택 (param: project name)",
        "category": "Development",
        "query": """
            SELECT ?tech_name ?category
            WHERE {
                ?project a :Project ;
                         :name ?pname .
                FILTER(CONTAINS(LCASE(STR(?pname)), LCASE("{param}")))
                ?project :usesTech ?tech .
                ?tech :name ?tech_name ;
                      :category ?category .
            }
            ORDER BY ?category ?tech_name
        """
    },
    "dev_topics": {
        "description": "Development 도메인 토픽 목록",
        "category": "Development",
        "query": """
            SELECT ?name ?file_count
            WHERE {
                ?topic a :Topic ;
                       :domainName "Development" ;
                       :name ?name .
                OPTIONAL { ?topic :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # ✝️ Faith — 성경, 설교, 토라포션
    # =====================================================================
    "faith_topics": {
        "description": "Faith 도메인 전체 토픽",
        "category": "Faith",
        "query": """
            SELECT ?name ?file_count
            WHERE {
                ?topic a :Topic ;
                       :domainName "Faith" ;
                       :name ?name .
                OPTIONAL { ?topic :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },
    "faith_notes": {
        "description": "Faith 관련 노트 검색 (param: keyword)",
        "category": "Faith",
        "query": """
            SELECT ?name ?filePath
            WHERE {
                ?note a :Note ;
                      :domainName "Faith" ;
                      :name ?name ;
                      :filePath ?filePath .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
            }
            ORDER BY ?name
            LIMIT 30
        """
    },
    "faith_all": {
        "description": "Faith 도메인 모든 엔티티 (토픽 + 노트 + 프로젝트)",
        "category": "Faith",
        "query": """
            SELECT ?type ?name ?file_count
            WHERE {
                {
                    ?entity a :Topic ;
                            :domainName "Faith" ;
                            :name ?name .
                    OPTIONAL { ?entity :fileCount ?file_count }
                    BIND("Topic" AS ?type)
                }
                UNION
                {
                    ?entity a :Project ;
                            :domainName "Faith" ;
                            :name ?name .
                    OPTIONAL { ?entity :fileCount ?file_count }
                    BIND("Project" AS ?type)
                }
            }
            ORDER BY ?type DESC(?file_count)
        """
    },

    # =====================================================================
    # 💼 Business — 투자, 재정, 사업 전략
    # =====================================================================
    "business_topics": {
        "description": "Business 도메인 토픽",
        "category": "Business",
        "query": """
            SELECT ?name ?file_count
            WHERE {
                ?topic a :Topic ;
                       :domainName "Business" ;
                       :name ?name .
                OPTIONAL { ?topic :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # 👨‍👩‍👧 Personal — 일기, 가족, 여행
    # =====================================================================
    "recent_journal": {
        "description": "최근 일기 (Last journal entries)",
        "category": "Personal",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?entry a :JournalEntry ;
                       :name ?name ;
                       :entryType "diary" .
                OPTIONAL { ?entry :date ?date }
                OPTIONAL { ?entry :summary ?summary }
            }
            ORDER BY DESC(?date)
            LIMIT 20
        """
    },
    "journal_by_date": {
        "description": "특정 기간 일기 (param: YYYY-MM)",
        "category": "Personal",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?entry a :JournalEntry ;
                       :name ?name .
                OPTIONAL { ?entry :date ?date }
                OPTIONAL { ?entry :summary ?summary }
                FILTER(STRSTARTS(STR(?date), "{param}"))
            }
            ORDER BY ?date
        """
    },
    "personal_topics": {
        "description": "Personal 도메인 토픽",
        "category": "Personal",
        "query": """
            SELECT ?name ?file_count
            WHERE {
                ?topic a :Topic ;
                       :domainName "Personal" ;
                       :name ?name .
                OPTIONAL { ?topic :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # ⚙️ PKM — 볼트 설정, 시스템
    # =====================================================================
    "pkm_notes": {
        "description": "PKM 관련 노트",
        "category": "PKM",
        "query": """
            SELECT ?name ?filePath
            WHERE {
                ?note :domainName "PKM" ;
                      :name ?name .
                OPTIONAL { ?note :filePath ?filePath }
            }
            ORDER BY ?name
        """
    },

    # =====================================================================
    # 🤖 AI/ML — 프롬프트, 바이브코딩
    # =====================================================================
    "ai_topics": {
        "description": "AI/ML 도메인 토픽",
        "category": "AI",
        "query": """
            SELECT ?name ?file_count
            WHERE {
                ?topic a :Topic ;
                       :domainName "AI" ;
                       :name ?name .
                OPTIONAL { ?topic :fileCount ?file_count }
            }
            ORDER BY DESC(?file_count)
        """
    },

    # =====================================================================
    # Projects — 프로젝트 공통 쿼리
    # =====================================================================
    "all_projects": {
        "description": "모든 프로젝트 (All projects)",
        "category": "Projects",
        "query": """
            SELECT ?name ?domain ?company_name ?file_count ?status
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL {
                    ?project :belongsTo ?company .
                    ?company :name ?company_name
                }
                OPTIONAL { ?project :fileCount ?file_count }
                OPTIONAL { ?project :status ?status }
            }
            ORDER BY ?domain DESC(?file_count)
        """
    },
    "active_projects": {
        "description": "활성 프로젝트 (Active projects)",
        "category": "Projects",
        "query": """
            SELECT ?name ?domain ?company_name ?file_count
            WHERE {
                ?project a :Project ;
                         :name ?name ;
                         :status "active" .
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL {
                    ?project :belongsTo ?company .
                    ?company :name ?company_name
                }
                OPTIONAL { ?project :fileCount ?file_count }
            }
            ORDER BY ?domain DESC(?file_count)
        """
    },
    "project_details": {
        "description": "프로젝트 상세 (param: project name)",
        "category": "Projects",
        "query": """
            SELECT ?name ?domain ?company_name ?summary ?file_count ?tag ?tech_name
            WHERE {
                ?project a :Project ;
                         :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL {
                    ?project :belongsTo ?company .
                    ?company :name ?company_name
                }
                OPTIONAL { ?project :summary ?summary }
                OPTIONAL { ?project :fileCount ?file_count }
                OPTIONAL { ?project :tag ?tag }
                OPTIONAL {
                    ?project :usesTech ?tech .
                    ?tech :name ?tech_name
                }
            }
        """
    },
    "project_timeline": {
        "description": "프로젝트 타임라인 (시간순 정렬)",
        "category": "Projects",
        "query": """
            SELECT ?name ?domain ?date ?company_name
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL { ?project :date ?date }
                OPTIONAL {
                    ?project :belongsTo ?company .
                    ?company :name ?company_name
                }
            }
            ORDER BY DESC(?date) ?name
        """
    },
    "search_projects": {
        "description": "프로젝트 키워드 검색 (param: keyword)",
        "category": "Projects",
        "query": """
            SELECT ?name ?domain ?summary
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :domainName ?domain }
                OPTIONAL { ?project :summary ?summary }
                FILTER(
                    CONTAINS(LCASE(STR(?name)), LCASE("{param}")) ||
                    CONTAINS(LCASE(STR(?summary)), LCASE("{param}"))
                )
            }
            ORDER BY ?name
        """
    },

    # =====================================================================
    # Meetings — 미팅 쿼리
    # =====================================================================
    "recent_meetings": {
        "description": "최근 미팅 (Last 20 meetings)",
        "category": "Meetings",
        "query": """
            SELECT ?date ?summary ?related_name
            WHERE {
                ?meeting a :Meeting ;
                         :date ?date .
                OPTIONAL { ?meeting :summary ?summary }
                OPTIONAL {
                    ?meeting :relatedTo ?related .
                    ?related :name ?related_name
                }
            }
            ORDER BY DESC(?date)
            LIMIT 20
        """
    },
    "meetings_by_date": {
        "description": "특정 기간 미팅 (param: YYYY-MM)",
        "category": "Meetings",
        "query": """
            SELECT ?date ?summary ?related_name ?domain
            WHERE {
                ?meeting a :Meeting ;
                         :date ?date .
                FILTER(STRSTARTS(STR(?date), "{param}"))
                OPTIONAL { ?meeting :summary ?summary }
                OPTIONAL { ?meeting :domainName ?domain }
                OPTIONAL {
                    ?meeting :relatedTo ?related .
                    ?related :name ?related_name
                }
            }
            ORDER BY ?date
        """
    },

    # =====================================================================
    # Relationships — 관계 쿼리
    # =====================================================================
    "linked_entities": {
        "description": "특정 엔티티와 연결된 엔티티 (param: entity name)",
        "category": "Relationships",
        "query": """
            SELECT ?source_name ?target_name
            WHERE {
                {
                    ?source :name ?source_name ;
                            :linksTo ?target .
                    ?target :name ?target_name .
                    FILTER(CONTAINS(LCASE(STR(?source_name)), LCASE("{param}")))
                }
                UNION
                {
                    ?source :linksTo ?target .
                    ?source :name ?source_name .
                    ?target :name ?target_name .
                    FILTER(CONTAINS(LCASE(STR(?target_name)), LCASE("{param}")))
                }
            }
            ORDER BY ?source_name ?target_name
            LIMIT 50
        """
    },
    "cross_domain": {
        "description": "도메인 간 연결 (Cross-domain links)",
        "category": "Relationships",
        "query": """
            SELECT ?source_name ?source_domain ?target_name ?target_domain
            WHERE {
                ?source :linksTo ?target ;
                        :name ?source_name ;
                        :domainName ?source_domain .
                ?target :name ?target_name ;
                        :domainName ?target_domain .
                FILTER(?source_domain != ?target_domain)
            }
            ORDER BY ?source_domain ?target_domain
            LIMIT 50
        """
    },
}


# ===========================================================================
# Functions
# ===========================================================================

def load_graph(ttl_path: Path) -> Graph:
    """Load TTL file"""
    g = Graph()
    g.bind('', ONT)
    g.bind('data', DATA)
    g.parse(str(ttl_path), format='turtle')
    return g


def execute_query(graph: Graph, query: str):
    """Execute SPARQL query"""
    full_query = f"""
        PREFIX : <http://obsidian.local/ontology#>
        PREFIX data: <http://obsidian.local/data#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        {query}
    """
    return graph.query(full_query)


def format_results(results, variables: list = None) -> str:
    """Format query results as table"""
    rows = list(results)
    if not rows:
        return "결과 없음 (No results)"

    if variables is None:
        variables = getattr(results, 'vars', [])

    output = []

    # Header
    header = " | ".join(str(v) for v in variables)
    output.append(header)
    output.append("-" * max(len(header), 40))

    # Data rows
    for row in rows:
        values = []
        for val in row:
            if val is None:
                values.append("-")
            else:
                val_str = str(val)
                if len(val_str) > 80:
                    val_str = val_str[:77] + "..."
                values.append(val_str)
        output.append(" | ".join(values))

    return "\n".join(output)


def list_presets():
    """List all preset queries grouped by category"""
    categories = {}
    for name, preset in PRESET_QUERIES.items():
        cat = preset.get('category', 'Other')
        if cat not in categories:
            categories[cat] = []
        categories[cat].append((name, preset['description']))

    output = ["사용 가능한 프리셋 쿼리 (Available Preset Queries)", "=" * 50]

    for cat, presets in sorted(categories.items()):
        output.append(f"\n[{cat}]")
        for name, desc in presets:
            output.append(f"  {name:30s} — {desc}")

    return "\n".join(output)


def interactive_mode(graph: Graph):
    """Interactive query mode"""
    print("\n" + "=" * 50)
    print("지식 그래프 쿼리 모드 (Knowledge Graph Query)")
    print("=" * 50)
    print()
    print(list_presets())
    print()
    print("사용법:")
    print("  <preset_name> [param]     — 프리셋 쿼리 실행")
    print("  query <SPARQL>            — 커스텀 SPARQL 실행")
    print("  list                      — 프리셋 목록")
    print("  exit / quit               — 종료")
    print()

    while True:
        try:
            user_input = input("query> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n종료합니다.")
            break

        if not user_input:
            continue

        if user_input.lower() in ('exit', 'quit'):
            print("종료합니다.")
            break

        if user_input.lower() == 'list':
            print(list_presets())
            continue

        # Custom SPARQL
        if user_input.lower().startswith('query '):
            query = user_input[6:]
            try:
                results = execute_query(graph, query)
                if results:
                    print(format_results(results, results.vars))
                else:
                    print("결과 없음")
            except Exception as e:
                print(f"쿼리 오류: {e}")
            print()
            continue

        # Preset query
        parts = user_input.split(maxsplit=1)
        preset_name = parts[0]
        param = parts[1] if len(parts) > 1 else ""

        if preset_name not in PRESET_QUERIES:
            print(f"알 수 없는 프리셋: {preset_name}")
            print("'list'를 입력하면 사용 가능한 프리셋을 볼 수 있습니다.")
            print()
            continue

        preset = PRESET_QUERIES[preset_name]
        query = preset['query'].replace("{param}", param)

        try:
            results = execute_query(graph, query)
            print(f"\n[{preset['description']}]")
            if results:
                print(format_results(results, results.vars))
            else:
                print("결과 없음")
        except Exception as e:
            print(f"쿼리 오류: {e}")

        print()


def main():
    parser = argparse.ArgumentParser(
        description='SPARQL queries on Obsidian knowledge graph'
    )
    parser.add_argument('ttl_file', nargs='?', help='TTL file path')
    parser.add_argument('--query', '-q', help='SPARQL query')
    parser.add_argument('--preset', '-p', choices=list(PRESET_QUERIES.keys()),
                        help='Preset query name')
    parser.add_argument('--param', default='', help='Preset query parameter')
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='Interactive mode')
    parser.add_argument('--list-presets', action='store_true',
                        help='List available presets')

    args = parser.parse_args()

    # List presets
    if args.list_presets:
        print(list_presets())
        sys.exit(0)

    if not args.ttl_file:
        print("Error: TTL file required")
        parser.print_help()
        sys.exit(1)

    ttl_path = Path(args.ttl_file)
    if not ttl_path.exists():
        print(f"Error: TTL file not found: {ttl_path}")
        sys.exit(1)

    print(f"Loading TTL: {ttl_path}")
    graph = load_graph(ttl_path)
    print(f"Triples: {len(graph)}")

    # Interactive mode
    if args.interactive:
        interactive_mode(graph)
        return

    # Execute query
    if args.query:
        query = args.query
    elif args.preset:
        preset = PRESET_QUERIES[args.preset]
        query = preset['query'].replace("{param}", args.param)
        print(f"\n[{preset['description']}]")
    else:
        print("Error: --query, --preset, or --interactive required")
        sys.exit(1)

    try:
        results = execute_query(graph, query)
        rows = list(results)
        print(f"\nResults ({len(rows)}):")
        print(format_results(rows, results.vars))
    except Exception as e:
        print(f"Query error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
