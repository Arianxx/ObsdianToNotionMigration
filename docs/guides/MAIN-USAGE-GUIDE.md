# Main Entry Point Usage Guide

## Overview

The `main.py` file is the primary command-line interface for the Obsidian to Notion migration tool. It provides a comprehensive set of commands for managing the migration process.

## Installation

Before using the tool, install the required dependencies:

```bash
pip install -r requirements-core.txt
```

## Configuration

Create a `config.yaml` file in the project root. You can use `config.example.yaml` as a template:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` and set your:
- Notion API token
- Notion parent page ID
- Obsidian vault path
- Other migration settings

## Usage

### Basic Commands

#### 1. Run Full Migration

```bash
python -m src.main migrate --config config.yaml
```

This will:
- Scan your Obsidian vault
- Parse all markdown files
- Upload images to Notion
- Create pages in Notion
- Populate content
- Verify the migration

#### 2. Dry Run Mode

Test the migration without making any changes:

```bash
python -m src.main migrate --config config.yaml --dry-run
```

This will:
- Scan and parse files
- Show what would be migrated
- NOT create any pages or upload images

#### 3. Resume Interrupted Migration

If a migration was interrupted, resume from where it left off:

```bash
python -m src.main resume --config config.yaml
```

#### 4. Rollback Migration

Delete all pages created during a specific migration:

```bash
python -m src.main rollback --config config.yaml --migration-id 1
```

Add `--force` to skip the confirmation prompt:

```bash
python -m src.main rollback --config config.yaml --migration-id 1 --force
```

#### 5. Check Migration Status

View the status of any incomplete migration:

```bash
python -m src.main status --config config.yaml
```

### Command-Line Options

#### Global Options

- `--config PATH`: Path to configuration file (default: `config.yaml`)

#### Migrate Command Options

- `--dry-run`: Run in dry-run mode (no actual changes)
- `--vault-path PATH`: Override vault path from config

#### Rollback Command Options

- `--migration-id ID`: Migration ID to rollback (required)
- `--force`: Skip confirmation prompt

## Examples

### Example 1: First-time Migration

```bash
# 1. Test with dry-run first
python -m src.main migrate --config config.yaml --dry-run

# 2. Review the output, then run actual migration
python -m src.main migrate --config config.yaml
```

### Example 2: Migration with Custom Vault Path

```bash
python -m src.main migrate --config config.yaml --vault-path /path/to/my/vault
```

### Example 3: Handling Interruptions

```bash
# If migration is interrupted (Ctrl+C, network error, etc.)
# Check status
python -m src.main status --config config.yaml

# Resume from where it left off
python -m src.main resume --config config.yaml
```

### Example 4: Rollback and Retry

```bash
# If something went wrong, rollback
python -m src.main rollback --config config.yaml --migration-id 1 --force

# Fix configuration, then retry
python -m src.main migrate --config config.yaml
```

## Output

### Console Output

The tool provides detailed progress information:
- Current phase (scanning, parsing, uploading, etc.)
- Progress bars for each phase
- Real-time statistics
- Error messages

### Migration Report

After completion, a detailed report is displayed showing:
- Migration ID and duration
- File statistics (total, successful, failed, skipped)
- Image statistics (uploaded, failed)
- Link statistics (resolved, broken)
- Performance metrics
- Error details

### Report Files

Reports are saved to:
- JSON: `./migration_report.json` (configurable in config.yaml)
- HTML: `./migration_report.html` (if enabled in config)

### Log Files

Logs are written to:
- File: `./migration.log` (configurable in config.yaml)
- Console: stdout (if enabled in config)

## Features

### 1. Configuration Management
- Load from YAML files
- Support for environment variables
- Command-line overrides
- Comprehensive validation

### 2. Module Initialization
- Automatic initialization of all required modules
- Proper dependency injection
- Error handling during initialization

### 3. Progress Tracking
- Real-time progress display
- Phase-by-phase status updates
- Detailed statistics

### 4. Error Handling
- Graceful error handling
- Detailed error logging
- Partial success support (some files can fail without stopping migration)

### 5. Resume Capability
- Automatic state persistence
- Resume from any phase
- No duplicate work

### 6. Rollback Support
- Delete all created pages
- Clean up state database
- Confirmation prompts for safety

## Exit Codes

- `0`: Success (no failures)
- `1`: Failure or partial success (some files failed)

## Troubleshooting

### Issue: "Configuration file not found"

**Solution**: Ensure `config.yaml` exists in the project root or specify the correct path with `--config`

### Issue: "Configuration validation failed"

**Solution**: Check your config.yaml for:
- Valid Notion token (starts with `secret_`)
- Valid Notion parent page ID
- Existing vault path
- Valid configuration values

### Issue: "No module named 'dotenv'"

**Solution**: Install dependencies:
```bash
pip install -r requirements-core.txt
```

### Issue: Migration interrupted

**Solution**: Use the resume command:
```bash
python -m src.main resume --config config.yaml
```

### Issue: "No incomplete migration found" when trying to resume

**Solution**: This means there's no migration to resume. Start a new migration with the `migrate` command.

## Advanced Usage

### Custom Logging

Configure logging in `config.yaml`:

```yaml
logging:
  level: DEBUG  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  file: ./migration.log
  console: true
  file_output: true
```

### Rate Limiting

Adjust API rate limits in `config.yaml`:

```yaml
rate_limit:
  max_concurrent_requests: 3
  requests_per_second: 3
  retry_attempts: 3
  retry_delay: 5
  request_delay: 0.3
```

### Content Processing

Configure content conversion in `config.yaml`:

```yaml
content:
  preserve_frontmatter: true
  convert_tags: true
  convert_wikilinks: true
  wikilink_mode: url  # or "mention"
  upload_images: true
  convert_callouts: true
  convert_math: true
```

## Architecture

The main.py file orchestrates the following modules:

1. **ConfigManager**: Load and validate configuration
2. **StateManager**: Track migration state and progress
3. **VaultScanner**: Scan Obsidian vault for files
4. **MarkdownParser**: Parse markdown content
5. **NotionClient**: Interact with Notion API
6. **ImageUploader**: Upload images to Notion
7. **NotionConverter**: Convert markdown to Notion blocks
8. **MigrationOrchestrator**: Coordinate all modules

## Best Practices

1. **Always test with dry-run first**
   ```bash
   python -m src.main migrate --config config.yaml --dry-run
   ```

2. **Keep backups of your Obsidian vault**
   - The tool doesn't modify your vault, but it's good practice

3. **Monitor the first few files**
   - Check the created Notion pages to ensure formatting is correct

4. **Use appropriate rate limits**
   - Don't set too high to avoid hitting Notion API limits

5. **Review the migration report**
   - Check for any errors or broken links
   - Fix issues and re-run if needed

## Support

For issues or questions:
1. Check the logs in `migration.log`
2. Review the migration report
3. Check the documentation in the project root
4. Refer to module-specific documentation in the docs folder
