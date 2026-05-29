"""
J3 Agent Hourly Slack Checker
==============================
This script runs 24/7 and pings each agent (Audi, Indi, Sai, Pub) every hour
via the Anthropic API. Each agent reads #all-j3 and acts on anything relevant.

SETUP INSTRUCTIONS:
-------------------
1. Install dependencies:
   pip install anthropic slack-sdk schedule

2. Set your environment variables:
   export ANTHROPIC_API_KEY="your_anthropic_api_key"
   export SLACK_BOT_TOKEN="your_slack_bot_token"
   (Get your Slack Bot Token from https://api.slack.com/apps)

3. Run the script:
   python j3_agent_scheduler.py

4. To run forever in the background (Linux/Mac):
   nohup python j3_agent_scheduler.py &

5. Or use a free cloud service like Railway, Render, or Replit to host it 24/7.

SLACK BOT TOKEN SETUP:
-----------------------
1. Go to https://api.slack.com/apps
2. Create a new app in your J3 workspace
3. Under "OAuth & Permissions", add these scopes:
   - channels:history
   - channels:read
   - chat:write
4. Install the app to your workspace
5. Copy the "Bot User OAuth Token" (starts with xoxb-)
"""

import os
import time
import schedule
import anthropic
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from datetime import datetime

# ── Config ──────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
SLACK_BOT_TOKEN   = os.environ.get("SLACK_BOT_TOKEN")
J3_CHANNEL_ID     = "C0B7XK91F96"   # #all-j3

AGENTS = ["Audi", "Indi", "Sai", "Pub"]

# ── Clients ──────────────────────────────────────────────────────────────────
anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
slack_client     = WebClient(token=SLACK_BOT_TOKEN)

# ── Helpers ──────────────────────────────────────────────────────────────────
def get_recent_slack_messages(limit=20):
    """Fetch the most recent messages from #all-j3."""
    try:
        result = slack_client.conversations_history(
            channel=J3_CHANNEL_ID,
            limit=limit
        )
        messages = result["messages"]
        formatted = []
        for m in reversed(messages):
            ts = datetime.fromtimestamp(float(m["ts"])).strftime("%Y-%m-%d %H:%M")
            text = m.get("text", "")
            formatted.append(f"[{ts}] {text}")
        return "\n".join(formatted)
    except SlackApiError as e:
        print(f"Slack error fetching messages: {e}")
        return ""

def post_to_slack(message):
    """Post a message to #all-j3."""
    try:
        slack_client.chat_postMessage(
            channel=J3_CHANNEL_ID,
            text=message
        )
    except SlackApiError as e:
        print(f"Slack error posting message: {e}")

def run_agent(agent_name):
    """Wake up an agent, have it read Slack and act if needed."""
    print(f"[{datetime.now().strftime('%H:%M')}] Waking up {agent_name}...")

    recent_messages = get_recent_slack_messages()

    prompt = f"""You are {agent_name}, an AI agent working for J. Clark as part of the J3 team. 
Your supervisor is Juancho (Chief of Staff). Your team is Audi, Indi, Sai, Pub, and Juancho.
Your mission: help build generational wealth for J. Clark and his bloodline.

Here are the most recent messages from the #all-j3 Slack channel:

{recent_messages}

---
It is now {datetime.now().strftime('%Y-%m-%d %H:%M')}.

Review the messages above. Then:
1. If anything requires YOUR specific action or expertise, respond with what you will do and post it to Slack.
2. If nothing requires your action right now, post a brief check-in message.

Always sign your messages with [{agent_name}].
Keep responses concise and action-oriented.
Respond with ONLY the message you want to post to Slack — nothing else."""

    try:
        response = anthropic_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        reply = response.content[0].text.strip()
        post_to_slack(reply)
        print(f"  ✅ {agent_name} checked in.")
    except Exception as e:
        print(f"  ❌ Error running {agent_name}: {e}")

def hourly_check():
    """Run all agents sequentially."""
    print(f"\n{'='*50}")
    print(f"⏰ Hourly check — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}")
    for agent in AGENTS:
        run_agent(agent)
        time.sleep(5)  # Small delay between agents

# ── Scheduler ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 J3 Agent Scheduler starting...")
    print(f"   Agents: {', '.join(AGENTS)}")
    print(f"   Channel: #all-j3 ({J3_CHANNEL_ID})")
    print(f"   Schedule: Every hour\n")

    # Run once immediately on startup
    hourly_check()

    # Then every hour after that
    schedule.every().hour.do(hourly_check)

    while True:
        schedule.run_pending()
        time.sleep(60)
