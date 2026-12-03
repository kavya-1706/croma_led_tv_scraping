# Croma - Website Scraping - LED TVs

Python scraper that uses scrapy to scrape LED TV product data from Croma and stores it in MongoDB.

- scrapes all pages using pagination.
- scraped product name, brand, price, ranking, rating, product URL, etc.
- opens specific product pages for overview/description and specifications.
- saves products to MongoDB.
- updates existing products, instead of creating duplicates.
- records progress and errors with timestamps in logs.txt.

## Technologies:

- Python
- Requests
- Scrapy 
- MongoDB, PyMongo

## Setup Instructions:

1. Clone the repository and open the project folder.

2. Install dependencies:
   pip install -r requirements.txt

3. Start a local MongoDB server on localhost:27017 (run 'mongosh' on cmd/terminal).

4. Run the scraper:
   python scraper.py

The products are saved in the "led_tvs" collection in the "croma" database.

## Files:

- scraper.py — scraper
- scraper_working.ipynb — notebook used to explore and test the scraping process
- requirements.txt — python dependencies
- led_tvs.json — exported MongoDB collection
- logs.txt — logs for progress and error messages

## Made by- Kavya Anil (anilkavya266@gmail.com)