#!/usr/bin/env python3
"""
Vault Sync Script (Customized for edenjw's vault)

Wrapper around vault_to_ttl.py for easy vault synchronization.

Usage:
    python sync_vault.py
    python sync_vault.py --vault ~/dev/obsidian/my-vault
    python sync_vault.py --skip-confluence

Environment Variables:
    VAULT_PATH - Default vault path (default: ~/dev/obsidian/my-vault)
    OUTPUT_FILE - Default output file (default: ./knowledge.ttl)
"""

import argparse
import os
import sys
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "ontology-engine" / "scripts"))

try:
    from vault_to_ttl import VaultGraphBuilder, ONT
    from rdflib import RDF
except ImportError as e:
    print(f"Error: Required module not found: {e}")
    print("Make sure ontology-engine/scripts/vault_to_ttl.py exists")
    sys.exit(1)


def main():
    # Defaults from environment (customized for edenjw)
    default_vault = os.environ.get('VAULT_PATH',
                                    os.path.expanduser('~/dev/obsidian/my-vault'))
    default_output = os.environ.get('OUTPUT_FILE', './knowledge.ttl')

    parser = argparse.ArgumentParser(
        description='Sync Obsidian vault to TTL knowledge graph'
    )
    parser.add_argument('--vault', '-v', default=default_vault,
                        help=f'Vault directory (default: {default_vault})')
    parser.add_argument('--output', '-o', default=default_output,
                        help=f'Output TTL file (default: {default_output})')
    parser.add_argument('--max-files-per-project', type=int, default=50,
                        help='Max files per project (default: 50)')
    parser.add_argument('--max-files-per-topic', type=int, default=30,
                        help='Max files per topic folder (default: 30)')
    parser.add_argument('--skip-confluence', action='store_true',
                        help='Skip Confluence Export files (faster)')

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
    if args.skip_confluence:
        print("(Skipping Confluence Export)")
    print()

    # Build graph
    options = {
        'max_files_per_project': args.max_files_per_project,
        'max_files_per_topic': args.max_files_per_topic,
        'skip_confluence': args.skip_confluence,
    }

    builder = VaultGraphBuilder(vault_path, options)
    graph = builder.build()

    # Save TTL
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(output_path), format='turtle')

    # Statistics
    builder.print_stats()
    print(f"\nOutput: {output_path}")


if __name__ == '__main__':
    main()
