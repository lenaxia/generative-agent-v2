"""
Coder Agent

This module contains the creation function for the Coder agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, patch_file, edit_file_section, execute_code
)

def create_coder(model, verbose=False):
    """
    Create the Coder agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Coder agent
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
    
    # Create the Coder agent
    coder = CodeAgent(
        tools=common_tools + [
            save_code, 
            save_code_part, 
            patch_file, 
            edit_file_section, 
            execute_code
        ],
        model=model,
        name="coder",
        description="Implements the code based on the architect's design and designer's specifications.",
        verbosity_level=2 if verbose else 1,
        max_steps=8,
        additional_authorized_imports=common_imports + ["inspect", "typing", "collections", "itertools"]
    )
    
    return coder
