import mysql.connector
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
from urllib.parse import urljoin

# ---- DATABASE CONFIG ----
db_config = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "kali",  # replace with your root password
    "database": "darkweb_monitor"
}

# ---- TOR PROXIES ----
tor_proxies = {
    'http': 'socks5h://127.0.0.1:9050',
    'https': 'socks5h://127.0.0.1:9050'
}

# ---- FUNCTION TO GET DB CONNECTION ----
def get_connection():
    return mysql.connector.connect(**db_config)

# ---- INSERT FORUM POST WITH DUPLICATE CHECK ----
def insert_forum_post(source_id, content, author, post_date):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Check duplicate
        cursor.execute(
            "SELECT id FROM forum_posts WHERE source_id=%s AND post_content=%s",
            (source_id, content)
        )
        if cursor.fetchone():
            print(f"[~] Duplicate forum post by {author} skipped")
            return

        query = """
            INSERT INTO forum_posts (source_id, post_content, author, post_date)
            VALUES (%s, %s, %s, %s)
        """
        values = (source_id, content, author, post_date)
        cursor.execute(query, values)
        conn.commit()
        print(f"[DB] Inserted forum post by {author} (ID: {cursor.lastrowid})")
    except mysql.connector.Error as err:
        print("[DB ERROR]", err)
    finally:
        cursor.close()
        conn.close()

# ---- INSERT MALWARE LOG WITH DUPLICATE CHECK ----
def insert_malware_log(source, malware_name, description):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Check duplicate
        cursor.execute(
            "SELECT id FROM malware_logs WHERE source=%s AND malware_name=%s",
            (source, malware_name)
        )
        if cursor.fetchone():
            print(f"[~] Duplicate malware '{malware_name}' skipped")
            return

        query = """
            INSERT INTO malware_logs (source, malware_name, description)
            VALUES (%s, %s, %s)
        """
        values = (source, malware_name, description)
        cursor.execute(query, values)
        conn.commit()
        print(f"[DB] Inserted malware log '{malware_name}' (ID: {cursor.lastrowid})")
    except mysql.connector.Error as err:
        print("[DB ERROR]", err)
    finally:
        cursor.close()
        conn.close()

# ---- CRAWL TOR PAGE ----
def crawl_tor_page(url):
    try:
        response = requests.get(url, proxies=tor_proxies, timeout=15)
        print(f"[TOR] Crawled {url} (first 200 chars):")
        print(response.text[:200])
        return response.text
    except requests.RequestException as e:
        print(f"[TOR ERROR] {url}: {e}")
        return None

# ---- PARSE AND INSERT POSTS ----
def parse_and_insert_posts(html_content):
    soup = BeautifulSoup(html_content, "html.parser")
    posts = soup.find_all("div", class_="post")  # adjust selector for forum HTML
    for p in posts:
        author_tag = p.find("span", class_="author")
        content_tag = p.find("div", class_="content")
        if not author_tag or not content_tag:
            continue
        author = author_tag.get_text(strip=True)
        content = content_tag.get_text(strip=True)
        post_date = datetime.now()  # replace with parsed date if available
        insert_forum_post(source_id=1, content=content, author=author, post_date=post_date)

        # Optional: detect malware name inside content
        if "malware" in content.lower():
            malware_name = content.split()[0]  # simple example, adjust as needed
            description = content
            insert_malware_log("Example Dark Web Forum", malware_name, description)

# ---- MAIN EXECUTION ----
# ---- MAIN EXECUTION ----
if __name__ == "__main__":
    # ▼▼▼ Everything below this line MUST be indented 4 spaces ▼▼▼
    start_url = "http://duckduckgogg42xjoc72x3sjasowoarfbgcmvfimaftt6twagswzczad.onion"
    url = start_url
    max_pages = 5
    page_count = 0
    delay = 5

    while url and page_count < max_pages:
        page_content = crawl_tor_page(url)
        if page_content:
            parse_and_insert_posts(page_content)

            # Find next page link
            soup = BeautifulSoup(page_content, "html.parser")
            next_page = soup.find("a", class_="next")
            if next_page and 'href' in next_page.attrs:
                url = urljoin(start_url, next_page['href'])
                page_count += 1
                time.sleep(delay)
            else:
                print("[*] No more pages found.")
                break
        else:
            break
