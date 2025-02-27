"""
Quality Assurance Agent

This module contains the creation function for the Quality Assurance agent,
which handles code review and approval.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, run_tests, 
    patch_file, edit_file_section, execute_code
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
        tools=common_tools + [run_tests, patch_file, edit_file_section, execute_code],
        model=model,
        name="quality_assurance",
        description="Reviews code for quality, identifies issues, suggests improvements, and makes final approval decisions.",
        verbosity_level=2 if verbose else 1,
        max_steps=8,
        additional_authorized_imports=common_imports + ["inspect", "unittest"]
    )
    
    return quality_assurance
