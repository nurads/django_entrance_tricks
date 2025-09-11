# Django-Based Database Seeding Commands

This document describes the Django management commands for database seeding, which replace the shell script approach with native Django functionality.

## Available Commands

### 1. `seed_manage` - Main Seeding Command

The primary Django command that replaces the shell script functionality.

```bash
python manage.py seed_manage [COMMAND] [OPTIONS]
```

**Commands:**
- `quick` - Create minimal test data (1 of each model)
- `full` - Create comprehensive test data (50 users, 20 exams)
- `clear` - Clear all data from database
- `reset` - Clear and create minimal test data
- `reset-full` - Clear and create comprehensive test data
- `help` - Show help message

**Options:**
- `--users N` - Number of users to create for full seeding (default: 50)
- `--exams N` - Number of exams to create for full seeding (default: 20)

**Examples:**
```bash
# Create minimal test data
python manage.py seed_manage quick

# Create comprehensive data with custom amounts
python manage.py seed_manage full --users 100 --exams 50

# Clear and reset with minimal data
python manage.py seed_manage reset

# Clear all data
python manage.py seed_manage clear
```

### 2. `db_seed` - Advanced Seeding Command

An enhanced Django command with additional features like status checking and validation.

```bash
python manage.py db_seed [COMMAND] [OPTIONS]
```

**Commands:**
- `quick` - Create minimal test data
- `full` - Create comprehensive test data
- `clear` - Clear all data from database
- `reset` - Clear and create minimal test data
- `reset-full` - Clear and create comprehensive test data
- `status` - Show current database status and statistics
- `validate` - Validate database integrity

**Options:**
- `--users N` - Number of users to create (default: 50)
- `--exams N` - Number of exams to create (default: 20)
- `--force` - Skip confirmation prompts
- `--dry-run` - Show what would be done without doing it
- `--verbose` - Show detailed output

**Examples:**
```bash
# Check database status
python manage.py db_seed status

# Validate database integrity
python manage.py db_seed validate

# Dry run to see what would be created
python manage.py db_seed full --dry-run --users 100

# Force clear without confirmation
python manage.py db_seed clear --force
```

### 3. `seed` - Simple Seeding Command

A simplified Django command for basic seeding operations.

```bash
python manage.py seed [COMMAND] [OPTIONS]
```

**Commands:**
- `quick` - Create minimal test data
- `full` - Create comprehensive test data
- `clear` - Clear all data from database
- `reset` - Clear and create minimal test data
- `reset-full` - Clear and create comprehensive test data

## Command Comparison

| Feature | `seed_manage` | `db_seed` | `seed` |
|---------|---------------|-----------|--------|
| Basic seeding | ✅ | ✅ | ✅ |
| Status checking | ❌ | ✅ | ❌ |
| Validation | ❌ | ✅ | ❌ |
| Dry run | ❌ | ✅ | ❌ |
| Force mode | ❌ | ✅ | ❌ |
| Verbose output | ❌ | ✅ | ❌ |
| Help command | ✅ | ❌ | ❌ |

## Usage Examples

### Development Setup

```bash
# Quick development setup
python manage.py seed_manage reset

# Check what was created
python manage.py db_seed status

# Validate the data
python manage.py db_seed validate
```

### Testing Different Scenarios

```bash
# Test with many users
python manage.py seed_manage full --users 200 --exams 100

# Check the results
python manage.py db_seed status

# Dry run to see what would be created
python manage.py db_seed full --dry-run --users 1000
```

### Production-like Data

```bash
# Create realistic dataset
python manage.py seed_manage full --users 1000 --exams 200

# Check statistics
python manage.py db_seed status
```

### Database Maintenance

```bash
# Check database integrity
python manage.py db_seed validate

# Clear everything
python manage.py seed_manage clear

# Or force clear without confirmation
python manage.py db_seed clear --force
```

## Status Command Output

The `db_seed status` command provides comprehensive information:

```
🌱 Django Entrance Tricks - Database Seeder
============================================================
Timestamp: 2025-09-10 15:22:12
Database: /home/murad/django_entrance_tricks/db.sqlite3

📊 Database Status:
  ✅ Grades: 1 records
  ✅ Subjects: 1 records
  ✅ Users: 1 records
  ✅ Devices: 1 records
  ✅ Exams: 1 records
  ✅ Questions: 1 records
  ✅ Choices: 4 records
  ✅ Chapters: 1 records
  ✅ Videos: 1 records
  ✅ Notes: 1 records
  ✅ News: 1 records
  ✅ Packages: 1 records
  ✅ Payment Methods: 1 records
  ✅ Payments: 1 records

👥 User Statistics:
  • Active Users: 1
  • Staff Users: 1

💰 Payment Statistics:
  • Successful Payments: 1
  • Total Revenue: 5,000.00 KZT
```

## Validation Command

The `db_seed validate` command checks for:

- Orphaned records (questions without exams, choices without questions)
- Questions without correct answers
- Exams without subjects
- Other data integrity issues

## Advantages of Django Commands

### Over Shell Scripts:

1. **Native Integration**: Works seamlessly with Django's management system
2. **Better Error Handling**: Django's built-in error handling and logging
3. **Consistent Interface**: Same interface as other Django commands
4. **IDE Support**: Better autocomplete and debugging support
5. **Cross-Platform**: Works on Windows, macOS, and Linux without modification
6. **Django Features**: Access to Django's ORM, settings, and utilities
7. **Testing**: Can be easily tested with Django's testing framework

### Features:

1. **Status Checking**: Real-time database statistics
2. **Validation**: Data integrity checking
3. **Dry Run**: Preview operations without executing
4. **Force Mode**: Skip confirmations for automation
5. **Verbose Output**: Detailed logging and information
6. **Error Handling**: Proper exception handling and user feedback

## Migration from Shell Script

If you were using the shell script (`./seed.sh`), here's the equivalent Django commands:

| Shell Script | Django Command |
|--------------|----------------|
| `./seed.sh quick` | `python manage.py seed_manage quick` |
| `./seed.sh full` | `python manage.py seed_manage full` |
| `./seed.sh full --users 100` | `python manage.py seed_manage full --users 100` |
| `./seed.sh clear` | `python manage.py seed_manage clear` |
| `./seed.sh reset` | `python manage.py seed_manage reset` |
| `./seed.sh reset-full` | `python manage.py seed_manage reset-full` |
| `./seed.sh help` | `python manage.py seed_manage help` |

## Best Practices

1. **Use `seed_manage`** for basic operations
2. **Use `db_seed`** for advanced operations and monitoring
3. **Check status** before and after operations
4. **Validate data** after seeding
5. **Use dry run** for large operations
6. **Use force mode** in automated scripts only

## Troubleshooting

### Common Issues

1. **Import Errors**: Make sure you're in the project directory and virtual environment is activated
2. **Permission Errors**: Ensure you have write access to the database
3. **Foreign Key Errors**: Use the built-in validation to check for issues

### Getting Help

```bash
# Show help for any command
python manage.py seed_manage help
python manage.py db_seed --help
python manage.py seed --help

# Check Django help
python manage.py help
```

## Integration with CI/CD

The Django commands can be easily integrated into CI/CD pipelines:

```bash
# In your CI/CD script
python manage.py db_seed clear --force
python manage.py seed_manage full --users 100 --exams 50
python manage.py db_seed validate
```

This approach provides a more robust, maintainable, and Django-native solution for database seeding.
