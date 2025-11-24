# Epic Games Documentation Extractor

A Playwright-based tool to extract content from Epic Games documentation pages.

## Setup (One-time)

1. **Install dependencies:**
   ```bash
   pip3 install -r requirements_docs_extractor.txt
   ```

2. **Install Playwright browsers:**
   ```bash
   playwright install chromium
   ```

## Usage

### Basic usage (auto-generated filename):
```bash
python3 extract_epic_docs.py <url>
```

### Specify output filename:
```bash
python3 extract_epic_docs.py <url> <output_file.md>
```

## Examples

### Extract reflection system documentation:
```bash
python3 extract_epic_docs.py https://dev.epicgames.com/documentation/en-us/unreal-engine/reflection-system-in-unreal-engine unreal_reflection_system.md
```

### Extract any Epic docs page:
```bash
python3 extract_epic_docs.py https://dev.epicgames.com/documentation/en-us/unreal-engine/smart-pointers-in-unreal-engine unreal_smart_pointers_official.md
```

## Features

- ✅ Bypasses bot protection by using real browser
- ✅ Extracts structured content (headings, code blocks, lists)
- ✅ Converts to clean Markdown format
- ✅ Preserves document structure
- ✅ Includes source URL and metadata
- ✅ Reusable for any Epic Games documentation page

## Output

The script creates a Markdown file with:
- Document title
- Source URL
- Extraction timestamp
- Full formatted content

## Troubleshooting

**If you get "playwright not found":**
```bash
pip3 install playwright
playwright install chromium
```

**If extraction fails:**
- Check your internet connection
- Verify the URL is accessible in your browser
- Some pages may require login (script doesn't handle authentication)
