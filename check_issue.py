# -*- coding: utf-8 -*-
"""
Check issue details to find the correct issue type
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

auth = (JIRA_EMAIL, JIRA_API_TOKEN)
headers = {
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

issue_key = "PAYPR-223"

print(f"Getting details for {issue_key}...")
print("=" * 80)

url = f"{JIRA_BASE_URL.rstrip('/')}/rest/api/3/issue/{issue_key}"

response = requests.get(url, auth=auth, headers=headers, verify=certifi.where())

if response.status_code == 200:
    issue = response.json()
    fields = issue.get('fields', {})

    print(f"Key: {issue['key']}")
    print(f"Summary: {fields.get('summary', 'N/A')}")

    issue_type = fields.get('issuetype', {})
    print(f"\nIssue Type:")
    print(f"  ID: {issue_type.get('id')}")
    print(f"  Name: {issue_type.get('name')}")
    print(f"  Description: {issue_type.get('description', 'N/A')}")

    status = fields.get('status', {})
    print(f"\nStatus:")
    print(f"  ID: {status.get('id')}")
    print(f"  Name: {status.get('name', {}).get('content', [{}])[0].get('text', status.get('name'))}")

    # Check if there's a parent
    if fields.get('parent'):
        parent = fields.get('parent')
        print(f"\nParent (Epic):")
        print(f"  Key: {parent.get('key')}")
        print(f"  Summary: {parent.get('fields', {}).get('summary', 'N/A')}")
    else:
        print(f"\nNo parent (not linked to Epic)")

    print("\n" + "=" * 80)
    print(f"Use this Issue Type ID for .env:")
    print(f"JIRA_ISSUE_TYPE_ID={issue_type.get('id')}")

else:
    print(f"Error: {response.status_code}")
    print(response.text)
