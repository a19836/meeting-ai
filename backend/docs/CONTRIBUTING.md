# Contributing to Meeting AI

Thank you for your interest in contributing to Meeting AI! We welcome contributions from the community.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/a19836/meeting-ai.git
   cd meeting-ai
   ```

3. **Create a virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

4. **Install dependencies in development mode**:
   ```bash
   pip install -e ".[dev]"
   ```

## Development Workflow

### Code Style

We follow PEP 8 and use automated tools to maintain consistency:

```bash
# Format code with Black
black src/ tests/ scripts/

# Sort imports with isort
isort src/ tests/ scripts/

# Check linting with flake8
flake8 src/ tests/ scripts/
```

### Testing

Before submitting a pull request, ensure all tests pass:

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/meeting_ai --cov-report=html

# Run specific test file
pytest tests/test_auto_language_detection.py -v
```

### Commit Guidelines

- Use clear, descriptive commit messages
- Reference issue numbers when relevant (e.g., "Fixes #123")
- Keep commits focused on a single logical change
- Use conventional commit format:
  ```
  type(scope): description

  [optional body]
  ```

  Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`

  Example:
  ```
  feat(audio): add support for WAV file input
  fix(diarization): resolve speaker tracking issue
  docs(README): clarify installation steps
  ```

## Pull Request Process

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/amazing-feature
   ```

2. **Make your changes** and test locally:
   ```bash
   pytest tests/ -v
   black src/ tests/
   isort src/ tests/
   ```

3. **Push to your fork**:
   ```bash
   git push origin feature/amazing-feature
   ```

4. **Open a Pull Request** with:
   - Clear description of changes
   - Reference to related issues
   - Test results showing all tests pass
   - Update to documentation if needed

5. **Respond to review feedback** gracefully and promptly

## Areas for Contribution

We welcome contributions in these areas:

- **Bug Fixes**: Report and fix issues
- **Features**: New functionality for transcription, diarization, or API
- **Documentation**: Improve README, guides, and inline code comments
- **Tests**: Expand test coverage and add regression tests
- **Performance**: Optimize audio processing and transcription
- **Examples**: Create example scripts and tutorials
- **Accessibility**: Improve CLI/web interface usability

## Reporting Issues

When reporting bugs:

1. **Check existing issues** to avoid duplicates
2. **Provide details**:
   - OS and Python version
   - Steps to reproduce
   - Expected vs actual behavior
   - Error messages and logs
   - Minimal reproducible example if possible

3. **Use the bug report template** if available

## Code of Conduct

Please be respectful and professional in all interactions. We're building a welcoming community for all contributors.

## Questions?

- Check the [documentation](docs/) first
- Open a [GitHub Discussion](https://github.com/jplpinto/meeting-ai/discussions)
- Create an [issue](https://github.com/jplpinto/meeting-ai/issues) if unsure

Thank you for making Meeting AI better! 🙏

