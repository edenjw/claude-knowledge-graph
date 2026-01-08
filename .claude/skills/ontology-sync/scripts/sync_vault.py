#!/usr/bin/env python3
"""
Vault Sync Script

Simple wrapper around vault_to_ttl.py for easy vault synchronization.

Usage:
    python sync_vault.py
    python sync_vault.py --vault ./my-vault --output ./knowledge.ttl

Environment Variables:
    VAULT_PATH - Default vault path (default: ./vault)
    OUTPUT_FILE - Default output file (default: ./knowledge.ttl)
    PERSONS_DIR - Persons directory name (default: persons)
    PROJECTS_DIR - Projects directory name (default: projects)
    ARCHIVES_DIR - Archives directory name (default: archives)
"""

import argparse
import os
import sys
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "ontology-engine" / "scripts"))

try:
    from vault_to_ttl import build_graph, ONT
    from rdflib import RDF
except ImportError as e:
    print(f"Error: Required module not found: {e}")
    print("Make sure ontology-engine/scripts/vault_to_ttl.py exists")
    sys.exit(1)


def main():
    # Defaults from environment
    default_vault = os.environ.get('VAULT_PATH', './vault')
    default_output = os.environ.get('OUTPUT_FILE', './knowledge.ttl')
    default_persons = os.environ.get('PERSONS_DIR', 'persons')
    default_projects = os.environ.get('PROJECTS_DIR', 'projects')
    default_archives = os.environ.get('ARCHIVES_DIR', 'archives')

    parser = argparse.ArgumentParser(
        description='Sync vault to TTL knowledge graph'
    )
    parser.add_argument('--vault', '-v', default=default_vault,
                        help=f'Vault directory (default: {default_vault})')
    parser.add_argument('--output', '-o', default=default_output,
                        help=f'Output TTL file (default: {default_output})')
    parser.add_argument('--persons-dir', default=default_persons,
                        help=f'Persons directory (default: {default_persons})')
    parser.add_argument('--projects-dir', default=default_projects,
                        help=f'Projects directory (default: {default_projects})')
    parser.add_argument('--archives-dir', default=default_archives,
                        help=f'Archives directory (default: {default_archives})')

    args = parser.parse_args()

    vault_path = Path(args.vault)
    if not vault_path.exists():
        print(f"Error: Vault not found: {vault_path}")
        sys.exit(1)

    print("=" * 50)
    print("Knowledge Graph Sync")
    print("=" * 50)
    print(f"\nVault: {vault_path}")
    print(f"Output: {args.output}")
    print(f"Persons: {args.persons_dir}/")
    print(f"Projects: {args.projects_dir}/")
    print(f"Archives: {args.archives_dir}/")
    print()

    # Build graph
    graph = build_graph(
        vault_path,
        args.persons_dir,
        args.projects_dir,
        args.archives_dir
    )

    # Save TTL
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(output_path), format='turtle')

    # Statistics
    print("\n" + "=" * 50)
    print("Sync Complete!")
    print("=" * 50)
    print(f"\nOutput: {output_path}")
    print(f"Total triples: {len(graph)}")
    print()

    for cls_name in ['Person', 'Project', 'Meeting', 'Organization', 'Topic']:
        cls_uri = ONT[cls_name]
        count = len(list(graph.subjects(RDF.type, cls_uri)))
        print(f"  {cls_name}: {count}")


if __name__ == '__main__':
    main()
