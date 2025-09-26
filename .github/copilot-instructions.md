# Hyprai Project Instructions

## Project Architecture

This is a hybrid Python/Hugo documentation project:

- **`hyprai/`** (root): Early-stage Python 3.13+ project using modern pyproject.toml configuration
- **`hyprland-wiki/`**: Complete Hugo-based documentation site for the Hyprland window manager

## Python Component (`hyprai`)

### Development Setup

- Uses Python 3.13+ (see `.python-version`)
- Modern Python project structure with `pyproject.toml`
- **Dependency Management**: Use `uv add <package>` to add dependencies (never edit pyproject.toml directly)
- Minimal dependencies currently (likely expanding)
- Entry point: `main.py` with standard `if __name__ == "__main__"` pattern

### Key Files

- `pyproject.toml`: Project metadata and dependencies
- `main.py`: Current entry point (basic Hello World)
- `.python-version`: Python version constraint (3.13)

## Hyprland Wiki Reference (`hyprland-wiki/`)

**⚠️ READ-ONLY REFERENCE - DO NOT EDIT**

This folder contains a mirror of the official Hyprland wiki for reference purposes only:

- **Purpose**: Reference for Hyprland syntax, configuration patterns, and API examples
- **Usage**: Consult when implementing Hyprland integrations or when unsure about syntax
- **Content**: Complete documentation including configuration variables, dispatchers, IPC examples
- **Status**: Mirror of official documentation - modifications will be overwritten

### Key Reference Areas

- `content/Configuring/`: Configuration syntax and options
- `content/IPC/`: Inter-process communication patterns
- `content/Useful Utilities/`: Integration examples and utilities
- `content/Hypr Ecosystem/`: Related tools and their configurations

## Commit Convention

Standard semantic commit messages for the Python project:

```
type(scope): description

Optional longer description
```

Examples: `feat: add hyprctl integration`, `fix: handle socket errors`

## Development Commands

### Python Development

```bash
python main.py                    # Run the Python component
uv add <package>                  # Add dependencies (use this instead of pip install)
uv add --dev <package>            # Add development dependencies
```

### Reference Usage

```bash
grep -r "hyprctl" hyprland-wiki/  # Search for command examples
find hyprland-wiki/content/ -name "*.md" | grep IPC  # Find IPC docs
```

## Integration Notes

- The Python component appears to be in early development
- Wiki content is comprehensive and production-ready
- Both components coexist but serve different purposes
- Consider how `hyprai` will integrate with or extend Hyprland functionality

## Content Guidelines

- **Wiki**: Reference only - do not modify any files in `hyprland-wiki/`
- **Python**: Use modern Python practices (type hints, docstrings when adding functionality)
- **Cross-reference**: Consult wiki for Hyprland syntax, configs, and integration patterns
