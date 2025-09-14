#!/usr/bin/env python3
"""
Initialize PostgreSQL database with required tables
Run this after migrating data to create the proper schema
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

# Import app and models to get the schema
from app import app
from models import db

def get_required_env_var(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        print(f"Missing required environment variable: {key}")
        sys.exit(1)
    return value

def init_postgres_database():
    """Initialize PostgreSQL database with required tables"""
    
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
    
    print("🚀 Initializing PostgreSQL database schema...")
    print(f"🔗 Host: {postgres_uri.split('@')[1].split('/')[0] if '@' in postgres_uri else 'Unknown'}")
    print(f"📊 Database: {postgres_uri.split('/')[-1] if '/' in postgres_uri else 'Unknown'}")
    print("-" * 50)
    
    try:
        # Create engine
        engine = create_engine(
            postgres_uri, 
            pool_pre_ping=True,
            pool_recycle=180,
            pool_size=1,
            max_overflow=0,
            pool_timeout=30
        )
        
        # Test connection first
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✅ Connected to PostgreSQL: {version}")
        
        # Create all tables using SQLAlchemy metadata
        with app.app_context():
            print("Creating database schema...")
            db.metadata.create_all(bind=engine)
            print("✅ All tables created successfully!")
            
            # Verify tables were created
            with engine.connect() as connection:
                result = connection.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    ORDER BY table_name
                """))
                tables = [row[0] for row in result.fetchall()]
                print(f"📋 Created {len(tables)} tables:")
                for table in tables:
                    print(f"   - {table}")
        
        print("-" * 50)
        print("🎉 Database initialization completed successfully!")
        print("💡 Your Flask app should now work with AWS RDS PostgreSQL.")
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
    print("🚀 PostgreSQL Database Schema Initialization")
    print("=" * 50)
    
    # Check if environment variables are set
    if not os.environ.get("DATABASE_URL") and not os.environ.get("DB_USERNAME"):
        print("❌ No database configuration found!")
        print("\nPlease set either:")
        print("   DATABASE_URL=postgresql://username:password@host:port/database")
        print("   OR individual components: DB_USERNAME, DB_PASSWORD, DB_NAME, etc.")
        print("\nSee AWS_RDS_SETUP_GUIDE.md for detailed instructions.")
        sys.exit(1)
    
    success = init_postgres_database()
    
    if success:
        print("\n✅ Ready to run your Flask app!")
        print("Run: python app.py")
    else:
        print("\n❌ Please fix issues before running your app.")
        sys.exit(1)
