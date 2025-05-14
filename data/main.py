import json
from issues import get_issues
from prs import get_prs
from utils import *
from constants import *
from diffs import parse_unified_diff
from examples import get_examples, get_examples_for_pr

def count_blocks():
    """Count the total number of files and hunks across all pull requests.
    
    Reads from prs_base.json and analyzes each PR's diff to count:
    - Total number of files changed
    - Total number of hunks across all files
    
    The results are printed to stdout.
    """
    with open("prs_base.json", "r") as f:
        prs = json.load(f)

    total_files = 0
    total_hunks = 0
    for pr in prs:
        pr_number = pr["number"]

        diff = get_diff(pr_number)
        diff_parsed = parse_unified_diff(diff)
        
        print(f"PR #{pr_number} has {len(diff_parsed)} files")
        total_files += len(diff_parsed)
        total_hunks += sum(len(file_diff["hunks"]) for file_diff in diff_parsed)

    print(f"Total files: {total_files}")
    print(f"Total hunks: {total_hunks}")


pr = {"number": 155837, "title": "Change _hfstorage to hfstorage", "bodyText": "Summary: Change HF classes to not have an underscore, there-by making them public, we will add documentation to them following this\nTest Plan:\nensure existing tests pass\nRollback Plan:\nDifferential Revision: D76364024", "createdAt": "2025-06-12T20:29:32Z", "baseRefOid": "bee93f9f0d16f4f563812bb5c16e862de15724c1", "headRefOid": "935d6e3da73bff85f08c78383595bf50e899eb23"}
if __name__ == "__main__":
    # get_prs(REPO_OWNER, REPO_NAME, 1)
    # get_issues(REPO_OWNER, REPO_NAME, 1)
    # get_examples_for_pr(pr)
    get_examples()
