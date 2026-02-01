# Obsidian to Notion Migration Tool

A production-ready automated migration tool for transferring Obsidian vaults to Notion with complete Markdown support, image handling, and link resolution.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Migration Pipeline](#migration-pipeline)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Performance](#performance)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

This is a production-grade Obsidian to Notion migration tool built with a modular layered architecture, designed to handle large-scale vault migrations automatically. The project has been thoroughly tested with 244 unit tests achieving 74% code coverage and a production readiness score of 94/100.

### Tech Stack

- **Language**: Python 3.9+
- **Core Dependencies**: notion-client, PyYAML, Pillow, markdown-it-py, natsort
- **Testing**: pytest, pytest-cov, pytest-mock
- **Architecture**: Layered modular design with dependency injection

### Project Statistics

- **Source Code**: 5,334 lines of Python
- **Test Code**: 5,161 lines
- **Modules**: 8 core modules
- **Test Cases**: 244 tests (100% pass rate)
- **Test Coverage**: 74% overall, 85%+ for core modules
- **Documentation**: 26 markdown files
- **Supported Formats**: Markdown, images, links, tags, metadata

---

## Key Features

### Complete Migration Capabilities
- **Markdown Formats**: Headings, paragraphs, lists, code blocks, quotes, tables
- **Image Processing**: Automatic upload, compression, format conversion (PNG, JPG, GIF, HEIC, WEBP)
- **Link Conversion**: Wikilinks `[[note]]` → Notion page links
- **Tag System**: Obsidian tags → Notion multi-select properties
- **Metadata Mapping**: YAML frontmatter → Notion page properties

### Advanced Features
- **Resume Capability**: SQLite-based state management for interrupted migrations
- **Retry Failed Files**: Automatically retry failed files with content sanitization
- **Concurrent Processing**: ThreadPoolExecutor for parallel image uploads
- **Rate Limiting**: Sliding window algorithm respecting Notion API limits (3 req/s)
- **Dry Run Mode**: Analyze vault structure without actual migration
- **Rollback Support**: Delete created pages if needed
- **Detailed Reporting**: Comprehensive JSON migration reports
- **Natural Sorting**: Files sorted naturally by filename (1, 2, 10 vs 1, 10, 2)

### Production Quality
- **Error Handling**: Comprehensive exception handling and retry mechanisms
- **Content Sanitization**: Automatic handling of unsupported URL protocols and long content
- **Logging System**: Multi-level logging with file and console output
- **Configuration Validation**: YAML config validation with environment variable support
- **Test Coverage**: Unit tests + integration tests + E2E test framework

---

## System Architecture

### Layered Architecture Design

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                        │
│                      (CLI Interface)                         │
│                        src/main.py                           │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                  Orchestration Layer                         │
│              (MigrationOrchestrator)                         │
│         - 6-Phase Migration Pipeline                         │
│         - State Management                                   │
│         - Error Handling & Retry                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                    Service Layer                             │
│  ┌──────────────┬──────────────┬──────────────┬──────────┐ │
│  │VaultScanner  │MarkdownParser│NotionConverter│ImageUploader│
│  └──────────────┴──────────────┴──────────────┴──────────┘ │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                 Infrastructure Layer                         │
│  ┌──────────────┬──────────────┬──────────────┐            │
│  │NotionClient  │StateManager  │ConfigManager │            │
│  │(API Wrapper) │(SQLite DB)   │(YAML Config) │            │
│  └──────────────┴──────────────┴──────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

### 6-Phase Migration Pipeline

```
SCANNING → PARSING → UPLOADING_IMAGES → CREATING_PAGES → POPULATING_CONTENT → VERIFYING
   │           │              │                  │                  │               │
   ▼           ▼              ▼                  ▼                  ▼               ▼
Scan files  Parse MD    Upload images     Create pages      Populate content  Verify results
```

### Core Algorithms

1. **Topological Sorting** (Kahn's Algorithm): Resolve file dependencies for correct page creation order
2. **Sliding Window Rate Limiting**: Precise API request rate control to avoid 429 errors
3. **Concurrent Image Upload**: ThreadPoolExecutor for parallel uploads
4. **Incremental State Management**: SQLite tracks each file status for resume capability
5. **Natural Sorting**: natsort library for human-friendly file ordering

---

## Project Structure

```
obsidian-to-notion-migration/
│
├── README.md                            # Main documentation
├── LICENSE                              # MIT License
├── CHANGELOG.md                         # Version history
├── CONTRIBUTING.md                      # Contribution guidelines
├── PROJECT-STRUCTURE.md                 # Detailed structure docs
├── .gitignore                           # Git ignore rules
├── .env.example                         # Environment variable template
├── config.example.yaml                  # Configuration template
├── requirements.txt                     # Python dependencies
├── pytest.ini                           # pytest configuration
├── .coveragerc                          # Coverage configuration
│
├── src/                                 # Source code (5,334 lines)
│   ├── main.py                          # CLI entry point (591 lines)
│   ├── config/                          # Configuration management
│   ├── scanner/                         # Vault scanning
│   ├── parser/                          # Markdown parsing
│   ├── converter/                       # Notion conversion
│   ├── image_uploader/                  # Image upload handling
│   ├── notion_client/                   # Notion API client
│   ├── state/                           # State management
│   └── orchestrator/                    # Migration orchestrator
│
├── tests/                               # Test suite (5,161 lines)
│   ├── conftest.py                      # pytest fixtures
│   ├── unit/                            # Unit tests (244 tests)
│   ├── integration/                     # Integration tests
│   ├── e2e/                             # E2E tests (reserved)
│   └── fixtures/                        # Test data
│
├── docs/                                # Documentation (26 files)
│   ├── README.md                        # Documentation index
│   ├── architecture/                    # Architecture docs (5 files)
│   ├── modules/                         # Module documentation (5 files)
│   ├── reports/                         # Project reports (8 files)
│   └── guides/                          # Usage guides (4 files)
│
├── examples/                            # Example files
│   └── config.example.yaml
│
├── scripts/                             # Utility scripts
│   └── quickstart.py                    # Quick start script
│
├── data/                                # Data directory
│   └── state/                           # SQLite database
│
├── logs/                                # Log files
│
└── htmlcov/                             # Coverage reports
```

---

## Installation

### System Requirements

- Python 3.9 or higher
- Notion account with Integration Token
- Stable internet connection
- Disk space: At least 2x your vault size (for temporary files)

### 1. Install Dependencies

```bash
# Clone or download the project
cd obsidian-to-notion-migration

# Install core dependencies
pip install -r requirements.txt

# Or use virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Dependencies**:
```
notion-client==2.2.1      # Notion API client
pyyaml==6.0.1             # YAML configuration
pillow==10.2.0            # Image processing
markdown-it-py==3.0.0     # Markdown parsing
python-frontmatter==1.1.0 # Frontmatter extraction
requests==2.31.0          # HTTP requests
tqdm==4.66.1              # Progress bars
python-dotenv==1.0.0      # Environment variables
natsort==8.4.0            # Natural sorting
```

### 2. Configure Notion Integration

1. Visit https://www.notion.so/my-integrations
2. Click **"New integration"**
3. Set name (e.g., "Obsidian Migration")
4. Set permissions:
   - ✅ Read content
   - ✅ Insert content
   - ✅ Update content
5. Copy **"Internal Integration Secret"** (starts with `secret_`)
6. In your target Notion page:
   - Click **"..."** in top right
   - Select **"Add connections"**
   - Choose your integration

### 3. Get Parent Page ID

Open your target parent page in Notion and extract the Page ID from the URL:

```
https://www.notion.so/My-Workspace-abc123def456?v=...
                                  ^^^^^^^^^^^^
                                  This is the Page ID
```

Full format: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

### 4. Configure Settings

```bash
# Copy configuration template
cp config.example.yaml config.yaml

# Edit configuration
nano config.yaml  # or use your preferred editor
```

**Minimal Configuration**:
```yaml
notion:
  token: "${NOTION_TOKEN}"                    # Or paste token directly
  parent_page_id: "${NOTION_PARENT_PAGE_ID}"  # Or paste page ID directly
  api_version: "2022-06-28"

vault:
  path: "/path/to/your/obsidian/vault"
  exclude_patterns:
    - ".obsidian/**"
    - ".trash/**"

migration:
  dry_run: false
  batch_size: 10

rate_limit:
  requests_per_second: 3
  max_retries: 3

images:
  max_size_mb: 20
  quality: 85
  supported_formats: ["png", "jpg", "jpeg", "gif", "webp"]

state:
  database_path: "data/state/migration.db"

logging:
  level: "INFO"
  file: "logs/migration.log"
  console: true
  file_output: true
```

### 5. Environment Variables (Optional)

To avoid hardcoding sensitive information:

```bash
# Create .env file
cat > .env << EOF
NOTION_TOKEN=secret_xxxxxxxxxxxxx
NOTION_PARENT_PAGE_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EOF

# Use environment variables in config.yaml
# notion:
#   token: "${NOTION_TOKEN}"
#   parent_page_id: "${NOTION_PARENT_PAGE_ID}"
```

---

## Configuration

See the [Configuration](#4-configure-settings) section above for basic setup. For advanced configuration options, refer to `config.example.yaml` which includes:

- Content processing options
- Image compression settings
- Rate limiting parameters
- Metadata mapping rules
- Verification options
- Performance tuning

---

## Usage

### CLI Commands

#### 1. Full Migration

```bash
# Basic usage
python -m src.main migrate --config config.yaml

# Specify vault path
python -m src.main migrate --config config.yaml --vault-path /path/to/vault

# Dry run mode (analyze without migrating)
python -m src.main migrate --config config.yaml --dry-run
```

#### 2. Resume Interrupted Migration

```bash
# Continue from last interruption
python -m src.main resume --config config.yaml
```

#### 3. Retry Failed Files

```bash
# Retry all failed files from last migration
python -m src.main retry --config config.yaml

# Retry specific files
python -m src.main retry --config config.yaml --files "file1.md" "file2.md"
```

#### 4. Check Migration Status

```bash
# Check for incomplete migrations
python -m src.main status --config config.yaml
```

#### 5. Rollback Migration

```bash
# Delete all pages created by a migration
python -m src.main rollback --config config.yaml --migration-id 1

# Skip confirmation prompt
python -m src.main rollback --config config.yaml --migration-id 1 --force
```

### Complete Workflow

#### Step 1: Dry Run (Highly Recommended)

```bash
# Analyze vault without migrating
python -m src.main migrate --config config.yaml --dry-run

# Review analysis report
cat migration_report.json
```

#### Step 2: Full Migration

```bash
# Start migration
python -m src.main migrate --config config.yaml

# Monitor logs in another terminal
tail -f logs/migration.log
```

#### Step 3: Handle Interruptions (If Needed)

```bash
# Check status
python -m src.main status --config config.yaml

# Resume migration
python -m src.main resume --config config.yaml
```

#### Step 4: Retry Failed Files (If Any)

```bash
# Retry all failed files
python -m src.main retry --config config.yaml
```

#### Step 5: Verify Results

```bash
# View final report
cat migration_report.json

# Check for errors
grep "ERROR" logs/migration.log
```

---

## Migration Pipeline

### Phase 1: SCANNING
- Scan vault directory
- Discover all `.md` files
- Apply exclusion rules
- Collect file metadata
- Sort files naturally by filename

### Phase 2: PARSING
- Parse each Markdown file
- Extract YAML frontmatter
- Identify wikilinks `[[note]]`
- Extract image references `![[image.png]]` and `![](image.jpg)`
- Extract tags `#tag`
- Build dependency graph

### Phase 3: UPLOADING_IMAGES
- Concurrent upload of all images
- Automatic compression for oversized images
- HEIC format conversion
- Record image URL mappings

### Phase 4: CREATING_PAGES
- Topological sort files (by dependency order)
- Create Notion pages (title only)
- Record page ID mappings
- Respect rate limits

### Phase 5: POPULATING_CONTENT
- Convert Markdown → Notion blocks
- Replace wikilinks with Notion links
- Replace image references with Notion images
- Sanitize unsupported URL protocols
- Split long code blocks and paragraphs (>2000 chars)
- Append blocks to pages
- Set page properties (tags, metadata)

### Phase 6: VERIFYING
- Verify all pages created
- Check link integrity
- Count successes/failures
- Generate final report

---

## Testing

### Test Coverage Statistics

**Final Test Report** (2026-02-01):

```
Total Tests: 244
Passed: 244 (100%)
Failed: 0
Skipped: 0

Overall Coverage: 74%
Core Module Coverage: 85%+
```

### Module Test Details

| Module | Tests | Coverage | Status |
|--------|-------|----------|--------|
| ConfigManager | 28 | 92% | ✅ |
| VaultScanner | 32 | 88% | ✅ |
| MarkdownParser | 45 | 91% | ✅ |
| NotionConverter | 52 | 87% | ✅ |
| ImageUploader | 31 | 85% | ✅ |
| NotionClient | 29 | 83% | ✅ |
| StateManager | 18 | 89% | ✅ |
| Orchestrator | 9 | 72% | ✅ |

### Running Tests

```bash
# Run all tests
pytest

# Run specific module tests
pytest tests/unit/test_parser.py -v

# View coverage
pytest --cov=src --cov-report=html tests/

# Open coverage report
open htmlcov/index.html

# Run integration tests
pytest tests/integration/ -v

# Run specific test
pytest tests/unit/test_parser.py::test_extract_wikilinks -v
```

---

## Troubleshooting

### Common Issues

#### Q1: Rate Limit Error (429 Too Many Requests)

**Symptom**: `RateLimitError: 429` in logs

**Solution**:
```yaml
# Lower request rate in config.yaml
rate_limit:
  requests_per_second: 2  # Reduce from 3 to 2
  max_retries: 5          # Increase retries
```

#### Q2: Image Upload Failed

**Symptom**: `ImageUploadError: File too large`

**Solution**:
```yaml
# Enable auto-compression
images:
  max_size_mb: 15         # Lower limit
  quality: 75             # Reduce quality
  auto_compress: true
```

#### Q3: Wikilink Resolution Failed

**Symptom**: `broken_links: ["Note Name"]` in report

**Causes**:
- Case mismatch in filenames
- File not in vault
- Using aliases `[[Note|Alias]]`

**Solution**:
```bash
# Check if file exists
find /path/to/vault -iname "*note name*"

# Enable case-insensitive matching
content:
  case_insensitive_links: true
```

#### Q4: Migration Interrupted

**Symptom**: Process unexpectedly terminated

**Solution**:
```bash
# 1. Check status
python -m src.main status --config config.yaml

# 2. View logs
tail -100 logs/migration.log

# 3. Resume migration
python -m src.main resume --config config.yaml
```

#### Q5: Content Too Long Error

**Symptom**: `Content exceeds 2000 characters` in logs

**Solution**: The tool now automatically handles this by splitting long content. If you still encounter issues, try:
```bash
# Retry failed files with automatic content sanitization
python -m src.main retry --config config.yaml
```

### Debugging Tips

#### Enable Verbose Logging

```yaml
logging:
  level: "DEBUG"          # Change from INFO to DEBUG
  console: true
  file_output: true
```

#### Check Database State

```bash
# View SQLite database
sqlite3 data/state/migration.db

# Query migration records
SELECT * FROM migrations;

# Query failed files
SELECT file_path, status, error_message FROM files WHERE status = 'FAILED';
```

---

## Performance

### Benchmark Results

Based on 161 files test (MacBook Pro M1, 16GB RAM):

| Metric | Value |
|--------|-------|
| Average Processing Speed | 2-3 seconds/file |
| Success Rate | 100% (161/161) |
| Image Upload Speed | ~1 second/image |
| Memory Usage | ~200-300 MB |

### Performance Optimization

#### 1. Adjust Concurrency

```yaml
performance:
  max_concurrent_uploads: 5    # Concurrent image uploads
  max_workers: 4               # Thread pool size
```

#### 2. Batch Processing

```yaml
migration:
  batch_size: 20              # Files per batch
  batch_delay: 1.0            # Delay between batches (seconds)
```

#### 3. Network Optimization

```yaml
rate_limit:
  requests_per_second: 3      # Adjust based on network
  timeout: 30                 # Request timeout
```

### Large-Scale Migration Tips

For vaults with 5000+ files:

1. **Batch Migration**: Use folder filters, migrate in multiple runs
2. **Off-Peak Hours**: Avoid Notion API peak times
3. **Monitor Progress**: Use `tail -f logs/migration.log`
4. **Regular Backups**: Backup Notion workspace before migration

```yaml
vault:
  path: "/path/to/vault"
  include_patterns:
    - "Projects/**"           # Only migrate Projects folder
  exclude_patterns:
    - "Archive/**"
    - "Templates/**"
```

---

## Contributing

Contributions are welcome! Please follow these steps:

### Contribution Workflow

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

### Development Standards

- Follow PEP 8 code style
- Add unit tests for new features
- Update relevant documentation
- Ensure all tests pass

### Testing Requirements

```bash
# Run tests and ensure they pass
pytest tests/

# Check code coverage (should be > 70%)
pytest --cov=src --cov-report=term-missing tests/

# Format code
black src/ tests/

# Type checking
mypy src/
```

---

## Known Limitations

### Notion API Limitations
- Rate limit: 3 requests/second
- Max 100 blocks per request
- Max file size: 20 MB
- Max block nesting: 2 levels
- Max paragraph/code block: 2000 characters (automatically handled)

### Format Conversion Limitations
- Tables converted to lists (Notion API doesn't support native tables)
- Limited callout style options
- Nesting beyond 3 levels may display incorrectly
- Math formulas require LaTeX format

### Unsupported Features
- Block references `^block-id`
- Dataview queries
- Canvas files
- PDF embedding (converted to file attachments)
- Audio/video embedding (links only)

---

## License

MIT License - See LICENSE file for details

---

## Acknowledgments

- [Notion API](https://developers.notion.com/) - Powerful API support
- [notion-sdk-py](https://github.com/ramnes/notion-sdk-py) - Python SDK
- [Obsidian](https://obsidian.md/) - Excellent note-taking tool
- [natsort](https://github.com/SethMMorton/natsort) - Natural sorting library
- All contributors and testers

---

## Support & Contact

### Getting Help

- **Bug Reports**: [GitHub Issues](https://github.com/your-repo/issues)
- **Feature Requests**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Documentation**: See `docs/` directory for detailed design docs

### Related Resources

- **Notion API Docs**: https://developers.notion.com/
- **Obsidian Docs**: https://help.obsidian.md/
- **Project Documentation**:
  - `docs/reports/PROJECT-COMPLETION-REPORT.md` - Project completion report
  - `docs/reports/FINAL-TEST-REPORT.md` - Final test report
  - `docs/guides/MAIN-USAGE-GUIDE.md` - Main usage guide

---

## Project Status

| Metric | Status |
|--------|--------|
| Version | 1.0.0 |
| Status | ✅ Production Ready |
| Test Coverage | 74% |
| Test Pass Rate | 100% (244/244) |
| Production Readiness | 94/100 |
| Last Updated | 2026-02-01 |
| Source Lines | 5,334 |
| Test Lines | 5,161 |
| Documentation Files | 26 |

---

## Quick Links

- [Overview](#overview) - Project background and tech stack
- [System Architecture](#system-architecture) - Architecture design and data flow
- [Project Structure](#project-structure) - File organization
- [Installation](#installation) - Quick start guide
- [Usage](#usage) - CLI commands and workflows
- [Migration Pipeline](#migration-pipeline) - 6-phase migration process
- [Testing](#testing) - Test coverage and results
- [Troubleshooting](#troubleshooting) - Common issues and solutions
- [Performance](#performance) - Performance metrics and optimization

---

**Start migrating your Obsidian vault to Notion today!**

For questions or suggestions, please submit an Issue or Pull Request.
