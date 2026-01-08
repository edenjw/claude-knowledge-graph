#!/bin/bash

# Claude Knowledge Graph - Setup Script
# Creates virtual environment and installs dependencies

set -e

echo "========================================"
echo "Claude Knowledge Graph Setup"
echo "========================================"
echo

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "Error: Python 3.10+ required (found $PYTHON_VERSION)"
    exit 1
fi

echo "Python version: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
else
    echo "Virtual environment already exists"
fi

# Activate venv
echo "Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env from template..."
    cp .env.example .env
else
    echo ".env already exists"
fi

# Create directories
echo "Creating directories..."
mkdir -p vault/persons
mkdir -p vault/projects
mkdir -p vault/archives

echo
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo
echo "Next steps:"
echo "1. Add markdown files to vault/persons/"
echo "2. Add project folders to vault/projects/"
echo "3. Run: source .venv/bin/activate"
echo "4. Build graph: python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ./vault"
echo "5. Query: python .claude/skills/ontology-query/scripts/query_knowledge.py ./knowledge.ttl --interactive"
echo
