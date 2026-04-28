# -*- coding: utf-8 -*-
"""
Скрипт для поиска ID транзиции статуса "передан на онбординг"
"""
import requests
import certifi
import json
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Configuration from environment variables
JIRA_BASE_URL = os.getenv('JIRA_BASE_URL')
JIRA_EMAIL = os.getenv('JIRA_EMAIL')
JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN')
PROJECT_KEY = os.getenv('JIRA_PROJECT_KEY')

# Validate required environment variables
if not all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, PROJECT_KEY]):
    print("ERROR: Missing required environment variables.")
    print("Please set the following in .env file:")
    print("  JIRA_BASE_URL")
    print("  JIRA_EMAIL")
    print("  JIRA_API_TOKEN")
    print("  JIRA_PROJECT_KEY")
    exit(1)

auth = (JIRA_EMAIL, JIRA_API_TOKEN)
headers = {
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

# Получить все тикеты проекта
print("Getting project tickets...")

url = f"{JIRA_BASE_URL.rstrip('/')}/rest/api/3/search/jql"
payload = {
    'jql': f'project={PROJECT_KEY}',
    'fields': ['id', 'key', 'status'],
    'maxResults': 5
}

try:
    response = requests.post(url, auth=auth, headers=headers, json=payload, verify=certifi.where())
    if response.status_code != 200:
        print(f"Error getting tickets: {response.status_code}")
        print(response.text)
        exit(1)

    issues = response.json().get('issues', [])
    if not issues:
        print("No tickets in project")
        exit(1)

    # Берем первый тикет
    issue_key = issues[0]['key']
    print(f"Using ticket: {issue_key}")

    # Получаем все транзиции для этого тикета
    print(f"\nGetting transitions for {issue_key}...")

    transition_url = f"{JIRA_BASE_URL.rstrip('/')}/rest/api/3/issue/{issue_key}/transitions"
    response = requests.get(transition_url, auth=auth, headers=headers, verify=certifi.where())

    if response.status_code != 200:
        print(f"Error getting transitions: {response.status_code}")
        print(response.text)
        exit(1)

    transitions = response.json().get('transitions', [])

    print("\nAvailable transitions:")
    print("-" * 60)

    target_name = "передан на онбординг"
    found = False

    for t in transitions:
        transition_id = t.get('id')
        name = t.get('name')

        # Handle both string and object types for name
        if isinstance(name, dict):
            transition_name = name.get('content', [{}])[0].get('text', '')
        else:
            transition_name = name

        # Подсветим целевой статус
        marker = ">>> " if target_name.lower() in str(transition_name).lower() else "    "
        print(f"{marker}ID: {transition_id:5s} | Name: {transition_name}")

        if target_name.lower() in transition_name.lower():
            found = True
            print(f"\nFOUND TRANSITION!")
            print(f"   ID: {transition_id}")
            print(f"   Name: {transition_name}")
            print(f"\nAdd to .env:")
            print(f"   JIRA_STATUS_TRANSITION_ID={transition_id}")

    if not found:
        print(f"\nTransition '{target_name}' not found")
        print(f"\nCheck the list above for similar status names.")

    print("-" * 60)

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
