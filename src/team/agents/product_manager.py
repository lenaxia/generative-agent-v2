"""
Product Manager Agent

This module contains the creation function for the Product Manager agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count
)

def create_product_manager(model, verbose=False):
    """
    Create the Product Manager agent.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The Product Manager agent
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
    
    # Create the Product Manager agent
    product_manager = CodeAgent(
        tools=common_tools,
        model=model,
        name="product_manager",
        description="Defines product requirements and coordinates the development team.",
        verbosity_level=2 if verbose else 1,
        max_steps=5,
        additional_authorized_imports=common_imports
    )
    
    return product_manager
