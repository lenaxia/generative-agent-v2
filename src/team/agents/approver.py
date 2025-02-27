"""
Approver Agent

This module contains the creation function for the Approver agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, run_tests, 
    execute_code
)

def create_approver(model, verbose=False):
    """
    Create the Approver agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Approver agent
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
    
    # Create the Approver agent
    approver = CodeAgent(
        tools=common_tools + [run_tests, execute_code],
        model=model,
        name="approver",
        description="Makes final approval decisions on the code.",
        verbosity_level=2 if verbose else 1,
        max_steps=3,
        additional_authorized_imports=common_imports
    )
    
    return approver
