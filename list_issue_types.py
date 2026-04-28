# -*- coding: utf-8 -*-
"""
List all issue types in the project
"""
import os
from dotenv import load_dotenv
import requests
import certifi
import json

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

print("Getting issue types for project...")
print("=" * 80)

url = f"{JIRA_BASE_URL.rstrip('/')}/rest/api/3/issue/createmeta"
params = {
    'projectKeys': PROJECT_KEY,
    'expand': 'projects.issuetypes.fields'
}

response = requests.get(url, auth=auth, headers=headers, params=params, verify=certifi.where())

if response.status_code == 200:
    data = response.json()

    if 'projects' in data and len(data['projects']) > 0:
        project = data['projects'][0]
        issue_types = project.get('issuetypes', [])

        print(f"Project: {project['name']} ({project['key']})")
        print(f"Found {len(issue_types)} issue type(s):\n")

        for it in issue_types:
            it_id = it.get('id')
            it_name = it.get('name')
            it_desc = it.get('description', 'No description')
            is_subtask = it.get('subtask', False)

            print(f"  ID: {it_id}")
            print(f"  Name: {it_name}")
            if it_desc != 'No description':
                print(f"  Description: {it_desc}")
            if is_subtask:
                print(f"  Subtask: Yes")
            print()
    else:
        print("No projects found or no issue types.")
else:
    print(f"Error: {response.status_code}")
    print(response.text)

print("=" * 80)
