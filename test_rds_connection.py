#!/usr/bin/env python3
"""
Test script to verify AWS RDS PostgreSQL connection
Run this before attempting the full migration
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

def get_required_env_var(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        print(f"Missing required environment variable: {key}")
        sys.exit(1)
    return value

def test_rds_connection():
    """Test connection to AWS RDS PostgreSQL"""
    
    # Try to get DATABASE_URL first, then construct from individual components
    postgres_uri = os.environ.get("DATABASE_URL")
    
    if not postgres_uri:
        # Construct DATABASE_URL from individual components
        db_username = get_required_env_var("DB_USERNAME")
        db_password = get_required_env_var("DB_PASSWORD")
        db_name = get_required_env_var("DB_NAME")
        db_host = os.environ.get("DB_HOST", "database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com")
        db_port = os.environ.get("DB_PORT", "5432")
        
        postgres_uri = f"postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    print("🔍 Testing AWS RDS PostgreSQL connection...")
    print(f"🔗 Host: {postgres_uri.split('@')[1].split('/')[0] if '@' in postgres_uri else 'Unknown'}")
    print(f"📊 Database: {postgres_uri.split('/')[-1] if '/' in postgres_uri else 'Unknown'}")
    print("-" * 50)
    
    try:
        # Create engine with connection pooling
        engine = create_engine(
            postgres_uri, 
            pool_pre_ping=True,
            pool_recycle=180,
            pool_size=1,
            max_overflow=0,
            pool_timeout=30
        )
        
        # Test connection
        with engine.connect() as connection:
            # Test basic connection
            result = connection.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✅ Connection successful!")
            print(f"📋 PostgreSQL version: {version}")
            
            # Test database permissions
            result = connection.execute(text("SELECT current_database(), current_user"))
            db_info = result.fetchone()
            print(f"📊 Connected to database: {db_info[0]}")
            print(f"👤 Connected as user: {db_info[1]}")
            
            # Test table creation permissions
            connection.execute(text("CREATE TABLE IF NOT EXISTS test_migration_table (id SERIAL PRIMARY KEY, test_data TEXT)"))
            connection.execute(text("DROP TABLE IF EXISTS test_migration_table"))
            print(f"✅ Table creation/deletion permissions confirmed")
            
            # Test sequence permissions
            connection.execute(text("CREATE SEQUENCE IF NOT EXISTS test_seq START 1"))
            connection.execute(text("DROP SEQUENCE IF EXISTS test_seq"))
            print(f"✅ Sequence creation/deletion permissions confirmed")
            
        print("-" * 50)
        print("🎉 All connection tests passed! Ready for migration.")
        return True
        
    except OperationalError as e:
        print(f"❌ Connection failed: {e}")
        print("\n💡 Troubleshooting tips:")
        print("   - Check if your IP is whitelisted in the RDS security group")
        print("   - Verify the database credentials are correct")
        print("   - Ensure the RDS instance is running and accessible")
        return False
        
    except ProgrammingError as e:
        print(f"❌ Permission error: {e}")
        print("\n💡 Troubleshooting tips:")
        print("   - Check if the user has CREATE TABLE permissions")
        print("   - Verify the database name is correct")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 AWS RDS PostgreSQL Connection Test")
    print("=" * 50)
    
    # Check if environment variables are set
    if not os.environ.get("DATABASE_URL") and not os.environ.get("DB_USERNAME"):
        print("❌ No database configuration found!")
        print("\nPlease set either:")
        print("   DATABASE_URL=postgresql://username:password@host:port/database")
        print("   OR individual components: DB_USERNAME, DB_PASSWORD, DB_NAME, etc.")
        print("\nSee AWS_RDS_SETUP_GUIDE.md for detailed instructions.")
        sys.exit(1)
    
    success = test_rds_connection()
    
    if success:
        print("\n✅ Ready to run migration!")
        print("Run: python migrate_to_postgres.py instance/ai_tools_hub.db")
    else:
        print("\n❌ Please fix connection issues before running migration.")
        sys.exit(1)
