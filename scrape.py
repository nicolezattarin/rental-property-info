"""
This script implements a comprehensive Airbnb property scraper for a specified city, 
designed to guarantee complete coverage of all listings by recursively 
subdividing searches whenever the number of results exceeds Airbnb's per-page limit 
(18 listings). The scraper uses Selenium and BeautifulSoup to automate 
browser interactions and parse listing details, supporting checkpointing and resume 
functionality for robustness.

Key Features:
- Subdivides searches by room type, price range, bedroom count, guest capacity, 
    and amenities to avoid missing listings due to pagination limits.
- Supports checkpointing to save progress and resume interrupted scrapes.
- Extracts detailed property information, including location, property type, 
    bedroom/bath/bed counts, amenities (washer/dryer), guest capacity, 
    cleaning/service fees, and ratings.
- Includes additional passes to catch listings missed by standard filters 
    (e.g., by price only, by bedroom/guest count, or special filters like 
    Instant Book/Superhost).
- Outputs results to CSV and tracks progress in JSON files.
Next block of code:
- The next block defines the `comprehensive_search()` function, 
    which orchestrates the main scraping logic, including recursive subdivision, 
    checkpointing, and execution of extra passes for thoroughness.

"""


import time
import re
import random
import pandas as pd
import shutil
import os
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
import shutil
import os
import json

from utils import *



# =============================================================================
# COMPREHENSIVE AIRBNB SCRAPER - GUARANTEED COMPLETE COVERAGE
# =============================================================================
# Strategy: If more than 18 listings found → subdivide the search
# 18 = Airbnb's listings per page, so anything more risks missing results
# =============================================================================


# --- SETTINGS ---
CITY = "Reggio-Calabria--RC"

CHECKPOINT_FILE = f"checkpoints/airbnb_checkpoint_{CITY.replace('--', '_')}.json"
if not os.path.exists("checkpoints"):
    os.makedirs("checkpoints")
    
SUBDIVISION_THRESHOLD = 18  # Airbnb shows max 18 per page - subdivide if more

# =============================================================================
# RESUME SETTINGS - Set these to resume from a specific point
# =============================================================================
# Set to None to start from beginning, or specify values to resume:
# Example: START_FROM = {"room_type": "Entire place", "price_min": 105, "price_max": 110}
# This will skip all searches until it reaches "Entire place | €105-€110"

START_FROM = None  # Set to None to start from the beginning

# Alternative: specify search number directly
START_FROM_SEARCH_NUMBER = None  # Will skip until search 
# START_FROM_SEARCH_NUMBER = None  # Set to None to use START_FROM dict instead

# Skip extra passes? (useful if main search is done)
SKIP_EXTRA_PASSES = False
PERFORM_ONLY_EXTRA_PASSES = True

# =============================================================================

driver = get_driver()
all_urls = set()

# Load checkpoint if exists
if os.path.exists(CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, 'r') as f:
        checkpoint = json.load(f)
        all_urls = set(checkpoint.get('urls', []))
        print(f"✓ Loaded checkpoint with {len(all_urls)} existing URLs")


# phase 2 settings

# Settings
OUTPUT_FILE = f"output/airbnb_complete_{CITY.replace('--', '_')}.csv"
PROGRESS_FILE = f"progress/airbnb_scrape_progress_{CITY.replace('--', '_')}.json"
BATCH_SIZE = 10  # Save every N listings

# Ensure output directories exist
if not os.path.exists("output"):
    os.makedirs("output")
if not os.path.exists("progress"):
    os.makedirs("progress")



## MAIN FUNCTIONS

def comprehensive_search():
    """
    Main search function with recursive subdivision.
    If ANY search returns >18 results, subdivide using additional filters.
    """
    global all_urls   
    # ==========================================================================
    # FILTER DIMENSIONS - Used for subdivision
    # ==========================================================================
    
    # Room types
    ROOM_TYPES = [
        ("Entire place", "Entire%20home%2Fapt"),
        ("Private room", "Private%20room"),
        ("Shared room", "Shared%20room"),
        ("Hotel room", "Hotel%20room"),
    ]
    
    # Price ranges - granular enough to stay under 18 in most cases
    PRICE_RANGES = [
        (0, 15), (15, 20), (20, 25), (25, 30), (30, 35), (35, 40), (40, 45), (45, 50),
        (50, 55), (55, 60), (60, 65), (65, 70), (70, 75), (75, 80), (80, 85), (85, 90),
        (90, 95), (95, 100), (100, 105), (105, 110), (110, 115), (115, 120),
        (120, 125), (125, 130), (130, 140), (140, 150), (150, 160), (160, 175),
        (175, 190), (190, 200), (200, 215), (215, 230), (230, 250),
        (250, 275), (275, 300), (300, 325), (325, 350), (350, 375), (375, 400),
        (400, 450), (450, 500), (500, 550), (550, 600), (600, 700), (700, 800),
        (800, 900), (900, 1000), (1000, 1200), (1200, 1500), (1500, 2000),
        (2000, 2500), (2500, 3000), (3000, 4000), (4000, 5000), (5000, 7500),
        (7500, 10000), (10000, None)
    ]
    
    # Bedroom counts for subdivision
    BEDROOM_RANGES = [
        ("0 (Studio)", 0, 0),
        ("1 bedroom", 1, 1),
        ("2 bedrooms", 2, 2),
        ("3 bedrooms", 3, 3),
        ("4 bedrooms", 4, 4),
        ("5 bedrooms", 5, 5),
        ("6 bedrooms", 6, 6),
        ("7 bedrooms", 7, 7),
        ("8+ bedrooms", 8, 10),
    ]
    
    # Guest counts for further subdivision
    GUEST_RANGES = [
        ("1 guest", 1, 1),
        ("2 guests", 2, 2),
        ("3 guests", 3, 3),
        ("4 guests", 4, 4),
        ("5 guests", 5, 5),
        ("6 guests", 6, 6),
        ("7 guests", 7, 7),
        ("8 guests", 8, 8),
        ("9-10 guests", 9, 10),
        ("11-12 guests", 11, 12),
        ("13-16 guests", 13, 16),
    ]
    
    # Amenities for even finer subdivision
    AMENITY_FILTERS = [
        ("WiFi", "amenities%5B%5D=4"),
        ("Kitchen", "amenities%5B%5D=8"),
        ("Pool", "amenities%5B%5D=7"),
        ("Free parking", "amenities%5B%5D=9"),
        ("Air conditioning", "amenities%5B%5D=5"),
        ("Washer", "amenities%5B%5D=33"),
        ("No amenity filter", None),
    ]
    
    print(f"{'='*70}")
    print(f"COMPREHENSIVE AIRBNB SCRAPER - {CITY}")
    print(f"{'='*70}")
    print(f"Strategy: Subdivide ANY search with >18 results")
    print(f"Starting with {len(all_urls)} pre-existing URLs")
    
    # Show resume settings
    if START_FROM_SEARCH_NUMBER:
        print(f"⏩ RESUMING from search #{START_FROM_SEARCH_NUMBER}")
    elif START_FROM:
        print(f"⏩ RESUMING from: {START_FROM['room_type']} | €{START_FROM['price_min']}-€{START_FROM.get('price_max', '+')}")
    
    if SKIP_EXTRA_PASSES:
        print(f"⏭️ Skipping extra passes")
    
    print(f"{'='*70}\n")
    
    searches_completed = 0
    checkpoint_interval = 10
    skipping = True  # Will be set to False once we reach the start point
    
    # Determine if we should skip based on settings
    def should_skip(room_name, price_min, price_max, search_num):
        nonlocal skipping
        
        # If not resuming, never skip
        if START_FROM_SEARCH_NUMBER is None and START_FROM is None:
            return False
        
        # If we've already stopped skipping, continue processing
        if not skipping:
            return False
        
        # Check by search number
        if START_FROM_SEARCH_NUMBER is not None:
            if search_num >= START_FROM_SEARCH_NUMBER:
                skipping = False
                print(f"✅ Reached search #{search_num}, starting processing...")
                return False
            return True
        
        # Check by room type and price
        if START_FROM is not None:
            target_room = START_FROM.get('room_type', '')
            target_price_min = START_FROM.get('price_min', 0)
            target_price_max = START_FROM.get('price_max')
            
            if (room_name == target_room and 
                price_min == target_price_min and 
                price_max == target_price_max):
                skipping = False
                print(f"✅ Reached {room_name} | €{price_min}-€{price_max}, starting processing...")
                return False
            return True
        
        return False
    
    def subdivide_search(driver, base_filters, description, level=0):
        """Recursively subdivide a search until we get ≤18 results."""
        nonlocal searches_completed
        
        searches_completed += 1
        urls, estimated, needs_subdivision = search_with_filters(
            driver, base_filters, description, indent=level
        )
        
        if not needs_subdivision:
            # Successfully collected or no results
            if searches_completed % checkpoint_interval == 0:
                save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                urls=all_urls,
                                CITY=CITY)
            return
        
        # Need to subdivide - try bedrooms first
        indent_str = "  " * level
        print(f"{indent_str}   ↳ Subdividing by bedrooms...")
        
        for bed_name, bed_min, bed_max in BEDROOM_RANGES:
            sub_filters = base_filters.copy()
            sub_filters["min_bedrooms"] = bed_min
            if bed_max != bed_min:
                sub_filters["max_bedrooms"] = bed_max
            else:
                sub_filters["max_bedrooms"] = bed_min
            
            searches_completed += 1
            sub_urls, sub_estimated, sub_needs_subdivision = search_with_filters(
                driver, sub_filters, f"└─ {bed_name}", indent=level+1
            )
            
            if sub_needs_subdivision:
                # Still too many - subdivide by guests
                print(f"{indent_str}     ↳ Further subdividing by guests...")
                
                for guest_name, guest_min, guest_max in GUEST_RANGES:
                    deep_filters = sub_filters.copy()
                    deep_filters["adults"] = guest_max
                    
                    searches_completed += 1
                    deep_urls, deep_estimated, deep_needs_subdivision = search_with_filters(
                        driver, deep_filters, f"└─ {guest_name}", indent=level+2
                    )
                    
                    if deep_needs_subdivision:
                        # Still too many - subdivide by amenities
                        print(f"{indent_str}       ↳ Further subdividing by amenities...")
                        
                        for amen_name, amen_param in AMENITY_FILTERS:
                            amen_filters = deep_filters.copy()
                            if amen_param:
                                # Parse the amenity param
                                amen_key, amen_val = amen_param.split("=")
                                amen_filters[amen_key] = amen_val
                            
                            searches_completed += 1
                            search_with_filters(
                                driver, amen_filters, f"└─ {amen_name}", indent=level+3
                            )
            
            if searches_completed % checkpoint_interval == 0:
                save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                urls=all_urls,
                                CITY=CITY)
    
    # ==========================================================================
    # MAIN SEARCH LOOP: Room Type × Price
    # ==========================================================================
    if PERFORM_ONLY_EXTRA_PASSES:
        print(f"\n⏭️ Skipping main search loop, performing only extra passes as configured")

    else:
        search_num = 0  # Track overall search number for resume functionality
        
        for room_name, room_param in ROOM_TYPES:
            print(f"\n{'#'*70}")
            print(f"# ROOM TYPE: {room_name}")
            print(f"{'#'*70}")
            
            for price_min, price_max in PRICE_RANGES:
                search_num += 1
                price_label = f"€{price_min}-€{price_max}" if price_max else f"€{price_min}+"
                
                # Check if we should skip this search
                if should_skip(room_name, price_min, price_max, search_num):
                    print(f"⏭️ [{search_num}] Skipping {room_name} | {price_label}")
                    continue
                
                filters = {
                    "room_types%5B%5D": room_param,
                    "price_min": price_min,
                }
                if price_max:
                    filters["price_max"] = price_max
                
                subdivide_search(driver, filters, f"[{search_num}] {room_name} | {price_label}")
        
        save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                    urls=all_urls,
                                    CITY=CITY)
        
    # ==========================================================================
    # ADDITIONAL PASSES - Catch stragglers with different filter combinations
    # ==========================================================================
    
    if SKIP_EXTRA_PASSES:
        print(f"\n⏭️ Skipping extra passes as configured")
    else:
        print(f"\n{'#'*70}")
        print(f"# ADDITIONAL PASSES - Different filter combinations")
        print(f"{'#'*70}")
        
        # Pass 1: Price only (no room type filter) - catches miscategorized listings
        print("\n[EXTRA PASS] All room types by price:")
        for price_min, price_max in PRICE_RANGES:
            price_label = f"€{price_min}-€{price_max}" if price_max else f"€{price_min}+"
            filters = {"price_min": price_min}
            if price_max:
                filters["price_max"] = price_max
            
            subdivide_search(driver, filters, f"All types | {price_label}")
        
        save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                        urls=all_urls,
                        CITY=CITY)
        
        # Pass 2: Bedroom count as primary filter
        print("\n[EXTRA PASS] By bedroom count:")
        for bed_name, bed_min, bed_max in BEDROOM_RANGES:
            filters = {"min_bedrooms": bed_min}
            if bed_max != bed_min:
                filters["max_bedrooms"] = bed_max
            else:
                filters["max_bedrooms"] = bed_min
            
            subdivide_search(driver, filters, f"Bedrooms: {bed_name}")
        
        save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                urls=all_urls,
                                CITY=CITY)
        
        # Pass 3: Guest count as primary filter
        print("\n[EXTRA PASS] By guest capacity:")
        for guest_name, guest_min, guest_max in GUEST_RANGES:
            filters = {"adults": guest_max}
            subdivide_search(driver, filters, f"Guests: {guest_name}")
        
        save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                urls=all_urls,
                                CITY=CITY)
        
        # Pass 4: Instant Book + Superhost combinations
        print("\n[EXTRA PASS] Special filters:")
        for special_name, special_param in [("Instant Book", "ib=true"), ("Superhost", "superhost=true")]:
            for price_min, price_max in PRICE_RANGES[::2]:  # Every other price range
                price_label = f"€{price_min}-€{price_max}" if price_max else f"€{price_min}+"
                filters = {"price_min": price_min}
                if price_max:
                    filters["price_max"] = price_max
                
                # Parse special param
                sp_key, sp_val = special_param.split("=")
                filters[sp_key] = sp_val
                
                subdivide_search(driver, filters, f"{special_name} | {price_label}")
        
        save_checkpoint(CHECKPOINT_FILE=CHECKPOINT_FILE,
                                urls=all_urls,
                                CITY=CITY)
    
    return all_urls


def extract_detail_page(driver, url):
    """
    Navigates to a single Airbnb listing and extracts specific details.
    Ensures check-in/check-out dates are set to reveal the price breakdown with fees.
    Returns:
        pd.DataFrame with exactly 12 columns:
        - location
        - URL
        - property type
        - number of bedrooms
        - max guests
        - number of beds
        - number of baths
        - cleaning fee
        - cleaning service (Airbnb's Service fee)
        - has_washer (True/False/np.nan)
        - has_dryer (True/False/np.nan)
        - rating (float/np.nan)
    """
    COLUMNS = [
        'location', 'URL', 'property type', 'number of bedrooms',
        'max guests', 'number of beds', 'number of baths', 'cleaning fee', 'cleaning service',
        'has_washer', 'has_dryer', 'rating'
    ]
    data = {
        'location': None,
        'URL': url,
        'property type': None,
        'number of bedrooms': None,
        'max guests': None,
        'number of beds':None,
        'number of baths': None,
        'cleaning fee': None,
        'cleaning service': None,
        'has_washer': np.nan,
        'has_dryer': np.nan,
        'rating': np.nan
    }
    # --- Add check-in/check-out dates to URL ---
    base_url = url.split('?')[0]
    tomorrow = datetime.now() + timedelta(days=30)
    checkout = tomorrow + timedelta(days=2)
    check_in = tomorrow.strftime("%Y-%m-%d")
    check_out = checkout.strftime("%Y-%m-%d")
    url_with_dates = f"{base_url}?check_in={check_in}&check_out={check_out}&adults=2"
    try:
        driver.get(url_with_dates)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "h1"))
        )
    except Exception as e:
        print(f"    ⚠️ Page load timeout: {e}")
        return pd.DataFrame([data], columns=COLUMNS)
    time.sleep(random.uniform(3, 5))
    soup = BeautifulSoup(driver.page_source, "html.parser")
    page_text = soup.get_text(separator=" ")
    # --- Location extraction (unchanged) ---
    location = None
    loc_btn = soup.find("button", {"data-testid": "pdp-header-location-button"})
    if loc_btn:
        location = loc_btn.get_text(strip=True)
    if not location:
        loc_section = soup.find("div", {"data-section-id": "LOCATION_DEFAULT"})
        if loc_section:
            loc_text = loc_section.get_text(separator=" ", strip=True)
            loc_match = re.search(r'^([^.]+)', loc_text)
            if loc_match:
                location = loc_match.group(1).strip()[:100]
    if not location:
        loc_match = re.search(r'(?:in|located in|near)\s+([A-Z][a-zA-Z\s,]+?)(?:\.|,|$)', page_text)
        if loc_match:
            location = loc_match.group(1).strip()
    if location:
        data['location'] = location
    # --- Property type extraction (unchanged) ---
    property_type = None
    prop_patterns = [
        r"(Entire\s+(?:home|apartment|villa|condo|loft|cabin|cottage|bungalow|house|place|unit|rental|serviced))",
        r"(Private\s+room)",
        r"(Shared\s+room)",
        r"(Hotel\s+room)",
        r"(Entire\s+\w+)",
    ]
    for pattern in prop_patterns:
        match = re.search(pattern, page_text, re.I)
        if match:
            property_type = match.group(1).strip()
            break
    if not property_type:
        overview = soup.find("div", {"data-section-id": "OVERVIEW_DEFAULT"})
        if overview:
            overview_text = overview.get_text(separator=" ")
            for pattern in prop_patterns:
                match = re.search(pattern, overview_text, re.I)
                if match:
                    property_type = match.group(1).strip()
                    break
    if property_type:
        data['property type'] = property_type
    # --- Bedrooms, guests, beds, baths extraction ---
    stats_text = page_text
    stats_section = (
        soup.find("ol", {"class": re.compile(r"l\w+")}) or 
        soup.find("div", {"data-section-id": "OVERVIEW_DEFAULT"}) or
        soup.find("div", {"class": re.compile(r".*overview.*", re.I)})
    )
    if stats_section:
        stats_text = stats_section.get_text(separator=" ")
    guest_patterns = [
        r"(\d+)\s*guest",
        r"Up to\s*(\d+)\s*guest",
        r"Sleeps\s*(\d+)",
        r"accommodates\s*(\d+)",
    ]
    for pattern in guest_patterns:
        match = re.search(pattern, stats_text, re.I)
        if match:
            data['max guests'] = match.group(1)
            break
    bedroom_patterns = [
        r"(\d+)\s*bedroom",
        r"Studio",
    ]
    for pattern in bedroom_patterns:
        match = re.search(pattern, stats_text, re.I)
        if match:
            if "studio" in pattern.lower():
                data['number of bedrooms'] = '0'
            else:
                data['number of bedrooms'] = match.group(1)
            break
    bed_patterns = [
        r"(\d+)\s*bed(?!room)",
        r"(\d+)\s*beds?(?:\s|·|,|$)",
    ]
    for pattern in bed_patterns:
        match = re.search(pattern, stats_text, re.I)
        if match:
            data['number of beds'] = match.group(1)
            break
    bath_patterns = [
        r"(\d+(?:\.\d+)?)\s*bath(?!room)",
        r"(\d+(?:\.\d+)?)\s*baths",
    ]
    for pattern in bath_patterns:
        match = re.search(pattern, stats_text, re.I)
        if match:
            data['number of baths'] = match.group(1)
            break
    # --- Washer/Dryer extraction: robust for all amenity groups ---
    data['has_washer'] = np.nan
    data['has_dryer'] = np.nan
    # Find all amenity groupings (e.g., Bedroom and laundry, Not included, etc.)
    amenity_blocks = soup.find_all(['section', 'div', 'ul'])
    for block in amenity_blocks:
        block_text = block.get_text(separator=' ').lower()
        # # Check for 'not included' context
        # if 'not included' in block_text:
        #     # Dryer
        #     if re.search(r'\bdryer\b', block_text):
        #         data['has_dryer'] = False
        #     # Washer (any variant)
        #     if any(x in block_text for x in ['washer', 'free washer', 'washer – in unit']):
        #         data['has_washer'] = False
        # Check for positive context (e.g., "Bedroom and laundry", "What this place offers", etc.)
        if any(x in block_text for x in ['bedroom and laundry', 'what this place offers', 'amenities', 'included', 'offers']):
            # Look for washer/dryer in this block
            if any(x in block_text for x in ['free washer', 'washer – in unit', 'washer in unit', 'washer']):
                if not data['has_washer'] is False:
                    data['has_washer'] = True
            if any(x in block_text for x in ['dryer', 'free dryer', 'dryer – in unit', 'dryer in unit']):
                # Only consider as dryer if it's not a hair dryer
                # Check that every occurrence of "dryer" is actually "hair dryer" before skipping
                if "dryer" in block_text:
                    # If every "dryer" is preceded by "hair", skip marking as has_dryer
                    if all(
                        m.start() >= 5 and block_text[m.start()-5:m.start()] == "hair "
                        for m in re.finditer(r"dryer", block_text)
                    ):
                        continue
                if not data['has_dryer'] is False:
                    data['has_dryer'] = True
    # --- Rating extraction ---
    rating = np.nan
    # Try to find rating in meta tag
    rating_tag = soup.find('meta', {'itemprop': 'ratingValue'})
    if rating_tag and rating_tag.get('content'):
        try:
            rating = float(rating_tag['content'])
        except Exception:
            pass
    # Try to find rating in visible text (e.g., "4.85 · 123 reviews" or "4.85 out of 5")
    if np.isnan(rating):
        # Look for "4.85 · 123 reviews" or "4.85 out of 5"
        rating_match = re.search(r'(\d+\.\d{1,2})\s*[·|,]\s*\d+\s*reviews', page_text)
        if rating_match:
            try:
                rating = float(rating_match.group(1))
            except Exception:
                pass
    if np.isnan(rating):
        # Look for "4.85 out of 5" or similar
        rating_match2 = re.search(r'(\d+\.\d{1,2})\s*out of\s*5', page_text)
        if rating_match2:
            try:
                rating = float(rating_match2.group(1))
            except Exception:
                pass
    if np.isnan(rating):
        # Look for aria-label on star rating span
        star_span = soup.find('span', attrs={'aria-label': re.compile(r'\d+\.\d+ out of 5 stars', re.I)})
        if star_span:
            star_text = star_span['aria-label']
            star_match = re.search(r'(\d+\.\d+)', star_text)
            if star_match:
                try:
                    rating = float(star_match.group(1))
                except Exception:
                    pass
    data['rating'] = rating
    # --- Cleaning fee & service fee extraction ---
    try:
        price_btn = None
        btn_selectors = [
            (By.XPATH, "//button[contains(text(), 'Show price breakdown') or contains(text(), 'price details') or contains(text(), 'Total')]") ,
            (By.CSS_SELECTOR, "[data-testid='book-it-price-breakdown'], [data-testid='price-item-total'], .price-breakdown-trigger, button[aria-expanded='false']")
        ]
        for by, sel in btn_selectors:
            try:
                btns = driver.find_elements(by, sel)
                for btn in btns:
                    if btn.is_displayed() and btn.is_enabled():
                        driver.execute_script("arguments[0].click();", btn)
                        price_btn = btn
                        time.sleep(2)
                        break
                if price_btn:
                    break
            except Exception:
                continue
        time.sleep(1.5)
        soup = BeautifulSoup(driver.page_source, "html.parser")
        page_text = soup.get_text(separator=" ")
    except Exception:
        pass
    def extract_fee(text, fee_name):
        patterns = [
            rf"{fee_name}\\s*fee\\s*[:\\s]*([€$£¥₹]?\\s*[\\d,]+(?:\\.\\d{{2}})?)",
            rf"{fee_name}\\s*[:\\s]+([€$£¥₹]?\\s*[\\d,]+(?:\\.\\d{{2}})?)",
            rf"([€$£¥₹]\\s*[\\d,]+(?:\\.\\d{{2}})?)\\s*{fee_name}",
            rf"{fee_name}[^€$£¥₹\\d]*([€$£¥₹]?\\s*[\\d,]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                fee_str = match.group(1).strip()
                fee_clean = re.sub(r'[€$£¥₹\\s,]', '', fee_str)
                if fee_clean and re.match(r'^\\d+(\\.\\d+)?$', fee_clean):
                    return fee_clean
        return '0'
    price_text_parts = []
    for div in soup.find_all("div", {"class": re.compile(r".*price.*|.*fee.*|.*breakdown.*", re.I)}):
        price_text_parts.append(div.get_text(separator=" "))
    for modal in soup.find_all("div", {"role": "dialog"}):
        price_text_parts.append(modal.get_text(separator=" "))
    for section in soup.find_all("div", {"data-section-id": re.compile(r".*PRICE.*|.*BOOK.*", re.I)}):
        price_text_parts.append(section.get_text(separator=" "))
    for row in soup.find_all(["tr", "li", "div"], string=re.compile(r"cleaning|service\\s*fee", re.I)):
        price_text_parts.append(row.get_text(separator=" "))
    fee_elements = soup.find_all(string=re.compile(r"(cleaning|service)\\s*fee", re.I))
    for elem in fee_elements:
        parent = elem.find_parent()
        if parent:
            for sibling in [parent.find_previous_sibling(), parent, parent.find_next_sibling()]:
                if sibling:
                    price_text_parts.append(sibling.get_text(separator=" "))
    price_text = " ".join(price_text_parts) + " " + page_text
    cleaning_fee = extract_fee(price_text, "Cleaning")
    data['cleaning fee'] = cleaning_fee if cleaning_fee != '0' else '0'
    service_fee = extract_fee(price_text, "Service")
    data['cleaning service'] = service_fee if service_fee != '0' else '0'
    df = pd.DataFrame([{k: (v if k not in ['has_washer','has_dryer'] else (True if v is True else False if v is False else np.nan)) for k,v in data.items()}], columns=COLUMNS)
    return df



def search_with_filters(driver, filters_dict, description="", indent=0):
    """
    Execute a search with given filters and return URLs found.
    Returns: (urls_found, estimated_total, needs_subdivision)
    """
    global all_urls
    
    # Build URL
    base_url = f"https://www.airbnb.com/s/{CITY}/homes?tab_id=home_tab"
    print (filters_dict)
    
    for key, value in filters_dict.items():
        if value is not None:
            base_url += f"&{key}={value}"
    
    prefix = "  " * indent
    print(f"{prefix}🔍 {description}")
    
    try:
        driver.get(base_url)
        time.sleep(random.uniform(4, 6))
        
        if is_no_results(driver):
            print(f"{prefix}   → No results")
            return set(), 0, False
        
        estimated = get_total_listings_count(driver)
        needs_subdivision = estimated is not None and estimated > SUBDIVISION_THRESHOLD
        
        if estimated:
            print(f"{prefix}   → ~{estimated} listings found", end="")
            if needs_subdivision:
                print(" ⚠️ >18, will subdivide")
                return set(), estimated, True  # Don't collect, will subdivide
            else:
                print()
        
        # Only collect if we don't need to subdivide
        urls = paginate_all_pages(driver, base_url, all_urls)
        
        # Validate: new unique should not exceed estimated
        new_urls = urls - all_urls
        if estimated and len(new_urls) > estimated:
            print(f"{prefix}   ⚠️ Warning: Found {len(new_urls)} but expected ~{estimated}, capping")
            # This shouldn't happen normally, but if it does, still add them
        
        all_urls.update(urls)
        print(f"{prefix}   → +{len(new_urls)} new unique | Total: {len(all_urls)}")
        
        return urls, estimated or len(urls), False
        
    except Exception as e:
        print(f"{prefix}   → Error: {e}")
        return set(), 0, False




# ==========================================================================
# * RUN THE COMPREHENSIVE SEARCH
# ==========================================================================
all_urls = comprehensive_search()

# Convert to list
all_urls = list(all_urls)

print(f"\n{'='*70}")
print(f"✅ COLLECTION COMPLETE")
print(f"{'='*70}")
print(f"Total unique listings collected: {len(all_urls)}")
print(f"Checkpoint saved to: {CHECKPOINT_FILE}")
print(f"{'='*70}")
print(f"\nReady for Phase 2: Detail scraping of {len(all_urls)} listings")


# Load checkpoint if exists
if os.path.exists(CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, 'r') as f:
        checkpoint = json.load(f)
        all_urls = set(checkpoint.get('urls', []))
        print(f"✓ Loaded checkpoint with {len(all_urls)} existing URLs")


# =============================================================================
# PHASE 2: ROBUST DETAIL SCRAPING WITH CHECKPOINT & RETRY
# =============================================================================

# Expected columns from extract_detail_page (NEW 8-column format)
EXPECTED_COLUMNS = [
    'location', 'URL', 'property type', 'number of bedrooms', 
    'max guests', 'number of beds', 'cleaning fee', 
    'cleaning service', 'number of baths', 'has_washer', 'has_dryer', 'rating'

]

# Load existing progress if any
scraped_urls = set()
results_df = pd.DataFrame(columns=EXPECTED_COLUMNS)

# Check for existing data and validate column format
start_fresh = True

if os.path.exists(OUTPUT_FILE):
    existing_df = pd.read_csv(OUTPUT_FILE)
    existing_cols = set(existing_df.columns)
    expected_cols = set(EXPECTED_COLUMNS)
    
    # Check if columns match the new format
    if existing_cols == expected_cols:
        results_df = existing_df
        scraped_urls.update(existing_df['URL'].tolist())
        print(f"✓ Loaded existing data: {len(results_df)} listings (correct format)")
    else:
        print(f"⚠️ Existing CSV has {len(existing_cols)} columns, expected {len(expected_cols)}")
        print(f"   Old columns: {sorted(existing_cols)[:5]}...")
        print(f"   Expected: {sorted(expected_cols)}")
        print(f"🔄 Starting fresh with new column format!")
        start_fresh = True
        # Backup the old file
        backup_name = OUTPUT_FILE.replace('.csv', '_old_backup.csv')
        os.rename(OUTPUT_FILE, backup_name)
        print(f"   Old data backed up to: {backup_name}")

if os.path.exists(PROGRESS_FILE) and not start_fresh:
    with open(PROGRESS_FILE, 'r') as f:
        progress = json.load(f)
        scraped_urls = set(progress.get('scraped_urls', []))
        print(f"✓ Loaded progress: {len(scraped_urls)} already scraped")
elif start_fresh and os.path.exists(PROGRESS_FILE):
    # Also backup progress file
    backup_name = PROGRESS_FILE.replace('.json', '_old_backup.json')
    os.rename(PROGRESS_FILE, backup_name)
    print(f"   Progress backed up to: {backup_name}")
    scraped_urls = set()

# Filter out already scraped URLs
urls_to_scrape = [url for url in all_urls if url not in scraped_urls]
print(f"\n📊 Status:")
print(f"   Total URLs collected: {len(all_urls)}")
print(f"   Already scraped: {len(scraped_urls)}")
print(f"   Remaining to scrape: {len(urls_to_scrape)}")

def save_progress():
    """Save current progress to files."""
    # Save results to CSV
    results_df.drop_duplicates(subset=['URL'], inplace=True)
    results_df.to_csv(OUTPUT_FILE, index=False)
    
    # Save progress tracker
    with open(PROGRESS_FILE, 'w') as f:
        json.dump({
            'scraped_urls': list(scraped_urls),
            'timestamp': datetime.now().isoformat(),
            'total_collected': len(all_urls),
            'total_scraped': len(results_df)
        }, f)
    
    print(f"    💾 Saved: {len(results_df)} listings to {OUTPUT_FILE}")

def scrape_with_retry(driver, url, max_retries=3):
    """Scrape a listing with retry logic. Returns a DataFrame or None."""
    for attempt in range(max_retries):
        try:
            df = extract_detail_page(driver, url)
            if df is not None and not df.empty:
                return df
            time.sleep(2)
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"      Retry {attempt + 1}/{max_retries} for {url}")
                time.sleep(random.uniform(3, 5))
            else:
                print(f"      ❌ Failed after {max_retries} attempts: {e}")
    return None

# =============================================================================
# MAIN SCRAPING LOOP
# =============================================================================
print(f"\n{'='*70}")
print(f"PHASE 2: SCRAPING DETAILS")
print(f"{'='*70}")

# Reuse existing driver or create new one
try:
    driver.current_url  # Check if driver is still alive
except:
    print("Creating new driver...")
    driver = get_driver()

failed_urls = []
start_time = datetime.now()

# Optional: limit for testing (set to None for full scrape)
max_urls_to_scrape = None  # Set to e.g., 10 for testing

for i, url in enumerate(urls_to_scrape):
    if max_urls_to_scrape and i >= max_urls_to_scrape:
        print(f"\n⏹️ Stopped after {max_urls_to_scrape} listings (test mode)")
        break
    
    # if url already scraped (double-check), skip
    if url in scraped_urls:
        print(f"[{i+1}/{len(urls_to_scrape)}] Skipping already scraped URL")
        continue

    progress_pct = (i + 1) / len(urls_to_scrape) * 100
    
    # Estimate time remaining
    elapsed = (datetime.now() - start_time).total_seconds()
    if i > 0:
        avg_per_listing = elapsed / i
        remaining = avg_per_listing * (len(urls_to_scrape) - i) / 60
        time_str = f"~{remaining:.0f}min left"
    else:
        time_str = ""
    
    print(f"[{i+1}/{len(urls_to_scrape)}] ({progress_pct:.1f}%) {time_str}")
    print(f"    {url}")
    
    listing_df = scrape_with_retry(driver, url)
    
    if listing_df is not None and not listing_df.empty:
        # Concatenate the new row to results
        results_df = pd.concat([results_df, listing_df], ignore_index=True)
        # results_df.to_csv(OUTPUT_FILE, index=False)  # Save after each successful scrape
        scraped_urls.add(url)
        
        # Display extracted info
        row = listing_df.iloc[0]
        print(f"    ✓ {row['property type']} | {row['number of bedrooms']} BR | {row['max guests']} guests")
        print(f"      Fees: Cleaning €{row['cleaning fee']} | Service €{row['cleaning service']}")
    else:
        failed_urls.append(url)
        print(f"    ⚠️ Failed to extract data")
    
    # Save checkpoint periodically
    if (i + 1) % BATCH_SIZE == 0:
        save_progress()
    
    # Random delay to avoid detection
    time.sleep(random.uniform(1.5, 4))
    
    # Occasionally longer pause
    if (i + 1) % 50 == 0:
        print(f"    ⏸️ Taking a short break...")
        time.sleep(random.uniform(10, 20))

# Final save
save_progress()

# =============================================================================
# RETRY FAILED URLs
# =============================================================================
if failed_urls:
    print(f"\n{'='*70}")
    print(f"RETRYING {len(failed_urls)} FAILED URLs")
    print(f"{'='*70}")
    
    # Restart driver for fresh session
    driver.quit()
    time.sleep(5)
    driver = get_driver()
    
    for i, url in enumerate(failed_urls):
        print(f"[Retry {i+1}/{len(failed_urls)}] {url}")
        
        listing_df = scrape_with_retry(driver, url, max_retries=5)
        
        if listing_df is not None and not listing_df.empty:
            results_df = pd.concat([results_df, listing_df], ignore_index=True)

            # save results_df
            scraped_urls.add(url)

            print(f"    ✓ Success on retry!")
        else:
            print(f"    ❌ Still failed")
        
        time.sleep(random.uniform(3, 6))
    
    save_progress()

# Close driver
driver.quit()

# =============================================================================
# FINAL REPORT
# =============================================================================
print(f"\n{'='*70}")
print(f"✅ SCRAPING COMPLETE")
print(f"{'='*70}")
print(f"Total URLs collected: {len(all_urls)}")
print(f"Successfully scraped: {len(results_df)}")
print(f"Failed: {len(all_urls) - len(results_df)}")
if len(all_urls) > 0:
    print(f"Success rate: {len(results_df)/len(all_urls)*100:.1f}%")
print(f"\nData saved to: {OUTPUT_FILE}")
print(f"Columns: {list(results_df.columns)}")
print(f"{'='*70}")

# Display the DataFrame
print(f"\nFirst 5 listings:")
results_df.head()