import requests
import re
from constants import *
from dateutil.parser import isoparse
import io
import tokenize
from collections import defaultdict

headers = {
    "Authorization": f"bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json"
}

def run_query(query: str, variables: dict = None) -> str:
    response = requests.post(GRAPHQL_API_URL, json={"query": query, "variables": variables}, headers=headers)
    if response.status_code != requests.codes.ok:
        raise Exception(f"Query failed with status code {response.status_code}: {response.text}")
    return response.json()

def get_diff(pr_number: int) -> str:
    url = f"{REST_API_URL}/repos/{REPO_OWNER}/{REPO_NAME}/pulls/{pr_number}"
    custom_headers = headers.copy()
    custom_headers["Accept"] = "application/vnd.github.v3.diff"
    response = requests.get(url, headers=custom_headers)
    return response.text

def get_file_at_ref(file: str, sha: str) -> dict[str, any]:
    url = f"{REST_API_URL}/repos/{REPO_OWNER}/{REPO_NAME}/contents/{file}?ref={sha}"
    return requests.get(url, headers=headers).json()

def remove_cc_block(text: str) -> str:
    # Matches "cc" followed by any @mentions till the end of string
    return re.sub(r"\n*cc\s+@[\w\-]+(?:\s+@[\w\-]+)*\s*", "", text, flags=re.IGNORECASE)

def remove_ghstack_block(text: str) -> str:
    # Matches "Stack from ghstack (oldest at bottom):" followed by PR list
    return re.sub(r"Stack from ghstack \(oldest at bottom\):\n*(?:([-> ]*)?#\d+\n?)*", "", text, flags=re.IGNORECASE)

def is_file_python(file: str) -> bool:
    return file.endswith(".py")

def is_file_cpp(file: str) -> bool:
    return file.endswith(".cpp") or file.endswith(".cc") or file.endswith(".c") or file.endswith(".h") or file.endswith(".hpp")

def is_file_cuda(file: str) -> bool:
    return file.endswith(".cu") or file.endswith(".cuh")

def is_file_supported(file: str) -> bool:
    return is_file_python(file) or is_file_cpp(file) or is_file_cuda(file)

def remove_comments_python(source_code: str) -> str:
    # Lines are used to preserve indentation (tokenize does not fully capture it)
    lines = source_code.splitlines()
    lines = [line + "\n" for line in lines]
    tokens = tokenize.generate_tokens(io.StringIO(source_code).readline)

    line_tokens = defaultdict(list)
    for item in tokens:
        line_tokens[item[4]].append(item)

    for i, line in enumerate(lines):
        tokens = line_tokens[line]
        for tok_type, _, start, end, _ in tokens:
            if tok_type == tokenize.COMMENT:
                lines[i] = line[:start[1]] + line[end[1]:]
                if (lines[i].isspace()):
                    lines[i] = ""

    return "".join(lines)

def link_prs_and_issues(prs: dict[int, dict[str, any]], issues: dict[int, dict[str, any]]) -> dict[int, set[int]]:
    links = {}

    for issue in issues.values():
        events = issue["timelineItems"]["nodes"]
        for event in events:
            source = event.get("source", {})
            if source and source["__typename"] == "PullRequest":
                pr_number = source["number"]
                # Skip PRs linked from other repos
                if not source["url"].startswith(f"https://github.com/{REPO_OWNER}/{REPO_NAME}/"):
                    continue
                # Skip PRs that were created before the issue
                if pr_number in prs and isoparse(issue["createdAt"]) > isoparse(prs[pr_number]["createdAt"]):
                    continue
                if pr_number == issue["number"]:
                    continue
                links[pr_number] = links.get(pr_number, set()) | {issue["number"]}

    return links