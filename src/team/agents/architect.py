"""
Architect Agent

This module contains the creation function for the Architect agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, create_diagram
)

def create_architect(model, verbose=False):
    """
    Create the Architect agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Architect agent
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
    
    # Create the Architect agent
    architect = CodeAgent(
        tools=common_tools + [save_code, save_code_part, create_diagram],
        model=model,
        name="architect",
        description="Designs the high-level architecture, system components, and their interactions.",
        verbosity_level=2 if verbose else 1,
        max_steps=5,
        additional_authorized_imports=common_imports + ["inspect"]
    )
    
    return architect
