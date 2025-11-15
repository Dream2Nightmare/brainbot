# G:\brainbot\core\tools\brave_seeker\brave_seeker.py      -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




import requests
import json
import os
from datetime import datetime



#api key query path and the monthly limit
BRAVE_API_KEY = "BSAVFX4F8WstqdnzbSe6n1L_GkcUlhQ"
QUERY_LOG_PATH = "dream_query_log.json"
MONTHLY_LIMIT = 1000




	
def current_month(): #defines the time

    return datetime.now().strftime("%Y-%m")

def load_query_log(): #loads questions from query

    if not os.path.exists(QUERY_LOG_PATH):
        return {"month": current_month(), "count": 0}

    with open(QUERY_LOG_PATH, "r") as f:
        return json.load(f)

def save_query_log(log): #logs what it saves from query

    with open(QUERY_LOG_PATH, "w") as f:
        json.dump(log, f)

def check_limit(): #checks limit on API key

    log = load_query_log()

    if log["month"] != current_month():
        log = {"month": current_month(), "count": 0}

    if log["count"] >= MONTHLY_LIMIT:
        return False, log
    log["count"] += 1
    save_query_log(log)
    return True, log

def search_with_brave_api(query): #search questions with brave

    allowed, log = check_limit()

    if not allowed:
        return {
            "status": "error",
            "glyph": "🚫",
            "thoughts": f"Monthly query limit reached ({MONTHLY_LIMIT}). Seeker is paused.",
            "result": None
        }
    query = query.strip().rstrip("?")
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "X-Subscription-Token": BRAVE_API_KEY,
        "Accept": "application/json"
    }
    params = {
        "q": query
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        if "web" in data and "results" in data["web"]:

            for result in data["web"]["results"]:

                if result.get("description"):
                    return {
                        "status": "success",
                        "glyph": "🔍",
                        "thoughts": f"Brave seeker found: {result.get('title', 'Untitled')}",
                        "result": result["description"]
                    }
        return {
            "status": "empty",
            "glyph": "🕳️",
            "thoughts": "No answer found in Brave API.",
            "result": None
        }

    except Exception as e:
        return {
            "status": "error",
            "glyph": "⚠️",
            "thoughts": f"Brave API error: {e}",
            "result": None
        }
