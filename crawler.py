#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import json
import time
import random
import re
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import MAX_PAGES, PAGE_DELAY_MIN, PAGE_DELAY_MAX, PAGE_LOAD_WAIT, CSV_FILENAME, JSON_FILENAME, BASE_URL

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MultiThreadCrawler:
    def __init__(self, num_threads=4):
        self.base_url = "https://bds123.vn"
        self.num_threads = num_threads
        self.results = []
        self.lock = threading.Lock()
        
    def create_driver(self):
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        prefs = {
            "profile.managed_default_content_settings.images": 2,
            "profile.default_content_setting_values.stylesheets": 2
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        try:
            # Clear cache and reinstall driver
            driver_path = ChromeDriverManager().install()
            
            # Make sure we have the correct executable path
            if not driver_path.endswith('.exe'):
                import os
                driver_dir = os.path.dirname(driver_path)
                for file in os.listdir(driver_dir):
                    if file.endswith('.exe') and 'chromedriver' in file:
                        driver_path = os.path.join(driver_dir, file)
                        break
            
            service = Service(driver_path)
            driver = webdriver.Chrome(service=service, options=chrome_options)
            return driver
        except Exception as e:
            logger.error(f"Failed to create driver: {e}")
            return None
    
    def get_page(self, driver, url, wait_time=PAGE_LOAD_WAIT):
        try:
            driver.get(url)
            WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(3)
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            return soup
        except Exception as e:
            logger.error(f"Error loading page {url}: {e}")
            return None
    
    def parse_property_listing(self, listing_element):
        try:
            property_data = {}
            
            details_container = listing_element.find('div', class_='d-flex text-nowrap mb-2')
            if details_container:
                price_element = details_container.find('span', class_='text-pink fw-semibold fs-5-5')
                if price_element:
                    property_data['price'] = price_element.get_text(strip=True)
                else:
                    price_spans = details_container.find_all('span', class_=re.compile(r'.*pink.*'))
                    for span in price_spans:
                        text = span.get_text(strip=True)
                        if any(keyword in text.lower() for keyword in ['tỷ', 'triệu', 'ty', 'trieu']):
                            property_data['price'] = text
                            break
                
                area_spans = details_container.find_all('span', class_='d-flex align-items-center')
                for span in area_spans:
                    text = span.get_text(strip=True)
                    if 'm²' in text or 'm2' in text:
                        property_data['area'] = text
                        break
                
                for span in area_spans:
                    text = span.get_text(strip=True)
                    if 'pn' in text.lower():
                        bedroom_match = re.search(r'(\d+)', text)
                        if bedroom_match:
                            property_data['bedrooms'] = bedroom_match.group(1)
                        else:
                            property_data['bedrooms'] = text
                        break
                
                for span in area_spans:
                    text = span.get_text(strip=True)
                    if 'wc' in text.lower():
                        bathroom_match = re.search(r'(\d+)', text)
                        if bathroom_match:
                            property_data['bathrooms'] = bathroom_match.group(1)
                        else:
                            property_data['bathrooms'] = text
                        break
            
            project_location_div = listing_element.find('div', class_='d-flex align-items-center mb-2')
            if project_location_div:
                project_link = project_location_div.find('a', class_='text-body text-nowrap hover-underline')
                if project_link:
                    property_data['project_name'] = project_link.get_text(strip=True)
                
                location_links = project_location_div.find_all('a', class_='text-body line-row-1 hover-underline')
                if location_links:
                    location_link = location_links[-1]
                    property_data['location'] = location_link.get_text(strip=True)
            
            img_element = listing_element.find('figure', class_='post_thumb')
            if img_element:
                img_tag = img_element.find('img')
                if img_tag:
                    property_data['image_url'] = img_tag.get('src', '')
                    if property_data['image_url'] and not property_data['image_url'].startswith('http'):
                        property_data['image_url'] = self.base_url + property_data['image_url']
            
            return property_data
            
        except Exception as e:
            logger.error(f"Error parsing property listing: {e}")
            return None
    
    def crawl_page(self, page_num, search_url):
        driver = self.create_driver()
        if not driver:
            return []
        
        try:
            if page_num == 1:
                page_url = search_url
            else:
                if '?' in search_url:
                    page_url = f"{search_url}&page={page_num}"
                else:
                    page_url = f"{search_url}?page={page_num}"
            
            logger.info(f"Thread {threading.current_thread().name}: Crawling page {page_num}")
            
            soup = self.get_page(driver, page_url)
            if not soup:
                return []
            
            listings = soup.find_all('li', class_=re.compile(r'bg-white.*rounded-4.*shadow-md.*border.*p-3.*mb-3.*row.*gx-0.*align-items-center'))
            
            if not listings:
                listings = soup.find_all('li', class_='bg-white')
            
            if not listings:
                listings = soup.find_all('li', attrs={'data-item-id': True})
            
            if not listings:
                logger.warning(f"Thread {threading.current_thread().name}: No listings found on page {page_num}")
                return []
            
            page_properties = []
            for listing in listings:
                property_data = self.parse_property_listing(listing)
                if property_data and property_data.get('price'):
                    page_properties.append(property_data)
            
            logger.info(f"Thread {threading.current_thread().name}: Found {len(page_properties)} properties on page {page_num}")
            
            time.sleep(random.uniform(PAGE_DELAY_MIN, PAGE_DELAY_MAX))
            return page_properties
            
        except Exception as e:
            logger.error(f"Thread {threading.current_thread().name}: Error crawling page {page_num}: {e}")
            return []
        finally:
            driver.quit()
    
    def crawl_all_pages(self, search_url, max_pages=MAX_PAGES):
        logger.info(f"Starting multi-threaded crawling with {self.num_threads} threads")
        logger.info(f"Total pages to crawl: {max_pages}")
        
        all_properties = []
        
        with ThreadPoolExecutor(max_workers=self.num_threads) as executor:
            future_to_page = {
                executor.submit(self.crawl_page, page_num, search_url): page_num 
                for page_num in range(1, max_pages + 1)
            }
            
            for future in as_completed(future_to_page):
                page_num = future_to_page[future]
                try:
                    page_properties = future.result()
                    if page_properties:
                        with self.lock:
                            all_properties.extend(page_properties)
                            logger.info(f"Total properties collected so far: {len(all_properties)}")
                except Exception as e:
                    logger.error(f"Page {page_num} generated an exception: {e}")
        
        return all_properties
    
    def save_to_csv(self, properties, filename=CSV_FILENAME):
        if not properties:
            logger.warning("No properties to save")
            return
        
        df = pd.DataFrame(properties)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        logger.info(f"Saved {len(properties)} properties to {filename}")
    
    def save_to_json(self, properties, filename=JSON_FILENAME):
        if not properties:
            logger.warning("No properties to save")
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(properties, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved {len(properties)} properties to {filename}")

def main():
    crawler = MultiThreadCrawler(num_threads=4)
    
    try:
        search_url = BASE_URL
        
        logger.info(f"Starting to crawl all data from: {search_url}")
        logger.info(f"Maximum pages to crawl: {MAX_PAGES}")
        
        start_time = time.time()
        properties = crawler.crawl_all_pages(search_url)
        end_time = time.time()
        
        if properties:
            crawler.save_to_csv(properties)
            crawler.save_to_json(properties)
            
            print(f"\n=== CRAWLING COMPLETED ===")
            print(f"Total properties found: {len(properties)}")
            print(f"Time taken: {end_time - start_time:.2f} seconds")
            print(f"Data saved to:")
            print(f"  - {CSV_FILENAME}")
            print(f"  - {JSON_FILENAME}")
        else:
            print("No properties found.")
    
    except Exception as e:
        logger.error(f"Error in main: {e}")

if __name__ == "__main__":
    main()