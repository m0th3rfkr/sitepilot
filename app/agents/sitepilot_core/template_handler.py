import json, os, boto3
from jinja2 import Template

S3 = boto3.client('s3')
BUCKET = os.environ['ARTIFACTS_BUCKET']

def s3read(s3uri):
    """Read JSON from S3 URI"""
    _, _, b, *k = s3uri.split('/', 3)
    key = k[-1]
    return json.loads(S3.get_object(Bucket=b, Key=key)['Body'].read())

def generate_html_template(theme):
    """Generate HTML template with theme"""
    return f"""
<!DOCTYPE html>
<html lang="{{{{ locale or 'en' }}}}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{{{ page.title or 'SitePilot Generated Site' }}}}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: '{theme.get('font', 'Inter')}', sans-serif;
            line-height: 1.6;
            color: {theme.get('text', '#111111')};
            background: {theme.get('bg', '#FFFFFF')};
        }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 0 20px; }}
        .hero {{ 
            background: {theme.get('primary', '#FFD800')};
            color: {theme.get('secondary', '#111111')};
            padding: 80px 0;
            text-align: center;
        }}
        .hero h1 {{ font-size: 3rem; margin-bottom: 1rem; }}
        .hero p {{ font-size: 1.2rem; max-width: 600px; margin: 0 auto; }}
        .section {{ padding: 60px 0; }}
        .section h2 {{ font-size: 2.5rem; margin-bottom: 2rem; text-align: center; }}
        .section h3 {{ font-size: 2rem; margin-bottom: 1.5rem; }}
        .section p {{ font-size: 1.1rem; margin-bottom: 1rem; }}
        .form {{ 
            background: #f8f9fa; 
            padding: 40px; 
            border-radius: 8px; 
            margin: 40px 0;
        }}
        .form input, .form textarea {{ 
            width: 100%; 
            padding: 12px; 
            margin: 8px 0; 
            border: 1px solid #ddd; 
            border-radius: 4px;
        }}
        .btn {{ 
            background: {theme.get('primary', '#FFD800')};
            color: {theme.get('secondary', '#111111')};
            padding: 12px 24px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
        }}
        .btn:hover {{ opacity: 0.9; }}
    </style>
</head>
<body>
    <div class="container">
        {{% for block in page.blocks %}}
            {{% if block.type == 'hero' %}}
                <div class="hero">
                    <h1>{{{{ block.text.split('.')[0] }}}}</h1>
                    <p>{{{{ block.text.split('.')[1:] | join('.') }}}}</p>
                </div>
            {{% elif block.type == 'section' %}}
                <div class="section">
                    <{{{{ block.heading or 'h2' }}}}>{{{{ block.text.split('.')[0] }}}}</{{{{ block.heading or 'h2' }}}}>
                    <p>{{{{ block.text.split('.')[1:] | join('.') }}}}</p>
                </div>
            {{% elif block.type == 'form' %}}
                <div class="form">
                    <h3>Contact Us</h3>
                    <form>
                        {{% for input in block.inputs %}}
                            <input type="{{{{ input.type }}}}" name="{{{{ input.name }}}}" placeholder="{{{{ input.placeholder or input.name }}}}" />
                        {{% endfor %}}
                        <button type="submit" class="btn">Submit</button>
                    </form>
                </div>
            {{% endif %}}
        {{% endfor %}}
    </div>
</body>
</html>
"""

def handler(event, context):
    schema_uri = event['schema_s3']
    template_pack = event.get('template_pack_id', 'bb_default_v1')
    theme = event.get('theme', {
        "primary": "#FFD800",
        "secondary": "#111111", 
        "font": "Inter",
        "text": "#111111",
        "bg": "#FFFFFF"
    })
    
    schema = s3read(schema_uri)
    
    # Generate HTML template
    html_template = generate_html_template(theme)
    template = Template(html_template)
    
    # Generate pages
    rendered_files = []
    run_id = schema_uri.split('runs/')[1].split('/')[0]
    
    for page in schema["pages"]:
        # Render page
        rendered_html = template.render(page=page, locale='en')
        
        # Generate filename
        path = page["path"] or "/"
        filename = "index.html" if path == "/" else f"{path.strip('/').replace('/', '_')}.html"
        
        # Store rendered page
        page_key = f"runs/{run_id}/render_bundle/{filename}"
        S3.put_object(
            Bucket=BUCKET,
            Key=page_key,
            Body=rendered_html.encode('utf-8'),
            ContentType='text/html'
        )
        
        rendered_files.append(filename)
    
    # Create manifest
    bundle = {
        "template": template_pack,
        "theme": theme,
        "rendered": rendered_files,
        "generated_at": event.get('timestamp', ''),
        "domain": schema["meta"]["domain"]
    }
    
    manifest_key = f"runs/{run_id}/render_bundle/manifest.json"
    S3.put_object(
        Bucket=BUCKET,
        Key=manifest_key,
        Body=json.dumps(bundle, indent=2).encode('utf-8'),
        ContentType='application/json'
    )
    
    return {
        "render_bundle": f"s3://{BUCKET}/runs/{run_id}/render_bundle/",
        "files_generated": len(rendered_files),
        "manifest": bundle
    }
