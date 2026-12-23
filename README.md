# The Daily Brief

A personal daily newspaper. It collects the latest stories from news agencies' public feeds, groups reports of the same event, and has Google's Gemini write a short, neutral summary of each.

The current topics are **World, Bangladesh, Business, Technology, Science, Health, Football, Cricket, Formula 1 and Entertainment**. Business also shows what a US dollar, a euro and a Saudi riyal cost in taka.

Each reader picks the topics they want and sees only those. The choice is saved in their own browser, so there are no accounts and the page collects nothing about them. A story that belongs to two chosen topics is shown once.

- Only fresh stories are used: the last 30 hours, or 48 for quieter topics such as Science and Formula 1.
- Every "Read more" link comes from the feed itself, never from the AI.
- The AI reads more of an article than the feed gives, but only where the site's robots.txt allows it and the article is free. Each story uses at most three reports.
- Photos are free-to-use file photos from Wikimedia Commons, with credit. News agencies' own photos are not used, because they need permission.
- The page is laid out like an old printed newspaper, with black-and-white photos. `share.png` is the preview picture that LinkedIn and X show with the link.
- After writing, a stronger AI model compares every story with its source articles and corrects or removes what they do not support. It may not add new names or numbers. The models are listed under `checkers` in `sources.json`.
- A sentence with a year or number that is not in its sources is removed.
- Feeds that fail are listed at the bottom of the page.
- If the AI is unavailable, the section shows the agencies' own headlines instead.
- If the morning run stops working, the old page says that it is old.

## Run it on your computer

You need Python 3.10 or newer and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/muhtasim-ra/The-Daily-Brief.git
cd The-Daily-Brief
pip install -r requirements.txt
```

**Windows**

1. Double-click `check_key.bat` to see whether your key works.
2. Double-click `setup_task.bat` to save the key and build the paper every day at 6:00 AM.
3. To build it right away, open a new terminal in this folder and run `python main.py`. Then open `index.html`.

The daily run writes its messages to `daily_brief.log`.

**macOS and Linux**

```bash
export GEMINI_API_KEY=your_key
python main.py --check-key
python main.py
```

## Put it online with GitHub

GitHub can build the paper every morning and publish it as a web page. **The page is public: anyone with the address can read it.**

1. In **Settings > Secrets and variables > Actions**, add a repository secret named `GEMINI_API_KEY`.
2. In **Actions > Daily Brief**, choose **Run workflow**. This tests the key and builds the paper without publishing it.
3. In **Settings > Pages**, set **Source** to **GitHub Actions**. This turns publishing on.
4. Run the workflow again, or wait for the next morning.

It is planned for 2:17 AM Dhaka time, because GitHub sometimes starts it hours late. GitHub pauses scheduled runs in a public repository after 60 days without activity and emails you first. You can turn them back on in the Actions tab.

## Change what it covers

Everything is in `sources.json`. Each section has a name, the number of stories, the maximum age of a story, a `focus` that tells the AI what belongs there, and its feeds. A section can also have `rates`. After a change, test the feeds with:

```bash
python main.py --check-feeds
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```
