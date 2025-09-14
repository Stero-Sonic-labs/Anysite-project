# AWS RDS PostgreSQL Migration Setup Guide

## Prerequisites

1. **AWS RDS PostgreSQL Instance**: You have an RDS instance at `database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com`
2. **Database Credentials**: Username, password, and database name for your RDS instance
3. **Network Access**: Ensure your IP is whitelisted in the RDS security group

## Environment Configuration

Create a `.env` file in your project root with the following variables:

```bash
# Option 1: Use full DATABASE_URL
DATABASE_URL=postgresql://username:password@database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com:5432/database_name

# Option 2: Use individual components (recommended for security)
DB_USERNAME=your_username_here
DB_PASSWORD=your_password_here
DB_NAME=your_database_name_here
DB_HOST=database-1.ccrs06igaa8i.us-east-1.rds.amazonaws.com
DB_PORT=5432

# Flask Configuration
SECRET_KEY=your-secret-key-here
FLASK_ENV=development

# Google OAuth (if using)
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
```

## Migration Steps

1. **Install Dependencies** (if not already installed):
   ```bash
   pip install psycopg2-binary python-dotenv
   ```

2. **Set Environment Variables**:
   - Copy the template above to `.env`
   - Replace the placeholder values with your actual AWS RDS credentials

3. **Run Migration**:
   ```bash
   python migrate_to_postgres.py instance/ai_tools_hub.db
   ```

4. **Verify Migration**:
   - Check the migration output for any errors
   - Verify data integrity in your AWS RDS instance

## Security Notes

- Never commit your `.env` file to version control
- Use strong passwords for your RDS instance
- Ensure your RDS security group only allows connections from trusted IPs
- Consider using AWS IAM database authentication for enhanced security

## Troubleshooting

### Connection Issues
- Verify your IP is whitelisted in the RDS security group
- Check that the database name, username, and password are correct
- Ensure the RDS instance is running and accessible

### Migration Errors
- Check the migration logs for specific error messages
- Verify that the source SQLite database exists and is accessible
- Ensure the target PostgreSQL database has sufficient permissions

### Performance
- For large databases, consider running the migration during off-peak hours
- Monitor RDS performance metrics during migration
- Consider using RDS read replicas for read-heavy workloads after migration
