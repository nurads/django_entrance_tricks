#!/bin/bash

# Database Seeding Script for Django Entrance Tricks
# This script provides easy access to database seeding commands

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_color() {
    echo -e "${1}${2}${NC}"
}

# Function to activate virtual environment
activate_venv() {
    if [ -d "env" ]; then
        source env/bin/activate
        print_color $GREEN "Virtual environment activated"
    else
        print_color $RED "Virtual environment not found. Please create one first."
        exit 1
    fi
}

# Function to show help
show_help() {
    print_color $BLUE "Django Entrance Tricks - Database Seeding Script"
    echo ""
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  quick       - Create minimal test data (1 of each model)"
    echo "  full        - Create comprehensive test data (50 users, 20 exams)"
    echo "  clear       - Clear all data from database"
    echo "  reset       - Clear and create minimal test data"
    echo "  reset-full  - Clear and create comprehensive test data"
    echo "  help        - Show this help message"
    echo ""
    echo "Options for 'full' command:"
    echo "  --users N   - Number of users to create (default: 50)"
    echo "  --exams N   - Number of exams to create (default: 20)"
    echo ""
    echo "Examples:"
    echo "  $0 quick                    # Create minimal test data"
    echo "  $0 full --users 100        # Create 100 users with default exams"
    echo "  $0 reset                   # Clear and create minimal data"
    echo "  $0 clear                   # Clear all data"
}

# Main script logic
case "$1" in
    "quick")
        print_color $YELLOW "Creating minimal test data..."
        activate_venv
        python manage.py quick_seed
        print_color $GREEN "Minimal test data created successfully!"
        ;;
    
    "full")
        print_color $YELLOW "Creating comprehensive test data..."
        activate_venv
        shift  # Remove 'full' from arguments
        python manage.py seed_database "$@"
        print_color $GREEN "Comprehensive test data created successfully!"
        ;;
    
    "clear")
        print_color $RED "Clearing all data from database..."
        activate_venv
        python manage.py clear_database --confirm
        print_color $GREEN "Database cleared successfully!"
        ;;
    
    "reset")
        print_color $YELLOW "Resetting database with minimal test data..."
        activate_venv
        python manage.py clear_database --confirm
        python manage.py quick_seed
        print_color $GREEN "Database reset with minimal test data!"
        ;;
    
    "reset-full")
        print_color $YELLOW "Resetting database with comprehensive test data..."
        activate_venv
        shift  # Remove 'reset-full' from arguments
        python manage.py clear_database --confirm
        python manage.py seed_database "$@"
        print_color $GREEN "Database reset with comprehensive test data!"
        ;;
    
    "help"|"-h"|"--help"|"")
        show_help
        ;;
    
    *)
        print_color $RED "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
