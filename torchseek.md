
### Model
*DeekSeek-V3-Base*
This is DeekSeek's most recent base model. It is the base model that DeepSeek-V3 (chatbot) and DeepSeek-R1 (reasoning model) were fine-tuned on.

It is available on HuggingFace

### Inference
SGLang


### Datasets
- The Stack [https://huggingface.co/datasets/bigcode/the-stack]: large dataset of raw code files of many languages
- The Stack Dedup [https://huggingface.co/datasets/bigcode/the-stack-dedup]: same as The Stack but with duplicates removed
- CodeParrot [https://huggingface.co/datasets/transformersbook/codeparrot]: raw python files
- CodeParrot Clean [https://huggingface.co/datasets/codeparrot/codeparrot-clean]: same as CodeParrot but with duplicates removed

#### Generating Dataset from PyTorch GitHub
Structure: Issues and PRs
Ideal Data Format:
{
    "prompt": <issue description>,
    "input": <code files touched in pr pre-commits>,
    "output": <code files touched in pr post-commits>
}

This requires a large collection of issues with corresponding prs


### Training



### GitHub PR notes
The PyTorch repo has some quirks that make data retrival harder:
- PRs don't have any closingIssuesReferences attached
- Issues don't have any closedByPullRequestsReferences attached
- Commits don't have any associatedPullRequests attached
- Commits from a PR can be merged into main and and the PR is still marked as closed (not merged)

This leads to the followed methods:
- To try and connect PRs with the issues they close a scan of the PR/Issue body and comments is done to look for mentions
- Commits shas are retrieved from the PR queries
- To see if a PR was actually merged, either its state must be merged, or its state must be closed AND it must have the "Merged" label

### Progress
Have mini version of the DeepSeek-V3-Base model for local testing

Infrastructure is in place to:
- pull PRs and issues and link them if they're related
- pull PR diffs, base files, and head files
- separate out the smallest logical code block for each change in the base and head files

Up Next: generate prompt instructions from the PR title, body text, and comments

You have:
- PR title
- PR body
- Issue title (possibly)
- Issue body (possibly)
- LLMS that can summarize

Two cases:
- PR does not have referenced issues
- PR has referenced issues

#### PR does not have referenced issues
The PR bodies rarely contain useful information. They're mostly used for referencing issues, stacks of related PRs (from ghstack), and tagging users. The best option here is to either just use the title, or feed the title and body into an LLM and have it summarize. 

Ideal behavior: Ask model to make a change and have the model make the code change. This structure would be like

{
    "prompt/instruction": <description of change to be made>,
    "input/before": <code files touched in pr pre-commits>,
    "output/after": <code files touched in pr post-commits>
}

#### PR has referenced issues
Lot of options here. Easiest would to feed issue and PR bodies and titles into LLM and have it summarize everything into an instruction. The issue title usually has the most clear statement of what the issue is. The body is usually steps to reproduce, stack traces, some possible findings.


Ideal behavior: Feed in an issue (title and body) to the model and have model make the fix. This implies ignoring the PR information and feed in the issue information raw. 

{
    "prompt/issue": <description of issue>,
    "input/before": <code files touched in pr pre-commits>,
    "output/after": <code files touched in pr post-commits>
}

The prompt itself could be something like 
"
Title: ...

Description: ...
"
or these could be split up in the json:

{
    "issue title": <issue title>,
    "issue description": <issue description>
    "input/before": <code files touched in pr pre-commits>,
    "output/after": <code files touched in pr post-commits>
}


#### How to include multiple code blocks and mutiple files in before/after code
PRs get broken up so that there is a single hunk per example. The structure is
{
    "instruction": <PR title>
    "file": <file path>
    "input": <base code hunk>
    "output": <head code hunk>
}
If there are multiple hunks in a file it will become multiple examples with the same instruction and file field. 

Issues are only a single example since all the interconnected code may be relevant to fix the issue. Also, since issues are connected to a PR which will be scraped with all the PRs, there will already be examples of the changes split up by file and hunk. The format for issue examples is
{
    "issue": <issue title>
    "description": <issue description>
    "changes": [
        {
            "file": <file path>
            "input": <base code hunk>
            "output": <head code hunk>
        },
        {
            "file": <file path>
            "input": <base code hunk>
            "output": <head code hunk>
        }
    ]
}



