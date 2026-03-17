import json
import os
import sys
import datetime
import feedparser
import google.generativeai as genai
from jinja2 import Environment, FileSystemLoader

# Configuration Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_FILE = os.path.join(BASE_DIR, "sources.json")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
OUTPUT_FILE = os.path.join(BASE_DIR, "index.html")
ARCHIVE_DIR = os.path.join(BASE_DIR, "archives")

def init_gemini():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n" + "="*60)
        print("ERROR: GEMINI_API_KEY environment variable is not set!")
        print("To run this aggregator, please set your Gemini API key.")
        print("Run: set GEMINI_API_KEY=your_key_here")
        print("="*60 + "\n")
        sys.exit(1)
    genai.configure(api_key=api_key)

def fetch_news():
    with open(SOURCES_FILE, "r") as f:
        sources = json.load(f)

    all_articles = []
    
    print("Fetching RSS feeds...")
    for source_name, url in sources.items():
        print(f" -> Fetching {source_name}...")
        try:
            feed = feedparser.parse(url)
            # Grab the top 4 entries from each to ensure enough varied data
            for entry in feed.entries[:4]:
                all_articles.append({
                    "source": source_name,
                    "title": entry.title,
                    "summary": getattr(entry, "summary", ""),
                    "link": entry.link
                })
        except Exception as e:
            print(f"    [!] Failed to fetch {source_name}: {e}")

    print(f"Total articles fetched: {len(all_articles)}\n")
    return all_articles

def summarize_with_ai(articles):
    print("Sending data to Gemini for clustering and summarization...")
    print("This may take 10-30 seconds depending on the model...\n")
    
    # Prepare the prompt
    articles_text = ""
    for idx, article in enumerate(articles):
        # Clean summary of severe HTML if present, keep it brief
        summary = str(article['summary'])[:500] 
        articles_text += f"[{idx+1}] Source: {article['source']}\nTitle: {article['title']}\nLink: {article['link']}\nSummary snippet: {summary}\n\n"

    prompt = f"""
    You are an expert news editor in chief for a prestigious global newspaper called 'The Daily Brief'.
    I am providing you with a list of recent news articles collected from various worldwide sources. 
    Many of these articles cover the EXACT SAME incident or event.
    
    Your task is to:
    1. Cluster the articles that are about the exact same event.
    2. Write a single, highly readable, comprehensive, and strictly objective (unbiased) summary for each distinct event. You MUST synthesize the facts from the different sources.
    3. Output between 6 to 12 major top stories.
    
    Return your response EXCLUSIVELY as a JSON list of objects. Do not include markdown formatting like ```json ... ```. Just the raw JSON array.
    
    Each JSON object must have:
    - "headline": A clear, engaging, classic newspaper-style headline.
    - "summary": A multi-sentence (3-5 sentences), comprehensive overview of the event, merging details.
    - "sources": A list of objects representing the sources that reported on this event. Each object MUST have "name" (e.g. "BBC") and "url" (the exact link to the original article provided below).
    
    Here is the raw news data with links:
    {articles_text}
    """

    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content(prompt)
    
    # Clean the response string in case the AI wraps it in markdown code blocks
    response_text = response.text.strip()
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    if response_text.startswith("```"):
        response_text = response_text[3:]
    if response_text.endswith("```"):
        response_text = response_text[:-3]
        
    try:
        clustered_news = json.loads(response_text)
        return clustered_news
    except json.JSONDecodeError as e:
        print("Failed to decode JSON from AI response:")
        print(response_text)
        print(f"Error: {e}")
        return []

def generate_html(news_items):
    print("Generating HTML portal...")
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("template.html")
    
    current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
    
    html_output = template.render(
        current_date=current_date,
        news_items=news_items
    )
    
    # Save the main index.html file
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html_output)
        
    # Create an archive copy
    if not os.path.exists(ARCHIVE_DIR):
        os.makedirs(ARCHIVE_DIR)
        
    archive_date = datetime.datetime.now().strftime("%Y-%m-%d")
    archive_file = os.path.join(ARCHIVE_DIR, f"brief_{archive_date}.html")
    with open(archive_file, "w", encoding="utf-8") as f:
        f.write(html_output)
    
    print(f"Done! The portal has been generated and archived ({archive_file}).")
    print(f"-> Open {OUTPUT_FILE} in your browser to read your Daily Brief.")

def cleanup_old_archives():
    if not os.path.exists(ARCHIVE_DIR):
        return
        
    print("Cleaning up old archives...")
    current_time = time.time()
    thirty_days_in_seconds = 30 * 24 * 60 * 60
    
    deleted_count = 0
    for filename in os.listdir(ARCHIVE_DIR):
        file_path = os.path.join(ARCHIVE_DIR, filename)
        if os.path.isfile(file_path):
            file_age = current_time - os.path.getmtime(file_path)
            if file_age > thirty_days_in_seconds:
                os.remove(file_path)
                deleted_count += 1
                
    if deleted_count > 0:
        print(f"Deleted {deleted_count} archive files older than 30 days.")
                
if __name__ == "__main__":
    import time
    init_gemini()
    
    articles = fetch_news()
    if not articles:
        print("No articles fetched. Exiting.")
        sys.exit(1)
        
    clustered_news = summarize_with_ai(articles)
    
    if clustered_news:
        generate_html(clustered_news)
        cleanup_old_archives()
    else:
        print("Failed to generate news summaries.")
