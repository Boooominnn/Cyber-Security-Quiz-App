# seed_data.py
import os
from pymongo import MongoClient
from dotenv import load_dotenv
import hashlib
from werkzeug.security import generate_password_hash

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/cyberguard")
client = MongoClient(MONGO_URI)
db = client.get_default_database()

quizData = {
    "phishing": [
        {
            "question": "What is the most common goal of phishing emails?",
            "options": [
                "To sell you products",
                "To steal your personal information",
                "To share important news",
                "To provide software updates"
            ],
            "answer": 1,
            "explanation": "Phishing emails typically aim to steal sensitive information like passwords or credit card numbers."
        },
        {
            "question": "Which of these is NOT a red flag for phishing emails?",
            "options": [
                "Urgent language demanding immediate action",
                "Generic greetings like 'Dear Customer'",
                "Links to well-known company websites",
                "Spelling and grammar mistakes"
            ],
            "answer": 2,
            "explanation": "Legitimate emails from reputable companies will link to their official websites, while phishing emails often use lookalike URLs."
        },
        {
            "question": "What should you do if you receive a suspicious email?",
            "options": [
                "Click on links to verify the sender",
                "Reply to ask if it's legitimate",
                "Report it to your IT department or email provider",
                "Forward it to friends to warn them"
            ],
            "answer": 2,
            "explanation": "Never interact with suspicious emails. Report them to the appropriate authorities in your organization or email provider."
        }
    ],
    "malware": [
        {
            "question": "What is the primary way malware spreads?",
            "options": [
                "Through legitimate software updates",
                "Via social media platforms only",
                "Email attachments and malicious downloads",
                "Through Wi-Fi signals"
            ],
            "answer": 2,
            "explanation": "Malware commonly spreads through email attachments, malicious downloads, or compromised websites."
        },
        {
            "question": "What does ransomware do?",
            "options": [
                "Slows down your computer",
                "Encrypts your files and demands payment",
                "Steals your browser history",
                "Displays unwanted advertisements"
            ],
            "answer": 1,
            "explanation": "Ransomware encrypts files on your device and demands payment, usually in cryptocurrency, to decrypt them."
        },
        {
            "question": "How can you best protect against malware?",
            "options": [
                "Only download files from trusted sources",
                "Keep your operating system and software updated",
                "Use reputable antivirus software",
                "All of the above"
            ],
            "answer": 3,
            "explanation": "A combination of all these practices provides the best protection against malware."
        }
    ],
    "password": [
        {
            "question": "What makes a strong password?",
            "options": [
                "Using your pet's name",
                "A combination of uppercase, lowercase, numbers, and symbols",
                "A common phrase with a number at the end",
                "Your birthdate spelled backwards"
            ],
            "answer": 1,
            "explanation": "Strong passwords include a mix of character types and are at least 12 characters long."
        },
        {
            "question": "Why should you use a password manager?",
            "options": [
                "It remembers all your passwords for you",
                "It can generate and store strong, unique passwords",
                "It helps protect against credential stuffing attacks",
                "All of the above"
            ],
            "answer": 3,
            "explanation": "Password managers offer all these benefits, greatly improving your online security."
        },
        {
            "question": "What is two-factor authentication (2FA)?",
            "options": [
                "Using two different passwords",
                "A security process where users provide two authentication factors",
                "A backup email address",
                "A type of password reset question"
            ],
            "answer": 1,
            "explanation": "2FA requires both something you know (password) and something you have (phone, token) for added security."
        }
    ],
    "privacy": [
        {
            "question": "What information should you avoid sharing on social media?",
            "options": [
                "Your vacation plans",
                "Your home address",
                "Your birth date",
                "All of the above"
            ],
            "answer": 3,
            "explanation": "All this information can be used by criminals for identity theft or physical break-ins."
        },
        {
            "question": "What is a VPN used for?",
            "options": [
                "To make your internet connection faster",
                "To encrypt your internet traffic and hide your location",
                "To block all advertisements",
                "To scan for viruses"
            ],
            "answer": 1,
            "explanation": "VPNs encrypt your internet traffic and mask your IP address, enhancing privacy and security."
        },
        {
            "question": "Why should you review app permissions?",
            "options": [
                "To see which friends also use the app",
                "To limit what data the app can access",
                "To increase the app's performance",
                "To get more features from the app"
            ],
            "answer": 1,
            "explanation": "Reviewing permissions helps prevent apps from accessing unnecessary data on your device."
        }
    ]
}

def main():
    # Drop collections (CAREFUL in prod)
    db.quizzes.drop()
    db.users.drop()
    db.leaderboard.drop()
    print("Dropped existing quizzes/users/leaderboard (if any).")

    # Insert quizzes
    for category, questions in quizData.items():
        for q in questions:
            q_doc = q.copy()
            q_doc['category'] = category
            db.quizzes.insert_one(q_doc)
    print("Inserted quiz questions.")

    # Create an example user
    example_user = {
        "username": "Anonymous",
        "email": "anon@example.com",
        "password_hash": generate_password_hash("password123"),
        "score": 0,
        "badges": [],
        "completed_quizzes": []
    }
    db.users.insert_one(example_user)
    print("Inserted example user: Anonymous / password123")

    # create an initial leaderboard entry
    db.leaderboard.insert_many([
        {"name": "CyberHero", "score": 350},
        {"name": "SecureSam", "score": 280},
        {"name": "PhishBuster", "score": 240},
        {"name": "Anonymous", "score": 0}
    ])
    print("Inserted mock leaderboard.")

if __name__ == "__main__":
    main()
