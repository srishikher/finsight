import os
import json
import time
import logging
from dotenv import load_dotenv
from groq import Groq

# Set up logging so we can see what the app is doing
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()

# Check if API key exists before even trying
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file. Please add it.")

client = Groq(api_key=api_key)


def analyze_earnings_call(transcript: str) -> dict:
    
    # Guard against empty input
    if not transcript or len(transcript.strip()) < 50:
        raise ValueError("Transcript is too short or empty. Please provide a real earnings call transcript.")

    prompt = f"""
You are a senior financial analyst. Analyze the following earnings call transcript and return a JSON object with exactly these fields:

{{
    "company": "company name",
    "sentiment": "positive/negative/neutral",
    "sentiment_score": a number from -1.0 (very negative) to 1.0 (very positive),
    "key_topics": ["topic1", "topic2", "topic3"],
    "risks": ["risk1", "risk2", "risk3"],
    "opportunities": ["opportunity1", "opportunity2"],
    "revenue_guidance": "what management said about future revenue, or null if not mentioned",
    "management_tone": "confident/cautious/defensive/optimistic",
    "summary": "3-4 sentence executive summary of the entire call"
}}

Return ONLY the JSON object. No explanation, no markdown, no extra text.

TRANSCRIPT:
{transcript}
"""

    logger.info("Sending transcript to Groq API...")
    start_time = time.time()

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a financial analysis expert. Always respond with valid JSON only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.1,
            max_tokens=1024,
        )
    except Exception as e:
        logger.error(f"API call failed: {e}")
        raise

    end_time = time.time()
    latency = round(end_time - start_time, 2)
    logger.info(f"API response received in {latency} seconds")

    raw_output = response.choices[0].message.content

    # Clean up markdown code blocks if LLM adds them
    raw_output = raw_output.strip()
    if raw_output.startswith("```"):
        raw_output = raw_output.split("```")[1]
        if raw_output.startswith("json"):
            raw_output = raw_output[4:]
    raw_output = raw_output.strip()

    try:
        result = json.loads(raw_output)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON response: {e}")
        logger.error(f"Raw output was: {raw_output}")
        raise ValueError("LLM did not return valid JSON. Try running again.")

    # Add metadata to the result
    result["latency_seconds"] = latency
    result["model_used"] = "llama-3.3-70b-versatile"
    result["transcript_length"] = len(transcript.split())

    return result


def load_transcript(filepath: str) -> str:
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Transcript file not found: {filepath}")
    
    with open(filepath, "r", encoding="utf-8") as f:
        transcript = f.read()
    
    logger.info(f"Loaded transcript from {filepath} ({len(transcript.split())} words)")
    return transcript


def save_results(analysis: dict, output_path: str):
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)
    
    logger.info(f"Results saved to {output_path}")


def format_report(analysis: dict) -> str:

    report = f"""
╔══════════════════════════════════════════════════════════╗
   FINSIGHT — EARNINGS CALL ANALYSIS REPORT
╚══════════════════════════════════════════════════════════╝

COMPANY         : {analysis['company']}
SENTIMENT       : {analysis['sentiment'].upper()} (score: {analysis['sentiment_score']})
MANAGEMENT TONE : {analysis['management_tone'].upper()}
WORDS ANALYSED  : {analysis['transcript_length']}
LATENCY         : {analysis['latency_seconds']}s
MODEL           : {analysis['model_used']}

SUMMARY
-------
{analysis['summary']}

KEY TOPICS
----------
{chr(10).join(f"  • {topic}" for topic in analysis['key_topics'])}

RISKS IDENTIFIED
----------------
{chr(10).join(f"  • {risk}" for risk in analysis['risks'])}

OPPORTUNITIES
-------------
{chr(10).join(f"  • {opp}" for opp in analysis['opportunities'])}

REVENUE GUIDANCE
----------------
  {analysis['revenue_guidance']}

══════════════════════════════════════════════════════════
"""
    return report