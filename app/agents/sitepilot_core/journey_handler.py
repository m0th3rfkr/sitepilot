import json, os, boto3, time
import requests

DDB = boto3.resource('dynamodb').Table(os.environ['EVENTS_TABLE'])
SM = boto3.client('secretsmanager')

def get_secret(secret_name):
    """Safely get secret from AWS Secrets Manager"""
    try:
        response = SM.get_secret_value(SecretId=secret_name)
        return response['SecretString']
    except Exception as e:
        print(f"Error getting secret {secret_name}: {str(e)}")
        return None

def elevenlabs_tts(text, voice_id='Rachel', api_key=None):
    """Generate speech using ElevenLabs TTS"""
    if not api_key:
        return None
    
    try:
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 200:
            return response.content  # Audio bytes
        else:
            print(f"ElevenLabs API error: {response.status_code}")
            return None
    except Exception as e:
        print(f"ElevenLabs TTS error: {str(e)}")
        return None

def did_avatar(script, audio_url=None, api_key=None):
    """Generate avatar video using D-ID"""
    if not api_key:
        return None
    
    try:
        url = "https://api.d-id.com/talks"
        headers = {
            "Authorization": f"Basic {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "script": {
                "type": "text",
                "input": script
            },
            "config": {
                "fluent": "false",
                "pad_audio": "0.0"
            }
        }
        
        if audio_url:
            data["script"] = {
                "type": "audio",
                "audio_url": audio_url
            }
        
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 201:
            return response.json().get('id')  # Video generation ID
        else:
            print(f"D-ID API error: {response.status_code}")
            return None
    except Exception as e:
        print(f"D-ID avatar error: {str(e)}")
        return None

def generate_summary(transcript):
    """Generate a 120-word summary from transcript"""
    # Extract key information
    answers = [qa.get('a', '') for qa in transcript if qa.get('a')]
    
    name = next((a for a in answers if '@' not in a and len(a.split()) <= 3), 'User')
    email = next((a for a in answers if '@' in a), 'Not provided')
    goal = next((a for a in answers[2:3]), 'General inquiry')
    budget = next((a for a in answers[3:4]), 'Not specified')
    timeline = next((a for a in answers[4:5]), 'Flexible')
    location = next((a for a in answers[5:6]), 'Not specified')
    
    summary = f"""
    Lead: {name} ({email}) is interested in our services. 
    Goal: {goal}. 
    Budget: {budget}. 
    Timeline: {timeline}. 
    Location: {location}. 
    This lead was captured through our automated onboarding system and appears to have genuine interest based on their responses. 
    Recommend follow-up within 24 hours to discuss their specific needs and provide a customized proposal.
    """.strip()
    
    # Trim to ~120 words
    words = summary.split()
    if len(words) > 120:
        summary = ' '.join(words[:120]) + '...'
    
    return summary

def calculate_intent_score(transcript):
    """Calculate intent score from 0-100"""
    score = 50  # Base score
    
    for qa in transcript:
        answer = qa.get('a', '').lower()
        
        # Positive indicators
        if any(word in answer for word in ['yes', 'interested', 'need', 'want', 'looking']):
            score += 10
        if any(word in answer for word in ['urgent', 'asap', 'soon', 'immediately']):
            score += 15
        if any(word in answer for word in ['budget', '$', 'invest', 'spend']):
            score += 10
        
        # Negative indicators
        if any(word in answer for word in ['no', 'not interested', 'maybe', 'unsure']):
            score -= 10
        if 'just looking' in answer:
            score -= 5
    
    return max(0, min(100, score))

def handler(event, context):
    # Default 6 questions for onboarding
    default_questions = [
        "What's your name?",
        "What's your email address?", 
        "What's your main goal or objective?",
        "What's your budget range?",
        "What's your timeline?",
        "What's your location?"
    ]
    
    journey_config = event.get('journey', {})
    questions = journey_config.get('questions', default_questions)
    enable_voice = journey_config.get('voice', False)
    enable_avatar = journey_config.get('avatar', False)
    locale = event.get('locale', 'en')
    
    # Mock transcript (in real implementation, this would come from chat interface)
    transcript = []
    for i, question in enumerate(questions):
        # Simulate user answers
        mock_answers = [
            "John Smith",
            "john.smith@example.com", 
            "I want to improve my website conversion rates",
            "$5,000 - $10,000",
            "2-3 months",
            "Mexico"
        ]
        
        answer = mock_answers[i] if i < len(mock_answers) else "Not specified"
        transcript.append({
            "q": question,
            "a": answer,
            "timestamp": int(time.time()) + i
        })
    
    # Generate summary and scoring
    summary = generate_summary(transcript)
    intent_score = calculate_intent_score(transcript)
    
    # Voice/Avatar processing
    audio_url = None
    avatar_id = None
    
    if enable_voice:
        api_key = get_secret('ElevenLabsKey')
        if api_key:
            # Generate TTS for summary
            audio_bytes = elevenlabs_tts(summary, 'Rachel', api_key)
            if audio_bytes:
                # In production, upload to S3 and get URL
                audio_url = "https://example.com/audio/summary.mp3"
    
    if enable_avatar and audio_url:
        api_key = get_secret('DidKey')
        if api_key:
            avatar_id = did_avatar(summary, audio_url, api_key)
    
    # Store in DynamoDB
    lead_id = f"lead#{int(time.time())}"
    item = {
        "pk": lead_id,
        "sk": "v0",
        "summary": summary,
        "transcript": transcript,
        "intent_score": intent_score,
        "locale": locale,
        "created_at": int(time.time()),
        "audio_url": audio_url,
        "avatar_id": avatar_id
    }
    
    DDB.put_item(Item=item)
    
    return {
        "lead_id": lead_id,
        "transcript": transcript,
        "summary": summary,
        "intent_score": intent_score,
        "audio_url": audio_url,
        "avatar_id": avatar_id,
        "ready_for_crm": True
    }
