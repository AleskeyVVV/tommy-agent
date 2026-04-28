import certifi
import re
import requests
from typing import Optional, Dict, Any
from logger import logger


def sanitize_jql_input(value: str) -> str:
    """
    Sanitize input for JQL queries to prevent injection attacks.

    Args:
        value: Input string to sanitize

    Returns:
        Sanitized string with JQL special characters escaped

    Raises:
        ValueError: If input contains malicious patterns
    """
    if not value or not isinstance(value, str):
        raise ValueError("Input must be a non-empty string")

    # Remove JQL special characters that could be used for injection
    # Characters to escape: " ' \ [ ] { } ( ) : ; ~ + | & ! * ? /
    value = re.sub(r'["\'\[\]\{\}\(\)\:\;\~\+\|\&\!\*\?\/]', '', value)

    # Remove JQL operators to prevent query manipulation
    # Remove: AND, OR, NOT, IN, IS, WAS, CHANGED, ORDER BY
    jql_operators = ['AND', 'OR', 'NOT', 'IN', 'IS', 'WAS', 'CHANGED', 'ORDER BY']
    for op in jql_operators:
        value = re.sub(rf'\b{op}\b', '', value, flags=re.IGNORECASE)

    # Limit length to prevent DoS
    if len(value) > 100:
        raise ValueError("Input too long (max 100 characters)")

    return value.strip()


class JiraClient:
    """Client for interacting with Jira API."""

    def __init__(
        self,
        base_url: str,
        email: str,
        api_token: str,
        project_key: str,
        issue_type_id: str,
        status_transition_id: str
    ):
        """
        Initialize Jira client.

        Args:
            base_url: Jira instance URL (e.g., https://domain.atlassian.net)
            email: Jira user email
            api_token: Jira API token
            project_key: Project key (e.g., "PAYPR")
            issue_type_id: Issue type ID (e.g., "10001" for Task)
            status_transition_id: Transition ID for "передан на онбординг"
        """
        self.base_url = base_url.rstrip('/')
        self.auth = (email, api_token)
        self.project_key = project_key
        self.issue_type_id = issue_type_id
        self.status_transition_id = status_transition_id

        self.headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def find_epic_by_name(self, epic_name: str) -> Optional[Dict]:
        """
        Find Epic by name (summary) in the project.

        Args:
            epic_name: Epic name (e.g., "Germany", "France")

        Returns:
            Epic dict with key and id if found, None otherwise
        """
        try:
            # Sanitize epic_name to prevent JQL injection
            sanitized_epic_name = sanitize_jql_input(epic_name)

            url = f'{self.base_url}/rest/api/3/search/jql'
            payload = {
                'jql': f'project={self.project_key} AND issuetype=Epic AND summary ~ "{sanitized_epic_name}"',
                'fields': ['key', 'id', 'summary'],
                'maxResults': 1
            }

            response = requests.post(
                url,
                json=payload,
                auth=self.auth,
                headers=self.headers,
                verify=certifi.where(),
                timeout=30
            )

            if response.status_code == 200:
                issues = response.json().get('issues', [])
                if issues:
                    epic = issues[0]
                    epic_key = epic['key']
                    logger.info(f"Found epic: {epic_key} - {epic_name}")
                    return epic
                else:
                    logger.warning(f"Epic not found: {epic_name}")
                    return None
            else:
                logger.error(f"Failed to search epic. Status: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error finding epic: {e}", exc_info=True)
            return None

    def create_issue(
        self,
        payment: str,
        geo: str,
        description: str
    ) -> Optional[str]:
        """
        Создать задачу в Jira и перевести её в статус "передан на онбординг".

        Geo связывается через Epic (parent) если найден, иначе добавляется в описание.
        Payment указывается в summary.

        Args:
            payment: Название платёжной системы
            geo: Название страны/региона на английском (например, "Germany", "France")
            description: Описание задачи (оригинальный текст сообщения)

        Returns:
            Ключ задачи если успешно, None если ошибка
        """
        try:
            # Find Epic for Geo (опционально)
            epic = self.find_epic_by_name(geo)
            if not epic:
                logger.warning(f"Epic '{geo}' not found, creating issue without Epic")

            # Create the issue
            issue_key = self._create_issue_request(payment, geo, description, epic['key'] if epic else None)
            if not issue_key:
                return None

            # Transition to "передан на онбординг"
            if not self._transition_issue(issue_key):
                logger.warning(f"Issue created but transition failed: {issue_key}")

            return issue_key

        except Exception as e:
            logger.error(f"Error creating issue: {e}", exc_info=True)
            return None

    def _create_issue_request(
        self,
        payment: str,
        geo: str,
        description: str,
        epic_key: Optional[str] = None
    ) -> Optional[str]:
        """Send create issue request to Jira API."""
        url = f'{self.base_url}/rest/api/3/issue'

        # Summary format: {Payment} (Geo is linked via Epic)
        summary = f"{payment}"

        # Build description content
        description_content = description or 'No description provided'

        # Create base payload
        payload = {
            'fields': {
                'project': {'key': self.project_key},
                'issuetype': {'id': self.issue_type_id},
                'summary': summary,
                'description': {
                    'type': 'doc',
                    'version': 1,
                    'content': [
                        {
                            'type': 'paragraph',
                            'content': [
                                {
                                    'type': 'text',
                                    'text': description_content
                                }
                            ]
                        }
                    ]
                }
            }
        }

        # Add Epic parent if provided
        if epic_key:
            payload['fields']['parent'] = {'key': epic_key}

        logger.debug(f"Creating issue with payload: {payload}")

        response = requests.post(
            url,
            json=payload,
            auth=self.auth,
            headers=self.headers,
            verify=certifi.where(),
            timeout=30
        )

        if response.status_code == 201:
            issue_key = response.json().get('key')
            logger.info(f"Issue created successfully: {issue_key}")
            return issue_key
        else:
            logger.error(
                f"Failed to create issue. Status: {response.status_code}, "
                f"Response: {response.text}"
            )
            return None

    def _transition_issue(self, issue_key: str) -> bool:
        """Transition issue to target status."""
        if not self.status_transition_id or self.status_transition_id == '0':
            logger.info("Skipping transition - no transition ID provided")
            return True

        url = f'{self.base_url}/rest/api/3/issue/{issue_key}/transitions'

        payload = {
            'transition': {'id': self.status_transition_id}
        }

        logger.debug(f"Transitioning issue {issue_key} with transition ID: {self.status_transition_id}")

        response = requests.post(
            url,
            json=payload,
            auth=self.auth,
            headers=self.headers,
            verify=certifi.where(),
            timeout=30
        )

        if response.status_code == 204:
            logger.info(f"Issue transitioned successfully: {issue_key}")
            return True
        else:
            logger.error(
                f"Failed to transition issue. Status: {response.status_code}, "
                f"Response: {response.text}"
            )
            return False

    def test_connection(self) -> bool:
        """Test connection to Jira API."""
        try:
            url = f'{self.base_url}/rest/api/3/myself'
            response = requests.get(
                url,
                auth=self.auth,
                headers=self.headers,
                verify=certifi.where(),
                timeout=10
            )
            if response.status_code == 200:
                logger.info("Jira connection successful")
                return True
            else:
                logger.error(f"Jira connection failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Jira connection error: {e}", exc_info=True)
            return False
