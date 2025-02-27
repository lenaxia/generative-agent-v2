"""
System Designer Agent

This module contains the creation function for the System Designer agent,
which combines the roles of Architect and Designer.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, create_diagram, create_component_file, 
    write_design_document, write_design_document_part
)

def create_system_designer(model, verbose=False):
    """
    Create the System Designer agent that handles both high-level architecture
    and detailed design specifications.
    
    Args:
        model: The model to use for the agent
        verbose: Whether to enable verbose output
        
    Returns:
        The System Designer agent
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
    
    # Create the System Designer agent with all design-related tools
    system_designer = CodeAgent(
        tools=common_tools + [
            save_code, 
            save_code_part, 
            create_diagram, 
            create_component_file, 
            write_design_document,
            write_design_document_part
        ],
        model=model,
        name="system_designer",
        description="Designs both high-level architecture and detailed specifications, including component interactions, interfaces, and data structures.",
        verbosity_level=2 if verbose else 1,
        max_steps=10,  # Increased steps since this agent handles more responsibilities
        additional_authorized_imports=common_imports + ["inspect", "typing"]
    )
    
    return system_designer
