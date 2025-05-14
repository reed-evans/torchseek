import re

def parse_unified_diff(diff_text: str) -> list[dict]:
    """Parse a unified diff format string into a structured representation.
    
    This function processes a Git unified diff format string and breaks it down into
    a list of file diffs, where each file diff contains information about the file
    being changed and a list of hunks representing the actual changes.
    
    Args:
        diff_text: A string containing the unified diff format text, typically from
                  a Git diff command output.
    
    Returns:
        A list of dictionaries, where each dictionary represents a file diff with the
        following structure:
        {
            'file': str,              # Path to the file being changed
            'base_commit': str,       # Base commit hash
            'head_commit': str,       # Head commit hash
            'hunks': [                # List of change hunks
                {
                    'base_start': int,    # Starting line number in base version
                    'base_length': int,   # Number of lines in base version
                    'head_start': int,    # Starting line number in head version
                    'head_length': int,   # Number of lines in head version
                    'num_context_lines': int, # Number of context lines before the first change
                    'function': str,      # Function name or context (if available)
                    'changes': [          # List of line changes
                        {
                            'type': str,  # One of: 'add', 'remove', 'context'
                            'line': str   # The actual line content
                        },
                        ...
                    ]
                },
                ...
            ]
        }
    
    Example:
        >>> diff = '''diff --git a/file.txt b/file.txt
        ... index abc123..def456 100644
        ... @@ -1,3 +1,4 @@
        ...  unchanged line
        ... -removed line
        ... +added line
        ... +another added line
        ...  unchanged line'''
        >>> parse_unified_diff(diff)
        [{'file': 'file.txt', 'base_commit': 'abc123', 'head_commit': 'def456',
          'hunks': [{'base_start': 1, 'base_length': 3, 'head_start': 1,
                    'head_length': 4, 'num_context_lines': 3, 'function': '',
                    'changes': [...]}]}]
    """
    files = []
    file_diff = None
    hunk = None
    current_changes = []
    num_context_lines = 0

    lines = diff_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]

        # Start of a new file diff
        if line.startswith('diff --git'):
            # Flush previous file and hunk if present
            if file_diff:
                if hunk:
                    hunk['changes'] = current_changes
                    file_diff['hunks'].append(hunk)
                    hunk = None
                    current_changes = []
                    num_context_lines = 0
                files.append(file_diff)

            m = re.match(r'diff --git a/(.+?) b/(.+)', line)
            if m:
                file_diff = {
                    'file': m.group(2),
                    'commit_base': '',
                    'commit_head': '',
                    'hunks': []
                }
            i += 1
            continue

        # File version information
        elif line.startswith('index') and file_diff:
            m = re.match(r'index ([0-9a-f]+)\.\.([0-9a-f]+)', line)
            if m:
                file_diff['commit_base'] = m.group(1)
                file_diff['commit_head'] = m.group(2)

        # Start of a new hunk
        elif line.startswith('@@') and file_diff:
            if hunk:
                hunk['changes'] = current_changes
                file_diff['hunks'].append(hunk)
                hunk = None
                current_changes = []
                num_context_lines = 0

            m = re.match(r'@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@ ?(.*)', line)
            if m:
                base_start = int(m.group(1))
                base_length = int(m.group(2) or '1')
                head_start = int(m.group(3))
                head_length = int(m.group(4) or '1')
                context = m.group(5).strip()
                hunk = {
                    'base_start': base_start,
                    'base_length': base_length,
                    'head_start': head_start,
                    'head_length': head_length,
                    'function': context,
                    'changes': []
                }

        # Hunk content (line additions, deletions, context)
        elif file_diff and hunk:
            if line.startswith('+'):
                current_changes.append({'type': 'add', 'line': line[1:]})
                if "num_context_lines" not in hunk:
                    hunk['num_context_lines'] = num_context_lines
            elif line.startswith('-'):
                current_changes.append({'type': 'remove', 'line': line[1:]})
                if "num_context_lines" not in hunk:
                    hunk['num_context_lines'] = num_context_lines
            elif line.startswith(' '):
                current_changes.append({'type': 'context', 'line': line[1:]})
                num_context_lines += 1

        i += 1

    # Final flush
    if hunk and file_diff:
        hunk['changes'] = current_changes
        file_diff['hunks'].append(hunk)
        files.append(file_diff)

    return files


if __name__ == "__main__":
    with open("test.diff", "r") as f:
        diff_text = f.read()

    parsed = parse_unified_diff(diff_text)

    from pprint import pprint
    pprint(parsed)
