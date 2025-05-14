import json
from utils import run_query, remove_cc_block

query = """
query ($owner: String!, $name: String!, $cursor: String) {
    repository(owner: $owner, name: $name) {
        issues(first: 100, after: $cursor, states: CLOSED, orderBy: {field: CREATED_AT, direction: DESC}) {
            pageInfo {
                endCursor
                hasNextPage
            }
            nodes {
                number
                title
                createdAt
                bodyText
                timelineItems(first: 10, itemTypes: [CONNECTED_EVENT, CROSS_REFERENCED_EVENT]) {
                    nodes {
                    __typename
                    ... on ConnectedEvent {
                        id
                        createdAt
                        subject {
                            __typename
                            ... on Issue {
                                number
                                title
                                url
                            }
                            ... on PullRequest {
                                number
                                title
                                url
                            }
                        }
                        source {
                            __typename
                            ... on Issue {
                                number
                                title
                                url
                            }
                            ... on PullRequest {
                                number
                                title
                                url
                            }
                        }
                    }
                    ... on CrossReferencedEvent {
                        id
                        createdAt
                        target {
                            __typename
                            ... on Issue {
                                number
                                title
                                url
                            }
                            ... on PullRequest {
                                number
                                title
                                url
                            }
                        }
                        source {
                            __typename
                            ... on Issue {
                                number
                                title
                                url
                            }
                            ... on PullRequest {
                                number
                                title
                                url
                            }
                        }
                    }
                    }
                }
            }
        }
    }
}
"""

def get_issues(owner: str, name: str, num_pages: int = None):
    """Retrieve issues from the GitHub repository and save them to a JSON file.
    
    This function fetches closed issues from the specified GitHub repository using the
    GitHub GraphQL API. It retrieves issues ordered by creation date in descending order.
    For each issue, it collects:
    - Issue number, title, and body text
    - Creation date
    - Timeline items including:
      - Connected events (issues/PRs connected to this issue)
      - Cross-referenced events (issues/PRs that reference this issue)
    
    The function saves the issues to 'issues.json'. Only issues that have timeline items
    (connections or references) are saved.
    
    Args:
        owner: The GitHub username or organization that owns the repository
        name: The name of the GitHub repository
        num_pages: Optional number of pages to retrieve. Each page contains 100 issues.
                  If None, retrieves all available issues.
    
    Note:
        The function requires the GitHub GraphQL API to be accessible via the run_query utility.
    """
    if num_pages == None:
        print("Retrieving all issues")
    else:
        print(f"Retrieving the first {num_pages} pages of issues (100 issues/page)")

    with open("issues.json", "a") as f:
        has_next_page = True
        end_cursor = None
        pages_retrieved = 0
        issues = []

        while has_next_page:
            variables = {
                "owner": owner,
                "name": name,
                "cursor": end_cursor
            }

            result = run_query(query, variables)
            issue_nodes = result["data"]["repository"]["issues"]["nodes"]
            for issue in issue_nodes:
                events = issue["timelineItems"]["nodes"]
                if not events:
                    continue
                issue["bodyText"] = remove_cc_block(issue["bodyText"])
                issues.append(issue)

            page_info = result["data"]["repository"]["issues"]["pageInfo"]
            has_next_page = page_info["hasNextPage"]
            end_cursor = page_info["endCursor"]
            pages_retrieved += 1
            if pages_retrieved == num_pages:
                break

        json.dump(issues, f)

        if num_pages != None:
            print(f"end_cursor: {end_cursor}")
