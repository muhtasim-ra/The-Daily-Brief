# The Daily Brief

A personalized, classic newspaper-style automated news aggregator powered by Google's Gemini AI. The application fetches recent articles from an array of trusted RSS feeds, clusters similar news stories, and uses AI to summarize them into a comprehensive daily briefing—without bias.

## Features

- **Automated Fetching:** Automatically pulls the latest news from provided RSS feeds.
- **AI Summarization:** Uses `gemini-2.5-flash` to read, cluster, and intelligently summarize multiple articles about the exact same event.
- **Newspaper Aesthetics:** Outputs the daily brief in a clean, readable `index.html` modeled after classic newspapers.
- **Archiving:** Automatically saves generated daily briefings into an `archives/` folder and cleans up files older than 30 days.
- **Windows Automation:** Comes with a built-in `setup_task.bat` file to schedule the run automatically in the background at 6:00 AM every day so your brief is waiting for you when you wake up.

## Prerequisites

- Python 3.7+
- A Google Gemini API Key. You can get yours from [Google AI Studio](https://aistudio.google.com/).
- Dependencies specified in `requirements.txt`.

## Installation

1. Clone this repository or download the ZIP.
   ```bash
   git clone https://github.com/muhtasim-ra/The-Daily-Brief.git
   cd The-Daily-Brief
   ```

2. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

The RSS feeds are configured within `sources.json`. You can easily add or remove any valid RSS feed you want the bot to read from.

Example `sources.json`:
```json
{
  "BBC News - World": "http://feeds.bbci.co.uk/news/world/rss.xml",
  "Reuters": "https://www.reutersagency.com/feed/"
}
```

## How to Run (Manual)

If you haven't set the system environment variable for your API Key, do so first:

**Windows:**
```cmd
set GEMINI_API_KEY=your_api_key_here
python main.py
```

**Linux/macOS:**
```bash
export GEMINI_API_KEY=your_api_key_here
python main.py
```

After execution, it will generate an `index.html` file in the root directory. Open `index.html` in any web browser to view your summarized news feed.

## Automation Setup (Windows Only)

For a fully automated daily brief, you can use the built-in Windows setup script:
1. Double click `setup_task.bat`.
2. It will prompt you for your **Gemini API Key**.
3. Paste the key and hit Enter. The script will securely save your key as an environment variable and set up a Windows Task Scheduler job to run the aggregator daily at **6:00 AM**.

## Contributing
Feel free to open issues or submit pull requests for features like email delivery, new themes, or additional AI providers.

## License
MIT License.
