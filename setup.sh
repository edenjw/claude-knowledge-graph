#!/bin/bash

# Claude Knowledge Graph - Setup Script
# Customized for edenjw's Obsidian vault

set -e

echo "========================================"
echo "Claude Knowledge Graph Setup"
echo "========================================"
echo

# Check Python version
PYTHON_CMD=""
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "Error: Python not found. Install Python 3.10+"
    exit 1
fi

PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "Error: Python 3.10+ required (found $PYTHON_VERSION)"
    exit 1
fi

echo "Python version: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv .venv
else
    echo "Virtual environment already exists"
fi

# Activate venv
echo "Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env from template..."
    cp .env.example .env
    echo ""
    echo "  ⚠️  Edit .env to set your VAULT_PATH"
    echo "     Default: ~/dev/obsidian/my-vault"
else
    echo ".env already exists"
fi

echo
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo
echo "Vault Structure Expected:"
echo "  my-vault/"
echo "  ├── Projects/     # Company/personal projects"
echo "  ├── Topics/       # Reference materials"
echo "  ├── Journal/      # Diary, meetings"
echo "  ├── _Archive_/    # Past materials"
echo "  ├── _Settings_/   # System settings"
echo "  └── _Inbox_/      # Unprocessed"
echo
echo "Next steps:"
echo "1. Edit .env to set VAULT_PATH"
echo "2. source .venv/bin/activate"
echo "3. Build graph:"
echo "   python .claude/skills/ontology-engine/scripts/vault_to_ttl.py ~/dev/obsidian/my-vault"
echo "4. Query:"
echo "   python .claude/skills/ontology-query/scripts/query_knowledge.py knowledge.ttl --interactive"
echo
echo "Quick sync:"
echo "   python .claude/skills/ontology-sync/scripts/sync_vault.py"
echo
