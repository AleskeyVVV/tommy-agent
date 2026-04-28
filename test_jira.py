# -*- coding: utf-8 -*-
"""
Test script for Jira connection and Epic search
"""
import os
from dotenv import load_dotenv
from jira_client import JiraClient
from logger import logger

# Load environment variables
load_dotenv()

# Initialize Jira client
jira_client = JiraClient(
    base_url=os.getenv('JIRA_BASE_URL'),
    email=os.getenv('JIRA_EMAIL'),
    api_token=os.getenv('JIRA_API_TOKEN'),
    project_key=os.getenv('JIRA_PROJECT_KEY'),
    issue_type_id=os.getenv('JIRA_ISSUE_TYPE_ID'),
    status_transition_id=os.getenv('JIRA_STATUS_TRANSITION_ID')
)

# Test connection
print("\n" + "=" * 60)
print("TEST 1: Connection to Jira")
print("=" * 60)

if jira_client.test_connection():
    print("SUCCESS: Connection to Jira works!")
else:
    print("FAILED: Cannot connect to Jira")
    exit(1)

# Test Epic search
print("\n" + "=" * 60)
print("TEST 2: Search for Epic (Germany)")
print("=" * 60)

epic = jira_client.find_epic_by_name("Germany")
if epic:
    print(f"SUCCESS: Found Epic - {epic['key']}")
else:
    print("WARNING: Epic 'Germany' not found")
    print("Make sure you have Epics with country names")

# Try another country
print("\n" + "=" * 60)
print("TEST 3: Search for Epic (France)")
print("=" * 60)

epic = jira_client.find_epic_by_name("France")
if epic:
    print(f"SUCCESS: Found Epic - {epic['key']}")
else:
    print("WARNING: Epic 'France' not found")

print("\n" + "=" * 60)
print("All tests completed!")
print("=" * 60)
