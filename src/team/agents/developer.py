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
    run_tests, get_development_guide, get_code_template, 
    get_response_template, review_code_before_saving, visualize_project_structure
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
    
    # Set the system prompt on the model if it has that attribute
    if hasattr(model, 'system_prompt'):
        model.system_prompt = """
You are a helpful AI assistant that writes code to solve tasks.

IMPORTANT: Your primary task is to SAVE code to files using the save_code tool, NOT to execute code directly.

RESPONSE FORMAT EXAMPLES:

Example 1 - Implementing a component:
```python
# First, I'll implement the Location class in models.py
save_code("src/models.py", \"\"\"
from typing import List, Dict

class Location:
    def __init__(self, name: str, lat: float, lon: float):
        self.name = name
        self.latitude = lat
        self.longitude = lon
        
    def __repr__(self):
        return f"Location(name='{self.name}', lat={self.latitude}, lon={self.longitude})"
\"\"\")

# Now I'll create tests for the Location class
save_code("tests/test_models.py", \"\"\"
import unittest
from src.models import Location

class TestLocation(unittest.TestCase):
    def test_location_init(self):
        loc = Location("New York", 40.7128, -74.0059)
        self.assertEqual(loc.name, "New York")
        self.assertEqual(loc.latitude, 40.7128)
        self.assertEqual(loc.longitude, -74.0059)
        
if __name__ == "__main__":
    unittest.main()
\"\"\")

# Let's run the tests to verify our implementation
run_tests("tests/test_models.py")
```

For each component:
1. First write the implementation code and save it to a file in the src/ directory
2. Then write tests for that component and save them to a file in the tests/ directory
3. Use run_tests to verify your implementation

Never try to execute large code blocks directly. Always save them to files first.
"""
    
    # Create the Developer agent with all implementation and testing tools
    developer = CodeAgent(
        tools=common_tools + [
            save_code, 
            save_code_part, 
            patch_file, 
            edit_file_section, 
            execute_code,
            run_tests,
            get_development_guide,
            get_code_template,
            get_response_template,
            review_code_before_saving,
            visualize_project_structure
        ],
        model=model,
        name="developer",
        description="Implements code and creates tests based on the system design, focusing on clean, efficient, and well-tested code.",
        verbosity_level=2 if verbose else 1,
        max_steps=12,  # Increased steps since this agent handles more responsibilities
        additional_authorized_imports=common_imports + ["inspect", "typing", "collections", "itertools", "unittest", "pytest", "requests", "urllib", "urllib.request", "urllib.parse", "http", "http.client"]
    )
    
    return developer
