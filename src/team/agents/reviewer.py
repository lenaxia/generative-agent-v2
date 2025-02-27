"""
Reviewer Agent

This module contains the creation function for the Reviewer agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, run_tests, 
    patch_file, edit_file_section
)

def create_reviewer(model, verbose=False):
    """
    Create the Reviewer agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Reviewer agent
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
    
    # Create the Reviewer agent
    reviewer = CodeAgent(
        tools=common_tools + [run_tests, patch_file, edit_file_section],
        model=model,
        name="reviewer",
        description="Reviews the code for quality, bugs, and potential improvements.",
        verbosity_level=2 if verbose else 1,
        max_steps=5,
        additional_authorized_imports=common_imports + ["inspect"]
    )
    
    return reviewer
