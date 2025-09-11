# Database Seeding Commands

This document describes the available management commands for seeding the database with sample data.

## Available Commands

### 1. `seed_database` - Comprehensive Seeding

Creates a full dataset with realistic sample data for development and testing.

```bash
python manage.py seed_database
```

**Options:**
- `--clear`: Clear existing data before seeding
- `--users N`: Number of users to create (default: 50)
- `--exams N`: Number of exams to create (default: 20)

**Examples:**
```bash
# Basic seeding
python manage.py seed_database

# Clear and seed with custom numbers
python manage.py seed_database --clear --users 100 --exams 50

# Just clear existing data and seed with defaults
python manage.py seed_database --clear
```

**What it creates:**
- 5 Grades (Grade 9-12, University Prep)
- 8 Subjects (Mathematics, Physics, Chemistry, etc.)
- 3 Payment Methods (Kazakhstan banks)
- 50 Users (configurable)
- 1-3 Devices per user
- 20 Exams (configurable)
- 10-20 Questions per exam with 4 choices each
- 5-8 Chapters per subject
- 3-5 Videos per subject
- 20 Notes
- 15 News items
- 4 Packages (Basic, Standard, Premium, Annual)
- Payments for 30% of users

### 2. `quick_seed` - Minimal Test Data

Creates minimal data for quick testing and development.

```bash
python manage.py quick_seed
```

**What it creates:**
- 1 Grade (Grade 12)
- 1 Subject (Mathematics)
- 1 User (test@example.com, password: admin123)
- 1 Device
- 1 Exam with 1 Question and 4 Choices
- 1 Chapter, Video, Note, News item
- 1 Package with 1 Payment

### 3. `clear_database` - Clear All Data

Removes all data from the database.

```bash
python manage.py clear_database --confirm
```

**⚠️ Warning:** This will delete ALL data from the database!

### 4. `load_fixtures` - Load from JSON Fixtures

Loads data from JSON fixture files.

```bash
python manage.py load_fixtures
```

**Options:**
- `--clear`: Clear existing data before loading fixtures

## Usage Examples

### Development Setup

```bash
# Clear everything and start fresh
python manage.py clear_database --confirm

# Quick setup for development
python manage.py quick_seed

# Or full dataset for testing
python manage.py seed_database --clear
```

### Testing Different Scenarios

```bash
# Test with many users
python manage.py seed_database --clear --users 200 --exams 100

# Test with minimal data
python manage.py clear_database --confirm
python manage.py quick_seed
```

### Production-like Data

```bash
# Create realistic dataset
python manage.py seed_database --clear --users 1000 --exams 200
```

## Data Relationships

The seeding commands create realistic relationships between models:

- **Users** have multiple **Devices**
- **Subjects** belong to **Grades**
- **Exams** belong to **Subjects**
- **Questions** belong to **Exams** and have multiple **Choices**
- **Chapters** and **Videos** belong to **Subjects**
- **Packages** contain multiple **Subjects** and **Exams**
- **Payments** link **Users** to **Packages** via **PaymentMethods**
- **Users** are added to **Packages** when payments are successful

## Customization

### Modifying Seed Data

Edit the seed commands to customize:
- User names and phone numbers
- Subject names and descriptions
- Exam types and dates
- Question templates
- Package pricing
- Payment success rates

### Adding New Models

To add seeding for new models:
1. Import the model in the seed command
2. Add a creation method
3. Call the method in the `handle()` function
4. Update the `clear_data()` method to include the new model

### Fixture Files

Create JSON fixture files in `app/fixtures/` for structured data:
- `grades.json` - Grade definitions
- `subjects.json` - Subject definitions
- `payment_methods.json` - Payment method definitions
- And more...

## Troubleshooting

### Common Issues

1. **Foreign Key Errors**: Make sure to create parent models before child models
2. **Duplicate Data**: Use `get_or_create()` to avoid duplicates
3. **Transaction Errors**: Wrap seeding in `transaction.atomic()`

### Performance Tips

- Use `bulk_create()` for large datasets
- Use `select_related()` in admin for better performance
- Consider using fixtures for static data

## Security Notes

- Default user password is `admin123` (change in production)
- Phone numbers are randomly generated
- Email addresses are auto-generated
- All data is for development/testing only
