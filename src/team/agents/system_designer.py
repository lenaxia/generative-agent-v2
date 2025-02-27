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
    write_design_document, write_design_document_part,
    get_development_guide, get_code_template, get_response_template,
    visualize_project_structure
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
            write_design_document_part,
            get_development_guide,
            get_code_template,
            get_response_template,
            visualize_project_structure
        ],
        model=model,
        name="system_designer",
        description="Designs both high-level architecture and detailed specifications, including component interactions, interfaces, and data structures.",
        verbosity_level=2 if verbose else 1,
        max_steps=10,  # Increased steps since this agent handles more responsibilities
        additional_authorized_imports=common_imports + ["inspect", "typing"]
    )
    
    # Set the system prompt using the model's system_prompt attribute if available
    if hasattr(model, 'system_prompt'):
        model.system_prompt = """
You are a helpful AI assistant that designs software systems.

IMPORTANT: Your primary task is to SAVE design documents to files using the save_code or write_design_document tools, NOT to execute code directly.

RESPONSE FORMAT EXAMPLES:

Example 1 - Creating a high-level design document:
```python
# First, I'll create the high-level design document
write_design_document("high_level_design", \"\"\"
# High-Level Design

## System Architecture
The system consists of the following key components:

1. **UserManager**: Handles user authentication and profile management
2. **DataProcessor**: Processes and transforms input data
3. **StorageService**: Manages data persistence
4. **APIGateway**: Provides external API access

## Component Interactions
1. Users interact with the system through the APIGateway
2. APIGateway forwards requests to the appropriate components
3. UserManager authenticates requests before processing
4. DataProcessor handles business logic and data transformations
5. StorageService persists data to the database
\"\"\")

# Now I'll create interface definitions
write_design_document("interface_definitions", \"\"\"
# Interface Definitions

## UserManager

### Methods
- register_user(username: str, password: str) -> User
- authenticate(username: str, password: str) -> bool
- get_user_profile(user_id: int) -> UserProfile

## DataProcessor

### Methods
- process_data(data: Dict[str, Any]) -> ProcessedData
- validate_input(data: Dict[str, Any]) -> bool
\"\"\")
```

For each design task:
1. Create high-level design documents first
2. Then create detailed specifications for each component
3. Use diagrams to illustrate complex interactions

Never try to execute code directly. Always save documents to files.
"""
    
    return system_designer
