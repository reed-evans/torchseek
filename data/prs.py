import json
from utils import run_query, remove_cc_block, remove_ghstack_block

"""What each field is used for:
- `title`: Used to generate prompt instruction.
- `bodyText`: Used to generate prompt instruction and possibly link to issues.
- `createdAt`: Used to distinguish if a PR linked to an issue was a cause or a fix.
- `number`: Used for identification (when mapping with issues).
- `labels`: Used to determine if the PR was merged. A PR can be merged and still marked as closed, but with have Merged label.
- `merged`: Used to determine if the PR was merged.
- `baseRefOid`: Used to get the base files which provieds the prompt before/input code.
- `headRefOid`: Used to get the head files which provieds the prompt after/output code.
"""
query = """
query ($owner: String!, $name: String!, $cursor: String) {
    repository(owner: $owner, name: $name) {
        pullRequests(first: 100, after: $cursor, states: [MERGED, CLOSED], orderBy: {field: CREATED_AT, direction: DESC}) {
            pageInfo {
                endCursor
                hasNextPage
            }
            nodes {
                number
                title
                bodyText
                createdAt
                merged
                baseRefOid
                headRefOid
                labels(first: 20) {
                    nodes {
                        name
                    }
                }
            }
        }
    }
}
"""

def get_prs(owner: str, name: str, num_pages: int = None):
    """Retrieve pull requests from the GitHub repository and save them to a JSON file.
    
    This function fetches pull requests from the specified GitHub repository using the
    GitHub GraphQL API. It retrieves merged and closed PRs, ordered by creation date
    in descending order. For each PR, it collects:
    - PR number, title, body text, and creation date
    - Base and head commit hashes
    - Labels (up to 20)
    
    The function saves the PRs to 'prs.json'. Only merged PRs are saved (determined by
    either the 'merged' field or the presence of a 'Merged' label).
    
    Args:
        owner: The GitHub username or organization that owns the repository
        name: The name of the GitHub repository
        num_pages: Optional number of pages to retrieve. Each page contains 100 PRs.
                  If None, retrieves all available PRs.
    
    Note:
        The function requires the GitHub GraphQL API to be accessible via the run_query utility.
    """
    if num_pages == None:
        print("Retrieving all PRs")
    else:
        print(f"Retrieving the first {num_pages} page(s) of PRs (100 PRs/page)")

    has_next_page = True
    end_cursor = None
    pages_retrieved = 0
    prs = []

    while has_next_page:
        variables = {
            "owner": owner,
            "name": name,
            "cursor": end_cursor
        }

        result = run_query(query, variables)
        if "data" not in result:
            print(f"Error: {result}")
            break
        pr_nodes = result["data"]["repository"]["pullRequests"]["nodes"]
        for pr in pr_nodes:
            merged = pr.pop("merged")
            labels = pr.pop("labels")["nodes"]
            for label in labels:
                if label["name"] == "Merged":
                    merged = True
            if not merged:
                continue
            body_text = pr["bodyText"]
            body_text = remove_cc_block(body_text)
            body_text = remove_ghstack_block(body_text)
            pr["bodyText"] = body_text
            prs.append(pr)

        page_info = result["data"]["repository"]["pullRequests"]["pageInfo"]
        has_next_page = page_info["hasNextPage"]
        end_cursor = page_info["endCursor"]
        pages_retrieved += 1
        if pages_retrieved == num_pages:
            break

    with open("prs.json", "w") as f:
        json.dump(prs, f)

    if num_pages != None:
        print(f"end_cursor: {end_cursor}")
