import os, json, boto3, requests, time

SM = boto3.client('secretsmanager')

def get_secret(secret_name):
    """Safely get secret from AWS Secrets Manager"""
    try:
        response = SM.get_secret_value(SecretId=secret_name)
        return response['SecretString']
    except Exception as e:
        print(f"Error getting secret {secret_name}: {str(e)}")
        return None

def load_mapping(system):
    """Load CRM field mapping configuration"""
    mappings = {
        "hubspot": {
            "object": "contact",
            "fields": {
                "email": "properties.email",
                "firstname": "properties.firstname", 
                "lastname": "properties.lastname",
                "notes": "properties.notes",
                "lead_score": "properties.hs_lead_score"
            }
        },
        "salesforce": {
            "object": "Lead",
            "fields": {
                "Email": "Email",
                "FirstName": "FirstName",
                "LastName": "LastName", 
                "Description": "Description",
                "Rating": "Rating"
            }
        },
        "zoho": {
            "object": "Leads",
            "fields": {
                "Email": "Email",
                "First_Name": "First_Name",
                "Last_Name": "Last_Name",
                "Description": "Description"
            }
        }
    }
    return mappings.get(system, {})

def extract_name_parts(full_name):
    """Extract first and last name from full name"""
    parts = full_name.strip().split()
    if len(parts) >= 2:
        return parts[0], ' '.join(parts[1:])
    elif len(parts) == 1:
        return parts[0], ''
    else:
        return '', ''

def push_to_hubspot(payload, api_key, mapping):
    """Push lead to HubSpot using Contacts API v3"""
    try:
        url = "https://api.hubapi.com/crm/v3/objects/contacts"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Map payload to HubSpot format
        hubspot_data = {"properties": {}}
        
        # Extract name parts
        name = payload.get('name', '')
        firstname, lastname = extract_name_parts(name)
        
        hubspot_data["properties"]["email"] = payload.get('email', '')
        hubspot_data["properties"]["firstname"] = firstname
        hubspot_data["properties"]["lastname"] = lastname
        hubspot_data["properties"]["notes"] = payload.get('notes', '')
        hubspot_data["properties"]["hs_lead_score"] = str(payload.get('intent_score', 50))
        hubspot_data["properties"]["lifecyclestage"] = "lead"
        
        # Add custom properties
        hubspot_data["properties"]["sitepilot_source"] = "website_cloner"
        hubspot_data["properties"]["sitepilot_timestamp"] = str(int(time.time()))
        
        # First, try to find existing contact by email
        search_url = "https://api.hubapi.com/crm/v3/objects/contacts/search"
        search_data = {
            "filterGroups": [{
                "filters": [{
                    "propertyName": "email",
                    "operator": "EQ", 
                    "value": payload.get('email', '')
                }]
            }]
        }
        
        search_response = requests.post(search_url, json=search_data, headers=headers)
        
        if search_response.status_code == 200:
            results = search_response.json().get('results', [])
            if results:
                # Update existing contact
                contact_id = results[0]['id']
                update_url = f"https://api.hubapi.com/crm/v3/objects/contacts/{contact_id}"
                response = requests.patch(update_url, json=hubspot_data, headers=headers)
                
                if response.status_code == 200:
                    return {
                        "success": True,
                        "action": "updated",
                        "contact_id": contact_id,
                        "hubspot_response": response.json()
                    }
        
        # Create new contact
        response = requests.post(url, json=hubspot_data, headers=headers)
        
        if response.status_code == 201:
            contact_data = response.json()
            return {
                "success": True,
                "action": "created", 
                "contact_id": contact_data.get('id'),
                "hubspot_response": contact_data
            }
        else:
            return {
                "success": False,
                "error": f"HubSpot API error: {response.status_code}",
                "response": response.text
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": f"HubSpot integration error: {str(e)}"
        }

def push_to_salesforce(payload, token, mapping):
    """Push lead to Salesforce (placeholder implementation)"""
    # This would implement Salesforce REST API integration
    return {
        "success": True,
        "action": "created",
        "lead_id": "mock_sf_lead_123",
        "note": "Salesforce integration not fully implemented"
    }

def push_to_zoho(payload, api_key, mapping):
    """Push lead to Zoho CRM (placeholder implementation)"""
    # This would implement Zoho CRM API integration
    return {
        "success": True,
        "action": "created", 
        "lead_id": "mock_zoho_lead_123",
        "note": "Zoho integration not fully implemented"
    }

def handler(event, context):
    # Extract lead data from previous step
    transcript = event.get('transcript', [])
    summary = event.get('summary', '')
    intent_score = event.get('intent_score', 50)
    
    # Extract contact info from transcript
    answers = [qa.get('a', '') for qa in transcript]
    name = answers[0] if len(answers) > 0 else 'Unknown'
    email = answers[1] if len(answers) > 1 else ''
    
    # CRM configuration
    crm_config = event.get('crm', {
        "system": "hubspot",
        "secret_name": "HubspotApiKey"
    })
    
    system = crm_config.get('system', 'hubspot').lower()
    secret_name = crm_config.get('secret_name')
    
    if not secret_name:
        return {
            "success": False,
            "error": "No CRM secret name provided"
        }
    
    # Get API credentials
    api_key = get_secret(secret_name)
    if not api_key:
        return {
            "success": False,
            "error": f"Could not retrieve API key from {secret_name}"
        }
    
    # Load field mapping
    mapping = load_mapping(system)
    if not mapping:
        return {
            "success": False,
            "error": f"No mapping found for CRM system: {system}"
        }
    
    # Prepare payload
    payload = {
        "name": name,
        "email": email,
        "notes": summary,
        "intent_score": intent_score,
        "source": "sitepilot_website_cloner",
        "transcript": transcript
    }
    
    # Push to appropriate CRM
    if system == 'hubspot':
        result = push_to_hubspot(payload, api_key, mapping)
    elif system == 'salesforce':
        result = push_to_salesforce(payload, api_key, mapping)
    elif system == 'zoho':
        result = push_to_zoho(payload, api_key, mapping)
    else:
        result = {
            "success": False,
            "error": f"Unsupported CRM system: {system}"
        }
    
    # Add metadata
    result["crm_system"] = system
    result["lead_data"] = {
        "name": name,
        "email": email,
        "intent_score": intent_score
    }
    
    return result
