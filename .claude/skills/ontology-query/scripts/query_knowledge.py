#!/usr/bin/env python3
"""
SPARQL Query Script

Load TTL file and execute SPARQL queries.

Usage:
    python query_knowledge.py <ttl_file> --query <sparql_query>
    python query_knowledge.py <ttl_file> --preset <preset_name> [--param <value>]
    python query_knowledge.py <ttl_file> --interactive

Example:
    python query_knowledge.py knowledge.ttl --preset person_meetings --param "John"
    python query_knowledge.py knowledge.ttl --query "SELECT ?name WHERE { ?p a :Person ; :name ?name }"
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


# Preset queries
PRESET_QUERIES = {
    "all_persons": {
        "description": "All persons",
        "query": """
            SELECT ?name ?affiliation ?summary
            WHERE {
                ?person a :Person ;
                        :name ?name .
                OPTIONAL { ?person :affiliatedWith ?org . ?org :name ?affiliation }
                OPTIONAL { ?person :summary ?summary }
            }
            ORDER BY ?name
        """
    },
    "person_meetings": {
        "description": "Meetings with specific person (param: name)",
        "query": """
            SELECT ?date ?summary
            WHERE {
                ?person a :Person ;
                        :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                ?meeting a :Meeting ;
                         :participant ?person ;
                         :date ?date .
                OPTIONAL { ?meeting :summary ?summary }
            }
            ORDER BY DESC(?date)
        """
    },
    "person_topics": {
        "description": "Topics discussed with person (param: name)",
        "query": """
            SELECT DISTINCT ?topic_name ?date
            WHERE {
                ?person a :Person ;
                        :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                ?meeting :participant ?person ;
                         :date ?date ;
                         :hasTopic ?topic .
                ?topic :name ?topic_name .
            }
            ORDER BY DESC(?date)
        """
    },
    "meetings_by_date": {
        "description": "Meetings in time period (param: YYYY-MM)",
        "query": """
            SELECT ?person_name ?date ?summary
            WHERE {
                ?meeting a :Meeting ;
                         :participant ?person ;
                         :date ?date .
                ?person :name ?person_name .
                FILTER(STRSTARTS(STR(?date), "{param}"))
                OPTIONAL { ?meeting :summary ?summary }
            }
            ORDER BY DESC(?date)
        """
    },
    "org_members": {
        "description": "Members of organization (param: org name)",
        "query": """
            SELECT ?name ?summary
            WHERE {
                ?org a :Organization ;
                     :name ?org_name .
                FILTER(CONTAINS(LCASE(STR(?org_name)), LCASE("{param}")))
                ?person :affiliatedWith ?org ;
                        :name ?name .
                OPTIONAL { ?person :summary ?summary }
            }
            ORDER BY ?name
        """
    },
    "person_network": {
        "description": "People that person knows (param: name)",
        "query": """
            SELECT ?related_name
            WHERE {
                ?person a :Person ;
                        :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                ?person :knows ?related .
                ?related :name ?related_name .
            }
        """
    },
    "recent_meetings": {
        "description": "Last 10 meetings",
        "query": """
            SELECT ?person_name ?date ?summary
            WHERE {
                ?meeting a :Meeting ;
                         :participant ?person ;
                         :date ?date .
                ?person :name ?person_name .
                OPTIONAL { ?meeting :summary ?summary }
            }
            ORDER BY DESC(?date)
            LIMIT 10
        """
    },
    "stats": {
        "description": "Overall statistics",
        "query": """
            SELECT
                (COUNT(DISTINCT ?person) AS ?persons)
                (COUNT(DISTINCT ?project) AS ?projects)
                (COUNT(DISTINCT ?meeting) AS ?meetings)
                (COUNT(DISTINCT ?org) AS ?organizations)
                (COUNT(DISTINCT ?topic) AS ?topics)
            WHERE {
                { ?person a :Person }
                UNION { ?project a :Project }
                UNION { ?meeting a :Meeting }
                UNION { ?org a :Organization }
                UNION { ?topic a :Topic }
            }
        """
    },
    "search_keyword": {
        "description": "Search meetings by keyword (param: keyword)",
        "query": """
            SELECT ?person_name ?date ?summary
            WHERE {
                ?meeting a :Meeting ;
                         :participant ?person ;
                         :date ?date ;
                         :summary ?summary .
                ?person :name ?person_name .
                FILTER(CONTAINS(LCASE(STR(?summary)), LCASE("{param}")))
            }
            ORDER BY DESC(?date)
        """
    },
    # Project queries
    "all_projects": {
        "description": "All projects",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :date ?date }
                OPTIONAL { ?project :summary ?summary }
            }
            ORDER BY DESC(?date)
        """
    },
    "active_projects": {
        "description": "Active (non-archived) projects",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :date ?date }
                OPTIONAL { ?project :summary ?summary }
                FILTER NOT EXISTS { ?project :tag "archived" }
            }
            ORDER BY DESC(?date)
        """
    },
    "archived_projects": {
        "description": "Archived projects",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?project a :Project ;
                         :name ?name ;
                         :tag "archived" .
                OPTIONAL { ?project :date ?date }
                OPTIONAL { ?project :summary ?summary }
            }
            ORDER BY DESC(?date)
        """
    },
    "project_details": {
        "description": "Project details (param: project name)",
        "query": """
            SELECT ?name ?date ?summary ?tag
            WHERE {
                ?project a :Project ;
                         :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                OPTIONAL { ?project :date ?date }
                OPTIONAL { ?project :summary ?summary }
                OPTIONAL { ?project :tag ?tag }
            }
        """
    },
    "project_meetings": {
        "description": "Project meetings (param: project name)",
        "query": """
            SELECT ?date ?summary
            WHERE {
                ?project a :Project ;
                         :name ?pname .
                FILTER(CONTAINS(LCASE(STR(?pname)), LCASE("{param}")))
                ?meeting :relatedTo ?project ;
                         :date ?date .
                OPTIONAL { ?meeting :summary ?summary }
            }
            ORDER BY DESC(?date)
        """
    },
    "project_participants": {
        "description": "Project participants (param: project name)",
        "query": """
            SELECT DISTINCT ?person_name
            WHERE {
                ?project a :Project ;
                         :name ?pname .
                FILTER(CONTAINS(LCASE(STR(?pname)), LCASE("{param}")))
                ?person :involvedIn ?project ;
                        :name ?person_name .
            }
            ORDER BY ?person_name
        """
    },
    "person_projects": {
        "description": "Projects person is involved in (param: name)",
        "query": """
            SELECT ?project_name ?date
            WHERE {
                ?person a :Person ;
                        :name ?name .
                FILTER(CONTAINS(LCASE(STR(?name)), LCASE("{param}")))
                ?person :involvedIn ?project .
                ?project :name ?project_name .
                OPTIONAL { ?project :date ?date }
            }
            ORDER BY DESC(?date)
        """
    },
    "search_projects": {
        "description": "Search projects by keyword (param: keyword)",
        "query": """
            SELECT ?name ?date ?summary
            WHERE {
                ?project a :Project ;
                         :name ?name .
                OPTIONAL { ?project :date ?date }
                OPTIONAL { ?project :summary ?summary }
                FILTER(
                    CONTAINS(LCASE(STR(?name)), LCASE("{param}")) ||
                    CONTAINS(LCASE(STR(?summary)), LCASE("{param}"))
                )
            }
            ORDER BY DESC(?date)
        """
    }
}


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
    """Format query results"""
    rows = list(results)
    if not rows:
        return "No results"

    if variables is None:
        variables = getattr(results, 'vars', [])

    output = []

    # Header
    header = " | ".join(str(v) for v in variables)
    output.append(header)
    output.append("-" * len(header))

    # Data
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


def interactive_mode(graph: Graph):
    """Interactive query mode"""
    print("\n=== Knowledge Graph Query Mode ===")
    print("Available presets:")
    for name, preset in PRESET_QUERIES.items():
        print(f"  - {name}: {preset['description']}")
    print("\nExit: exit or quit")
    print("Custom query: query <SPARQL>")
    print("Preset: <preset_name> [param]\n")

    while True:
        try:
            user_input = input("query> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not user_input:
            continue

        if user_input.lower() in ('exit', 'quit'):
            print("Exiting.")
            break

        # Custom query
        if user_input.lower().startswith('query '):
            query = user_input[6:]
            try:
                results = execute_query(graph, query)
                if results:
                    print(format_results(results, results.vars))
                else:
                    print("No results")
            except Exception as e:
                print(f"Query error: {e}")
            continue

        # Preset query
        parts = user_input.split(maxsplit=1)
        preset_name = parts[0]
        param = parts[1] if len(parts) > 1 else ""

        if preset_name not in PRESET_QUERIES:
            print(f"Unknown preset: {preset_name}")
            continue

        preset = PRESET_QUERIES[preset_name]
        query = preset['query'].replace("{param}", param)

        try:
            results = execute_query(graph, query)
            if results:
                print(format_results(results, results.vars))
            else:
                print("No results")
        except Exception as e:
            print(f"Query error: {e}")

        print()


def main():
    parser = argparse.ArgumentParser(
        description='SPARQL queries on knowledge graph'
    )
    parser.add_argument('ttl_file', nargs='?', help='TTL file path')
    parser.add_argument('--query', '-q', help='SPARQL query')
    parser.add_argument('--preset', '-p', choices=list(PRESET_QUERIES.keys()),
                        help='Preset query')
    parser.add_argument('--param', default='', help='Preset query parameter')
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='Interactive mode')
    parser.add_argument('--list-presets', action='store_true',
                        help='List available presets')

    args = parser.parse_args()

    # List presets
    if args.list_presets:
        print("Available preset queries:")
        for name, preset in PRESET_QUERIES.items():
            print(f"\n  {name}")
            print(f"    Description: {preset['description']}")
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
        print(f"\nPreset: {args.preset} - {preset['description']}")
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
