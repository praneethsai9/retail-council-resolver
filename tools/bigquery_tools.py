import os
import json
from datetime import datetime
from google.cloud import bigquery
from google.adk.tools import FunctionTool

# Initialize BigQuery client
client = bigquery.Client(project=os.getenv("GCP_PROJECT_ID"))
DATASET = os.getenv("BQ_DATASET")


def fetch_market_signals(status: str = "detected", limit: int = 50) -> str:
    """Fetch competitor pricing signals from market_signals table
    
    Args:
        status: Filter by status (detected, processed, resolved)
        limit: Maximum number of signals to return
    
    Returns:
        JSON string with market signals and product details
    """
    query = f"""
    SELECT 
        ms.signal_id,
        ms.product_id,
        ms.competitor_name,
        ms.detected_price,
        ms.observed_at,
        ms.status,
        p.name as product_name,
        p.cost_price,
        p.current_stock,
        p.supplier_email
    FROM `{client.project}.{DATASET}.market_signals` ms
    JOIN `{client.project}.{DATASET}.products` p ON ms.product_id = p.product_id
    WHERE ms.status = @status
    ORDER BY ms.observed_at DESC
    LIMIT @limit
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("status", "STRING", status),
            bigquery.ScalarQueryParameter("limit", "INT64", limit)
        ]
    )
    
    try:
        results = client.query(query, job_config=job_config).result()
        rows = [dict(row) for row in results]
        return json.dumps(rows, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


def fetch_product_details(product_id: str) -> str:
    """Fetch detailed information about a specific product
    
    Args:
        product_id: The product identifier
        
    Returns:
        JSON string with product details
    """
    query = f"""
    SELECT 
        product_id,
        name,
        cost_price,
        current_stock,
        supplier_email
    FROM `{client.project}.{DATASET}.products`
    WHERE product_id = @product_id
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("product_id", "STRING", product_id)
        ]
    )
    
    try:
        results = client.query(query, job_config=job_config).result()
        rows = [dict(row) for row in results]
        if rows:
            return json.dumps(rows[0], default=str)
        else:
            return json.dumps({"error": "Product not found"})
    except Exception as e:
        return json.dumps({"error": str(e)})


def log_debate(product_id: str, cmo_proposal: str, cfo_rebuttal: str, 
               ceo_verdict: str, signal_id: int = None) -> str:
    """Log the council debate to council_debates table
    
    Args:
        product_id: Product being discussed
        cmo_proposal: CMO's recommendation
        cfo_rebuttal: CFO's response
        ceo_verdict: CEO's final decision
        signal_id: Optional market signal ID that triggered this
        
    Returns:
        JSON string with success status and debate_id
    """
    table_ref = f"{client.project}.{DATASET}.council_debates"
    
    rows_to_insert = [{
        "product_id": product_id,
        "cmo_proposal": cmo_proposal,
        "cfo_rebuttal": cfo_rebuttal,
        "ops_input": "N/A",  # Placeholder since we're not using OPS agent yet
        "ceo_verdict": ceo_verdict,
        "status": "decided",
        "timestamp": datetime.utcnow().isoformat()
    }]
    
    try:
        errors = client.insert_rows_json(table_ref, rows_to_insert)
        if errors:
            return json.dumps({"success": False, "errors": errors})
        return json.dumps({"success": True, "message": "Debate logged successfully"})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def update_market_signal_status(signal_id: int, new_status: str) -> str:
    """Update the status of a market signal
    
    Args:
        signal_id: The signal identifier
        new_status: New status (detected, processed, resolved)
        
    Returns:
        JSON string with success status
    """
    query = f"""
    UPDATE `{client.project}.{DATASET}.market_signals`
    SET status = @new_status
    WHERE signal_id = @signal_id
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("signal_id", "INT64", signal_id),
            bigquery.ScalarQueryParameter("new_status", "STRING", new_status)
        ]
    )
    
    try:
        client.query(query, job_config=job_config).result()
        return json.dumps({"success": True, "signal_id": signal_id, "new_status": new_status})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def update_product_pricing(product_id: str, new_price: float, reason: str) -> str:
    """Update product pricing in the products table
    
    Args:
        product_id: Product to update
        new_price: New selling price
        reason: Reason for the price change
        
    Returns:
        JSON string with success status
    """
    # Note: You'll need to add a 'selling_price' or 'current_price' column to your products table
    # For now, we'll just log the intent
    query = f"""
    UPDATE `{client.project}.{DATASET}.products`
    SET cost_price = @new_price
    WHERE product_id = @product_id
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("product_id", "STRING", product_id),
            bigquery.ScalarQueryParameter("new_price", "FLOAT64", new_price)
        ]
    )
    
    try:
        client.query(query, job_config=job_config).result()
        return json.dumps({
            "success": True, 
            "product_id": product_id, 
            "new_price": new_price,
            "reason": reason
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def get_recent_debates(limit: int = 10) -> str:
    """Get recent council debates
    
    Args:
        limit: Number of debates to return
        
    Returns:
        JSON string with recent debates
    """
    query = f"""
    SELECT 
        debate_id,
        product_id,
        cmo_proposal,
        cfo_rebuttal,
        ceo_verdict,
        status,
        timestamp
    FROM `{client.project}.{DATASET}.council_debates`
    ORDER BY timestamp DESC
    LIMIT @limit
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("limit", "INT64", limit)
        ]
    )
    
    try:
        results = client.query(query, job_config=job_config).result()
        rows = [dict(row) for row in results]
        return json.dumps(rows, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# Create ADK FunctionTool wrappers
fetch_market_signals_tool = FunctionTool(fetch_market_signals)
fetch_product_details_tool = FunctionTool(fetch_product_details)
log_debate_tool = FunctionTool(log_debate)
update_market_signal_status_tool = FunctionTool(update_market_signal_status)
update_product_pricing_tool = FunctionTool(update_product_pricing)
get_recent_debates_tool = FunctionTool(get_recent_debates)