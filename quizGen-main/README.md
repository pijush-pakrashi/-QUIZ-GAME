# QuizGen

QuizGen is a Django-based web application that helps users generate, take, and review quizzes with AI assistance. The platform combines authentication, quiz generation, quiz history, progress statistics, and an FAQ-powered chatbot in a single experience.

## Overview

QuizGen allows users to:
- Create an account and log in securely
- Generate custom multiple-choice quizzes from a title and description
- Choose categories and subcategories for better quiz organization
- Take quizzes question by question
- View results, scores, and detailed history
- Track quiz performance through statistics
- Ask questions through an AI-powered FAQ assistant

## Key Features

### User Features
- Secure login and signup flow
- Profile management
- Password change support
- Quiz generation using Google Gemini AI
- Quiz-taking experience with navigation between questions
- Quiz result review and score tracking
- Quiz history and performance analytics

### Admin Features
- Django admin panel with Jazzmin styling
- Manage users, quizzes, questions, categories, and history

### AI / Chatbot Features
- AI-generated quizzes from user input
- FAQ chatbot powered by Gemini


## Tech Stack

- Python
- Django 5.2
- SQLite database
- Google Gemini API
- HTML/CSS/Bootstrap-based templates
- Django Jazzmin admin theme

## Project Structure

- Authentication/: user authentication, login, signup, profile handling
- quiz_logic/: core quiz logic, models, views, AI chatbot, FAQ indexing
- quiz/: Django project settings and URL configuration
- templates/: shared frontend templates
- static/: custom CSS and static assets
- requirements.txt: Python dependencies

## Prerequisites

Make sure you have the following installed:
- Python 3.10 or newer
- pip
- Virtual environment support

## Installation

1. Clone the repository
   ```bash
   git clone <repository-url>
   cd QuizGen
   ```

2. Create and activate a virtual environment
   ```bash
   python -m venv myenv
   myenv\Scripts\activate
   ```

3. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

4. Create a .env file in the project root with the following values:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   GOOGLE_KEY=your-google-gemini-api-key
   ```

## Database Setup

Run the migrations:
```bash
python manage.py migrate
```

## FAQ Chatbot Setup

If you want to use the FAQ chatbot, build the vector index:
```bash
python quiz_logic/load_faqs.py
```

This will create the FAQ index used by the chatbot.

## Run the Application

Start the development server:
```bash
python manage.py runserver
```

Then open:
- http://127.0.0.1:8000/

## Usage

1. Open the landing page and create an account or log in.
2. Navigate to quiz generation and enter your quiz topic details.
3. The system will generate quiz questions automatically.
4. Take the quiz and review your score.
5. Visit your quiz history and statistics pages to track progress.
6. Use the chatbot page to ask questions about the platform or related FAQs.

## Notes

- The default database is SQLite.
- The project currently uses the Google Gemini API for quiz generation and FAQ answers.
- A valid GOOGLE_KEY is required for AI features to work.
- The FAQ chatbot depends on the generated FAISS index under the quiz_logic/faq_index folder.

## License

This project is for educational and personal development purposes.
