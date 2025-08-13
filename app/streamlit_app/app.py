import streamlit as st
import json
import requests
import os
import boto3
from datetime import datetime

# Configure Streamlit
st.set_page_config(
    page_title="SitePilot - Website Clone & Journey", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize AWS clients
@st.cache_resource
def init_aws_clients():
    return {
        'stepfunctions': boto3.client('stepfunctions'),
        's3': boto3.client('s3')
    }

def main():
    st.title("🚀 SitePilot - Website Clone & Journey")
    st.markdown("*AWS-native website cloning with CRM integration and conversational onboarding*")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("Configuration")
        
        # Source domain
        source_domain = st.text_input(
            "Source Domain", 
            value="https://www.plantationsinternational.com",
            help="The website to clone"
        )
        
        # Crawling options
        st.subheader("Crawling Options")
        obey_robots = st.checkbox("Obey robots.txt", value=True)
        depth = st.slider("Crawl Depth", 1, 5, 2)
        
        # Template options
        st.subheader("Template & Theme")
        template_pack_id = st.selectbox(
            "Template Pack", 
            ["bb_default_v1", "modern_v1", "classic_v1"],
            index=0
        )
        
        col1, col2 = st.columns(2)
        with col1:
            primary_color = st.color_picker("Primary Color", "#FFD800")
        with col2:
            secondary_color = st.color_picker("Secondary Color", "#111111")
        
        font_family = st.selectbox(
            "Font Family",
            ["Inter", "Roboto", "Open Sans", "Lato", "Montserrat"],
            index=0
        )
        
        # Journey options
        st.subheader("Conversational Journey")
        enable_voice = st.checkbox("Enable ElevenLabs Voice", value=False)
        enable_avatar = st.checkbox("Enable D-ID Avatar", value=False)
        
        # Localization
        language = st.selectbox(
            "Language", 
            ["auto", "en", "es", "fr", "de"],
            index=0,
            help="auto = detect from IP"
        )
        
        # CRM Integration
        st.subheader("CRM Integration")
        crm_system = st.selectbox(
            "CRM System",
            ["hubspot", "salesforce", "zoho"],
            index=0
        )
        
        # Execution options
        st.subheader("Execution")
        dry_run = st.checkbox("Dry Run", value=True, help="Skip external API calls")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("Pipeline Execution")
        
        # Build theme object
        theme = {
            "primary": primary_color,
            "secondary": secondary_color,
            "font": font_family,
            "text": "#111111",
            "bg": "#FFFFFF"
        }
        
        # Display configuration
        with st.expander("Current Configuration", expanded=False):
            config = {
                "source_domain": source_domain,
                "obey_robots": obey_robots,
                "depth": depth,
                "template_pack_id": template_pack_id,
                "theme": theme,
                "journey": {
                    "voice": enable_voice,
                    "avatar": enable_avatar
                },
                "locale": language,
                "crm": {
                    "system": crm_system,
                    "secret_name": f"{crm_system.title()}ApiKey"
                },
                "dry_run": dry_run
            }
            st.json(config)
        
        # Execution buttons
        st.subheader("Execute Pipeline")
        
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        
        with col_btn1:
            if st.button("🕷️ Crawl Only", use_container_width=True):
                execute_step("crawl", config)
        
        with col_btn2:
            if st.button("🎨 Crawl + Template", use_container_width=True):
                execute_step("template", config)
        
        with col_btn3:
            if st.button("🚀 Full Pipeline", use_container_width=True):
                execute_step("full", config)
        
        # Results area
        if 'execution_results' in st.session_state:
            st.subheader("Execution Results")
            
            results = st.session_state.execution_results
            
            # Show success/error status
            if results.get('success'):
                st.success("✅ Pipeline executed successfully!")
            else:
                st.error(f"❌ Pipeline failed: {results.get('error', 'Unknown error')}")
            
            # Show detailed results
            with st.expander("Detailed Results", expanded=True):
                st.json(results)
            
            # Show artifacts if available
            if 'artifacts' in results:
                st.subheader("Generated Artifacts")
                artifacts = results['artifacts']
                
                if 'preview_url' in artifacts:
                    st.markdown(f"**Preview URL:** [{artifacts['preview_url']}]({artifacts['preview_url']})")
                
                if 'crawl_s3' in artifacts:
                    st.markdown(f"**Raw Crawl:** `{artifacts['crawl_s3']}`")
                
                if 'schema_s3' in artifacts:
                    st.markdown(f"**Site Schema:** `{artifacts['schema_s3']}`")
                
                if 'render_bundle' in artifacts:
                    st.markdown(f"**Render Bundle:** `{artifacts['render_bundle']}`")
    
    with col2:
        st.header("Live Preview")
        
        # Mock preview area
        st.markdown("### Website Preview")
        
        preview_html = f"""
        <div style="
            background: {theme['bg']};
            border: 2px solid {theme['primary']};
            border-radius: 8px;
            padding: 20px;
            text-align: center;
            font-family: {theme['font']}, sans-serif;
        ">
            <div style="
                background: {theme['primary']};
                color: {theme['secondary']};
                padding: 40px 20px;
                border-radius: 4px;
                margin-bottom: 20px;
            ">
                <h1 style="margin: 0; font-size: 2rem;">Your Cloned Site</h1>
                <p style="margin: 10px 0 0 0;">Powered by SitePilot</p>
            </div>
            <div style="color: {theme['text']};">
                <h2>Welcome Section</h2>
                <p>This is a preview of how your cloned website will look with the selected theme.</p>
                <button style="
                    background: {theme['primary']};
                    color: {theme['secondary']};
                    border: none;
                    padding: 10px 20px;
                    border-radius: 4px;
                    font-family: {theme['font']};
                    cursor: pointer;
                ">Get Started</button>
            </div>
        </div>
        """
        
        st.markdown(preview_html, unsafe_allow_html=True)
        
        # Journey Preview
        st.markdown("### Onboarding Journey")
        
        questions = [
            "What's your name?",
            "What's your email address?",
            "What's your main goal?",
            "What's your budget range?",
            "What's your timeline?",
            "What's your location?"
        ]
        
        for i, question in enumerate(questions):
            st.markdown(f"**{i+1}.** {question}")
        
        if enable_voice:
            st.info("🔊 Voice enabled with ElevenLabs")
        
        if enable_avatar:
            st.info("👤 Avatar enabled with D-ID")

def execute_step(step_type, config):
    """Execute pipeline step"""
    
    # Mock execution for demo
    st.info(f"Executing {step_type} pipeline...")
    
    # Simulate API call delay
    import time
    progress_bar = st.progress(0)
    
    steps = ["Crawling", "Normalizing", "Templating", "Publishing", "Journey", "CRM Push"]
    
    results = {
        "success": True,
        "step_type": step_type,
        "timestamp": datetime.now().isoformat(),
        "config": config,
        "artifacts": {},
        "metrics": {}
    }
    
    try:
        for i, step in enumerate(steps):
            if step_type == "crawl" and i > 0:
                break
            if step_type == "template" and i > 2:
                break
            
            progress_bar.progress((i + 1) / len(steps))
            st.text(f"Step {i+1}: {step}...")
            time.sleep(0.5)
            
            # Mock step results
            if step == "Crawling":
                results["artifacts"]["crawl_s3"] = f"s3://sitepilot-artifacts/runs/{int(time.time())}/raw_crawl.json"
                results["metrics"]["pages_found"] = 12
            
            elif step == "Normalizing":
                results["artifacts"]["schema_s3"] = f"s3://sitepilot-artifacts/runs/{int(time.time())}/site_schema.json"
                results["metrics"]["blocks_extracted"] = 45
            
            elif step == "Templating":
                results["artifacts"]["render_bundle"] = f"s3://sitepilot-artifacts/runs/{int(time.time())}/render_bundle/"
                results["metrics"]["files_generated"] = 8
            
            elif step == "Publishing":
                results["artifacts"]["preview_url"] = f"https://preview.sitepilot.example.com/{int(time.time())}/"
                results["metrics"]["files_published"] = 8
            
            elif step == "Journey":
                results["artifacts"]["lead_id"] = f"lead#{int(time.time())}"
                results["metrics"]["intent_score"] = 85
            
            elif step == "CRM Push":
                results["artifacts"]["crm_contact_id"] = "hubspot_contact_123456"
                results["metrics"]["crm_success"] = True
        
        progress_bar.progress(1.0)
        st.success("✅ Execution completed!")
        
    except Exception as e:
        results["success"] = False
        results["error"] = str(e)
        st.error(f"❌ Execution failed: {str(e)}")
    
    # Store results in session state
    st.session_state.execution_results = results

if __name__ == "__main__":
    main()
