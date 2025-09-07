# Database Setup Guide for AWS EC2 Deployment

## Current Setup
Your application currently uses SQLite: `sqlite:///ai_tools_hub.db`

## Option 1: AWS RDS PostgreSQL (Recommended)

### 1. Create RDS Instance

#### Via AWS Console:
1. Go to RDS in AWS Console
2. Click "Create database"
3. Choose "PostgreSQL"
4. Select "Free tier" for development or appropriate instance class
5. Configure:
   - DB instance identifier: `ai-tools-hub-db`
   - Master username: `admin`
   - Master password: `YourSecurePassword123!`
   - DB name: `ai_tools_hub`
   - VPC: Your EC2 VPC
   - Security group: Allow PostgreSQL (port 5432) from your EC2 security group

#### Via AWS CLI:
```bash
aws rds create-db-instance \
    --db-instance-identifier ai-tools-hub-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username admin \
    --master-user-password YourSecurePassword123! \
    --allocated-storage 20 \
    --vpc-security-group-ids sg-xxxxxxxxx \
    --db-subnet-group-name your-subnet-group \
    --backup-retention-period 7 \
    --storage-encrypted
```

### 2. Update Application Configuration

#### Create `.env` file on EC2:
```bash
# Database Configuration
SQLALCHEMY_DATABASE_URI=postgresql://admin:YourSecurePassword123!@ai-tools-hub-db.xxxxxxxxx.us-east-1.rds.amazonaws.com:5432/ai_tools_hub

# Flask Configuration
SECRET_KEY=your-super-secret-production-key-here
FLASK_ENV=production

# Google OAuth (if using)
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
```

#### Update requirements.txt:
```txt
Flask==2.3.3
Flask-SQLAlchemy==3.0.5
Flask-Login==0.6.3
Flask-Compress==1.13
Werkzeug==2.3.7
SQLAlchemy==2.0.21
Jinja2==3.1.2
MarkupSafe==2.1.3
itsdangerous==2.1.2
click==8.1.7
blinker==1.6.3
Authlib==1.2.1
requests-oauthlib==1.3.1
python-dotenv==1.0.0
psycopg2-binary==2.9.7
gunicorn==21.2.0
```

### 3. Database Migration Script

Create `migrate_to_postgres.py`:
```python
import os
import sqlite3
import psycopg2
from sqlalchemy import create_engine, text
from models import db, User, Tool, Prompt, Post, Category, ToolBookmark, PromptBookmark, ToolVote, PromptVote, PostVote, FollowedCategory, UserActivity, UserNotification, PromptLike, PostLike, ToolReview, PostComment, CommentLike, ToolCategory
from app import app

def migrate_from_sqlite_to_postgres():
    """Migrate data from SQLite to PostgreSQL"""
    
    # SQLite connection
    sqlite_conn = sqlite3.connect('ai_tools_hub.db')
    sqlite_cursor = sqlite_conn.cursor()
    
    # PostgreSQL connection
    postgres_uri = os.environ.get('SQLALCHEMY_DATABASE_URI')
    if not postgres_uri:
        print("Please set SQLALCHEMY_DATABASE_URI environment variable")
        return
    
    engine = create_engine(postgres_uri)
    
    with app.app_context():
        # Create all tables in PostgreSQL
        db.create_all()
        
        # Migrate data table by table
        tables = [
            'user', 'category', 'tool', 'prompt', 'post',
            'tool_category', 'tool_bookmark', 'prompt_bookmark',
            'tool_vote', 'prompt_vote', 'post_vote', 'followed_category',
            'user_activity', 'user_notification', 'prompt_like',
            'post_like', 'tool_review', 'post_comment', 'comment_like'
        ]
        
        for table in tables:
            try:
                # Get all data from SQLite
                sqlite_cursor.execute(f"SELECT * FROM {table}")
                rows = sqlite_cursor.fetchall()
                
                if rows:
                    # Get column names
                    column_names = [description[0] for description in sqlite_cursor.description]
                    
                    # Insert into PostgreSQL
                    for row in rows:
                        columns = ', '.join(column_names)
                        placeholders = ', '.join(['%s'] * len(row))
                        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
                        
                        with engine.connect() as conn:
                            conn.execute(text(query), row)
                            conn.commit()
                    
                    print(f"Migrated {len(rows)} rows from {table}")
                
            except Exception as e:
                print(f"Error migrating {table}: {e}")
    
    sqlite_conn.close()
    print("Migration completed!")

if __name__ == "__main__":
    migrate_from_sqlite_to_postgres()
```

### 4. Deployment Script

Create `deploy.sh`:
```bash
#!/bin/bash

# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install python3 python3-pip python3-venv -y

# Install PostgreSQL client (for testing connection)
sudo apt install postgresql-client -y

# Create application directory
sudo mkdir -p /opt/ai-tools-hub
sudo chown $USER:$USER /opt/ai-tools-hub
cd /opt/ai-tools-hub

# Clone your repository
git clone https://github.com/yourusername/ai-tools-hub.git .

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=postgresql://admin:YourSecurePassword123!@ai-tools-hub-db.xxxxxxxxx.us-east-1.rds.amazonaws.com:5432/ai_tools_hub
SECRET_KEY=your-super-secret-production-key-here
FLASK_ENV=production
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
EOF

# Run migration
python migrate_to_postgres.py

# Test the application
python app.py

# Install and configure Gunicorn
pip install gunicorn

# Create Gunicorn service file
sudo tee /etc/systemd/system/ai-tools-hub.service > /dev/null << EOF
[Unit]
Description=AI Tools Hub Gunicorn Application
After=network.target

[Service]
User=$USER
Group=$USER
WorkingDirectory=/opt/ai-tools-hub
Environment="PATH=/opt/ai-tools-hub/venv/bin"
ExecStart=/opt/ai-tools-hub/venv/bin/gunicorn --workers 3 --bind 0.0.0.0:8000 app:app
ExecReload=/bin/kill -s HUP \$MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable ai-tools-hub
sudo systemctl start ai-tools-hub

# Install and configure Nginx
sudo apt install nginx -y

# Create Nginx configuration
sudo tee /etc/nginx/sites-available/ai-tools-hub > /dev/null << EOF
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static {
        alias /opt/ai-tools-hub/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Enable the site
sudo ln -s /etc/nginx/sites-available/ai-tools-hub /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

echo "Deployment completed! Your application should be running on http://your-domain.com"
```

## Option 2: Self-Managed PostgreSQL on EC2

### 1. Install PostgreSQL on EC2:
```bash
# Update system
sudo apt update

# Install PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# Start and enable PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Switch to postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE ai_tools_hub;
CREATE USER ai_user WITH PASSWORD 'YourSecurePassword123!';
GRANT ALL PRIVILEGES ON DATABASE ai_tools_hub TO ai_user;
\q
```

### 2. Configure PostgreSQL:
```bash
# Edit postgresql.conf
sudo nano /etc/postgresql/14/main/postgresql.conf

# Uncomment and modify:
listen_addresses = 'localhost'

# Edit pg_hba.conf
sudo nano /etc/postgresql/14/main/pg_hba.conf

# Add line for local connections:
local   ai_tools_hub    ai_user    md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

### 3. Update .env file:
```bash
SQLALCHEMY_DATABASE_URI=postgresql://ai_user:YourSecurePassword123!@localhost:5432/ai_tools_hub
```

## Option 3: Keep SQLite (Not Recommended for Production)

If you want to keep SQLite for simplicity:

### 1. Create data directory:
```bash
sudo mkdir -p /opt/ai-tools-hub/data
sudo chown $USER:$USER /opt/ai-tools-hub/data
```

### 2. Update .env:
```bash
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
```

### 3. Set up regular backups:
```bash
# Create backup script
cat > /opt/ai-tools-hub/backup_db.sh << EOF
#!/bin/bash
DATE=\$(date +%Y%m%d_%H%M%S)
cp /opt/ai-tools-hub/data/ai_tools_hub.db /opt/ai-tools-hub/backups/ai_tools_hub_\$DATE.db
# Keep only last 7 days of backups
find /opt/ai-tools-hub/backups/ -name "ai_tools_hub_*.db" -mtime +7 -delete
EOF

chmod +x /opt/ai-tools-hub/backup_db.sh

# Add to crontab for daily backups
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/ai-tools-hub/backup_db.sh") | crontab -
```

## Security Considerations

### 1. Database Security:
- Use strong passwords
- Enable SSL/TLS connections
- Restrict database access to application servers only
- Regular security updates

### 2. Application Security:
- Use environment variables for sensitive data
- Enable HTTPS with SSL certificates
- Set up proper firewall rules
- Regular application updates

### 3. Backup Strategy:
- Automated daily backups
- Test restore procedures
- Store backups in different AWS regions
- Monitor backup success/failure

## Monitoring and Maintenance

### 1. Database Monitoring:
```bash
# Install monitoring tools
pip install psutil

# Create monitoring script
cat > /opt/ai-tools-hub/monitor_db.py << EOF
import psutil
import psycopg2
import os
from datetime import datetime

def check_database_health():
    try:
        # Check database connection
        conn = psycopg2.connect(os.environ['SQLALCHEMY_DATABASE_URI'])
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        conn.close()
        
        print(f"{datetime.now()}: Database connection OK")
        return True
    except Exception as e:
        print(f"{datetime.now()}: Database connection FAILED - {e}")
        return False

if __name__ == "__main__":
    check_database_health()
EOF
```

### 2. Log Management:
```bash
# Set up log rotation
sudo tee /etc/logrotate.d/ai-tools-hub > /dev/null << EOF
/opt/ai-tools-hub/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 $USER $USER
}
EOF
```

## Cost Optimization

### 1. RDS Cost Optimization:
- Use t3.micro for development
- Enable automated backups only if needed
- Use single-AZ for non-critical applications
- Monitor storage usage

### 2. EC2 Cost Optimization:
- Use t3.micro or t3.small instances
- Enable CloudWatch monitoring
- Set up auto-scaling if needed
- Use spot instances for non-critical workloads

## Troubleshooting

### Common Issues:

1. **Connection Refused:**
   - Check security groups
   - Verify database is running
   - Check connection string

2. **Permission Denied:**
   - Verify user permissions
   - Check pg_hba.conf settings

3. **Migration Errors:**
   - Check data types compatibility
   - Verify foreign key constraints
   - Test with small dataset first

### Useful Commands:
```bash
# Check database status
sudo systemctl status postgresql

# View database logs
sudo tail -f /var/log/postgresql/postgresql-14-main.log

# Connect to database
psql -h localhost -U ai_user -d ai_tools_hub

# Check application logs
sudo journalctl -u ai-tools-hub -f

# Test database connection
python -c "import psycopg2; print('Connection OK')"
```
