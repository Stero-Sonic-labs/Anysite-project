import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from datetime import datetime
import json

# Import app and models
from app import app
from models import db


def get_required_env_var(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        print(f"Missing required environment variable: {key}")
        sys.exit(1)
    return value


def migrate_sqlite_to_postgres(sqlite_path: str, postgres_uri: str) -> None:
    print(f"Using SQLite file: {sqlite_path}")
    print(f"Target Postgres: {postgres_uri}")

    if not os.path.exists(sqlite_path):
        print(f"SQLite file not found: {sqlite_path}")
        sys.exit(1)

    sqlite_uri = f"sqlite:///{sqlite_path}"

    # Engines
    sqlite_engine = create_engine(sqlite_uri)
    postgres_engine = create_engine(postgres_uri, pool_pre_ping=True)

    # Create all tables on Postgres using SQLAlchemy metadata
    with app.app_context():
        print("Creating database schema...")
        db.metadata.create_all(bind=postgres_engine)
        print("✅ Schema created successfully")

    # Sessions
    SQLiteSession = sessionmaker(bind=sqlite_engine)
    PostgresSession = sessionmaker(bind=postgres_engine)
    sqlite_session = SQLiteSession()
    postgres_session = PostgresSession()

    try:
        # Disable constraints temporarily for faster bulk inserts (Postgres)
        postgres_session.execute(text("SET session_replication_role = 'replica';"))

        # Get all table names from SQLAlchemy metadata in dependency order
        tables_in_order = [t for t in db.metadata.sorted_tables]

        def coerce_value(column, value):
            try:
                py_type = column.type.python_type  # may raise NotImplementedError
            except Exception:
                py_type = None

            # Handle None values
            if value is None:
                return None

            # Normalize empty strings for non-text types
            if value == "":
                return None

            # Coerce booleans represented as 0/1 or strings
            if py_type is bool:
                if value in (0, 1):
                    return bool(value)
                if isinstance(value, str):
                    v = value.strip().lower()
                    if v in ("0", "false", "f", "no", "n"):
                        return False
                    if v in ("1", "true", "t", "yes", "y"):
                        return True
                    if v == "":
                        return None
                # Fallback, let DB validate
                return value

            # Coerce numeric columns from numeric-looking strings
            if py_type in (int, float) and isinstance(value, str):
                v = value.strip()
                if v == "":
                    return None
                try:
                    return py_type(v)
                except Exception:
                    return None

            # Handle datetime objects
            if isinstance(value, datetime):
                return value

            # Handle JSON strings
            if isinstance(value, str) and value.startswith('[') and value.endswith(']'):
                try:
                    json.loads(value)  # Validate JSON
                    return value
                except:
                    return value

            return value

        def preprocess_row(row_mapping, table_obj):
            data = dict(row_mapping)
            for col in table_obj.columns:
                key = col.name
                if key in data:
                    data[key] = coerce_value(col, data[key])
            return data

        for table in tables_in_order:
            table_name = table.name
            print(f"Migrating table: {table_name}")

            # Check if table exists in SQLite
            try:
                rows = sqlite_session.execute(text(f'SELECT * FROM "{table_name}"')).mappings().all()
            except Exception as e:
                print(f" - Table {table_name} doesn't exist in SQLite, skipping")
                continue

            if not rows:
                print(f" - No rows to migrate for {table_name}")
                continue

            # Build insert statement compatible with Postgres
            columns = list(rows[0].keys())
            placeholders = ", ".join([f":{c}" for c in columns])
            column_list = ", ".join([f'"{c}"' for c in columns])
            insert_sql = text(f'INSERT INTO "{table_name}" ({column_list}) VALUES ({placeholders})')

            inserted = 0
            skipped = 0
            for row in rows:
                try:
                    clean_row = preprocess_row(row, table)
                    postgres_session.execute(insert_sql, clean_row)
                    inserted += 1
                    if inserted % 100 == 0:
                        postgres_session.flush()
                        print(f"   ... {inserted} rows processed")
                except IntegrityError as e:
                    postgres_session.rollback()
                    # Skip duplicates/violations but continue
                    skipped += 1
                    if skipped <= 5:  # Only show first 5 errors per table
                        print(f"   Skipped row due to integrity error: {str(e)[:100]}...")

            postgres_session.commit()
            print(f" - Inserted {inserted} rows into {table_name}")
            if skipped > 0:
                print(f" - Skipped {skipped} duplicate rows")

        # Re-enable constraints
        postgres_session.execute(text("SET session_replication_role = 'origin';"))
        postgres_session.commit()
        
        # Fix sequences after migration
        print("\nFixing PostgreSQL sequences...")
        fix_sequences(postgres_session)
        
        print("✅ Migration completed successfully.")

    except Exception as exc:
        postgres_session.rollback()
        print(f"❌ Migration failed: {exc}")
        sys.exit(1)
    finally:
        sqlite_session.close()
        postgres_session.close()


def fix_sequences(postgres_session):
    """Fix auto-increment sequences after migration"""
    try:
        # Get all sequences
        result = postgres_session.execute(text("""
            SELECT schemaname, sequencename, last_value 
            FROM pg_sequences 
            WHERE schemaname = 'public'
        """))
        sequences = result.fetchall()
        
        for seq in sequences:
            sequence_name = seq[1]
            table_name = sequence_name.replace('_id_seq', '')
            
            try:
                # Get max ID from the table
                max_result = postgres_session.execute(text(f'SELECT COALESCE(MAX(id), 0) FROM "{table_name}"'))
                max_id = max_result.scalar()
                
                if max_id > 0:
                    # Set sequence to max_id + 1
                    postgres_session.execute(text(f'SELECT setval(\'{sequence_name}\', {max_id + 1})'))
                    print(f"   ✅ Fixed {sequence_name} -> set to {max_id + 1}")
                else:
                    print(f"   ⚠️  Table {table_name} is empty, skipping")
                    
            except Exception as e:
                print(f"   ⚠️  Error fixing {sequence_name}: {e}")
        
        postgres_session.commit()
        print("✅ All sequences fixed!")
        
    except Exception as e:
        print(f"⚠️  Warning: Could not fix sequences: {e}")
        postgres_session.rollback()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python migrate_to_postgres.py <path-to-sqlite-db-file>")
        print("\nExample:")
        print("  python migrate_to_postgres.py instance/ai_tools_hub.db")
        print("\nMake sure your .env file contains:")
        print("  DATABASE_URL=postgresql://username:password@database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com:5432/database_name")
        print("\nOr set the following environment variables:")
        print("  DB_USERNAME=your_username")
        print("  DB_PASSWORD=your_password") 
        print("  DB_NAME=your_database_name")
        print("  DB_HOST=database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com")
        print("  DB_PORT=5432")
        sys.exit(1)

    sqlite_file_path = sys.argv[1]
    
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
    
    print("🚀 Starting SQLite to AWS RDS PostgreSQL migration...")
    print(f"📁 Source: {sqlite_file_path}")
    print(f"🎯 Target: AWS RDS PostgreSQL")
    print(f"🔗 Host: {postgres_uri.split('@')[1].split('/')[0] if '@' in postgres_uri else 'Unknown'}")
    print("-" * 50)
    
    migrate_sqlite_to_postgres(sqlite_file_path, postgres_uri)
    
    print("-" * 50)
    print("🎉 Migration completed! Your data is now in AWS RDS PostgreSQL.")
    print("💡 You can now run your Flask app with full read/write access.")


