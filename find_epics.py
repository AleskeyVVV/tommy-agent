import requests
import certifi
from dotenv import load_dotenv
import os

load_dotenv()

# Jira настройки
BASE_URL = os.getenv('JIRA_BASE_URL')
EMAIL = os.getenv('JIRA_EMAIL')
API_TOKEN = os.getenv('JIRA_API_TOKEN')
PROJECT_KEY = os.getenv('JIRA_PROJECT_KEY')

auth = (EMAIL, API_TOKEN)
headers = {
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

print("Поиск всех Epics в проекте...\n")

# Поиск всех Epics
url = f'{BASE_URL}/rest/api/3/search/jql'
payload = {
    'jql': f'project={PROJECT_KEY} AND issuetype=Epic',
    'fields': ['key', 'id', 'summary'],
    'maxResults': 100
}

response = requests.post(
    url,
    json=payload,
    auth=auth,
    headers=headers,
    verify=certifi.where(),
    timeout=30
)

if response.status_code == 200:
    data = response.json()
    epics = data.get('issues', [])
    total = data.get('total', 0)

    print(f"Найдено Epics: {total}\n")
    print(f"{'Ключ':<15} {'Название':<30}")
    print("-" * 45)

    for epic in epics:
        key = epic['key']
        summary = epic['fields']['summary']
        print(f"{key:<15} {summary:<30}")

    # Поиск конкретно "India"
    print("\n" + "="*45)
    print("Поиск Epic с названием 'India':")
    url = f'{BASE_URL}/rest/api/3/search/jql'
    payload = {
        'jql': f'project={PROJECT_KEY} AND issuetype=Epic AND summary ~ "India"',
        'fields': ['key', 'id', 'summary'],
        'maxResults': 10
    }

    response = requests.post(
        url,
        json=payload,
        auth=auth,
        headers=headers,
        verify=certifi.where(),
        timeout=30
    )

    if response.status_code == 200:
        data = response.json()
        india_epics = data.get('issues', [])
        if india_epics:
            print(f"Найдено {len(india_epics)} Epic с 'India':")
            for epic in india_epics:
                key = epic['key']
                summary = epic['fields']['summary']
                print(f"  - {key}: {summary}")
        else:
            print("  Epic с 'India' не найден!")

else:
    print(f"Ошибка: {response.status_code}")
    print(response.text)
