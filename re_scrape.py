import requests
import time

print("Fetching products...")
res = requests.get('http://localhost:8000/api/products/')
try:
    products = res.json()
    print(f"Found {len(products)} products.")

    for p in products:
        url = p['product_url']
        print(f"Triggering scrape for {url}")
        requests.post(f'http://localhost:8000/api/scrape/?url={url}')
        time.sleep(2)  # Space them out slightly to allow background tasks to queue smoothly
        
    print("Done triggering scrapes. The backend pipeline is now processing them.")
except Exception as e:
    print("Error:", e)
