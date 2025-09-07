# 📤 Upload SQLite Database to AWS EC2 Guide

## 🎯 Overview

You want to upload your existing SQLite database file (`instance/ai_tools_hub.db`) to AWS EC2 and use it directly there. Here are the best methods to do this.

## 📁 Your Current Database

I can see you have:
- `instance/ai_tools_hub.db` - Your main database
- `instance/ai_tools_hub_backup_20250907_124304.db` - A backup
- `instance/site.db` - Another database file

## 🚀 Method 1: Direct Upload (Recommended for Quick Setup)

### Step 1: Prepare Your Database File

```bash
# Navigate to your project directory
cd E:\anysite_hub

# Check the size of your database
ls -la instance/ai_tools_hub.db

# Create a compressed backup for faster upload
tar -czf ai_tools_hub_database.tar.gz instance/ai_tools_hub.db
```

### Step 2: Upload to EC2

#### Option A: Using SCP (Secure Copy)
```bash
# Upload the database file to your EC2 instance
scp -i your-key.pem instance/ai_tools_hub.db ubuntu@your-ec2-ip:/opt/ai-tools-hub/

# Or upload the compressed version
scp -i your-key.pem ai_tools_hub_database.tar.gz ubuntu@your-ec2-ip:/opt/ai-tools-hub/
```

#### Option B: Using SFTP
```bash
# Connect to your EC2 instance
sftp -i your-key.pem ubuntu@your-ec2-ip

# Navigate to the application directory
cd /opt/ai-tools-hub

# Upload the database file
put instance/ai_tools_hub.db

# Exit SFTP
exit
```

#### Option C: Using AWS S3 (Recommended for Large Files)
```bash
# Upload to S3 first
aws s3 cp instance/ai_tools_hub.db s3://your-bucket-name/ai_tools_hub.db

# Then download on EC2
aws s3 cp s3://your-bucket-name/ai_tools_hub.db /opt/ai-tools-hub/ai_tools_hub.db
```

### Step 3: Set Up on EC2

```bash
# SSH into your EC2 instance
ssh -i your-key.pem ubuntu@your-ec2-ip

# Navigate to application directory
cd /opt/ai-tools-hub

# If you uploaded a compressed file, extract it
tar -xzf ai_tools_hub_database.tar.gz

# Set proper permissions
sudo chown ubuntu:ubuntu ai_tools_hub.db
chmod 644 ai_tools_hub.db

# Create data directory (if using SQLite)
mkdir -p data
mv ai_tools_hub.db data/

# Update your .env file to use SQLite
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
SECRET_KEY=your-super-secret-production-key-here
FLASK_ENV=production
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
EOF
```

## 🔄 Method 2: Migration to PostgreSQL (Recommended for Production)

### Step 1: Upload Database File
```bash
# Upload your SQLite database
scp -i your-key.pem instance/ai_tools_hub.db ubuntu@your-ec2-ip:/opt/ai-tools-hub/
```

### Step 2: Set Up PostgreSQL
```bash
# SSH into EC2
ssh -i your-key.pem ubuntu@your-ec2-ip

# Install PostgreSQL
sudo apt update
sudo apt install postgresql postgresql-contrib -y

# Start PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Create database and user
sudo -u postgres psql
CREATE DATABASE ai_tools_hub;
CREATE USER ai_user WITH PASSWORD 'YourSecurePassword123!';
GRANT ALL PRIVILEGES ON DATABASE ai_tools_hub TO ai_user;
\q
```

### Step 3: Run Migration
```bash
cd /opt/ai-tools-hub

# Set up environment
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=postgresql://ai_user:YourSecurePassword123!@localhost:5432/ai_tools_hub
SECRET_KEY=your-super-secret-production-key-here
FLASK_ENV=production
EOF

# Install dependencies
pip install psycopg2-binary

# Run migration
python migrate_to_postgres.py
```

## 🛠️ Method 3: Automated Upload Script

Create an upload script to automate the process:

### Create `upload_database.sh`
```bash
#!/bin/bash

# Database Upload Script for AWS EC2
# Usage: ./upload_database.sh your-key.pem your-ec2-ip

set -e

KEY_FILE=$1
EC2_IP=$2
EC2_USER="ubuntu"
APP_DIR="/opt/ai-tools-hub"

if [ -z "$KEY_FILE" ] || [ -z "$EC2_IP" ]; then
    echo "Usage: $0 <key-file> <ec2-ip>"
    echo "Example: $0 my-key.pem 54.123.45.67"
    exit 1
fi

echo "🚀 Uploading database to AWS EC2..."

# Check if database file exists
if [ ! -f "instance/ai_tools_hub.db" ]; then
    echo "❌ Database file not found at instance/ai_tools_hub.db"
    exit 1
fi

# Check if key file exists
if [ ! -f "$KEY_FILE" ]; then
    echo "❌ Key file not found: $KEY_FILE"
    exit 1
fi

# Create compressed backup
echo "📦 Creating compressed backup..."
tar -czf ai_tools_hub_database.tar.gz instance/ai_tools_hub.db

# Upload to EC2
echo "📤 Uploading to EC2..."
scp -i "$KEY_FILE" ai_tools_hub_database.tar.gz "$EC2_USER@$EC2_IP:/tmp/"

# Extract and set up on EC2
echo "🔧 Setting up on EC2..."
ssh -i "$KEY_FILE" "$EC2_USER@$EC2_IP" << EOF
    # Create application directory if it doesn't exist
    sudo mkdir -p $APP_DIR
    sudo chown $EC2_USER:$EC2_USER $APP_DIR
    cd $APP_DIR
    
    # Extract database
    tar -xzf /tmp/ai_tools_hub_database.tar.gz
    
    # Create data directory
    mkdir -p data
    mv instance/ai_tools_hub.db data/
    
    # Set permissions
    chmod 644 data/ai_tools_hub.db
    
    # Create .env file
    cat > .env << EOL
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
FLASK_ENV=production
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
EOL
    
    # Clean up
    rm /tmp/ai_tools_hub_database.tar.gz
    
    echo "✅ Database setup completed!"
    echo "📁 Database location: $APP_DIR/data/ai_tools_hub.db"
    echo "⚙️  Configuration: $APP_DIR/.env"
EOF

# Clean up local files
rm ai_tools_hub_database.tar.gz

echo "🎉 Database upload completed successfully!"
echo "🔗 Next steps:"
echo "   1. SSH into your EC2: ssh -i $KEY_FILE $EC2_USER@$EC2_IP"
echo "   2. Navigate to app: cd $APP_DIR"
echo "   3. Install dependencies: pip install -r requirements.txt"
echo "   4. Test application: python app.py"
```

### Make it executable and run:
```bash
chmod +x upload_database.sh
./upload_database.sh your-key.pem your-ec2-ip
```

## 🔧 Method 4: Using Git (For Small Databases)

If your database is small (< 100MB), you can include it in your Git repository:

```bash
# Add database to git (not recommended for large files)
git add instance/ai_tools_hub.db
git commit -m "Add database file"
git push origin main

# On EC2, pull the repository
git pull origin main
```

## 📊 Database Size Considerations

### Check your database size:
```bash
# Check database file size
ls -lh instance/ai_tools_hub.db

# Check database contents
sqlite3 instance/ai_tools_hub.db "SELECT name FROM sqlite_master WHERE type='table';"
sqlite3 instance/ai_tools_hub.db "SELECT COUNT(*) FROM user;"
sqlite3 instance/ai_tools_hub.db "SELECT COUNT(*) FROM tool;"
```

### Size-based recommendations:
- **< 10MB**: Direct upload via SCP/SFTP
- **10-100MB**: Compress first, then upload
- **> 100MB**: Use AWS S3 or migrate to PostgreSQL

## 🚨 Important Considerations

### 1. Database Location on EC2
```bash
# Recommended structure
/opt/ai-tools-hub/
├── app.py
├── models.py
├── requirements.txt
├── .env
├── data/
│   └── ai_tools_hub.db
└── logs/
```

### 2. Permissions
```bash
# Set proper permissions
sudo chown -R ubuntu:ubuntu /opt/ai-tools-hub
chmod 644 /opt/ai-tools-hub/data/ai_tools_hub.db
chmod 600 /opt/ai-tools-hub/.env
```

### 3. Backup Strategy
```bash
# Create backup script on EC2
cat > /opt/ai-tools-hub/backup_db.sh << EOF
#!/bin/bash
DATE=\$(date +%Y%m%d_%H%M%S)
cp /opt/ai-tools-hub/data/ai_tools_hub.db /opt/ai-tools-hub/backups/ai_tools_hub_\$DATE.db
find /opt/ai-tools-hub/backups/ -name "*.db" -mtime +7 -delete
EOF

chmod +x /opt/ai-tools-hub/backup_db.sh
```

## 🎯 Quick Start Commands

### For immediate setup:
```bash
# 1. Upload database
scp -i your-key.pem instance/ai_tools_hub.db ubuntu@your-ec2-ip:/opt/ai-tools-hub/data/

# 2. SSH and configure
ssh -i your-key.pem ubuntu@your-ec2-ip
cd /opt/ai-tools-hub

# 3. Create .env
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
FLASK_ENV=production
EOF

# 4. Install and run
pip install -r requirements.txt
python app.py
```

## 🔍 Verification

After upload, verify everything works:

```bash
# Check database file
ls -la /opt/ai-tools-hub/data/ai_tools_hub.db

# Test database connection
python3 -c "
import sqlite3
conn = sqlite3.connect('/opt/ai-tools-hub/data/ai_tools_hub.db')
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM user')
print(f'Users: {cursor.fetchone()[0]}')
cursor.execute('SELECT COUNT(*) FROM tool')
print(f'Tools: {cursor.fetchone()[0]}')
conn.close()
print('Database connection successful!')
"

# Test application
python3 -c "
from app import app
print('Application imports successful!')
"
```

## 🎉 Next Steps

1. **Upload your database** using one of the methods above
2. **Configure your application** with proper environment variables
3. **Test the application** to ensure everything works
4. **Set up production deployment** using the deployment script
5. **Configure domain and SSL** for production use

Your database will be ready to use on AWS EC2! 🚀
