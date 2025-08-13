import json, os, boto3, time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

S3 = boto3.client('s3')
BUCKET = os.environ['ARTIFACTS_BUCKET']

def check_robots_txt(domain, obey_robots=True):
    """Check robots.txt for crawling permissions"""
    if not obey_robots:
        return True
    
    try:
        rp = RobotFileParser()
        rp.set_url(f"{domain}/robots.txt")
        rp.read()
        return rp.can_fetch('*', domain)
    except:
        return True  # If robots.txt can't be read, assume allowed

def crawl_page(url, visited, max_depth, current_depth=0):
    """Recursively crawl pages"""
    if current_depth >= max_depth or url in visited:
        return []
    
    visited.add(url)
    pages = []
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract page data
        page_data = {
            "url": url,
            "title": soup.title.string if soup.title else "",
            "content": soup.get_text()[:1000],  # First 1000 chars
            "links": [],
            "images": [],
            "meta": {}
        }
        
        # Extract meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content')
            if name and content:
                page_data['meta'][name] = content
        
        # Extract links for further crawling
        base_domain = urlparse(url).netloc
        for link in soup.find_all('a', href=True):
            href = urljoin(url, link['href'])
            parsed = urlparse(href)
            
            if parsed.netloc == base_domain and href not in visited:
                page_data['links'].append(href)
        
        # Extract images
        for img in soup.find_all('img', src=True):
            img_src = urljoin(url, img['src'])
            page_data['images'].append(img_src)
        
        pages.append(page_data)
        
        # Recursively crawl linked pages
        if current_depth < max_depth - 1:
            for link in page_data['links'][:5]:  # Limit to 5 links per page
                pages.extend(crawl_page(link, visited, max_depth, current_depth + 1))
                
    except Exception as e:
        print(f"Error crawling {url}: {str(e)}")
    
    return pages

def handler(event, context):
    domain = event.get('source_domain')
    obey = event.get('obey_robots', True)
    depth = int(event.get('depth', 2))
    
    if not domain:
        return {"error": "source_domain is required"}
    
    # Ensure domain has protocol
    if not domain.startswith(('http://', 'https://')):
        domain = f"https://{domain}"
    
    # Check robots.txt
    if not check_robots_txt(domain, obey):
        return {"error": "Crawling not allowed by robots.txt"}
    
    # Perform crawl
    visited = set()
    pages = crawl_page(domain, visited, depth)
    
    crawl_data = {
        "domain": domain,
        "depth": depth,
        "obey_robots": obey,
        "pages": pages,
        "crawled_at": int(time.time())
    }
    
    # Store in S3
    key = f"runs/{int(time.time())}/raw_crawl.json"
    S3.put_object(
        Bucket=BUCKET, 
        Key=key, 
        Body=json.dumps(crawl_data, indent=2).encode('utf-8'),
        ContentType='application/json'
    )
    
    return {
        "crawl_s3": f"s3://{BUCKET}/{key}",
        "pages_found": len(pages),
        "domain": domain
    }
