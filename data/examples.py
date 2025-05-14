import base64
import json
from utils import *
from constants import *
from diffs import parse_unified_diff
from blocks import get_enclosing_block_py, get_enclosing_block_cpp, get_enclosing_block_cu

def get_blocks_for_hunk(hunk: dict[str, any], file_name: str, base_file: str, head_file: str) -> tuple[str, str] | tuple[None, None]:
    """Extract the code blocks containing a hunk's changes from both base and head refs.
    
    Args:
        hunk: Dictionary containing hunk information including start lines and lengths
        file_name: Name of the file being changed
        base_file: Content of the file in the base ref
        head_file: Content of the file in the head ref
        
    Returns:
        Tuple of (base_block, head_block) containing the code blocks that contain the changes,
        or (None, None) if the file type is not supported
    """
    base_start = hunk["base_start"] + hunk["num_context_lines"]
    head_start = hunk["head_start"] + hunk["num_context_lines"]
    base_end = base_start + hunk["base_length"]
    head_end = head_start + hunk["head_length"]

    if is_file_python(file_name):
        print(f"Getting Python block for {file_name} at line {base_start}")
        base_block = get_enclosing_block_py(base_file, base_start, (base_start, base_end))
        head_block = get_enclosing_block_py(head_file, head_start, (head_start, head_end))
    elif is_file_cpp(file_name):
        base_block = get_enclosing_block_cpp(base_file, base_start)
        head_block = get_enclosing_block_cpp(head_file, head_start)
    elif is_file_cuda(file_name):
        base_block = get_enclosing_block_cu(base_file, base_start)
        head_block = get_enclosing_block_cu(head_file, head_start)
    else:
        print(f"Error: Unknown file type: {file_name}")
        return None, None
    
    return base_block, head_block

def get_examples_for_pr(pr: dict[str, any]) -> list[dict[str, any]]:
    """Generate training examples from a pull request's changes.
    
    For each file changed in the PR, extracts code blocks containing the changes
    and creates examples with the PR title as instruction.
    
    Args:
        pr: Dictionary containing PR information including number, title, and commit hashes
        
    Returns:
        List of dictionaries, each containing:
        - instruction: The PR title
        - file: Name of the changed file
        - input: Code block from base ref
        - output: Code block from head ref
    """
    print(f"Getting examples for PR #{pr['number']} {pr['title']}")
    pr_number = pr["number"]
    pr_title = pr["title"]
    pr_base_ref_oid = pr["baseRefOid"]
    pr_head_ref_oid = pr["headRefOid"]

    diff = get_diff(pr_number)
    diff_parsed = parse_unified_diff(diff)

    examples = []

    for file_diff in diff_parsed:
        if not is_file_supported(file_diff["file"]):
            continue
        print(f"Processing file {file_diff['file']}")
        file_name = file_diff["file"]

        base_file_response = get_file_at_ref(file_name, pr_base_ref_oid)
        base_file = ""
        # If the file was newly created there will be no content in the base ref
        if "content" in base_file_response:
            base_file = base64.b64decode(base_file_response["content"]).decode("utf-8")

        # If the file was deleted there will be no content in the head ref
        head_file_response = get_file_at_ref(file_name, pr_head_ref_oid)
        head_file = ""
        if "content" in head_file_response:
            head_file = base64.b64decode(head_file_response["content"]).decode("utf-8")

        hunks = file_diff["hunks"]

        for hunk in hunks:
            print(f"Processing hunk {hunk['head_start']}")
            base_block, head_block = get_blocks_for_hunk(hunk, file_name, base_file, head_file)
            if base_block is not None and head_block is not None:
                example = {"instruction": pr_title, "file": file_name, "input": base_block, "output": head_block}
                # There are cases where multiple hunks touch the same block
                if example not in examples:
                    examples.append(example)
    
    return examples

def get_example_for_issue(issue: dict[str, any], pr: dict[str, any]) -> dict[str, any] | None:
    """Generate a training example from an issue and its associated PR.
    
    Extracts code blocks from all files changed in the PR and combines them with
    the issue information to create a comprehensive example.
    
    Args:
        issue: Dictionary mapping issue number to issue information including title and body
        pr: Dictionary mapping PR number to PR information including commit hashes
        
    Returns:
        Dictionary containing:
        - issue: The issue title
        - description: The issue body text
        - input: Dictionary mapping file names to their base ref code blocks
        - output: Dictionary mapping file names to their head ref code blocks
    """
    print(f"Getting example for issue {issue['number']} {issue['title']}")
    issue_title = issue["title"]
    issue_body = issue["bodyText"]
    pr_base_ref_oid = pr["baseRefOid"]
    pr_head_ref_oid = pr["headRefOid"]

    diff = get_diff(pr["number"])
    diff_parsed = parse_unified_diff(diff)
    
    changes = []
    
    for file_diff in diff_parsed:
        if not is_file_supported(file_diff["file"]):
            continue
        print(f"Processing file {file_diff['file']}")
        file_name = file_diff["file"]

        # If the file was newly created there will be no content in the base ref
        base_file_response = get_file_at_ref(file_name, pr_base_ref_oid)
        base_file = ""
        if "content" in base_file_response:
            base_file = base64.b64decode(base_file_response["content"]).decode("utf-8")

        # If the file was deleted there will be no content in the head ref
        head_file_response = get_file_at_ref(file_name, pr_head_ref_oid)
        head_file = ""
        if "content" in head_file_response:
            head_file = base64.b64decode(head_file_response["content"]).decode("utf-8")

        hunks = file_diff["hunks"]

        for hunk in hunks:
            print(f"Processing hunk {hunk['head_start']}")
            base_block, head_block = get_blocks_for_hunk(hunk, file_name, base_file, head_file)
            if base_block is not None and head_block is not None:
                changes.append({
                    "file": file_name,
                    "input": base_block,
                    "output": head_block
                })
        
    if changes:
        return {"issue": issue_title, "description": issue_body, "changes": changes}
    return None

def get_examples():
    """Generate all training examples from PRs and issues.
    
    Reads from prs.json and issues.json, links PRs to their related issues,
    and generates examples for both standalone PRs and issue-related changes.
    The examples are saved to examples.json.
    """
    with open("prs.json", "r") as f:
        prs = json.load(f)

    with open("issues.json", "r") as f:
        issues = json.load(f)

    prs = {pr["number"]: pr for pr in prs}
    issues = {issue["number"]: issue for issue in issues}
    links = link_prs_and_issues(prs, issues)
    examples = []

    for pr_number, pr in prs.items():
        if pr_number in links:
            issue_numbers = links[pr_number]
            for issue_number in issue_numbers:
                issue = issues[issue_number]
                issue_example = get_example_for_issue(issue, pr)
                if issue_example:
                    examples.append(issue_example)
        
        pr_examples = get_examples_for_pr(pr)
        examples.extend(pr_examples)

    with open("examples.json", "w") as f:
        json.dump(examples, f, indent=4)