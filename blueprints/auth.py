"""
Auth Blueprint for AnySite Hub
==============================
Handles user authentication: login, register, logout, password reset, email verification.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User
from validators import validate_email, validate_password, validate_username
from decorators import email_verified_required
from datetime import datetime

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login route"""
    if request.method == 'POST':
        login_identifier = request.form.get('username')  # Can be username or email
        password = request.form.get('password')
        
        if not login_identifier or not password:
            return render_template('login.html', error='Please enter both username/email and password')
        
        # Try to find user by username first, then by email
        user = User.query.filter_by(username=login_identifier).first()
        if not user:
            user = User.query.filter_by(email=login_identifier).first()
        
        if user and user.password_hash and check_password_hash(user.password_hash, password):
            if not getattr(user, 'email_verified', False):
                try:
                    from app import send_verification_email
                    send_verification_email(user)
                except Exception as e:
                    current_app.logger.error(f"Resend verification failed: {e}")
                return render_template('login.html', 
                    error='Email not verified. We resent a verification link to your email.')
            
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        
        return render_template('login.html', error='Invalid username/email or password')
    
    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Validate inputs
        is_valid, error = validate_username(username)
        if not is_valid:
            return render_template('register.html', error=f'Username: {error}')
        
        is_valid, error = validate_email(email)
        if not is_valid:
            return render_template('register.html', error=f'Email: {error}')
        
        is_valid, error = validate_password(password)
        if not is_valid:
            return render_template('register.html', error=f'Password: {error}')
        
        # Check for existing user
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists')
        
        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already registered')
        
        # Create new user
        user = User(
            username=username,
            email=email.lower(),
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        
        # Send verification email
        try:
            from app import send_verification_email
            send_verification_email(user)
        except Exception as e:
            current_app.logger.error(f"Failed to send verification email: {e}")
        
        flash('Account created! Please check your email to verify your account.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout route"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/verify-email-required')
def verify_email_required():
    """Show page requesting email verification"""
    return render_template('verify_email_required.html')


@auth_bp.route('/verify-email/<token>')
def verify_email(token):
    """Verify user's email address with token"""
    try:
        from app import confirm_email_token
        data = confirm_email_token(token)
        
        if not data:
            flash('Verification link is invalid or expired.', 'error')
            return redirect(url_for('auth.login'))
        
        user = User.query.filter_by(id=data['user_id']).first()
        if not user or user.email != data['email']:
            flash('Invalid verification link.', 'error')
            return redirect(url_for('auth.login'))
        
        # Mark email as verified
        user.email_verified = True
        user.email_verified_at = datetime.utcnow()
        user.email_verification_token = None
        db.session.commit()
        
        flash('Email verified successfully! You can now log in.', 'success')
        return redirect(url_for('auth.login'))
    
    except Exception as e:
        current_app.logger.error(f"Email verification failed: {e}")
        flash('Verification failed. Please try again.', 'error')
        return redirect(url_for('auth.login'))


@auth_bp.route('/resend-verification', methods=['GET', 'POST'])
def resend_verification():
    """Resend email verification link"""
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            return render_template('resend_verification.html', error='Please enter your email')
        
        user = User.query.filter_by(email=email.lower()).first()
        
        if user and not user.email_verified:
            try:
                from app import send_verification_email
                send_verification_email(user)
                flash('Verification email sent! Please check your inbox.', 'success')
                return redirect(url_for('auth.login'))
            except Exception as e:
                current_app.logger.error(f"Resend verification failed: {e}")
                return render_template('resend_verification.html', 
                    error='Failed to send verification email. Please try again.')
        else:
            # Don't reveal if email exists or is already verified
            flash('If an account with that email exists and is not verified, a verification link has been sent.', 'info')
            return redirect(url_for('auth.login'))
    
    return render_template('resend_verification.html')
