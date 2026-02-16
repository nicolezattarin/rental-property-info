"""
utils.py
---------
Utility functions for scraping, processing, and analyzing Airbnb property data.

Functions:
    save_checkpoint: Save scraping progress to a checkpoint file.
    collect_visible_urls: Collect all Airbnb listing URLs currently visible on the page.
    scroll_and_collect_page: Scroll through a page and collect all listing URLs.
    get_total_listings_count: Get the total number of listings from the search results.
    is_no_results: Check if the current page has no results.
    paginate_all_pages: Paginate through all result pages and collect listing URLs.
    get_driver: Initialize and return a Selenium Chrome WebDriver with custom options.

Dependencies:
    - selenium
    - pandas
    - numpy
    - bs4 (BeautifulSoup)
    - webdriver_manager
    - json, os, re, time, random, shutil, datetime
"""

import time
import re
import random
import pandas as pd
import shutil
import os
import json
import os
from datetime import datetime
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import numpy as np



def save_checkpoint(CHECKPOINT_FILE, urls, CITY):
    """Save progress to avoid losing work."""
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump({
            'urls': list(urls),
            'timestamp': datetime.now().isoformat(),
            'city': CITY
        }, f)
    print(f"    💾 Checkpoint saved: {len(urls)} URLs")


def collect_visible_urls(driver):
    """Collect all listing URLs currently visible on the page."""
    urls = set()
    try:
        elements = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/rooms/"]')
        for elem in elements:
            href = elem.get_attribute('href')
            if href:
                match = re.search(r'/rooms/(\d+)', href)
                if match:
                    urls.add(f"https://www.airbnb.com/rooms/{match.group(1)}")
    except:
        pass
    return urls



def scroll_and_collect_page(driver, pause_time=2.5):
    """Scroll through current page and collect all listings."""
    urls = set()
    
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1)
    
    scroll_position = 0
    scroll_step = 500
    max_scrolls = 30
    
    for _ in range(max_scrolls):
        urls.update(collect_visible_urls(driver))
        scroll_position += scroll_step
        driver.execute_script(f"window.scrollTo(0, {scroll_position});")
        time.sleep(pause_time)
        
        page_height = driver.execute_script("return document.body.scrollHeight")
        window_height = driver.execute_script("return window.innerHeight")
        current_scroll = driver.execute_script("return window.pageYOffset")
        
        if current_scroll + window_height >= page_height - 100:
            time.sleep(1.5)
            urls.update(collect_visible_urls(driver))
            break
    
    return urls

def get_total_listings_count(driver):
    """Get the total number of listings shown in search results."""
    try:
        soup = BeautifulSoup(driver.page_source, "html.parser")
        text = soup.get_text()
        # Match patterns like "Over 1,000 places" or "300+ stays" or "45 homes"
        match = re.search(r'(?:Over\s+)?([\d,]+)\+?\s*(?:places|stays|homes|results)', text, re.I)
        if match:
            count = int(match.group(1).replace(',', ''))
            return count
    except:
        pass
    return None

def is_no_results(driver):
    """Check if the page has no results."""
    page_source = driver.page_source.lower()
    indicators = ["no exact matches", "no results", "0 places", "try adjusting", "can't find"]
    return any(ind in page_source for ind in indicators)

def paginate_all_pages(driver, base_url, already_collected, max_pages=15):
    """Go through all pages using URL-based pagination."""
    page_urls = set()
    page_num = 1
    consecutive_no_new = 0
    
    while page_num <= max_pages:
        # For pages 2+, navigate using items_offset parameter
        if page_num > 1:
            offset = (page_num - 1) * 18
            if "items_offset=" in base_url:
                page_url = re.sub(r'items_offset=\d+', f'items_offset={offset}', base_url)
            elif "?" in base_url:
                page_url = f"{base_url}&items_offset={offset}"
            else:
                page_url = f"{base_url}?items_offset={offset}"
            
            driver.get(page_url)
            time.sleep(random.uniform(3, 5))
            
            if is_no_results(driver):
                break
        
        # Scroll and collect
        current_page_urls = scroll_and_collect_page(driver)
        new_on_page = current_page_urls - page_urls - already_collected
        page_urls.update(current_page_urls)
        
        if len(new_on_page) == 0:
            consecutive_no_new += 1
            if consecutive_no_new >= 2:
                break
        else:
            consecutive_no_new = 0
        
        # Check for next page
        try:
            next_btn = driver.find_element(By.CSS_SELECTOR, 'a[aria-label="Next"]')
            if not next_btn.is_displayed():
                break
        except:
            break
        
        page_num += 1
    
    return page_urls

    


def get_driver():
    options = Options()
    # options.add_argument("--headless")  # Uncomment to run without a window
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-extensions")
    options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    try:
        driver_path = ChromeDriverManager().install()
        print(f"✓ ChromeDriver path: {driver_path}")
        service = Service(driver_path)
        driver = webdriver.Chrome(service=service, options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        print("✓ Driver initialized successfully")
        return driver
    except Exception as e:
        print(f"❌ Error with webdriver_manager: {e}")
        print("Trying alternative approach...")
        try:
            options.add_argument("--remote-debugging-port=9222")
            driver = webdriver.Chrome(options=options)
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            print("✓ Driver initialized with Chrome's built-in driver")
            return driver
        except Exception as e2:
            print(f"❌ Alternative also failed: {e2}")
            raise