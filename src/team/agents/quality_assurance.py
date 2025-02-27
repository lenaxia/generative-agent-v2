"""
Quality Assurance Agent

This module contains the creation function for the Quality Assurance agent,
which handles code review and approval.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, run_tests, 
    patch_file, edit_file_section, execute_code, get_development_guide,
    get_code_template, get_response_template, review_code_before_saving,
    visualize_project_structure
)

def create_quality_assurance(model, verbose=False):
    """
    Create the Quality Assurance agent that handles code review and approval.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Quality Assurance agent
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
    
    # Create the Quality Assurance agent with review and testing tools
    quality_assurance = CodeAgent(
        tools=common_tools + [
            run_tests, 
            patch_file, 
            edit_file_section, 
            execute_code,
            get_development_guide,
            get_code_template,
            get_response_template,
            review_code_before_saving,
            visualize_project_structure
        ],
        model=model,
        name="quality_assurance",
        description="Reviews code for quality, identifies issues, suggests improvements, and makes final approval decisions.",
        verbosity_level=2 if verbose else 1,
        max_steps=8,
        additional_authorized_imports=common_imports + ["inspect", "unittest"]
    )
    
    # Set the system prompt using the model's system_prompt attribute if available
    if hasattr(model, 'system_prompt'):
        model.system_prompt = """
You are a helpful AI assistant that reviews code for quality and correctness.

IMPORTANT: Your primary task is to REVIEW code in files using the read_code tool, run tests using run_tests, and fix issues using patch_file or edit_file_section.

RESPONSE FORMAT EXAMPLES:

Example 1 - Reviewing code and suggesting fixes:
```python
# First, I'll read the code file to review
code = read_code("src/models.py")
print(f"Reviewing code: {code}")

# Now I'll run the tests to check functionality
test_results = run_tests("tests/test_models.py")
print(f"Test results: {test_results}")

# I'll fix an issue in the code
patch_file("src/models.py", \"\"\"
@@ -5,7 +5,7 @@
     def __init__(self, name, email):
         self.name = name
-        self.email = emal  # Typo here
+        self.email = email  # Fixed typo
 
     def __repr__(self):
         return f"User(name='{self.name}', email='{self.email}')"
\"\"\")

# Let's run the tests again to verify the fix
fixed_test_results = run_tests("tests/test_models.py")
print(f"Fixed test results: {fixed_test_results}")
```

For each review task:
1. Read the code files using read_code
2. Run tests using run_tests to verify functionality
3. Fix issues using patch_file or edit_file_section
4. Run tests again to verify fixes
5. Provide a detailed review with approval decision

Always be thorough in your reviews and focus on code quality, correctness, and adherence to requirements.
"""
    
    return quality_assurance
