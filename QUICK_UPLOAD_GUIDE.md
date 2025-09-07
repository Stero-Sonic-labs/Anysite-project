# 🚀 Quick Database Upload Guide

## 📤 Upload Your SQLite Database to AWS EC2

### Method 1: Direct SCP Upload (Fastest)

```bash
# 1. Upload your database file
scp -i your-key.pem instance/ai_tools_hub.db ubuntu@your-ec2-ip:/opt/ai-tools-hub/data/

# 2. SSH into your EC2 instance
ssh -i your-key.pem ubuntu@your-ec2-ip

# 3. Navigate to your app directory
cd /opt/ai-tools-hub

# 4. Create data directory if it doesn't exist
mkdir -p data

# 5. Move database to data directory (if not already there)
mv ai_tools_hub.db data/

# 6. Set proper permissions
chmod 644 data/ai_tools_hub.db

# 7. Create .env file
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
FLASK_ENV=production
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here
EOF

# 8. Install dependencies
pip install -r requirements.txt

# 9. Test your application
python app.py
```

### Method 2: Using the Automated Script

```bash
# 1. Make the script executable
chmod +x upload_database.sh

# 2. Run the upload script
./upload_database.sh your-key.pem your-ec2-ip

# Example:
# ./upload_database.sh my-key.pem 54.123.45.67
```

### Method 3: Compressed Upload (For Large Files)

```bash
# 1. Create compressed backup
tar -czf ai_tools_hub_database.tar.gz instance/ai_tools_hub.db

# 2. Upload compressed file
scp -i your-key.pem ai_tools_hub_database.tar.gz ubuntu@your-ec2-ip:/tmp/

# 3. SSH and extract
ssh -i your-key.pem ubuntu@your-ec2-ip
cd /opt/ai-tools-hub
tar -xzf /tmp/ai_tools_hub_database.tar.gz
mv instance/ai_tools_hub.db data/
rm /tmp/ai_tools_hub_database.tar.gz
```

## 🔧 Quick Setup Commands

### On Your Local Machine:
```bash
# Check database size
ls -lh instance/ai_tools_hub.db

# Upload database
scp -i your-key.pem instance/ai_tools_hub.db ubuntu@your-ec2-ip:/opt/ai-tools-hub/data/
```

### On Your EC2 Instance:
```bash
# Navigate to app directory
cd /opt/ai-tools-hub

# Create .env file
cat > .env << EOF
SQLALCHEMY_DATABASE_URI=sqlite:////opt/ai-tools-hub/data/ai_tools_hub.db
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
FLASK_ENV=production
EOF

# Install dependencies
pip install -r requirements.txt

# Test application
python app.py
```

## ✅ Verification

```bash
# Check if database file exists
ls -la /opt/ai-tools-hub/data/ai_tools_hub.db

# Test database connection
sqlite3 /opt/ai-tools-hub/data/ai_tools_hub.db "SELECT COUNT(*) FROM user;"

# Test application
python3 -c "from app import app; print('App imports successfully!')"
```

## 🎯 Your Database File

Your database is located at: `instance/ai_tools_hub.db`

**File size check:**
```bash
ls -lh instance/ai_tools_hub.db
```

## 🚨 Important Notes

1. **Replace placeholders:**
   - `your-key.pem` → Your actual EC2 key file
   - `your-ec2-ip` → Your actual EC2 IP address
   - Update Google OAuth credentials in .env if using OAuth

2. **Security:**
   - Set proper permissions: `chmod 400 your-key.pem`
   - Keep your .env file secure: `chmod 600 .env`

3. **Database location on EC2:**
   - Final location: `/opt/ai-tools-hub/data/ai_tools_hub.db`
   - Configuration: `/opt/ai-tools-hub/.env`

## 🎉 You're Ready!

After uploading, your database will be ready to use on AWS EC2 with your existing data intact!
