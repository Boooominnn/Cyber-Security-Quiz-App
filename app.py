import os
import random
import string
import smtplib
import csv
import io
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, jsonify, request, render_template, redirect, url_for, session, flash, send_file
from pymongo import MongoClient, DESCENDING
from bson.objectid import ObjectId
from bson import json_util
from dotenv import load_dotenv
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "cyberguard_quiz")

# SMTP Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@cyberguard.com")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
users_col = db["users"]
scores_col = db["scores"]
badges_col = db["badges"]
leaderboard_col = db["leaderboard"]
admin_col = db["admins"]
admin_registrations_col = db["admin_registrations"]
# Use the correct collection name - "questions"
questions_col = db["questions"]

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["JSONIFY_PRETTYPRINT_REGULAR"] = True
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key-change-this-in-production")

# Preload badge definitions if not present
DEFAULT_BADGES = [
    {"_id": "novice-defender", "title": "Novice Defender", "desc": "Score 100 points", "criteria": {"total_score": 100}},
    {"_id": "malware-buster", "title": "Malware Buster", "desc": "Complete malware quiz", "criteria": {"completed_category": "malware"}},
    {"_id": "password-pro", "title": "Password Pro", "desc": "Score perfect on password quiz", "criteria": {"category_perfect": "password"}},
    {"_id": "cyber-guardian", "title": "Cyber Guardian", "desc": "Complete all quizzes with 90%+", "criteria": {"all_categories_90plus": True}}
]

def ensure_badges():
    for b in DEFAULT_BADGES:
        badges_col.update_one({"_id": b["_id"]}, {"$setOnInsert": b}, upsert=True)

ensure_badges()

# Check MongoDB connection
def check_mongo_connection():
    try:
        # Test connection
        client.admin.command('ping')
        print("✅ MongoDB connection successful")
        
        # Test database access
        db_names = client.list_database_names()
        print(f"📊 Available databases: {db_names}")
        
        if DB_NAME in db_names:
            print(f"✅ Database '{DB_NAME}' exists")
            collections = db.list_collection_names()
            print(f"📁 Collections: {collections}")
        else:
            print(f"❌ Database '{DB_NAME}' not found")
            
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")

check_mongo_connection()

# Verify questions are loaded
def verify_questions_loaded():
    try:
        count = questions_col.count_documents({})
        print(f"🔍 Questions in database: {count}")
        if count > 0:
            categories = questions_col.distinct("category")
            print(f"📊 Categories found: {categories}")
            for category in categories:
                cat_count = questions_col.count_documents({"category": category})
                print(f"   {category}: {cat_count} questions")
        return count
    except Exception as e:
        print(f"❌ Error verifying questions: {e}")
        return 0

# Initialize questions collection with sample data if empty
def initialize_questions():
    try:
        # Check if questions already exist
        existing_count = questions_col.count_documents({})
        if existing_count > 0:
            print(f"✅ Questions already exist in database: {existing_count} questions")
            verify_questions_loaded()
            return
        
        print("📥 Initializing sample questions...")
        sample_questions = [
            # Phishing Questions (10 questions)
            {
                "category": "phishing",
                "question": "What is the main goal of a phishing attack?",
                "options": {
                    "A": "To steal sensitive information",
                    "B": "To speed up your computer", 
                    "C": "To install antivirus software",
                    "D": "To provide software updates"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Phishing attacks aim to trick users into revealing sensitive information like passwords or credit card details.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "A phishing email often:",
                "options": {
                    "A": "Uses generic greetings like 'Dear Customer'",
                    "B": "Comes from official company addresses only", 
                    "C": "Contains no links or attachments",
                    "D": "Is always grammatically correct"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Phishing emails often use generic greetings because they're sent to many people at once.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "What should you do if you suspect an email is a phishing attempt?",
                "options": {
                    "A": "Click the link to confirm it's fake",
                    "B": "Reply and ask for clarification", 
                    "C": "Report it to your IT department or provider",
                    "D": "Ignore and delete all your emails"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Always report suspicious emails to your IT department - they can investigate and warn others.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "A legitimate organization will usually:",
                "options": {
                    "A": "Ask for your password via email",
                    "B": "Request personal info over insecure links", 
                    "C": "Provide official communication channels",
                    "D": "Use shortened URLs for security"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Legitimate organizations provide official communication channels and don't ask for sensitive info via email.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "Which of these is a sign of a phishing website?",
                "options": {
                    "A": "The site has a padlock symbol (HTTPS)",
                    "B": "Unusual domain name or misspellings", 
                    "C": "It matches the company's official domain",
                    "D": "It redirects to the secure site"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Phishing sites often use domains with misspellings or unusual names to mimic legitimate sites.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "What should you check before entering credentials online?",
                "options": {
                    "A": "The site design only",
                    "B": "The sender's name in email", 
                    "C": "The URL for correctness and HTTPS",
                    "D": "How fast the site loads"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Always verify the URL is correct and the connection is secure (HTTPS) before entering credentials.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "Phishing is mainly done through:",
                "options": {
                    "A": "Email and fake websites",
                    "B": "Physical mail only", 
                    "C": "Phone calls from friends",
                    "D": "Software updates"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Phishing primarily uses email and fake websites to trick users into revealing information.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "What's a common tactic used by phishing attackers?",
                "options": {
                    "A": "Creating urgency or fear",
                    "B": "Offering free security software", 
                    "C": "Fixing your device remotely",
                    "D": "Providing real-time support"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Phishing often creates urgency (e.g., 'Your account will be closed') to make you act without thinking.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "You should hover over links in emails to:",
                "options": {
                    "A": "Click them faster",
                    "B": "Preview the true destination URL", 
                    "C": "Report them to social media",
                    "D": "Change your password"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Hovering over links shows the actual URL destination, helping you spot fake links.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "phishing",
                "question": "Multi-factor authentication helps prevent phishing by:",
                "options": {
                    "A": "Making passwords unnecessary",
                    "B": "Adding another layer of verification", 
                    "C": "Disabling phishing emails",
                    "D": "Encrypting all messages"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "MFA adds an extra verification step, so even if phishers get your password, they can't access your account.",
                "created_at": datetime.now(),
                "created_by": "system"
            },

            # Malware Questions (10 questions)
            {
                "category": "malware",
                "question": "What is malware?",
                "options": {
                    "A": "Malicious software",
                    "B": "A backup tool",
                    "C": "A type of firewall", 
                    "D": "Cloud storage"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Malware is any software intentionally designed to cause damage to a computer, server, client, or computer network.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "Which malware encrypts your files and demands payment?",
                "options": {
                    "A": "Adware",
                    "B": "Ransomware", 
                    "C": "Spyware",
                    "D": "Rootkit"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Ransomware encrypts your files and demands payment (ransom) to restore access.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "How does a worm typically spread?",
                "options": {
                    "A": "Via self-replication across networks",
                    "B": "By physical theft", 
                    "C": "Only through email attachments",
                    "D": "Through system updates"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Worms are standalone malware that replicate themselves to spread to other computers.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "A Trojan Horse is:",
                "options": {
                    "A": "A disguised malicious program",
                    "B": "A network scanner", 
                    "C": "An antivirus",
                    "D": "A type of backup"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Trojans disguise themselves as legitimate software but contain malicious code.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "What does spyware do?",
                "options": {
                    "A": "Steals information",
                    "B": "Increases CPU speed", 
                    "C": "Encrypts the hard drive",
                    "D": "Blocks ads"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Spyware secretly monitors and collects user information without consent.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "Best defense against malware includes:",
                "options": {
                    "A": "Updating software",
                    "B": "Ignoring updates", 
                    "C": "Disabling antivirus",
                    "D": "Sharing passwords"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Regular software updates patch security vulnerabilities that malware exploits.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "Which is a sign of infection?",
                "options": {
                    "A": "Slower performance and unexpected pop-ups",
                    "B": "Faster downloads", 
                    "C": "Cleaner desktop",
                    "D": "Fewer email notifications"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Malware often consumes system resources, causing slowdowns and displaying unwanted pop-ups.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "What is a rootkit used for?",
                "options": {
                    "A": "Hide malicious activity",
                    "B": "Speed up the system", 
                    "C": "Encrypt files for backups",
                    "D": "Protect against DDoS"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Rootkits are designed to hide the existence of other malware from detection.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "Which practice reduces malware risk?",
                "options": {
                    "A": "Don't open unknown attachments",
                    "B": "Use the same password everywhere", 
                    "C": "Disable your firewall",
                    "D": "Click all popups"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Avoiding suspicious email attachments is a key defense against malware delivery.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "malware",
                "question": "Where can malware hide itself?",
                "options": {
                    "A": "In legitimate-looking apps",
                    "B": "Only on USB drives", 
                    "C": "Only in browsers",
                    "D": "Only on servers"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Malware can hide in seemingly legitimate software, files, or system areas.",
                "created_at": datetime.now(),
                "created_by": "system"
            },

            # Password Security Questions (10 questions)
            {
                "category": "password",
                "question": "What makes a strong password?",
                "options": {
                    "A": "Short and simple",
                    "B": "Reused across sites", 
                    "C": "Long with mixed characters",
                    "D": "Your birthdate"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Strong passwords are long (12+ characters) and include a mix of uppercase, lowercase, numbers, and symbols.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "What is a password manager used for?",
                "options": {
                    "A": "Generating & storing passwords",
                    "B": "Sharing passwords publicly", 
                    "C": "Deleting passwords",
                    "D": "Encrypting emails"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Password managers generate strong, unique passwords and store them securely for all your accounts.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "What is two-factor authentication (2FA)?",
                "options": {
                    "A": "Two passwords",
                    "B": "Extra verification method", 
                    "C": "Password hint",
                    "D": "Password expiration"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "2FA adds an extra layer of security by requiring a second verification method beyond just a password.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "Why avoid password reuse?",
                "options": {
                    "A": "It's faster",
                    "B": "Increases security", 
                    "C": "Compromises multiple accounts if leaked",
                    "D": "Makes backup easier"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Reusing passwords means if one account is compromised, all your accounts with the same password are at risk.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "What is a passphrase?",
                "options": {
                    "A": "Single word",
                    "B": "Sequence of words", 
                    "C": "Numeric PIN",
                    "D": "Browser cookie"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Passphrases are sequences of random words that are long, easy to remember, and hard to crack.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "Recommended minimal password length?",
                "options": {
                    "A": "4 chars",
                    "B": "8 chars", 
                    "C": "12+ chars",
                    "D": "2 chars"
                },
                "correct_answer": "C",
                "points": 1,
                "explanation": "Modern security standards recommend passwords of at least 12 characters for better protection.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "Which storage is unsafe?",
                "options": {
                    "A": "Hashed passwords",
                    "B": "Plaintext in notes", 
                    "C": "Encrypted vault",
                    "D": "Password manager"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Storing passwords in plaintext (unencrypted) in notes or documents makes them easily accessible to attackers.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "What is credential stuffing?",
                "options": {
                    "A": "Testing many passwords on one site",
                    "B": "A kind of antivirus", 
                    "C": "Encrypting data",
                    "D": "Password recovery"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Credential stuffing uses leaked username/password combinations to try to access other accounts.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "Best immediate response to a leaked password?",
                "options": {
                    "A": "Ignore it",
                    "B": "Change the password everywhere", 
                    "C": "Post it online",
                    "D": "Delete your account"
                },
                "correct_answer": "B",
                "points": 1,
                "explanation": "Immediately change the compromised password on all accounts where you used it.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "password",
                "question": "What strengthens an account besides a password?",
                "options": {
                    "A": "2FA/MFA",
                    "B": "Same password", 
                    "C": "Public sharing",
                    "D": "Weak PIN"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Multi-factor authentication (MFA) significantly strengthens account security beyond just passwords.",
                "created_at": datetime.now(),
                "created_by": "system"
            },

            # Privacy Questions (10 questions)
            {
                "category": "privacy",
                "question": "What is online privacy?",
                "options": {
                    "A": "Control over personal data",
                    "B": "Faster internet", 
                    "C": "More ads",
                    "D": "Public sharing of everything"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Online privacy refers to your ability to control what personal information you share online and who can access it.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What do cookies do?",
                "options": {
                    "A": "Track preferences",
                    "B": "Encrypt data", 
                    "C": "Delete files",
                    "D": "Scan for viruses"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Cookies are small files that websites store on your device to remember your preferences and track your activity.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What helps limit tracking?",
                "options": {
                    "A": "Using private mode or VPN",
                    "B": "Sharing passwords", 
                    "C": "Clicking ads",
                    "D": "Using public Wi-Fi without VPN"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Private browsing modes and VPNs help protect your privacy by limiting tracking and hiding your IP address.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "GDPR is a law that protects:",
                "options": {
                    "A": "Personal data of EU residents",
                    "B": "Only company secrets", 
                    "C": "Only ad companies",
                    "D": "IP addresses"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "GDPR (General Data Protection Regulation) protects the personal data and privacy of EU citizens.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What is data minimization?",
                "options": {
                    "A": "Collecting only necessary data",
                    "B": "Collecting all possible data", 
                    "C": "Selling data",
                    "D": "Ignoring user consent"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Data minimization means collecting only the data that is absolutely necessary for the intended purpose.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "Which is sensitive personal data?",
                "options": {
                    "A": "National ID or medical records",
                    "B": "Favorite color", 
                    "C": "Non-identifying stats",
                    "D": "Public business address"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Sensitive personal data includes information that could cause harm if disclosed, like medical records or government IDs.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "Why use encryption?",
                "options": {
                    "A": "Protect data from interception",
                    "B": "Make site slower", 
                    "C": "Share more data",
                    "D": "Increase storage"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Encryption converts data into coded form to prevent unauthorized access during transmission or storage.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What permission can violate privacy?",
                "options": {
                    "A": "Unnecessary camera/mic access",
                    "B": "Theme preference", 
                    "C": "Language setting",
                    "D": "Cookie consent"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Unnecessary app permissions like camera or microphone access can seriously compromise your privacy.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What is anonymization?",
                "options": {
                    "A": "Removing identifiers from data",
                    "B": "Publishing names", 
                    "C": "Encryption key sharing",
                    "D": "Making data public"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Anonymization removes personally identifiable information from data sets to protect individual privacy.",
                "created_at": datetime.now(),
                "created_by": "system"
            },
            {
                "category": "privacy",
                "question": "What should you read to understand data use?",
                "options": {
                    "A": "Privacy policy",
                    "B": "Random forums", 
                    "C": "Ad text",
                    "D": "None of the above"
                },
                "correct_answer": "A",
                "points": 1,
                "explanation": "Privacy policies explain how organizations collect, use, and protect your personal data.",
                "created_at": datetime.now(),
                "created_by": "system"
            }
        ]
        
        result = questions_col.insert_many(sample_questions)
        print(f"✅ Sample questions initialized in 'questions' collection - {len(result.inserted_ids)} questions")
        verify_questions_loaded()
        
    except Exception as e:
        print(f"❌ Error initializing questions: {e}")

# Call this when app starts
initialize_questions()

# Template filters for category styling
@app.template_filter('get_category_color')
def get_category_color(category):
    colors = {
        'phishing': 'blue',
        'malware': 'red', 
        'password': 'green',
        'privacy': 'purple'
    }
    return colors.get(category, 'gray')

@app.template_filter('get_category_icon')
def get_category_icon(category):
    icons = {
        'phishing': 'fa-envelope',
        'malware': 'fa-virus',
        'password': 'fa-key',
        'privacy': 'fa-user-shield'
    }
    return icons.get(category, 'fa-trophy')

# -----------------------
# Utility Functions
# -----------------------
def generate_otp(length=6):
    """Generate a random OTP with letters and numbers"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def send_otp_email(email, otp):
    """Send OTP via SMTP email with comprehensive error handling"""
    try:
        # Validate SMTP configuration
        if not SMTP_USERNAME or not SMTP_PASSWORD:
            raise ValueError("SMTP credentials not configured. Check your .env file")
        
        print(f"📧 Attempting to send OTP email to: {email}")
        print(f"🔧 SMTP Server: {SMTP_SERVER}:{SMTP_PORT}")
        print(f"👤 SMTP Username: {SMTP_USERNAME}")
        
        # Create message
        message = MIMEMultipart("alternative")
        message["Subject"] = "CyberGuard Admin Registration - Verification Code"
        message["From"] = FROM_EMAIL
        message["To"] = email
        
        # Create HTML content
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }}
                .container {{ max-width: 600px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white; text-align: center; }}
                .otp-code {{ font-size: 32px; font-weight: bold; text-align: center; letter-spacing: 5px; background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 5px; border: 2px dashed #667eea; color: #333; }}
                .footer {{ margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee; color: #666; font-size: 12px; }}
                .note {{ background: #fff3cd; border: 1px solid #ffeaa7; padding: 10px; border-radius: 5px; margin: 15px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔐 CyberGuard Quiz</h1>
                    <h2>Admin Registration Verification</h2>
                </div>
                
                <p>Hello,</p>
                
                <p>You are registering for an admin account on CyberGuard Quiz. Use the verification code below to complete your registration:</p>
                
                <div class="otp-code">{otp}</div>
                
                <div class="note">
                    <strong>⚠️ Important:</strong> This code will expire in <strong>10 minutes</strong>.
                </div>
                
                <p>If you didn't request this verification, please ignore this email.</p>
                
                <div class="footer">
                    <p>This is an automated message from CyberGuard Quiz System.</p>
                    <p>© 2024 CyberGuard Quiz. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Create plain text content
        text = f"""
        CyberGuard Admin Registration Verification
        
        Your verification code is: {otp}
        
        Important: This code will expire in 10 minutes.
        
        If you didn't request this verification, please ignore this email.
        
        CyberGuard Quiz System
        """
        
        # Add both HTML and plain text parts
        message.attach(MIMEText(text, "plain"))
        message.attach(MIMEText(html, "html"))
        
        # Create SMTP session with timeout
        print(f"🔗 Connecting to SMTP server...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30)
        
        print(f"🔒 Starting TLS encryption...")
        server.starttls()  # Enable security
        
        print(f"🔑 Authenticating with SMTP server...")
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        
        print(f"📤 Sending email to {email}...")
        server.send_message(message)
        server.quit()
        
        print(f"✅ OTP email successfully sent to {email}")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        error_msg = f"❌ SMTP Authentication failed: {e}"
        print(error_msg)
        print("💡 Please check:")
        print("   1. Your Gmail username and password are correct")
        print("   2. You're using an App Password (not your regular Gmail password)")
        print("   3. 2-Factor Authentication is enabled on your Gmail account")
        return False
        
    except smtplib.SMTPConnectError as e:
        error_msg = f"❌ SMTP Connection failed: {e}"
        print(error_msg)
        print("💡 Please check:")
        print("   1. Your internet connection")
        print("   2. SMTP server and port are correct")
        print("   3. Firewall isn't blocking the connection")
        return False
        
    except smtplib.SMTPException as e:
        error_msg = f"❌ SMTP error occurred: {e}"
        print(error_msg)
        return False
        
    except ValueError as e:
        error_msg = f"❌ Configuration error: {e}"
        print(error_msg)
        return False
        
    except Exception as e:
        error_msg = f"❌ Unexpected error sending email: {e}"
        print(error_msg)
        return False

# -----------------------
# Authentication Decorators
# -----------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "username" not in session:
            print("🔒 Login required - redirecting to login")
            flash("Please log in to access this page", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "username" not in session:
            print("🔒 Login required - redirecting to login")
            flash("Please log in to access this page", "error")
            return redirect(url_for("login"))
        if "is_admin" not in session or not session["is_admin"]:
            print("🚫 Admin access required")
            flash("Admin access required for this page", "error")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated_function

# -----------------------
# Routes: Authentication
# -----------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    # If user is already logged in, redirect to home
    if "username" in session:
        print(f"✅ User already logged in: {session['username']}, redirecting to index")
        return redirect(url_for("index"))
    
    if request.method == "POST":
        username = request.form.get("name")
        password = request.form.get("password")
        
        print(f"🔐 Login attempt for user: {username}")
        
        if not username or not password:
            flash("Username and password are required", "error")
            return render_template("login.html", error="Username and password are required")
        
        # Find user in database
        user = users_col.find_one({"username": username})
        
        if not user:
            print(f"❌ User not found: {username}")
            flash("Invalid username or password", "error")
            return render_template("login.html", error="Invalid username or password")
        
        # Check password
        if not check_password_hash(user['password'], password):
            print("❌ Invalid password")
            flash("Invalid username or password", "error")
            return render_template("login.html", error="Invalid username or password")
        
        # Set session
        session['username'] = username
        session['user_id'] = str(user['_id'])
        session['email'] = user.get('email', '')
        session['is_admin'] = False  # Regular user
        
        print(f"✅ Login successful for: {username}")
        print(f"📋 Session data: {dict(session)}")
        
        # ALWAYS redirect to index after successful login
        print("🔄 Redirecting to index page")
        flash(f"Welcome back, {username}!", "success")
        return redirect(url_for("index"))
    
    # GET request - show login form
    success = request.args.get('success')
    return render_template("login.html", success=success)

@app.route("/login_admin", methods=["GET", "POST"])
def login_admin():
    # If admin is already logged in, redirect to admin dashboard
    if "username" in session and session.get("is_admin"):
        print(f"✅ Admin already logged in: {session['username']}, redirecting to admin dashboard")
        return redirect(url_for("admin_dashboard"))
    
    if request.method == "POST":
        username = request.form.get("name")
        password = request.form.get("password")
        
        print(f"🔐 Admin login attempt: {username}")
        
        if not username or not password:
            flash("Username and password are required", "error")
            return render_template("login_admin.html", error="Username and password are required")
        
        # Find admin in database
        admin = admin_col.find_one({"username": username})
        
        if not admin:
            print(f"❌ Admin not found: {username}")
            flash("Invalid admin credentials", "error")
            return render_template("login_admin.html", error="Invalid admin credentials")
        
        # Check password
        if not check_password_hash(admin['password'], password):
            print("❌ Invalid admin password")
            flash("Invalid admin credentials", "error")
            return render_template("login_admin.html", error="Invalid admin credentials")
        
        # Set admin session
        session['username'] = username
        session['user_id'] = str(admin['_id'])
        session['email'] = admin.get('email', '')
        session['is_admin'] = True
        session['admin_level'] = admin.get('admin_level', 'moderator')
        
        print(f"✅ Admin login successful: {username}")
        print(f"📋 Admin session data: {dict(session)}")
        
        flash(f"Welcome back, Admin {username}!", "success")
        return redirect(url_for("admin_dashboard"))
    
    # GET request - show admin login form
    return render_template("login_admin.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    # If user is already logged in, redirect to home
    if "username" in session:
        return redirect(url_for("index"))
    
    if request.method == "POST":
        username = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        terms = request.form.get("terms")
        
        print(f"📝 Registration attempt - Username: {username}, Email: {email}")
        
        # Validation
        if not all([username, email, password, confirm_password, terms]):
            return render_template("register.html", error="All fields are required")
        
        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match")
        
        if len(password) < 6:
            return render_template("register.html", error="Password must be at least 6 characters long")
        
        # Check if user already exists
        existing_user = users_col.find_one({"$or": [{"username": username}, {"email": email}]})
        if existing_user:
            return render_template("register.html", error="Username or email already exists")
        
        # Hash password and create user
        hashed_password = generate_password_hash(password)
        user_data = {
            "username": username,
            "email": email,
            "password": hashed_password,
            "created_at": datetime.now(),
            "total_score": 0,
            "completed_quizzes": [],
            "badges": []
        }
        
        result = users_col.insert_one(user_data)
        print(f"✅ User created with ID: {result.inserted_id}")
        
        # Verify user was created
        verify_user = users_col.find_one({"username": username})
        if verify_user:
            print(f"✅ User verified in database: {verify_user['username']}")
        else:
            print("❌ ERROR: User not found after creation!")
        
        # Redirect to login page after successful registration
        return redirect(url_for('login', success="Account created successfully! Please login."))
    
    return render_template("register.html")

@app.route("/register_admin", methods=["GET", "POST"])
def register_admin():
    # If admin is already logged in, redirect to admin dashboard
    if "username" in session and session.get("is_admin"):
        return redirect(url_for("admin_dashboard"))
    
    if request.method == "POST":
        username = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        terms = request.form.get("terms")
        
        print(f"📝 Admin registration attempt - Username: {username}, Email: {email}")
        
        # Validation
        if not all([username, email, password, confirm_password, terms]):
            return render_template("register_admin.html", error="All fields are required")
        
        if password != confirm_password:
            return render_template("register_admin.html", error="Passwords do not match")
        
        if len(password) < 6:
            return render_template("register_admin.html", error="Password must be at least 6 characters long")
        
        # Check if admin already exists
        existing_admin = admin_col.find_one({"$or": [{"username": username}, {"email": email}]})
        if existing_admin:
            return render_template("register_admin.html", error="Admin username or email already exists")
        
        # Check if username exists in regular users
        existing_user = users_col.find_one({"username": username})
        if existing_user:
            return render_template("register_admin.html", error="Username already exists as regular user")
        
        # Generate OTP
        otp = generate_otp()
        otp_expires = datetime.now() + timedelta(minutes=10)  # OTP valid for 10 minutes
        
        # Store registration data temporarily
        registration_data = {
            "username": username,
            "email": email,
            "password": generate_password_hash(password),  # Hash now for security
            "otp": otp,
            "otp_expires": otp_expires,
            "created_at": datetime.now(),
            "attempts": 0  # Track OTP verification attempts
        }
        
        # Remove any existing pending registration for this email
        admin_registrations_col.delete_many({"email": email})
        
        # Insert new registration
        result = admin_registrations_col.insert_one(registration_data)
        registration_id = str(result.inserted_id)
        
        # Send OTP via email
        print(f"🔄 Sending OTP to {email}...")
        email_sent = send_otp_email(email, otp)
        
        if not email_sent:
            # Clean up registration data if email failed
            admin_registrations_col.delete_one({"_id": result.inserted_id})
            return render_template("register_admin.html", 
                                 error="Failed to send verification email. Please check your email configuration and try again.")
        
        print(f"✅ OTP generated and sent to {email}")
        print(f"📋 Registration ID: {registration_id}")
        
        # Redirect to OTP verification page
        return redirect(url_for('verify_admin_otp', registration_id=registration_id))
    
    return render_template("register_admin.html")

@app.route("/verify_admin_otp", methods=["GET", "POST"])
def verify_admin_otp():
    if request.method == "POST":
        registration_id = request.form.get("registration_id")
        otp_attempt = request.form.get("otp", "").upper().strip()
        
        print(f"🔐 OTP verification attempt for registration: {registration_id}")
        
        if not registration_id or not otp_attempt:
            return render_template("verify_otp.html", 
                                 registration_id=registration_id,
                                 error="OTP is required")
        
        # Find registration data
        registration = admin_registrations_col.find_one({"_id": ObjectId(registration_id)})
        
        if not registration:
            return render_template("verify_otp.html", 
                                 error="Invalid registration session. Please start over.")
        
        # Check if OTP has expired
        if datetime.now() > registration['otp_expires']:
            admin_registrations_col.delete_one({"_id": ObjectId(registration_id)})
            return render_template("verify_otp.html", 
                                 error="OTP has expired. Please register again.")
        
        # Check attempt limit
        if registration.get('attempts', 0) >= 3:
            admin_registrations_col.delete_one({"_id": ObjectId(registration_id)})
            return render_template("verify_otp.html", 
                                 error="Too many failed attempts. Please register again.")
        
        # Verify OTP
        if otp_attempt != registration['otp']:
            # Increment attempt counter
            admin_registrations_col.update_one(
                {"_id": ObjectId(registration_id)},
                {"$inc": {"attempts": 1}}
            )
            remaining_attempts = 3 - (registration.get('attempts', 0) + 1)
            return render_template("verify_otp.html", 
                                 registration_id=registration_id,
                                 error=f"Invalid verification code. {remaining_attempts} attempts remaining.")
        
        # OTP is correct - create admin account
        admin_data = {
            "username": registration['username'],
            "email": registration['email'],
            "password": registration['password'],  # Already hashed
            "admin_level": "moderator",
            "created_at": datetime.now(),
            "permissions": ["manage_users", "view_analytics", "manage_content"],
            "is_active": True
        }
        
        # Create admin account
        result = admin_col.insert_one(admin_data)
        print(f"✅ Admin account created: {registration['username']}")
        
        # Clean up temporary registration data
        admin_registrations_col.delete_one({"_id": ObjectId(registration_id)})
        
        # Redirect to admin login with success message
        flash("Admin account created successfully! Please login.", "success")
        return redirect(url_for('login_admin'))
    
    # GET request - show OTP verification form
    registration_id = request.args.get('registration_id')
    if not registration_id:
        return redirect(url_for('register_admin'))
    
    # Verify registration exists
    registration = admin_registrations_col.find_one({"_id": ObjectId(registration_id)})
    if not registration:
        return redirect(url_for('register_admin'))
    
    return render_template("verify_otp.html", registration_id=registration_id)

@app.route("/logout")
def logout():
    username = session.get('username', 'Unknown')
    is_admin = session.get('is_admin', False)
    session.clear()
    print(f"🚪 User logged out: {username} (Admin: {is_admin})")
    flash("You have been logged out successfully", "success")
    return redirect(url_for("login"))

# -----------------------
# Routes: Protected Pages
# -----------------------
@app.route("/")
@login_required
def index():
    print(f"🏠 Index route - User: {session.get('username')}")
    print(f"📋 Full session: {dict(session)}")
    return render_template("index.html", 
                         username=session['username'], 
                         email=session.get('email', ''))

@app.route("/phishing_quiz")
@login_required
def phishing_quiz():
    return render_template("phishing.html", username=session['username'])

@app.route("/malware")
@login_required
def malware():
    return render_template("malware.html", username=session['username'])

@app.route("/password")
@login_required
def password():
    return render_template("password.html", username=session['username'])

@app.route("/privacy")
@login_required
def privacy():
    return render_template("privacy.html", username=session['username'])

@app.route("/simple_leaderboard")
@login_required
def simple_leaderboard():
    try:
        # Get all scores sorted by score (descending)
        scores = list(leaderboard_col.find({}).sort("score", DESCENDING))
        
        cleaned_scores = []
        for score in scores:
            # Format the date for display
            created_at = score.get('created_at', datetime.now())
            if isinstance(created_at, datetime):
                created_at_str = created_at.strftime('%Y-%m-%d %H:%M')
            else:
                created_at_str = str(created_at)
                
            cleaned_scores.append({
                'name': score.get('name', 'Anonymous'),
                'category': score.get('category', 'general'),
                'score': score.get('score', 0),
                'total': score.get('total', 10),
                'badge': score.get('badge', ''),
                'created_at': created_at_str
            })
        
        # Add ranks
        for i, score in enumerate(cleaned_scores):
            score['rank'] = i + 1
            
        return render_template("simple_leaderboard.html", 
                             scores=cleaned_scores, 
                             username=session['username'])
        
    except Exception as e:
        print(f"Error in simple_leaderboard: {e}")
        flash("Error loading leaderboard", "error")
        return render_template("simple_leaderboard.html", scores=[], username=session['username'])

# -----------------------
# Admin Routes
# -----------------------
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    # Get basic stats for admin dashboard
    total_users = users_col.count_documents({})
    total_admins = admin_col.count_documents({})
    total_quizzes = leaderboard_col.count_documents({})
    
    # Get recent activity
    recent_scores = list(leaderboard_col.find({})
                        .sort("created_at", DESCENDING)
                        .limit(10))
    
    return render_template("admin_dashboard.html", 
                         username=session['username'],
                         admin_level=session.get('admin_level', 'moderator'),
                         total_users=total_users,
                         total_admins=total_admins,
                         total_quizzes=total_quizzes,
                         recent_scores=recent_scores)

@app.route("/admin/users")
@admin_required
def admin_users():
    # Get all users with their stats
    users = list(users_col.find({}))
    user_stats = []
    
    for user in users:
        user_scores = list(leaderboard_col.find({'name': user['username']}))
        total_score = sum(score.get('score', 0) for score in user_scores)
        quizzes_taken = len(user_scores)
        
        user_stats.append({
            'username': user['username'],
            'email': user.get('email', ''),
            'created_at': user.get('created_at', datetime.now()),
            'quizzes_taken': quizzes_taken,
            'total_score': total_score,
            'last_active': user_scores[0].get('created_at') if user_scores else user.get('created_at')
        })
    
    return render_template("admin_users.html",
                         username=session['username'],
                         users=user_stats)

@app.route("/admin/scores")
@admin_required
def admin_scores():
    # Get all scores with pagination
    page = int(request.args.get('page', 1))
    per_page = 20
    skip = (page - 1) * per_page
    
    total_scores = leaderboard_col.count_documents({})
    scores = list(leaderboard_col.find({})
                .sort("created_at", DESCENDING)
                .skip(skip)
                .limit(per_page))
    
    return render_template("admin_scores.html",
                         username=session['username'],
                         scores=scores,
                         page=page,
                         total_pages=(total_scores + per_page - 1) // per_page)

# -----------------------
# Enhanced Quiz Management Routes
# -----------------------
@app.route("/admin/quiz_questions", methods=["GET", "POST", "DELETE"])
@admin_required
def admin_quiz_questions():
    if request.method == "POST":
        try:
            data = request.get_json()
            print(f"📝 Received question data: {data}")
            
            # Validate required fields
            required_fields = ['category', 'question', 'correctAnswer']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({"success": False, "error": f"Missing required field: {field}"})
            
            # Validate options
            options_required = ['optionA', 'optionB', 'optionC', 'optionD']
            for option in options_required:
                if not data.get(option):
                    return jsonify({"success": False, "error": f"Missing required option: {option}"})
            
            # Validate correct answer is valid
            if data['correctAnswer'] not in ['A', 'B', 'C', 'D']:
                return jsonify({"success": False, "error": "Correct answer must be A, B, C, or D"})
            
            question_data = {
                "category": data.get('category'),
                "question": data.get('question'),
                "options": {
                    "A": data.get('optionA'),
                    "B": data.get('optionB'),
                    "C": data.get('optionC'),
                    "D": data.get('optionD')
                },
                "correct_answer": data.get('correctAnswer'),
                "points": int(data.get('points', 1)),
                "explanation": data.get('explanation', ''),
                "created_at": datetime.now(),
                "created_by": session['username']
            }
            
            # Use the correct collection - questions
            result = questions_col.insert_one(question_data)
            print(f"✅ Question added to 'questions' collection: {result.inserted_id}")
            
            return jsonify({
                "success": True, 
                "message": "Question added successfully",
                "question_id": str(result.inserted_id)
            })
            
        except Exception as e:
            print(f"❌ Error adding question: {e}")
            return jsonify({"success": False, "error": str(e)})
    
    elif request.method == "DELETE":
        try:
            question_id = request.args.get('id')
            # Use the correct collection - questions
            result = questions_col.delete_one({"_id": ObjectId(question_id)})
            
            if result.deleted_count > 0:
                return jsonify({"success": True, "message": "Question deleted successfully"})
            else:
                return jsonify({"success": False, "error": "Question not found"})
                
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
    
    else:  # GET - Retrieve questions
        try:
            category = request.args.get('category', '')
            search = request.args.get('search', '')
            
            query = {}
            if category:
                query["category"] = category
            if search:
                query["question"] = {"$regex": search, "$options": "i"}
            
            print(f"🔍 Fetching from 'questions' collection with query: {query}")
            # Use the correct collection - questions
            questions = list(questions_col.find(query).sort("created_at", DESCENDING))
            print(f"✅ Found {len(questions)} questions in 'questions' collection")
            
            return jsonify({
                "success": True, 
                "questions": json.loads(json_util.dumps(questions))
            })
        except Exception as e:
            print(f"❌ Error in admin_quiz_questions: {e}")
            return jsonify({"success": False, "error": str(e)})

@app.route("/admin/quiz_categories", methods=["GET", "POST"])
@admin_required
def admin_quiz_categories():
    if request.method == "POST":
        try:
            data = request.get_json()
            category_data = {
                "name": data.get('name'),
                "color": data.get('color'),
                "icon": data.get('icon'),
                "description": data.get('description', ''),
                "created_at": datetime.now(),
                "created_by": session['username']
            }
            
            # Check if category already exists
            existing = db.quiz_categories.find_one({"name": category_data['name']})
            if existing:
                return jsonify({"success": False, "error": "Category already exists"})
            
            result = db.quiz_categories.insert_one(category_data)
            return jsonify({
                "success": True, 
                "message": "Category added successfully",
                "category_id": str(result.inserted_id)
            })
            
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
    
    else:  # GET
        try:
            categories = list(db.quiz_categories.find({}))
            return jsonify({
                "success": True, 
                "categories": json.loads(json_util.dumps(categories))
            })
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})

@app.route("/admin/export_questions_csv")
@admin_required
def admin_export_questions_csv():
    """Export questions as CSV"""
    try:
        # Use the correct collection - questions
        questions = list(questions_col.find({}))
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Category', 'Question', 'Option A', 'Option B', 'Option C', 'Option D', 
                        'Correct Answer', 'Points', 'Explanation', 'Created By', 'Created At'])
        
        # Write data
        for question in questions:
            writer.writerow([
                question.get('category', ''),
                question.get('question', ''),
                question.get('options', {}).get('A', ''),
                question.get('options', {}).get('B', ''),
                question.get('options', {}).get('C', ''),
                question.get('options', {}).get('D', ''),
                question.get('correct_answer', ''),
                question.get('points', 1),
                question.get('explanation', ''),
                question.get('created_by', ''),
                question.get('created_at', datetime.now()).strftime('%Y-%m-%d %H:%M')
            ])
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'cyberguard-questions-{datetime.now().strftime("%Y-%m-%d")}.csv'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/export_user_data_csv")
@admin_required
def admin_export_user_data_csv():
    """Export user data as CSV"""
    try:
        users = list(users_col.find({}))
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Username', 'Email', 'Member Since', 'Quizzes Taken', 'Total Score', 'Average Score', 'Last Active'])
        
        # Write data
        for user in users:
            user_scores = list(leaderboard_col.find({'name': user['username']}))
            quizzes_taken = len(user_scores)
            total_score = sum(score.get('score', 0) for score in user_scores)
            average_score = round((total_score / (quizzes_taken * 10)) * 100, 1) if quizzes_taken > 0 else 0
            
            # Get last active date
            last_active = user.get('created_at', datetime.now())
            if user_scores:
                last_active = max(score.get('created_at', last_active) for score in user_scores)
            
            if isinstance(last_active, datetime):
                last_active_str = last_active.strftime('%Y-%m-%d %H:%M')
            else:
                last_active_str = str(last_active)
                
            member_since = user.get('created_at', datetime.now())
            if isinstance(member_since, datetime):
                member_since_str = member_since.strftime('%Y-%m-%d')
            else:
                member_since_str = str(member_since)
            
            writer.writerow([
                user['username'],
                user.get('email', ''),
                member_since_str,
                quizzes_taken,
                total_score,
                f"{average_score}%",
                last_active_str
            ])
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'cyberguard-users-{datetime.now().strftime("%Y-%m-%d")}.csv'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/export_quiz_data_csv")
@admin_required
def admin_export_quiz_data_csv():
    """Export quiz data as CSV"""
    try:
        # Get all quiz attempts with detailed information
        scores = list(leaderboard_col.find({}).sort("created_at", DESCENDING))
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Username', 'Category', 'Score', 'Total', 'Percentage', 'Badge', 'Timestamp'])
        
        # Write data
        for score in scores:
            percentage = (score.get('score', 0) / score.get('total', 10)) * 100
            created_at = score.get('created_at', datetime.now())
            if isinstance(created_at, datetime):
                timestamp = created_at.strftime('%Y-%m-%d %H:%M:%S')
            else:
                timestamp = str(created_at)
                
            writer.writerow([
                score.get('name', 'Anonymous'),
                score.get('category', 'general'),
                score.get('score', 0),
                score.get('total', 10),
                f"{percentage:.1f}%",
                score.get('badge', ''),
                timestamp
            ])
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'cyberguard-quiz-data-{datetime.now().strftime("%Y-%m-%d")}.csv'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/search_users")
@admin_required
def admin_search_users():
    """Search users with filters"""
    try:
        search_term = request.args.get('search', '')
        filter_type = request.args.get('filter', 'all')
        
        query = {}
        
        # Add search filter
        if search_term:
            query['username'] = {'$regex': search_term, '$options': 'i'}
        
        # Add activity filter (this is a simplified version)
        if filter_type == 'active':
            # Users who have taken at least one quiz in the last 30 days
            thirty_days_ago = datetime.now() - timedelta(days=30)
            active_users = leaderboard_col.distinct('name', {
                'created_at': {'$gte': thirty_days_ago}
            })
            query['username'] = {'$in': active_users}
        elif filter_type == 'inactive':
            # Users who haven't taken any quizzes or haven't been active recently
            thirty_days_ago = datetime.now() - timedelta(days=30)
            active_users = leaderboard_col.distinct('name', {
                'created_at': {'$gte': thirty_days_ago}
            })
            query['username'] = {'$nin': active_users}
        
        users = list(users_col.find(query))
        user_stats = []
        
        for user in users:
            user_scores = list(leaderboard_col.find({'name': user['username']}))
            total_score = sum(score.get('score', 0) for score in user_scores)
            quizzes_taken = len(user_scores)
            average_score = round((total_score / (quizzes_taken * 10)) * 100, 1) if quizzes_taken > 0 else 0
            
            # Get last active
            last_active = user.get('created_at', datetime.now())
            if user_scores:
                last_active = max(score.get('created_at', last_active) for score in user_scores)
            
            user_stats.append({
                'username': user['username'],
                'email': user.get('email', ''),
                'created_at': user.get('created_at', datetime.now()),
                'quizzes_taken': quizzes_taken,
                'total_score': total_score,
                'average_score': average_score,
                'last_active': last_active
            })
        
        return jsonify({
            "success": True, 
            "users": json.loads(json_util.dumps(user_stats))
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/export_leaderboard_pdf")
@admin_required
def admin_export_leaderboard_pdf():
    """Export full leaderboard as PDF"""
    try:
        # Get all leaderboard data
        scores = list(leaderboard_col.find({}).sort("score", DESCENDING))
        
        # Create PDF in memory
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Add title
        title_style = styles['Heading1']
        title_style.alignment = 1  # Center alignment
        title = Paragraph("CyberGuard Quiz - Leaderboard Report", title_style)
        elements.append(title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Add report date
        date_style = styles['Normal']
        date_style.alignment = 1
        date_text = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", date_style)
        elements.append(date_text)
        elements.append(Spacer(1, 0.3*inch))
        
        # Add summary statistics
        total_players = users_col.count_documents({})
        total_quizzes = len(scores)
        avg_score = round(sum(score.get('score', 0) for score in scores) / len(scores), 1) if scores else 0
        
        stats_data = [
            ["Total Players", str(total_players)],
            ["Total Quizzes Taken", str(total_quizzes)],
            ["Average Score", f"{avg_score}/10"]
        ]
        
        stats_table = Table(stats_data, colWidths=[2*inch, 2*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(stats_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Prepare leaderboard data
        leaderboard_data = [['Rank', 'Username', 'Category', 'Score', 'Total', 'Percentage', 'Date']]
        
        for i, score in enumerate(scores, 1):
            percentage = (score.get('score', 0) / score.get('total', 10)) * 100
            created_at = score.get('created_at', datetime.now())
            if isinstance(created_at, datetime):
                date_str = created_at.strftime('%Y-%m-%d')
            else:
                date_str = str(created_at)
                
            leaderboard_data.append([
                str(i),
                score.get('name', 'Anonymous'),
                score.get('category', 'general').title(),
                str(score.get('score', 0)),
                str(score.get('total', 10)),
                f"{percentage:.1f}%",
                date_str
            ])
        
        # Create leaderboard table
        leaderboard_table = Table(leaderboard_data, colWidths=[0.5*inch, 1.2*inch, 1*inch, 0.6*inch, 0.6*inch, 1*inch, 1*inch])
        leaderboard_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightcyan])
        ]))
        elements.append(leaderboard_table)
        
        # Build PDF
        doc.build(elements)
        
        # Prepare response
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'cyberguard-leaderboard-{datetime.now().strftime("%Y-%m-%d")}.pdf'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/analytics")
@admin_required
def admin_analytics():
    """Get analytics data for charts - updated to 0-10 scale"""
    try:
        # Category performance data - convert to 0-10 scale
        categories = ['phishing', 'malware', 'password', 'privacy']
        category_stats = {}
        
        for category in categories:
            category_scores = list(leaderboard_col.find({'category': category}))
            if category_scores:
                # Calculate average score on 0-10 scale
                avg_score = sum(score.get('score', 0) for score in category_scores) / len(category_scores)
                category_stats[category] = round(avg_score, 1)
            else:
                category_stats[category] = 0
        
        # User activity data (last 7 days)
        activity_data = []
        for i in range(7):
            date = datetime.now() - timedelta(days=6-i)
            start_of_day = datetime(date.year, date.month, date.day)
            end_of_day = start_of_day + timedelta(days=1)
            
            daily_quizzes = leaderboard_col.count_documents({
                'created_at': {'$gte': start_of_day, '$lt': end_of_day}
            })
            activity_data.append(daily_quizzes)
        
        # Get additional stats for the dashboard
        total_users = users_col.count_documents({})
        total_quizzes = leaderboard_col.count_documents({})
        
        # Calculate score distribution for pie chart
        score_ranges = {
            '0-2': 0,
            '3-5': 0,
            '6-8': 0,
            '9-10': 0
        }
        
        all_scores = list(leaderboard_col.find({}))
        for score in all_scores:
            score_value = score.get('score', 0)
            if score_value <= 2:
                score_ranges['0-2'] += 1
            elif score_value <= 5:
                score_ranges['3-5'] += 1
            elif score_value <= 8:
                score_ranges['6-8'] += 1
            else:
                score_ranges['9-10'] += 1
        
        return jsonify({
            "success": True,
            "category_stats": category_stats,
            "activity_data": activity_data,
            "activity_labels": ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            "total_users": total_users,
            "total_quizzes": total_quizzes,
            "score_distribution": score_ranges
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# -----------------------
# API Routes for Quiz Questions
# -----------------------
@app.route("/api/get_questions")
@login_required
def get_questions():
    try:
        category = request.args.get('category', '')
        if not category:
            return jsonify({"success": False, "error": "Category parameter required"})
        
        # Use the correct collection - questions
        questions = list(questions_col.find({"category": category})
                        .sort("created_at", 1)
                        .limit(10))
        
        print(f"🔍 API: Found {len(questions)} questions for category '{category}'")
        
        if len(questions) < 1:
            return jsonify({
                "success": True,
                "questions": [],
                "message": "No questions available for this category"
            })
        
        return jsonify({
            "success": True,
            "questions": json.loads(json_util.dumps(questions)),
            "total_available": len(questions)
        })
        
    except Exception as e:
        print(f"Error fetching questions: {e}")
        return jsonify({"success": False, "error": str(e)})

@app.route("/api/submit_score", methods=["POST"])
@login_required
def submit_score():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data received"}), 400

        name = session['username']  # Use logged-in user's name
        category = data.get("category", "general")
        score = int(data.get("score", 0))
        badge = data.get("badge", "")
        total = int(data.get("total", 10))

        # Save to MongoDB
        leaderboard_col.insert_one({
            "name": name,
            "category": category,
            "score": score,
            "badge": badge,
            "total": total,
            "created_at": datetime.now()
        })

        print(f"✅ Score saved: {name} | {category} | {score} | {badge}")
        
        # Return success with leaderboard redirect suggestion
        return jsonify({
            "status": "success", 
            "badge": badge,
            "message": "Score submitted successfully!",
            "redirect_url": url_for("simple_leaderboard")  # This will generate the correct URL
        }), 200

    except Exception as e:
        print("❌ Error saving score:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/get_user_profile")
@login_required
def get_user_profile():
    try:
        username = session['username']
        
        # Get user's basic info
        user_info = users_col.find_one({"username": username})
        if not user_info:
            return jsonify({'success': False, 'error': 'User not found'})
        
        # Get user's scores
        user_scores = list(leaderboard_col.find({'name': username}))
        
        # Calculate profile data
        quizzes_taken = len(user_scores)
        total_score = sum(score.get('score', 0) for score in user_scores)
        average_score = round((total_score / (quizzes_taken * 10)) * 100, 1) if quizzes_taken > 0 else 0
        overall_progress = min(100, round((quizzes_taken / 4) * 100))  # 4 possible quizzes
        
        # Get member since date
        member_since = user_info.get('created_at', datetime.now())
        if isinstance(member_since, datetime):
            member_since = member_since.strftime('%b %d, %Y')
        
        # Get unique badges
        badges = []
        for score in user_scores:
            if score.get('badge'):
                badges.append({
                    'name': score.get('badge'),
                    'category': score.get('category', 'general')
                })
        
        # Remove duplicate badges
        unique_badges = [dict(t) for t in {tuple(d.items()) for d in badges}]
        
        # Quiz performance by category
        quiz_performance = []
        categories = ['phishing', 'malware', 'password', 'privacy']
        for category in categories:
            category_scores = [s for s in user_scores if s.get('category') == category]
            if category_scores:
                best_score = max([s.get('score', 0) for s in category_scores])
                best_badge = next((s.get('badge') for s in category_scores if s.get('score') == best_score), None)
                quiz_performance.append({
                    'category': category,
                    'score': best_score,
                    'badge': best_badge
                })
            else:
                quiz_performance.append({
                    'category': category,
                    'score': 0,
                    'badge': None
                })
        
        return jsonify({
            'success': True,
            'username': username,
            'email': user_info.get('email', 'No email provided'),
            'member_since': member_since,
            'quizzes_taken': quizzes_taken,
            'total_score': total_score,
            'average_score': average_score,
            'overall_progress': overall_progress,
            'quizzes_completed': quizzes_taken,
            'badges': unique_badges,
            'quiz_performance': quiz_performance
        })
        
    except Exception as e:
        print(f"Error in user profile: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route("/api/get_leaderboard_preview")
@login_required
def get_leaderboard_preview():
    try:
        # Get top 3 scores for each category
        categories = ['phishing', 'malware', 'password', 'privacy']
        leaderboard_data = {}
        
        for category in categories:
            top_scores = list(leaderboard_col.find(
                {'category': category}
            ).sort('score', DESCENDING).limit(3))
            
            leaderboard_data[f'{category}_leaders'] = []
            for score in top_scores:
                leaderboard_data[f'{category}_leaders'].append({
                    'name': score.get('name', 'Anonymous'),
                    'score': score.get('score', 0),
                    'badge': score.get('badge', '')
                })
        
        # Get overall stats
        total_players = users_col.count_documents({})
        all_scores = list(leaderboard_col.find({}))
        total_quizzes = len(all_scores)
        
        if all_scores:
            average_score = round(sum(score.get('score', 0) for score in all_scores) / len(all_scores), 1)
        else:
            average_score = 0
        
        return jsonify({
            'success': True,
            'total_players': total_players,
            'total_quizzes': total_quizzes,
            'average_score': average_score,
            **leaderboard_data
        })
        
    except Exception as e:
        print(f"Error in leaderboard preview: {e}")
        return jsonify({'success': False, 'error': str(e)})

# -----------------------
# Diagnostic Routes
# -----------------------
@app.route("/debug/check-questions")
def debug_check_questions():
    """Check if questions exist in the database"""
    try:
        # Use the correct collection - questions
        questions = list(questions_col.find({}))
        
        # Count by category
        categories = ['phishing', 'malware', 'password', 'privacy']
        category_counts = {}
        for category in categories:
            count = questions_col.count_documents({"category": category})
            category_counts[category] = count
        
        return jsonify({
            "total_questions": len(questions),
            "category_counts": category_counts,
            "collection_name": "questions",
            "sample_questions": json.loads(json_util.dumps(questions[:2])) if questions else []
        })
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/admin/force-init-questions")
@admin_required
def force_init_questions():
    """Force reinitialize questions (for testing)"""
    try:
        # Clear existing questions
        questions_col.delete_many({})
        print("🗑️ Cleared existing questions")
        
        # Reinitialize
        initialize_questions()
        
        # Verify
        count = questions_col.count_documents({})
        return jsonify({
            "success": True,
            "message": f"Questions reinitialized. Total: {count}",
            "total_questions": count
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/admin/debug")
@admin_required
def admin_debug():
    """Debug endpoint to check database state"""
    try:
        # Check collections
        collections = db.list_collection_names()
        
        # Check questions
        questions_count = questions_col.count_documents({})
        questions_by_category = {}
        for category in ['phishing', 'malware', 'password', 'privacy']:
            count = questions_col.count_documents({"category": category})
            questions_by_category[category] = count
        
        return jsonify({
            "collections": collections,
            "questions_count": questions_count,
            "questions_by_category": questions_by_category,
            "mongodb_uri": MONGO_URI,
            "db_name": DB_NAME
        })
    except Exception as e:
        return jsonify({"error": str(e)})

# Add this temporary redirect route (remove after fixing quiz files)
@app.route("/leaderboard")
@login_required
def redirect_leaderboard():
    print("🔄 Redirecting from /leaderboard to /simple_leaderboard")
    return redirect(url_for("simple_leaderboard"))

# -----------------------
# Security Headers
# -----------------------
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

# Health check
@app.route("/health")
def health():
    return jsonify({"status": "ok", "db": DB_NAME})

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.getenv("PORT", 5000)))