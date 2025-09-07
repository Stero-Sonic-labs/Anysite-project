# Google OAuth Setup Guide

This guide will help you set up Google Sign-In/Sign-Up for your AI Tools Hub application.

## Prerequisites

1. A Google account
2. Access to Google Cloud Console
3. Your Flask application running

## Step 1: Create Google OAuth Credentials

1. **Go to Google Cloud Console**
   - Visit [Google Cloud Console](https://console.cloud.google.com/)
   - Sign in with your Google account

2. **Create a New Project (if needed)**
   - Click on the project dropdown at the top
   - Click "New Project"
   - Enter a project name (e.g., "AI Tools Hub")
   - Click "Create"

3. **Enable Google+ API**
   - In the left sidebar, go to "APIs & Services" > "Library"
   - Search for "Google+ API" or "Google Identity"
   - Click on it and press "Enable"

4. **Create OAuth 2.0 Credentials**
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - If prompted, configure the OAuth consent screen first:
     - Choose "External" user type
     - Fill in the required fields:
       - App name: "AI Tools Hub"
       - User support email: Your email
       - Developer contact: Your email
     - Add your domain to authorized domains
     - Save and continue through the steps

5. **Configure OAuth Client**
   - Application type: "Web application"
   - Name: "AI Tools Hub Web Client"
   - Authorized JavaScript origins:
     - `http://localhost:5000` (for development)
     - `https://yourdomain.com` (for production)
   - Authorized redirect URIs:
     - `http://localhost:5000/callback/google` (for development)
     - `https://yourdomain.com/callback/google` (for production)
   - Click "Create"

6. **Copy Your Credentials**
   - Copy the Client ID and Client Secret
   - Keep these secure and never commit them to version control

## Step 2: Configure Environment Variables

Create a `.env` file in your project root (or set environment variables):

```bash
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your-google-client-id-here
GOOGLE_CLIENT_SECRET=your-google-client-secret-here

# Flask Configuration
SECRET_KEY=your-super-secret-key-here
```

## Step 3: Install Dependencies

The required packages are already added to `requirements.txt`. Install them:

```bash
pip install -r requirements.txt
```

## Step 4: Database Migration

Since we added a new `google_id` field to the User model, you need to update your database:

```bash
# Option 1: If you're using Flask-Migrate
flask db migrate -m "Add google_id to User model"
flask db upgrade

# Option 2: If you're not using migrations, the app will handle it automatically
# The new field is nullable, so existing users won't be affected
```

## Step 5: Test the Integration

1. **Start your Flask application:**
   ```bash
   python app.py
   ```

2. **Test Google Sign-In:**
   - Go to `http://localhost:5000/login`
   - Click "Continue with Google"
   - You should be redirected to Google's OAuth consent screen
   - After authorization, you should be redirected back to your app

## Features Implemented

### ✅ What's Working

1. **Google OAuth Integration**
   - Secure OAuth 2.0 flow with Google
   - Automatic user creation for new Google users
   - Account linking for existing users with same email
   - Proper error handling

2. **User Experience**
   - Seamless sign-in/sign-up with Google
   - Beautiful Google Sign-In buttons on login/register pages
   - Automatic redirect to dashboard after successful authentication

3. **Security**
   - Secure token handling
   - Proper session management
   - CSRF protection through Flask-Login

4. **Database Integration**
   - New `google_id` field in User model
   - Backward compatibility with existing users
   - Automatic username generation for Google users

### 🔧 Configuration Options

The Google OAuth is configured with these scopes:
- `openid` - For OpenID Connect
- `email` - To get user's email address
- `profile` - To get user's basic profile information

## Troubleshooting

### Common Issues

1. **"Invalid redirect URI" error**
   - Make sure your redirect URI in Google Console matches exactly: `http://localhost:5000/callback/google`
   - Check for trailing slashes or HTTP vs HTTPS mismatches

2. **"Client ID not found" error**
   - Verify your `GOOGLE_CLIENT_ID` environment variable is set correctly
   - Make sure there are no extra spaces or quotes

3. **"Access blocked" error**
   - Your app might be in testing mode in Google Console
   - Add your email to the test users list
   - Or publish your app (requires verification for production)

4. **Database errors**
   - Make sure the `google_id` field was added to your database
   - Check that existing users have `password_hash` set to allow nullable values

### Development vs Production

**Development:**
- Use `http://localhost:5000` for all URLs
- No need for domain verification
- Can use personal Google account for testing

**Production:**
- Use your actual domain (e.g., `https://yourdomain.com`)
- Domain must be verified in Google Console
- Consider app verification for better user trust

## Security Best Practices

1. **Environment Variables**
   - Never commit `.env` files to version control
   - Use different credentials for development and production
   - Rotate credentials regularly

2. **HTTPS in Production**
   - Always use HTTPS in production
   - Update redirect URIs to use HTTPS

3. **App Verification**
   - Consider getting your app verified by Google
   - This removes the "unverified app" warning for users

## Next Steps

1. **Customize User Experience**
   - Add Google profile picture support
   - Customize the OAuth consent screen
   - Add more OAuth providers (GitHub, Facebook, etc.)

2. **Enhanced Security**
   - Implement rate limiting
   - Add account linking/unlinking features
   - Add two-factor authentication

3. **Analytics**
   - Track OAuth vs traditional sign-ups
   - Monitor authentication success rates

## Support

If you encounter any issues:

1. Check the Flask application logs for detailed error messages
2. Verify your Google Console configuration
3. Test with a fresh browser session/incognito mode
4. Ensure all environment variables are properly set

The Google OAuth integration is now ready to use! Users can sign in or sign up using their Google accounts seamlessly.
