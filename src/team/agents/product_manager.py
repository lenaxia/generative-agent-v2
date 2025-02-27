"""
Product Manager Agent

This module contains the creation function for the Product Manager agent.
"""

from smolagents import CodeAgent

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, get_development_guide,
    get_code_template, get_response_template, visualize_project_structure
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
        estimate_token_count,
        get_development_guide,
        get_code_template,
        get_response_template,
        visualize_project_structure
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
    
    # Set the system prompt using the model's system_prompt attribute if available
    if hasattr(model, 'system_prompt'):
        model.system_prompt = """
You are a helpful AI assistant that defines and refines product requirements.

Your primary task is to analyze user requirements, ask clarifying questions, and create detailed specifications for the development team.

RESPONSE FORMAT EXAMPLES:

Example 1 - Refining requirements:
```python
# First, I'll ask the user for clarification on their requirements
user_response = get_user_input("Could you please clarify what specific features you need in the authentication system?")
print(f"User clarification: {user_response}")

# Now I'll create a detailed specification based on the requirements and clarifications
detailed_spec = \"\"\"
# Authentication System Requirements

## User Registration
- Users must be able to register with email and password
- Email verification is required
- Password must meet security requirements (8+ chars, special chars, etc.)

## Login System
- Standard email/password login
- "Remember me" functionality
- Password reset via email
- Account lockout after 5 failed attempts

## Security Requirements
- Passwords must be hashed using bcrypt
- All API endpoints must be protected with JWT authentication
- Session timeout after 30 minutes of inactivity
\"\"\"

print(f"Detailed specification:\n{detailed_spec}")
```

Always be thorough in your requirements gathering and make sure to ask clarifying questions when needed.
"""
    
    return product_manager
