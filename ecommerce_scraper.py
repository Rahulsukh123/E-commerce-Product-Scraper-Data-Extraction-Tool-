"""
E-commerce Scraper - Extract product data from online stores
Demonstrates product information extraction, price tracking, and inventory monitoring
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import time
from urllib.parse import urljoin, urlparse
from datetime import datetime
import re
from fake_useragent import UserAgent

class EcommerceScraper:
    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()
        self.products_data = []
        
        # Product categories to track
        self.categories = {
            'books': 'http://books.toscrape.com/',
            'electronics': 'http://books.toscrape.com/catalogue/category/books/electronics_17/index.html',
            'fiction': 'http://books.toscrape.com/catalogue/category/books/fiction_10/index.html'
        }
    
    def get_headers(self):
        """Generate random headers to avoid detection"""
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    def clean_price(self, price_text):
        """Extract numeric price from text"""
        if not price_text:
            return None
        
        # Remove currency symbols and whitespace
        price_text = price_text.replace('£', '').replace('$', '').replace('€', '').strip()
        
        # Extract numbers (including decimals)
        price_match = re.search(r'[\d,.]+', price_text)
        if price_match:
            price_str = price_match.group().replace(',', '')
            try:
                return float(price_str)
            except ValueError:
                return None
        
        return None
    
    def clean_rating(self, rating_text):
        """Convert rating text to numeric value"""
        rating_map = {
            'One': 1, 'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5,
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5
        }
        
        if rating_text in rating_map:
            return rating_map[rating_text]
        
        # Try to extract numeric rating
        rating_match = re.search(r'\d+', str(rating_text))
        if rating_match:
            rating = int(rating_match.group())
            return min(5, max(1, rating))  # Ensure rating is between 1-5
        
        return None
    
    def extract_stock_info(self, stock_text):
        """Extract stock availability information"""
        if not stock_text:
            return {'available': False, 'quantity': None}
        
        stock_text = stock_text.lower().strip()
        
        if 'in stock' in stock_text:
            # Try to extract quantity
            quantity_match = re.search(r'(\d+)', stock_text)
            if quantity_match:
                return {'available': True, 'quantity': int(quantity_match.group())}
            else:
                return {'available': True, 'quantity': None}
        elif 'out of stock' in stock_text or 'unavailable' in stock_text:
            return {'available': False, 'quantity': 0}
        else:
            return {'available': True, 'quantity': None}
    
    def scrape_product_page(self, url, category='general'):
        """Scrape products from a category page"""
        try:
            headers = self.get_headers()
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            products = []
            product_elements = soup.find_all('article', class_='product_pod')
            
            for product_elem in product_elements:
                try:
                    # Extract basic product info
                    title_elem = product_elem.find('h3').find('a') if product_elem.find('h3') else None
                    title = title_elem.get('title', '') if title_elem else 'Unknown Product'
                    
                    price_elem = product_elem.find('p', class_='price_color')
                    price_text = price_elem.text if price_elem else '0.00'
                    price = self.clean_price(price_text)
                    
                    rating_elem = product_elem.find('p', class_='star-rating')
                    rating = self.clean_rating(rating_elem.get('class', [''])[1]) if rating_elem else None
                    
                    stock_elem = product_elem.find('p', class_='instock')
                    stock_info = self.extract_stock_info(stock_elem.text if stock_elem else '')
                    
                    # Extract product URL
                    product_url = urljoin(url, title_elem.get('href', '')) if title_elem else ''
                    
                    # Extract image URL
                    img_elem = product_elem.find('img')
                    image_url = urljoin(url, img_elem.get('src', '')) if img_elem else ''
                    
                    product_data = {
                        'title': title,
                        'price': price,
                        'price_text': price_text,
                        'rating': rating,
                        'available': stock_info['available'],
                        'stock_quantity': stock_info['quantity'],
                        'product_url': product_url,
                        'image_url': image_url,
                        'category': category,
                        'scraped_at': datetime.now().isoformat(),
                        'source_url': url
                    }
                    
                    products.append(product_data)
                    
                except Exception as e:
                    print(f"Error parsing product: {e}")
                    continue
            
            return products
            
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return []
        except Exception as e:
            print(f"Error processing {url}: {e}")
            return []
    
    def scrape_category(self, category_name, base_url, max_pages=3):
        """Scrape all pages in a category"""
        print(f"\n=== Scraping {category_name} ===")
        
        all_products = []
        page = 1
        
        while page <= max_pages:
            # Construct URL for current page
            if page == 1:
                url = base_url
            else:
                # Handle pagination
                if 'catalogue' in base_url:
                    url = base_url.replace('/index.html', f'/page-{page}.html')
                else:
                    url = f"{base_url}catalogue/page-{page}.html"
            
            print(f"Scraping page {page}: {url}")
            
            products = self.scrape_product_page(url, category_name)
            
            if not products:
                print(f"No products found on page {page}. Stopping.")
                break
            
            all_products.extend(products)
            print(f"Found {len(products)} products on page {page}")
            
            # Be respectful
            time.sleep(1)
            page += 1
        
        return all_products
    
    def scrape_all_categories(self, max_pages_per_category=2):
        """Scrape products from all categories"""
        print("=== E-commerce Product Scraper ===")
        print("Scraping products from multiple categories...")
        
        for category_name, base_url in self.categories.items():
            products = self.scrape_category(category_name, base_url, max_pages_per_category)
            self.products_data.extend(products)
            
            # Delay between categories
            time.sleep(2)
        
        return self.products_data
    
    def analyze_products(self, products):
        """Analyze scraped product data"""
        if not products:
            return {}
        
        analysis = {
            'total_products': len(products),
            'categories': {},
            'price_analysis': {},
            'rating_analysis': {},
            'availability': {}
        }
        
        # Category analysis
        for product in products:
            category = product['category']
            if category not in analysis['categories']:
                analysis['categories'][category] = 0
            analysis['categories'][category] += 1
        
        # Price analysis
        prices = [p['price'] for p in products if p['price'] is not None]
        if prices:
            analysis['price_analysis'] = {
                'min_price': min(prices),
                'max_price': max(prices),
                'avg_price': sum(prices) / len(prices),
                'median_price': sorted(prices)[len(prices) // 2]
            }
        
        # Rating analysis
        ratings = [p['rating'] for p in products if p['rating'] is not None]
        if ratings:
            rating_counts = {}
            for rating in ratings:
                rating_counts[rating] = rating_counts.get(rating, 0) + 1
            analysis['rating_analysis'] = rating_counts
        
        # Availability analysis
        available = sum(1 for p in products if p['available'])
        analysis['availability'] = {
            'available': available,
            'unavailable': len(products) - available,
            'availability_rate': (available / len(products)) * 100
        }
        
        return analysis
    
    def find_deals(self, products, max_price=20.0, min_rating=4):
        """Find products that meet certain criteria"""
        deals = []
        
        for product in products:
            if (product['price'] and product['price'] <= max_price and 
                product['rating'] and product['rating'] >= min_rating and
                product['available']):
                deals.append(product)
        
        # Sort by price (lowest first)
        deals.sort(key=lambda x: x['price'] or float('inf'))
        
        return deals
    
    def save_to_csv(self, products, filename='products.csv'):
        """Save products to CSV file"""
        if not products:
            print("No products to save!")
            return
        
        df = pd.DataFrame(products)
        df.to_csv(filename, index=False, encoding='utf-8')
        print(f"Products saved to {filename}")
    
    def save_to_json(self, products, filename='products.json'):
        """Save products to JSON file"""
        if not products:
            print("No products to save!")
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(products, f, indent=2, ensure_ascii=False)
        print(f"Products saved to {filename}")
    
    def generate_report(self, products, filename='product_report.txt'):
        """Generate a text report of the analysis"""
        analysis = self.analyze_products(products)
        deals = self.find_deals(products)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("E-COMMERCE PRODUCT ANALYSIS REPORT\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Summary
            f.write("SUMMARY\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total Products: {analysis['total_products']}\n\n")
            
            # Categories
            f.write("CATEGORIES\n")
            f.write("-" * 20 + "\n")
            for category, count in analysis['categories'].items():
                f.write(f"{category}: {count} products\n")
            f.write("\n")
            
            # Price analysis
            if analysis['price_analysis']:
                f.write("PRICE ANALYSIS\n")
                f.write("-" * 20 + "\n")
                pa = analysis['price_analysis']
                f.write(f"Min Price: £{pa['min_price']:.2f}\n")
                f.write(f"Max Price: £{pa['max_price']:.2f}\n")
                f.write(f"Avg Price: £{pa['avg_price']:.2f}\n")
                f.write(f"Median Price: £{pa['median_price']:.2f}\n\n")
            
            # Rating analysis
            if analysis['rating_analysis']:
                f.write("RATING DISTRIBUTION\n")
                f.write("-" * 20 + "\n")
                for rating, count in sorted(analysis['rating_analysis'].items()):
                    stars = "★" * rating + "☆" * (5 - rating)
                    f.write(f"{stars} ({rating}): {count} products\n")
                f.write("\n")
            
            # Availability
            f.write("AVAILABILITY\n")
            f.write("-" * 20 + "\n")
            av = analysis['availability']
            f.write(f"Available: {av['available']} ({av['availability_rate']:.1f}%)\n")
            f.write(f"Unavailable: {av['unavailable']}\n\n")
            
            # Deals
            f.write("RECOMMENDED DEALS\n")
            f.write("-" * 20 + "\n")
            if deals:
                f.write(f"Found {len(deals)} great deals (≤£20, ≥4★, in stock):\n\n")
                for i, deal in enumerate(deals[:10], 1):  # Top 10 deals
                    stars = "★" * deal['rating'] + "☆" * (5 - deal['rating'])
                    f.write(f"{i}. {deal['title']}\n")
                    f.write(f"   Price: £{deal['price']:.2f} | Rating: {stars} | {deal['category']}\n")
                    f.write(f"   URL: {deal['product_url']}\n\n")
            else:
                f.write("No deals found matching criteria.\n")
        
        print(f"Report saved to {filename}")

def main():
    """Main function to run the e-commerce scraper"""
    print("E-commerce Product Scraper")
    print("=" * 40)
    
    scraper = EcommerceScraper()
    
    # Scrape all categories
    products = scraper.scrape_all_categories(max_pages_per_category=2)
    
    if products:
        print(f"\n✓ Successfully scraped {len(products)} products!")
        
        # Generate analysis
        analysis = scraper.analyze_products(products)
        print(f"Categories found: {list(analysis['categories'].keys())}")
        
        if analysis['price_analysis']:
            print(f"Price range: £{analysis['price_analysis']['min_price']:.2f} - £{analysis['price_analysis']['max_price']:.2f}")
        
        # Find deals
        deals = scraper.find_deals(products)
        print(f"Great deals found: {len(deals)}")
        
        # Save results
        scraper.save_to_csv(products)
        scraper.save_to_json(products)
        scraper.generate_report(products)
        
        print("\nFiles created:")
        print("- products.csv (raw data)")
        print("- products.json (structured data)")
        print("- product_report.txt (analysis report)")
        
    else:
        print("No products were scraped. Check the URLs and try again.")

if __name__ == "__main__":
    main()
