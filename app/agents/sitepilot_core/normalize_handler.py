import json, os, boto3
from bs4 import BeautifulSoup

S3 = boto3.client('s3')
BUCKET = os.environ['ARTIFACTS_BUCKET']

def s3read(s3uri):
    """Read JSON from S3 URI"""
    _, _, b, *k = s3uri.split('/', 3)
    key = k[-1]
    return json.loads(S3.get_object(Bucket=b, Key=key)['Body'].read())

def extract_blocks(content):
    """Extract structured blocks from page content"""
    soup = BeautifulSoup(content, 'html.parser')
    blocks = []
    
    # Extract hero section (usually first h1 + p)
    h1 = soup.find('h1')
    if h1:
        hero_text = h1.get_text().strip()
        next_p = h1.find_next('p')
        if next_p:
            hero_text += " " + next_p.get_text().strip()
        
        blocks.append({
            "type": "hero",
            "text": hero_text,
            "priority": 1
        })
    
    # Extract other headings as sections
    for i, heading in enumerate(soup.find_all(['h2', 'h3', 'h4'])):
        section_text = heading.get_text().strip()
        next_content = heading.find_next(['p', 'div'])
        if next_content:
            section_text += " " + next_content.get_text().strip()[:200]
        
        blocks.append({
            "type": "section",
            "heading": heading.name,
            "text": section_text,
            "priority": i + 2
        })
    
    # Extract forms
    for form in soup.find_all('form'):
        inputs = []
        for input_tag in form.find_all(['input', 'textarea', 'select']):
            inputs.append({
                "type": input_tag.get('type', 'text'),
                "name": input_tag.get('name', ''),
                "placeholder": input_tag.get('placeholder', '')
            })
        
        if inputs:
            blocks.append({
                "type": "form",
                "inputs": inputs,
                "priority": 10
            })
    
    return blocks

def handler(event, context):
    crawl_uri = event['crawl_s3']
    crawl = s3read(crawl_uri)
    
    # Normalize crawl data to SiteSchema
    schema = {
        "meta": {
            "domain": crawl["domain"],
            "crawled_at": crawl.get("crawled_at"),
            "pages_count": len(crawl["pages"])
        },
        "pages": [],
        "assets": {
            "images": [],
            "stylesheets": [],
            "scripts": []
        }
    }
    
    # Process each page
    for page in crawl["pages"]:
        normalized_page = {
            "path": page["url"].replace(crawl["domain"], ""),
            "title": page.get("title", ""),
            "meta": page.get("meta", {}),
            "blocks": extract_blocks(page.get("content", ""))
        }
        
        schema["pages"].append(normalized_page)
        
        # Collect assets
        for img in page.get("images", []):
            if img not in schema["assets"]["images"]:
                schema["assets"]["images"].append(img)
    
    # Store normalized schema
    run_id = crawl_uri.split('runs/')[1].split('/')[0]
    key = f"runs/{run_id}/site_schema.json"
    
    S3.put_object(
        Bucket=BUCKET, 
        Key=key, 
        Body=json.dumps(schema, indent=2).encode('utf-8'),
        ContentType='application/json'
    )
    
    return {
        "schema_s3": f"s3://{BUCKET}/{key}",
        "pages_normalized": len(schema["pages"]),
        "blocks_extracted": sum(len(p["blocks"]) for p in schema["pages"])
    }
