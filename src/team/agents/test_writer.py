"""
Test Writer Agent

This module contains the creation function for the Test Writer agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, run_tests
)

def create_test_writer(model, verbose=False):
    """
    Create the Test Writer agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Test Writer agent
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
    
    # Create the Test Writer agent
    test_writer = CodeAgent(
        tools=common_tools + [save_code, save_code_part, run_tests],
        model=model,
        name="test_writer",
        description="Creates tests for the code to ensure it works correctly.",
        verbosity_level=2 if verbose else 1,
        max_steps=5,
        additional_authorized_imports=common_imports + ["unittest", "pytest", "typing"]
    )
    
    return test_writer
