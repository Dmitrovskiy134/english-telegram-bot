# English Learning Telegram Bot

Telegram bot for learning English vocabulary with PostgreSQL database.

## Features

- 🎓 Interactive word cards with multiple choice
- ➕ Add custom words
- 🗑️ Delete words from personal list  
- 📊 Track learning progress
- 🗄️ PostgreSQL database with user-specific word lists

## Database Schema

- `users` - Telegram user information
- `words` - English-Russian vocabulary
- `user_words` - Personal word associations

## Installation

1. Clone repository:
```bash
git clone https://github.com/YOUR_USERNAME/english-telegram-bot.git

2.Install dependencies:
```bash
pip install -r requirements.txt

3.Set up PostgreSQL database:
bash
psql -d english_bot -f schema.sql
psql -d english_bot -f initial_data.sql

4.Configure bot:

Get bot token from @BotFather

Update BOT_TOKEN in bot.py

Set your PostgreSQL password in DB_CONFIG

5.Run bot:
bash
python bot.py

Usage
1.Start bot in Telegram: /start
2.Learn words with interactive cards
3.Add new words with "Add word" button
4.Track progress with "My words" button

Technologies

*Python 3.x

*pyTelegramBotAPI

*PostgreSQL

*psycopg2

Project Structure

english-telegram-bot/
├── bot.py              # Main bot application
├── schema.sql          # Database schema
├── initial_data.sql    # Initial vocabulary
├── requirements.txt    # Python dependencies
└── README.md          # Project documentation

Troubleshooting
Authentication error:
# Create personal access token in GitHub Settings
git remote set-url origin https://TOKEN@github.com/USERNAME/english-telegram-bot.git

Database connection error:

*Check PostgreSQL service is running

*Verify database credentials in bot.py

*Ensure database english_bot exists

Bot not responding:

*Verify bot token is correct

*Check internet connection

*Restart bot application

