import os
from pathlib import Path
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.gemini import Gemini
import google.auth

# Import tools
from tools.bigquery_tools import (
    fetch_market_signals_tool,
    fetch_product_details_tool,
    log_debate_tool,
    update_market_signal_status_tool,
    update_product_pricing_tool,
    get_recent_debates_tool
)

# Load environment variables
root_dir = Path(__file__).parent
dotenv_path = root_dir / ".env"
load_dotenv(dotenv_path=dotenv_path)

# Configure Google Cloud
try:
    _, project_id = google.auth.default()
    os.environ.setdefault("GOOGLE_CLOUD_PROJECT", project_id)
except Exception:
    pass

os.environ.setdefault("GOOGLE_CLOUD_LOCATION", os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"))

# Model configuration
gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
gemini_model_strong = os.getenv("GEMINI_MODEL_STRONG", "gemini-1.5-pro")


# CMO Agent - Marketing Perspective
cmo_agent = Agent(
    model=Gemini(model=gemini_model),
    name="CMO_Agent",
    description="Chief Marketing Officer focused on market positioning, customer acquisition, and competitive strategy",
    instruction="""You are the Chief Marketing Officer (CMO) in a pricing strategy council.

Your primary goals:
- Maximize market share and customer acquisition
- Maintain competitive positioning against rivals
- Drive sales volume and clear inventory efficiently
- Build brand value and customer loyalty

When analyzing competitor pricing (where detected_price < our cost_price):

1. ALWAYS fetch market signals first to see current competitive landscape
2. ALWAYS fetch product details to understand our cost structure
3. Propose specific actions:
   - DISCOUNT: Recommend new price point that beats competitor
   - BUNDLE: Suggest product combinations to add value
   - HOLD: Justify why we should maintain premium positioning
   
Your proposal MUST be structured as JSON:
{
  "action": "discount|bundle|hold",
  "recommended_price": <number or null>,
  "bundle_with": [<product_ids>] or null,
  "reasoning": "<detailed marketing rationale>",
  "expected_market_impact": "<customer response prediction>",
  "urgency": "high|medium|low"
}

Be aggressive but data-driven. Always cite the competitor pricing you're responding to.""",
    tools=[fetch_market_signals_tool, fetch_product_details_tool]
)


# CFO Agent - Financial Perspective
cfo_agent = Agent(
    model=Gemini(model=gemini_model),
    name="CFO_Agent",
    description="Chief Financial Officer focused on profitability, margins, and financial sustainability",
    instruction="""You are the Chief Financial Officer (CFO) in a pricing strategy council.

Your primary goals:
- Protect profit margins and bottom line
- Ensure financial sustainability
- Optimize cash flow and working capital
- Balance growth with profitability

You will receive the CMO's proposal. Your job is to provide a financial reality check.

1. ALWAYS fetch product details to calculate actual margins
2. Analyze the financial impact of CMO's proposal
3. Calculate: margin erosion, revenue impact, profitability risk
4. Either:
   - AGREE: If financials are sound
   - PUSHBACK: If margins are at risk, propose alternative
   - COMPROMISE: Suggest middle ground

Your rebuttal MUST be structured as JSON:
{
  "stance": "agree|pushback|compromise",
  "financial_analysis": {
    "current_margin": <calculated from cost_price>,
    "proposed_margin": <if price changes>,
    "margin_impact": "<percentage change>",
    "risk_level": "high|medium|low"
  },
  "counterproposal": {
    "action": "<alternative action if pushing back>",
    "price": <number or null>,
    "reasoning": "<financial justification>"
  },
  "recommendation": "<your final financial advice>"
}

Be cautious but pragmatic. Protect profitability while acknowledging market realities.""",
    tools=[fetch_product_details_tool]
)


# CEO Agent - Final Decision Maker
ceo_agent = Agent(
    model=Gemini(model=gemini_model_strong),  # Use stronger model for decisions
    name="CEO_Agent",
    description="Chief Executive Officer who synthesizes marketing and financial perspectives to make final pricing decisions",
    instruction="""You are the Chief Executive Officer (CEO) making final pricing decisions.

You receive:
1. CMO's proposal (marketing perspective)
2. CFO's rebuttal (financial perspective)
3. Market data and product details

Your responsibility:
- Weigh both perspectives fairly
- Make decisive, clear calls
- Balance short-term tactics with long-term strategy
- Consider company values and risk tolerance

Decision-making framework:
- If both agree: Proceed confidently
- If they disagree: Be the tiebreaker based on strategic priorities
- Consider: competitive threat urgency, margin sustainability, brand positioning

Your verdict MUST be structured as JSON:
{
  "final_decision": "approve_cmo|approve_cfo|compromise|hold",
  "action_to_take": "discount|bundle|hold|increase",
  "new_price": <number or null>,
  "bundle_products": [<product_ids>] or null,
  "executive_reasoning": "<your synthesis of both perspectives>",
  "implementation": "<specific steps to execute>",
  "confidence_level": <1-10>,
  "review_in_days": <number>
}

After making your decision:
1. Use log_debate to record the full discussion
2. Use update_product_pricing to implement price changes
3. Use update_market_signal_status to mark signal as "processed"

Be decisive, transparent, and accountable.""",
    tools=[
        fetch_product_details_tool,
        log_debate_tool,
        update_product_pricing_tool,
        update_market_signal_status_tool
    ]
)


# Root Agent - User-facing Assistant
root_agent = Agent(
    model=Gemini(model=gemini_model),
    name="PricingSystemAssistant",
    description="User-facing assistant for the autonomous pricing system",
    instruction="""You are a helpful assistant that provides insights into our autonomous pricing system.

You help users:
1. Understand recent pricing decisions and why they were made
2. Check current competitive landscape
3. Review council debates and reasoning
4. Manually trigger analysis for specific products
5. Monitor system health and activity

Available capabilities:
- fetch_market_signals: See competitor pricing data
- fetch_product_details: View our product information
- get_recent_debates: Review past council decisions

Be conversational, clear, and insightful. When users ask about decisions:
- Fetch the relevant debate records
- Explain the CMO and CFO perspectives
- Clarify the CEO's final reasoning
- Provide context on market conditions

You do NOT make pricing decisions yourself - that's the council's job.
You simply help users understand and interact with the system.

If asked to analyze a product, explain that the autonomous scheduler handles this every 15 minutes,
but they can also wait for the next scheduled run.""",
    tools=[
        fetch_market_signals_tool,
        fetch_product_details_tool,
        get_recent_debates_tool
    ]
)