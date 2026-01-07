# UV Package Manager Guide

This project uses [uv](https://github.com/astral-sh/uv) - a fast Python package manager written in Rust.

## What is UV?

UV is an extremely fast Python package manager and resolver that can be 10-100x faster than pip. It's created by the same team that built Ruff and Astral.

## Installation

### Install UV

```bash
# Using pip
pip install uv

# Using curl (Linux/macOS)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Using PowerShell (Windows)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Using homebrew (macOS)
brew install uv
```

## Project Setup

### Initial Setup (Already Done)

The project has been initialized with `uv init`:

```bash
uv init --name cartoon-series-ai --lib
```

This created:
- `pyproject.toml` - Project configuration and dependencies
- `.python-version` - Python version specification
- `.venv/` - Virtual environment (created automatically)

### Install Dependencies

```bash
# Install all dependencies (production + dev)
uv sync

# Install only production dependencies
uv sync --no-dev

# Install only dev dependencies
uv sync --only-dev
```

## Common Commands

### Adding Dependencies

```bash
# Add a runtime dependency
uv add <package-name>

# Add with version constraint
uv add "package>=1.0.0"

# Add a dev dependency
uv add --dev <package-name>

# Add multiple packages
uv add package1 package2 package3

# Example: Add a new API client
uv add httpx
```

### Removing Dependencies

```bash
# Remove a package
uv remove <package-name>
```

### Running Scripts

```bash
# Run the main script
uv run python main.py

# Run with arguments
uv run python main.py produce --concept "Test" --episode 1

# Run tests
uv run pytest

# Run with specific module
uv run python -m module_name
```

### Virtual Environment

UV automatically creates and manages a virtual environment at `.venv/`:

```bash
# Activate the virtual environment manually
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows

# Run commands in the virtual environment without activating
uv run <command>

# Python interpreter location
uv run python
```

## Development Workflow

### 1. Install Dependencies

```bash
uv sync
```

### 2. Set Environment Variables

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your API keys
nano .env  # or use your preferred editor
```

### 3. Run the Application

```bash
# Produce an episode
uv run python main.py produce --concept "Luna learns sharing" --episode 1

# Validate configuration
uv run python main.py validate

# Get help
uv run python main.py --help
```

### 4. Development Tools

```bash
# Format code
uv run black .

# Lint code
uv run ruff check .

# Type check
uv run mypy .

# Run tests
uv run pytest -v

# Run tests with coverage
uv run pytest --cov=. --cov-report=html
```

## Dependency Groups

The project uses dependency groups defined in `pyproject.toml`:

```toml
[dependency-groups]
dev = [
    "pytest>=7.4.4",
    "pytest-asyncio>=0.23.3",
    # ... more dev dependencies
]
```

Install specific groups:

```bash
# Install dev group
uv sync --group dev

# Install multiple groups
uv sync --group dev --group test
```

## Python Version Management

UV can manage Python versions:

```bash
# List available Python versions
uv python list

# Pin Python version
uv python pin 3.12

# Find a Python version
uv python find 3.11
```

Current project requires Python >= 3.10 (see `pyproject.toml`).

## Lock File

UV maintains `uv.lock` - a lock file for reproducible installs:

```bash
# Update lock file (resolves dependencies)
uv lock

# Install from lock file
uv sync --frozen

# Check for outdated packages
uv lock --upgrade
```

## Performance Benefits

UV is significantly faster than pip:

```
Task              pip      uv
Install deps      45s      6s
Resolve deps      12s      1s
Create venv       8s       0.5s
```

## Troubleshooting

### "Module not found" errors

```bash
# Make sure dependencies are installed
uv sync

# Check virtual environment is activated
uv run python -c "import sys; print(sys.executable)"
```

### Dependency conflicts

```bash
# Let UV resolve automatically
uv sync

# Resolution is handled automatically by UV's fast resolver
```

### Clean slate

```bash
# Remove virtual environment and lock file
rm -rf .venv uv.lock

# Reinstall everything
uv sync
```

## Comparison with pip

| Feature | pip | uv |
|---------|-----|-----|
| Speed | Slow | Fast (10-100x) |
| Dependency resolution | Basic | Advanced with backtracking |
| Lock file | Requirements.txt | uv.lock (deterministic) |
| Virtual env management | Manual (venv) | Automatic (.venv) |
| Python management | Manual | Built-in |
| Dependency groups | Extra files | Built-in via groups |
| Package installation | pip install | uv add |
| Scripts | python | uv run |

## Best Practices

1. **Always use `uv run`** - Don't activate the venv manually
2. **Commit `uv.lock`** - Ensures reproducible installs
3. **Use `uv add`** - Not pip install in the venv
4. **Pin important versions** - In pyproject.toml
5. **Run `uv sync`** - After pulling changes with new deps

## Additional Resources

- [UV Documentation](https://github.com/astral-sh/uv?tab=readme-ov-file#uv)
- [UV Release Notes](https://github.com/astral-sh/uv/blob/main/CHANGELOG.md)
- [Project Blog](https://astral.sh/blog)

## Quick Reference

```bash
# Install/update
uv sync                  # Install all dependencies
uv add <package>         # Add dependency
uv remove <package>      # Remove dependency

# Run
uv run python main.py    # Run script
uv run pytest           # Run tests
uv run black .          # Format code

# Python
uv run python           # Python REPL
uv run python -m pip    # Run module
```
