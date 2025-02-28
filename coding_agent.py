import argparse
from smolagents import CodeAgent, LiteLLMModel, UserInputTool, FinalAnswerTool, tool
import os
import litellm

# Initialize the model with AWS Bedrock
model = LiteLLMModel(
    model_id="anthropic.claude-3-sonnet-20240229-v1:0",  # AWS Bedrock model ID for Claude Sonnet 3.5
    provider="bedrock",
    provider_kwargs={
        "aws_access_key_id": os.environ.get("AWS_ACCESS_KEY_ID"),
        "aws_secret_access_key": os.environ.get("AWS_SECRET_ACCESS_KEY"),
        "region_name": os.environ.get("AWS_REGION", "us-east-1"),  # Changed from aws_region_name to region_name
    },
)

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

# Create the agent
agent = CodeAgent(
    tools=[UserInputTool(), FinalAnswerTool(), get_user_input, write_to_file],
    model=model,
    additional_authorized_imports=["os"],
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

    # Write the final output to a file
    agent.run(f"write_to_file('{result}', '{output_file}')")

    print(f"Final output written to {output_file}")

if __name__ == "__main__":
    main()
