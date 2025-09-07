# Google OAuth Troubleshooting Guide

## The Error You're Seeing

```
requests.exceptions.HTTPError: 404 Client Error: Not Found for url: https://accounts.google.com/.well-known/openid_configuration
```

This error occurs because the Google OAuth credentials are not properly configured.

## Quick Fix Steps

### 1. Install Required Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Google OAuth Credentials

**Option A: Create a .env file (Recommended)**
1. Create a file named `.env` in your project root directory
2. Add the following content:
```bash
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your-actual-google-client-id-here
GOOGLE_CLIENT_SECRET=your-actual-google-client-secret-here

# Flask Configuration
SECRET_KEY=your-super-secret-key-here
```

**Option B: Set Environment Variables Directly**

**Windows (PowerShell):**
```powershell
$env:GOOGLE_CLIENT_ID="your-actual-google-client-id-here"
$env:GOOGLE_CLIENT_SECRET="your-actual-google-client-secret-here"
$env:SECRET_KEY="your-super-secret-key-here"
```

**Windows (Command Prompt):**
```cmd
set GOOGLE_CLIENT_ID=your-actual-google-client-id-here
set GOOGLE_CLIENT_SECRET=your-actual-google-client-secret-here
set SECRET_KEY=your-super-secret-key-here
```

**Linux/Mac:**
```bash
export GOOGLE_CLIENT_ID="your-actual-google-client-id-here"
export GOOGLE_CLIENT_SECRET="your-actual-google-client-secret-here"
export SECRET_KEY="your-super-secret-key-here"
```

### 3. Get Your Google OAuth Credentials

If you don't have Google OAuth credentials yet:

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com/
   - Sign in with your Google account

2. **Create or Select a Project**
   - Create a new project or select an existing one

3. **Enable Google+ API**
   - Go to "APIs & Services" > "Library"
   - Search for "Google+ API" or "Google Identity"
   - Click on it and press "Enable"

4. **Create OAuth 2.0 Credentials**
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - If prompted, configure the OAuth consent screen first

5. **Configure OAuth Client**
   - Application type: "Web application"
   - Name: "AI Tools Hub Web Client"
   - Authorized JavaScript origins: `http://localhost:5000`
   - Authorized redirect URIs: `http://localhost:5000/callback/google`
   - Click "Create"

6. **Copy Your Credentials**
   - Copy the Client ID and Client Secret
   - Replace the placeholder values in your `.env` file

### 4. Test the Configuration

Run the setup helper script:
```bash
python setup_google_oauth.py
```

This will check if your credentials are properly configured.

### 5. Start Your Application

```bash
python app.py
```

You should see:
```
✅ Loaded environment variables from .env file
✅ Google OAuth configured successfully
🚀 Starting AI Tools Hub...
```

## Common Issues and Solutions

### Issue 1: "Google OAuth is not configured"
**Solution:** Make sure your `.env` file exists and contains valid credentials (not the placeholder values).

### Issue 2: "Invalid redirect URI"
**Solution:** In Google Cloud Console, make sure your redirect URI is exactly: `http://localhost:5000/callback/google`

### Issue 3: "Access blocked" or "App not verified"
**Solution:** 
- Add your email to the test users list in Google Cloud Console
- Or publish your app (requires verification for production)

### Issue 4: Still getting 404 errors
**Solution:** 
1. Check your internet connection
2. Verify the credentials are correct (no extra spaces, quotes, etc.)
3. Make sure you're using the correct project in Google Cloud Console

## Testing the Integration

1. **Start your app:** `python app.py`
2. **Go to:** `http://localhost:5000/login`
3. **Click:** "Continue with Google"
4. **You should be redirected to Google's OAuth consent screen**

## Security Notes

- Never commit your `.env` file to version control
- Use different credentials for development and production
- Keep your Client Secret secure

## Still Having Issues?

1. Check the Flask application logs for detailed error messages
2. Verify your Google Console configuration matches exactly
3. Test with a fresh browser session/incognito mode
4. Make sure all environment variables are properly set

The error you're seeing is simply because the Google OAuth credentials aren't configured yet. Once you set them up following the steps above, the Google Sign-In will work perfectly!
