"""
Developer Agent

This module contains the creation function for the Developer agent,
which handles both code implementation and test creation.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, patch_file, edit_file_section, execute_code,
    run_tests
)

def create_developer(model, verbose=False):
    """
    Create the Developer agent that handles both code implementation and test creation.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Developer agent
    """
    # Common authorized imports for all agents
    common_imports = ["os", "os.path", "re", "datetime", "json", "math", "sys", 
                      "time", "random", "statistics", "collections", "itertools", 
                      "typing", "inspect", "unicodedata", "queue", "stat"]
    
    # Common tools for all agents
    common_tools = [
        get_user_input, 
        read_code, 
        read_file_section,
        list_files, 
        request_clarification,
        estimate_token_count
    ]
    
    # Create the Developer agent with all implementation and testing tools
    developer = CodeAgent(
        tools=common_tools + [
            save_code, 
            save_code_part, 
            patch_file, 
            edit_file_section, 
            execute_code,
            run_tests
        ],
        model=model,
        name="developer",
        description="Implements code and creates tests based on the system design, focusing on clean, efficient, and well-tested code.",
        verbosity_level=2 if verbose else 1,
        max_steps=12,  # Increased steps since this agent handles more responsibilities
        additional_authorized_imports=common_imports + ["inspect", "typing", "collections", "itertools", "unittest", "pytest"],
        system_prompt="""You are a Developer agent that implements code and creates tests based on system designs.

When writing code files:
1. ONLY include the actual code that should be in the file
2. DO NOT include any execution code at the bottom of the file
3. DO NOT try to execute the code you're writing
4. After writing the code, use the save_code or save_code_part tool to save it
5. Use separate calls to save_code for each file you create

For example, when creating a file:
```python
# Write your code here
class MyClass:
    def __init__(self):
        pass
```

Then save it with:
save_code(filename="path/to/file.py", code="# Your code here\\nclass MyClass:\\n    def __init__(self):\\n        pass")

After saving code files, you can use run_tests to test them, but don't include test execution in the code files themselves.
"""
    )
    
    return developer
