#!/usr/bin/env python3
"""Initialize the database with required tables"""

from database import db_manager

def init_database():
    """Create all database tables"""
    try:
        print("Creating database tables...")
        db_manager.create_tables()
        print("✓ Database tables created successfully!")
        
        # Test database connection
        stats = db_manager.get_analysis_stats()
        print(f"✓ Database connection verified. Current stats: {stats}")
        
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        raise

if __name__ == "__main__":
    init_database()