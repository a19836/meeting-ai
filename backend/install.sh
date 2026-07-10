#!/bin/bash
set -e

echo "=========================================="
echo "Meeting AI - Installation Script"
echo "=========================================="
echo ""

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✓ Found Python $python_version"

# Proper version check (compare major and minor separately)
python_major=$(python3 -c 'import sys; print(sys.version_info[0])')
python_minor=$(python3 -c 'import sys; print(sys.version_info[1])')

if [ "$python_major" -lt 3 ] || ([ "$python_major" -eq 3 ] && [ "$python_minor" -lt 8 ]); then
    echo "✗ Python 3.8+ required"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install -U pip setuptools wheel

# Install requirements
echo ""
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo ""
echo "Setting up directories..."
mkdir -p transcripts

# Test imports
echo ""
echo "Verifying installation..."
python3 -c "
import sounddevice
import numpy
import faster_whisper
import yaml
print('✓ All dependencies installed successfully')
"

echo ""
echo "=========================================="
echo "Installation Complete!"
echo "=========================================="
echo ""
echo "To get started:"
echo "  1. Activate the environment: source venv/bin/activate"
echo "  2. Run the application: python3 -m meeting_ai.main"
echo "  3. Select option 2 to list available audio devices"
echo ""
echo "For more information, see README.md"
echo "=========================================="

