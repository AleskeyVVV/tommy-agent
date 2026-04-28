# -*- coding: utf-8 -*-
"""
List all Epics in the project
"""
import os
from dotenv import load_dotenv
import requests
import certifi

# Load environment variables
load_dotenv()

JIRA_BASE_URL = os.getenv('JIRA_BASE_URL')
JIRA_EMAIL = os.getenv('JIRA_EMAIL')
JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN')
PROJECT_KEY = os.getenv('JIRA_PROJECT_KEY')

auth = (JIRA_EMAIL, JIRA_API_TOKEN)
headers = {
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

print("Searching for all Epics in project...")
print("=" * 80)

url = f"{JIRA_BASE_URL.rstrip('/')}/rest/api/3/search/jql"
payload = {
    'jql': f'project={PROJECT_KEY} AND issuetype=Epic',
    'fields': ['key', 'id', 'summary'],
    'maxResults': 50
}

response = requests.post(url, auth=auth, headers=headers, json=payload, verify=certifi.where())

if response.status_code == 200:
    data = response.json()
    issues = data.get('issues', [])

    if not issues:
        print("No Epics found in the project!")
        print("\nYou need to create Epics for countries first.")
    else:
        print(f"Found {len(issues)} Epic(s):\n")

        for issue in issues:
            key = issue['key']
            summary = issue['fields']['summary']
            print(f"  - {key}: {summary}")

    print("\n" + "=" * 80)
    print("Note: Epic names must match country names exactly:")
    print("  Germany, France, Spain, Italy, etc.")
else:
    print(f"Error: {response.status_code}")
    print(response.text)
