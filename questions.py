"""Synthetic quiz content. Answer keys remain on the server."""

QUESTIONS = [
    {"id": "phishing", "topic": "Phishing", "text": "An urgent email asks you to sign in using an unfamiliar link. What should you do?", "options": ["Verify through the official website or a trusted contact", "Open the link immediately", "Forward the link to everyone", "Reply with your login details to confirm your identity"], "answer": 0},
    {"id": "passwords", "topic": "Passwords", "text": "Which approach best protects your accounts?", "options": ["Use unique, long passwords and a password manager", "Reuse one short password", "Share your password with a friend", "Use your date of birth for every account"], "answer": 0},
    {"id": "mfa", "topic": "Account safety", "text": "You receive an unexpected multi-factor authentication request. What should you do?", "options": ["Reject it and check your account through an official channel", "Approve it to dismiss the notification", "Share the verification code", "Disable multi-factor authentication to stop the requests"], "answer": 0},
    {"id": "updates", "topic": "Safe browsing", "text": "How should you get a security update for your browser?", "options": ["Use the browser's official update mechanism", "Use a pop-up advertisement", "Download a random attachment", "Install an update from an unsolicited chat message"], "answer": 0},
    {"id": "data", "topic": "Data protection", "text": "Before sharing a screenshot publicly, what should you check?", "options": ["Whether it exposes personal or confidential information", "Only the image size", "Whether it looks interesting", "Only whether the colors match your profile"], "answer": 0},
]


def grade(answers):
    """Validate submitted choices; omitted questions count as incorrect."""
    question_ids = {q['id'] for q in QUESTIONS}
    if not isinstance(answers, dict) or not set(answers).issubset(question_ids):
        raise ValueError('Provide answers using only known question IDs.')
    for question in QUESTIONS:
        if question['id'] not in answers:
            continue
        choice = answers[question['id']]
        if type(choice) is not int or not 0 <= choice < len(question['options']):
            raise ValueError('Choose one valid option for each question.')
    return sum(answers.get(q['id']) == q['answer'] for q in QUESTIONS)
