import argparse
from smolagents import CodeAgent, LiteLLMModel, UserInputTool, FinalAnswerTool, tool
import os
import litellm

# Initialize the model with AWS Bedrock
model_kwargs = {}

# Check for AWS credentials
aws_access_key = os.environ.get("AWS_ACCESS_KEY_ID")
aws_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
aws_region = os.environ.get("AWS_REGION", "us-east-1")

if aws_access_key and aws_secret_key:
    # Configure for AWS Bedrock
    os.environ["LITELLM_AWS_ACCESS_KEY_ID"] = aws_access_key
    os.environ["LITELLM_AWS_SECRET_ACCESS_KEY"] = aws_secret_key
    os.environ["LITELLM_AWS_REGION_NAME"] = aws_region
    
    # Use a Bedrock model
    model_id = "anthropic.claude-3-sonnet-20240229-v1:0"
    
    # Set model ID
    model_kwargs["model_id"] = model_id
else:
    # Default to a reasonable model
    model_kwargs["model_id"] = "gpt-4"
    
# Set temperature for more deterministic responses
model_kwargs["temperature"] = 0.2

model = LiteLLMModel(**model_kwargs)

# Define a tool to get user input
@tool
def get_user_input(prompt: str) -> str:
    """
    Gets input from the user with a custom prompt.
    
    Args:
        prompt: The prompt to display to the user.
    """
    return input(prompt)

# Define a tool to write the final output to a file
@tool
def write_to_file(code: str, filename: str) -> str:
    """
    Writes code to a file.
    
    Args:
        code: The code content to write.
        filename: The name of the file to write to.
    """
    with open(filename, "w") as f:
        f.write(code)
    return f"Code written to {filename}"

# Custom system prompt that explicitly instructs the LLM to store code in a variable
custom_system_prompt = """You are a helpful AI coding assistant that writes Python code based on user requirements.

When writing code:
1. ALWAYS store your complete code solution in a variable named 'code_solution'
2. NEVER execute the code directly
3. After storing the code in the variable, use the write_to_file function to save it to disk

Example format:
```python
# Store the complete solution in a variable
code_solution = '''
def hello_world():
    print("Hello, world!")
    
if __name__ == "__main__":
    hello_world()
'''

# Write the solution to a file
write_to_file(code_solution, "hello_world.py")
```

Follow this format for ALL coding tasks. Always include proper documentation, error handling, and follow best practices.
"""

# Set the system prompt on the model if it has that attribute
if hasattr(model, 'system_prompt'):
    model.system_prompt = custom_system_prompt

# Create the agent
agent = CodeAgent(
    tools=[UserInputTool(), FinalAnswerTool(), get_user_input, write_to_file],
    model=model,
    # Removed system_prompt parameter
    additional_authorized_imports=[
        # Already authorized imports
        'statistics', 'time', 'os', 're', 'itertools', 'random', 'queue', 'math', 
        'stat', 'datetime', 'unicodedata', 'collections',
        # Additional useful imports
        'requests', 'json', 'sys', 'csv', 'io', 'pathlib', 'urllib', 'base64',
        'hashlib', 'logging', 'functools', 'operator', 'copy', 'string', 'typing',
        'tempfile', 'shutil', 'glob', 'zipfile', 'gzip', 'tarfile', 'configparser',
        'argparse', 'xml', 'html', 'uuid', 'socket', 'email', 'calendar'
    ],
    verbosity_level=2
)

def main():
    parser = argparse.ArgumentParser(description="Coding Agent CLI")
    parser.add_argument("--output", type=str, default=None, help="Output file name")
    args = parser.parse_args()

    # Prompt the user for instructions
    task = input("Enter your coding instructions: ")

    # Run the agent
    result = agent.run(task)

    # Get the output file name from the user if not provided
    if not args.output:
        output_file = input("Enter the output file name: ")
    else:
        output_file = args.output

    # Write the final output to a file if it hasn't been written already
    print(f"Final output: {result}")
    print(f"You can find your code in the file specified during the agent's execution.")

if __name__ == "__main__":
    main()
